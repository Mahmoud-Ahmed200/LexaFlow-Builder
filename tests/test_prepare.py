"""Small regressions for irreversible information loss and graph correctness."""

import copy
import json
from pathlib import Path

import pytest

from builder.prepare import clean, fingerprint, graph_stats, normalized, run
from builder.validator import validate


def workflow():
    return dict(
        nodes=[
            dict(
                id=str(i),
                name=f"N{i}",
                type="n8n-nodes-base.set",
                typeVersion=3.4,
                position=[i, 0],
                parameters={},
            )
            for i in range(3)
        ],
        connections={
            "N0": {
                "main": [
                    [
                        dict(node="N1", type="main", index=0),
                        dict(node="N2", type="main", index=0),
                    ]
                ]
            }
        },
    )


def test_redaction_preserves_graph_and_runtime_references():
    w = workflow()
    w["nodes"][0]["credentials"] = {"api": {"id": "private", "name": "personal"}}
    w["nodes"][0]["parameters"] = {
        "password": "hidden",
        "token": "={{ $env.TOKEN }}",
        "headers": [{"name": "Authorization", "value": "hidden"}],
        "email": "person@private.org",
        "code": "const api_key = 'hidden';",
    }
    original = copy.deepcopy(w)
    c, redactions, dependencies = clean(w)
    assert w == original
    assert "hidden" not in json.dumps(c)
    assert "person@private.org" not in json.dumps(c)
    assert "credentials" not in c["nodes"][0]
    assert c["nodes"][0]["parameters"]["token"] == "={{ $env.TOKEN }}"
    assert (
        c["nodes"][0]["parameters"]["code"]
        == "const api_key = '__REQUIRES_CONFIGURATION__';"
    )
    assert c["connections"] == w["connections"]
    assert redactions and "credentials" in dependencies
    assert not validate(c)["errors"]


def test_near_dedup_keeps_parameter_and_port_differences():
    a = workflow()
    b = copy.deepcopy(a)
    b["id"] = "other"
    b["nodes"][0]["position"] = [999, 999]
    assert fingerprint(normalized(a)) == fingerprint(normalized(b))
    b["nodes"][0]["parameters"]["value"] = "changed"
    assert fingerprint(normalized(a)) != fingerprint(normalized(b))
    b = copy.deepcopy(a)
    b["connections"]["N0"]["main"][0][0]["index"] = 1
    assert fingerprint(normalized(a)) != fingerprint(normalized(b))


def test_cycles_branches_and_disconnected():
    w = workflow()
    s = graph_stats(w, validate(w))
    assert s["branching"] and not s["cycle"] and s["components"] == 1
    w["connections"]["N1"] = {"main": [[dict(node="N0", type="main", index=0)]]}
    assert graph_stats(w, validate(w))["cycle"]
    w["connections"] = {}
    assert graph_stats(w, validate(w))["components"] == 3


def test_pipeline_audit_determinism_and_exclusions(tmp_path):
    source = tmp_path / "raw"
    source.mkdir()
    a = workflow()
    for name in ("a", "b"):
        (source / f"{name}.json").write_text(json.dumps(a))
    a["name"] = "presentation variant"
    (source / "c.json").write_text(json.dumps(a))
    (source / "metadata.json").write_text('{"nodeTypes":{}}')
    (source / "bad.json").write_text('{"nodes":[],"nodes":[]}')
    a["connections"]["missing"] = {}
    (source / "broken.json").write_text(json.dumps(a))
    original = {p.name: p.read_bytes() for p in source.iterdir()}
    catalog = Path("configs/n8n-node-catalog.json")
    first, second = tmp_path / "first", tmp_path / "second"
    result = run(source, first, catalog)
    assert result["status_counts"] == dict(
        retained=1,
        exact_duplicate=1,
        near_duplicate=1,
        companion_metadata=1,
        duplicate_json_key=1,
        invalid=1,
    )
    run(source, second, catalog)
    assert {
        p.relative_to(first): p.read_bytes() for p in first.rglob("*") if p.is_file()
    } == {
        p.relative_to(second): p.read_bytes() for p in second.rglob("*") if p.is_file()
    }
    assert original == {p.name: p.read_bytes() for p in source.iterdir()}
    with pytest.raises(ValueError, match="disjoint"):
        run(source, source / "output", catalog)
    with pytest.raises(ValueError, match="existing runs"):
        run(source, first, catalog)


def test_sensitive_identifiers_quarantined():
    w = workflow()
    w["nodes"][0]["name"] = "person@private.org"
    with pytest.raises(ValueError, match="sensitive_node_identifier"):
        clean(w)


def test_runtime_state_cannot_collapse_into_presentation_duplicates():
    a = workflow()
    for field in ("staticData", "pinData"):
        b = copy.deepcopy(a)
        b[field] = {"cursor": "next-page"}
        assert fingerprint(normalized(a, for_dedup=True)) != fingerprint(
            normalized(b, for_dedup=True)
        )
    b = copy.deepcopy(a)
    b["nodes"][0]["credentials"] = {"api": {"id": "different-account"}}
    assert fingerprint(normalized(a, for_dedup=True)) != fingerprint(
        normalized(b, for_dedup=True)
    )


@pytest.mark.parametrize("for_dedup", [False, True])
def test_normalization_retains_unknown_fields_without_aliasing(for_dedup):
    w = workflow()
    w["custom"] = {"nested": [1]}
    w["nodes"][0]["custom"] = {"nested": [2]}
    w["nodes"][0]["webhookId"] = "endpoint-one"
    original = copy.deepcopy(w)
    result = normalized(w, for_dedup=for_dedup)
    assert result["custom"] == w["custom"]
    assert result["nodes"][0]["custom"] == w["nodes"][0]["custom"]
    assert ("webhookId" in result["nodes"][0]) is for_dedup
    result["custom"]["nested"].append(3)
    result["nodes"][0]["custom"]["nested"].append(4)
    assert w == original


def test_webhook_identity_prevents_duplicate_merge():
    a = workflow()
    a["nodes"][0]["webhookId"] = "endpoint-one"
    b = copy.deepcopy(a)
    b["nodes"][0]["webhookId"] = "endpoint-two"
    assert fingerprint(normalized(a, for_dedup=True)) != fingerprint(
        normalized(b, for_dedup=True)
    )
    assert normalized(a) == normalized(b)


def test_numeric_parameters_are_lossless_and_not_false_duplicates(tmp_path):
    from builder.jsonio import lossless_dumps, strict_loads

    root = tmp_path / "raw"
    root.mkdir()
    w = workflow()
    w["nodes"][0]["parameters"] = {"number": "NUMBER"}
    for i, number in enumerate(("1.00000000000000001", "1.00000000000000002")):
        (root / f"{i}.json").write_text(json.dumps(w).replace('"NUMBER"', number))
    result = run(root, tmp_path / "out", Path("configs/n8n-node-catalog.json"))
    assert result["status_counts"] == {"retained": 2}
    contents = [(p.read_text()) for p in (tmp_path / "out/workflows").iterdir()]
    assert any("1.00000000000000001" in c for c in contents)
    assert any("1.00000000000000002" in c for c in contents)
    assert lossless_dumps(strict_loads('{"x":-0}', preserve_numbers=True)) == '{"x":-0}'


def test_missing_canonical_hash_never_groups_unrelated_files(tmp_path, monkeypatch):
    root = tmp_path / "raw"
    root.mkdir()
    w = workflow()
    for i in range(2):
        w["nodes"][0]["parameters"]["value"] = i
        (root / f"{i}.json").write_text(json.dumps(w))
    monkeypatch.setattr("builder.reader.canonical_sha256", lambda raw: None)
    result = run(root, tmp_path / "out", Path("configs/n8n-node-catalog.json"))
    assert result["status_counts"] == {"retained": 2}


def test_redaction_paths_identify_expression_and_code_changes():
    w = workflow()
    w["nodes"][0]["parameters"] = {
        "jsCode": "const token = 'hidden-value'; return items;",
        "value": "={{ 'person@private.org' }}",
        "password": "={{ $secrets.vault.PASSWORD }}",
    }
    paths = []
    cleaned, _, _ = clean(w, changes=paths)
    assert ["nodes", 0, "parameters", "jsCode"] in paths
    assert ["nodes", 0, "parameters", "value"] in paths
    assert (
        cleaned["nodes"][0]["parameters"]["password"]
        == "={{ $secrets.vault.PASSWORD }}"
    )


def test_sensitive_dictionary_keys_are_quarantined():
    w = workflow()
    w["nodes"][0]["parameters"] = {"person@private.org": "value"}
    with pytest.raises(ValueError, match="sensitive_dictionary_key"):
        clean(w)


def test_metadata_like_workflow_filename_is_not_silently_ignored(tmp_path):
    root = tmp_path / "raw"
    root.mkdir()
    (root / "workflow.json").write_text('{"user_username":"someone"}')
    (root / "metada-123.json").write_text('{"user_username":"someone"}')
    summary = run(root, tmp_path / "out", Path("configs/n8n-node-catalog.json"))
    assert summary["status_counts"] == {"companion_metadata": 1, "invalid": 1}


def test_secret_named_nodes_do_not_destroy_connections():
    w = workflow()
    for i, name in enumerate(("Refresh token", "Password", "Authorization")):
        w["nodes"][i]["name"] = name
    w["connections"] = {
        "Refresh token": {"main": [[dict(node="Password", type="main", index=0)]]}
    }
    cleaned, _, _ = clean(w)
    assert cleaned["connections"] == w["connections"]
    assert not validate(cleaned)["errors"]


def test_basic_auth_detection_preserves_ordinary_labels():
    w = workflow()
    w["nodes"][0]["parameters"] = {
        "Basic Information": "Handle Basic Questions",
        "code": "const header = 'Basic dXNlcjpwYXNz';",
        "description": "Basic Parameters and Basic variables",
    }
    cleaned, changes, _ = clean(w)
    p = cleaned["nodes"][0]["parameters"]
    assert p["Basic Information"] == "Handle Basic Questions"
    assert p["description"] == "Basic Parameters and Basic variables"
    assert p["code"] == "const header = '__REQUIRES_CONFIGURATION__';"
    assert changes == {"basic_auth": 1}


def test_phone_detector_does_not_rewrite_numeric_ranges_or_url_identifiers():
    from collections import Counter

    from builder.prepare import scrub

    for text in (
        "Salary 50000+10000000000 USD/year",
        "https://example.org/?id=kwd-2971+1234567890123",
        "item_+1234567890123",
        'resourceName format: "customers/+1234567890/campaigns/+1234567890"',
    ):
        counts = Counter()
        assert scrub(text, counts) == text
        assert not +counts
    assert scrub("Call +123456789012", Counter()) == "Call __REQUIRES_CONFIGURATION__"


@pytest.mark.parametrize(
    "value",
    [
        "={{ $('Login').item.json.access_token }}",
        "={{ $node['Login'].json.token }}",
        "=Bearer {{ $('Login').first().json.access_token }}",
    ],
)
def test_pure_runtime_auth_references_survive(value):
    w = workflow()
    w["nodes"][0]["parameters"] = {"token": value}
    cleaned, changes, _ = clean(w)
    assert cleaned["nodes"][0]["parameters"]["token"] == value
    assert not changes


def test_workflow_metadata_references_prevent_false_duplicate_merge():
    a = workflow()
    a["id"] = "source-one"
    a["nodes"][0]["parameters"]["value"] = "={{ $workflow.id }}"
    b = copy.deepcopy(a)
    b["id"] = "source-two"
    assert fingerprint(normalized(a, for_dedup=True)) != fingerprint(
        normalized(b, for_dedup=True)
    )


def test_pipeline_edits_during_run_cannot_get_completion_marker(tmp_path, monkeypatch):
    root = tmp_path / "raw"
    root.mkdir()
    (root / "workflow.json").write_text(json.dumps(workflow()))
    original = Path.read_bytes
    reads = 0

    def simulated_edit(path):
        nonlocal reads
        data = original(path)
        if path.name == "analysis.py":
            reads += 1
            if reads > 1:
                return data + b"\n# changed"
        return data

    monkeypatch.setattr(Path, "read_bytes", simulated_edit)
    out = tmp_path / "out"
    with pytest.raises(ValueError, match="source changed"):
        run(root, out, Path("configs/n8n-node-catalog.json"))
    assert not (out / "summary.json").exists()
