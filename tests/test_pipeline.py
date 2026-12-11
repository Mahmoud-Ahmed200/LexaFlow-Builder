"""Consolidated Phase 1 test suite covering clean, dedup, and analyze end-to-end."""

from __future__ import annotations

import copy
import csv
import json
import shutil
from pathlib import Path

import pytest

from builder.analyze import (
    analyze_dataset,
    graph_metrics,
    node_category,
    node_operation,
)
from builder.clean import (
    REDACTED,
    DuplicateKeyError,
    clean_dataset,
    clean_workflow,
    extract_overview,
    is_companion_metadata,
    strict_loads,
    validate_workflow,
)
from builder.dedup import (
    cluster_workflows,
    compute_split_groups,
    compute_structure_hash,
    dedup_dataset,
)

FIXTURES = Path(__file__).parent / "fixtures"
CATALOG = Path("configs/n8n-node-catalog.json")


def _sample_wf(n: int = 3) -> dict:
    return {
        "name": "Sample workflow",
        "nodes": [
            {
                "id": f"id-{i}", "name": f"N{i}", "type": "n8n-nodes-base.set",
                "typeVersion": 3.4, "position": [i * 200, 0], "parameters": {},
            }
            for i in range(n)
        ],
        "connections": {
            "N0": {"main": [[
                {"node": "N1", "type": "main", "index": 0},
                {"node": "N2", "type": "main", "index": 0},
            ]]}
        },
        "active": True,
    }


def _set_node(w: dict, idx: int, **updates) -> dict:
    out = copy.deepcopy(w)
    out["nodes"][idx].update(updates)
    return out


def _set_edge(w: dict, **updates) -> dict:
    out = copy.deepcopy(w)
    out["connections"]["N0"]["main"][0][0].update(updates)
    return out


def test_strict_loads_rejects_duplicate_keys_and_nonfinite():
    with pytest.raises(DuplicateKeyError) as exc:
        strict_loads('{"token": "SECRET_A", "token": "SECRET_B"}')
    assert "SECRET_A" not in str(exc.value)
    for bad in ("NaN", "Infinity", "-Infinity", '{"x": 1e9999}'):
        with pytest.raises(ValueError):
            strict_loads(bad)


def test_companion_metadata_vs_invalid_workflow():
    assert is_companion_metadata("metada-4448.json", {"user_username": "alice"})
    assert is_companion_metadata("metadata.json", {"nodeTypes": {}})
    assert not is_companion_metadata("workflow.json", {"user_username": "alice"})
    assert not is_companion_metadata("metada-1.json", {"nodes": [], "connections": {}})


@pytest.mark.parametrize(
    "mutator,expected",
    [
        (lambda _: [], "root_not_object"),
        (lambda w: {**w, "nodes": []}, "empty_workflow"),
        (lambda w: {**w, "connections": []}, "connections_not_object"),
        (lambda w: _set_node(w, 0, id=""), "invalid_node_id"),
        (lambda w: _set_node(w, 0, typeVersion=True), "invalid_typeVersion"),
        (lambda w: _set_node(w, 0, position=[0]), "invalid_position"),
        (lambda w: _set_node(w, 1, name="N0"), "duplicate_node_names"),
        (lambda w: _set_node(w, 1, id="id-0"), "duplicate_node_ids"),
        (lambda w: _set_edge(w, index=True), "malformed_connection"),
        (lambda w: _set_edge(w, node="Missing"), "missing_connection_destination"),
    ],
)
def test_validate_workflow_strict_rules(mutator, expected):
    assert expected in validate_workflow(mutator(_sample_wf()))


def test_validate_allows_sparse_null_slots_and_rejects_annotation_only():
    branching = json.loads((FIXTURES / "branching.json").read_text(encoding="utf-8"))
    assert validate_workflow(branching) == []
    only_notes = _sample_wf(1)
    only_notes["nodes"][0]["type"] = "n8n-nodes-base.stickyNote"
    only_notes["connections"] = {}
    assert validate_workflow(only_notes) == ["annotation_only"]


def test_clean_strips_ui_noise_and_redacts_secrets_safely():
    raw = json.loads((FIXTURES / "sticky_and_secrets.json").read_text(encoding="utf-8"))
    original = copy.deepcopy(raw)
    cleaned = clean_workflow(raw)

    assert raw == original and cleaned["active"] is False
    assert not any(
        k in cleaned for k in ("id", "name", "pinData", "staticData", "description")
    )
    assert len(cleaned["nodes"]) == 2
    for node in cleaned["nodes"]:
        assert node["type"] != "n8n-nodes-base.stickyNote"
        assert not ({"id", "position", "credentials", "webhookId"} & node.keys())

    params = cleaned["nodes"][0]["parameters"]
    assert params["token"] == "={{ $('Login').item.json.access_token }}"
    assert params["password"] == REDACTED
    assert params["Basic Information"] == "Handle Basic Questions"
    assert params["headers"][0]["value"] == REDACTED
    assert params["email"] == REDACTED
    assert params["range"] == "Salary 50000+10000000000 USD/year"
    assert params["contactText"] == f"Call {REDACTED}"
    assert cleaned["connections"] == raw["connections"]


def test_clean_quarantines_sensitive_node_names_and_dict_keys():
    wf = _sample_wf(2)
    wf["connections"] = {}
    wf["nodes"][0]["name"] = "person@private.org"
    with pytest.raises(ValueError, match="sensitive_node_identifier"):
        clean_workflow(wf)

    wf2 = _sample_wf(2)
    wf2["connections"] = {}
    wf2["nodes"][0]["parameters"] = {"person@private.org": "v"}
    with pytest.raises(ValueError, match="sensitive_dictionary_key"):
        clean_workflow(wf2)


def test_overview_extraction_priority_and_nl_generator_compatibility(tmp_path):
    wf_dir = tmp_path / "wf"
    wf_dir.mkdir()
    wf_path = wf_dir / "workflow.json"
    raw = json.loads((FIXTURES / "sticky_and_secrets.json").read_text(encoding="utf-8"))

    (wf_dir / "readme-1.md").write_text(
        "# Demo Flow\n### 1. Workflow Overview\nSyncs leads to CRM.\n"
        "**Target Use Cases:**\n- Sales teams\n",
        encoding="utf-8",
    )
    ov = extract_overview(raw, wf_path)
    assert ov["source_type"] == "readme" and ov["overview"] == "Syncs leads to CRM."

    from builder.nl_pairs import build_generation_messages

    msgs = build_generation_messages({"overview": ov, "workflow": clean_workflow(raw)})
    assert len(msgs) == 2 and "Syncs leads to CRM." in msgs[1]["content"]

    (wf_dir / "readme-1.md").unlink()
    ov_sticky = extract_overview(raw, wf_path)
    assert ov_sticky["source_type"] == "sticky_notes"
    assert "Fetches records" in ov_sticky["overview"]


def test_structure_hash_and_near_duplicate_clustering():
    wf1 = clean_workflow(_sample_wf(3))
    wf2 = copy.deepcopy(wf1)
    wf2["nodes"][0]["name"] = "StartRenamed"
    wf2["nodes"][0]["parameters"] = {"mode": "raw"}
    wf2["connections"] = {"StartRenamed": wf2["connections"].pop("N0")}
    assert compute_structure_hash(wf1) == compute_structure_hash(wf2)

    base = _sample_wf(5)
    base["connections"] = {
        f"N{i}": {"main": [[{"node": f"N{i + 1}", "type": "main", "index": 0}]]}
        for i in range(4)
    }
    variant = copy.deepcopy(base)
    variant["nodes"].append({
        "id": "id-5", "name": "N5", "type": "n8n-nodes-base.httpRequest",
        "typeVersion": 4, "position": [1000, 0], "parameters": {"method": "GET"},
    })
    variant["connections"]["N4"] = {
        "main": [[{"node": "N5", "type": "main", "index": 0}]]
    }
    secret_raw = json.loads(
        (FIXTURES / "sticky_and_secrets.json").read_text(encoding="utf-8")
    )
    wfs = [clean_workflow(base), clean_workflow(variant), clean_workflow(secret_raw)]
    hashes = [compute_structure_hash(w) for w in wfs]
    cids = cluster_workflows(wfs, hashes, threshold=0.75)
    assert cids[0] == cids[1] and cids[2] != cids[0]


def test_split_groups_join_similarity_chains_and_preserve_frozen_records():
    workflows = []
    for size in (10, 12, 14):
        wf = _sample_wf(size)
        wf["connections"] = {
            f"N{i}": {"main": [[
                {"node": f"N{i + 1}", "type": "main", "index": 0}
            ]]}
            for i in range(size - 1)
        }
        workflows.append(clean_workflow(wf))
    hashes = [compute_structure_hash(wf) for wf in workflows]
    # A-B and B-C exceed 0.80; A-C does not. Frozen clustering stays unchanged.
    frozen = cluster_workflows(workflows, hashes)
    assert frozen[0] == frozen[1] and frozen[1] != frozen[2]
    assert len(set(cluster_workflows(workflows, hashes, transitive=True))) == 1

    records = [
        {"id": f"wf-{i:05d}", "workflow": wf,
         "structure_hash": sh, "cluster_id": cid}
        for i, (wf, sh, cid) in enumerate(
            zip(workflows, hashes, frozen, strict=True), start=1
        )
    ]
    # Preserve existing membership even if its structural link is not rediscovered.
    for i, kind, cid in ((4, "webhook", frozen[2]), (5, "gmail", "c-other")):
        wf = _sample_wf(1)
        wf["connections"] = {}
        wf["nodes"][0]["type"] = f"n8n-nodes-base.{kind}"
        records.append({
            "id": f"wf-{i:05d}", "workflow": clean_workflow(wf),
            "cluster_id": cid,
        })
    original = copy.deepcopy(records)
    groups = compute_split_groups(records)
    assert len({groups[f"wf-{i:05d}"] for i in range(1, 5)}) == 1
    assert groups["wf-00005"] != groups["wf-00001"]
    assert compute_split_groups(list(reversed(records))) == groups
    assert records == original


def test_graph_metrics_cycles_loops_depth_and_operations():
    wf = clean_workflow(_sample_wf(3))
    st = graph_metrics(wf)
    assert st["branching"] and st["fanout"] and not st["cycle"] and st["depth"] == 1

    wf["connections"]["N1"] = {"main": [[{"node": "N0", "type": "main", "index": 0}]]}
    cyc = graph_metrics(wf)
    assert cyc["cycle"] and cyc["loop_nodes"] == 0 and cyc["complexity"] == "complex"

    assert node_operation(
        {"type": "n8n-nodes-base.httpRequest", "parameters": {"method": "POST"}}
    ).endswith("method=POST")
    assert node_operation(
        {"type": "n8n-nodes-base.httpRequest", "parameters": {"method": "={{ $json }}"}}
    ).endswith("method=<dynamic>")
    assert node_category("@n8n/n8n-nodes-langchain.agent") == "ai"
    assert node_category("@n8n/n8n-nodes-langchain.chatTrigger") == "trigger"
    assert node_category("custom.node") == "community_or_unclassified"


def test_topological_ordering_and_cycle_preservation():
    # Exported in reverse canvas order + contains a cycle B <-> C downstream of Trigger.
    raw = {
        "nodes": [
            {
                "id": "4", "name": "Done", "type": "n8n-nodes-base.noOp",
                "typeVersion": 1, "position": [600, 0], "parameters": {},
            },
            {
                "id": "3", "name": "LoopB", "type": "n8n-nodes-base.set",
                "typeVersion": 3.4, "position": [400, 0], "parameters": {},
            },
            {
                "id": "2", "name": "LoopA", "type": "n8n-nodes-base.set",
                "typeVersion": 3.4, "position": [200, 0], "parameters": {},
            },
            {
                "id": "1", "name": "Webhook", "type": "n8n-nodes-base.webhook",
                "typeVersion": 2, "position": [0, 0],
                "parameters": {"path": "123e4567-e89b-12d3-a456-426614174000"},
            },
        ],
        "connections": {
            "LoopB": {"main": [[
                {"node": "LoopA", "type": "main", "index": 0},
                {"node": "Done", "type": "main", "index": 0},
            ]]},
            "Webhook": {"main": [[{"node": "LoopA", "type": "main", "index": 0}]]},
            "LoopA": {"main": [[{"node": "LoopB", "type": "main", "index": 0}]]},
        },
    }
    cleaned = clean_workflow(raw)
    names = [n["name"] for n in cleaned["nodes"]]
    assert len(names) == 4
    assert names == ["Webhook", "LoopA", "LoopB", "Done"]
    assert list(cleaned["connections"].keys()) == ["Webhook", "LoopA", "LoopB"]
    # Webhook path UUID must NEVER be stripped.
    assert cleaned["nodes"][0]["parameters"]["path"] == (
        "123e4567-e89b-12d3-a456-426614174000"
    )


def test_connection_slot_guardrail_and_edge_dedup():
    wf = _sample_wf(3)
    edge = {"node": "N2", "type": "main", "index": 0}
    # Leading [] at index 0 MUST stay; duplicate edge deduped; trailing []/None trimmed.
    wf["connections"] = {"N0": {"main": [[], [edge, dict(edge)], [], None]}}
    cleaned = clean_workflow(wf)
    assert cleaned["connections"]["N0"]["main"] == [[], [edge]]


def test_ui_row_uuids_cache_and_stray_keys_stripped():
    wf = _sample_wf(1)
    wf["connections"] = {}
    wf["nodeGroups"] = [{"id": "g1"}]
    wf["settings"] = {"executionOrder": "v1"}
    wf["nodes"][0]["cid"] = "author-1"
    wf["nodes"][0]["creator"] = "author"
    wf["nodes"][0]["disabled"] = True
    wf["nodes"][0]["parameters"] = {
        "sheetId": {
            "__rl": True, "mode": "list", "value": "gid-1",
            "cachedResultName": "Sheet1", "cachedResultUrl": "https://docs.google.com/1",
        },
        "assignments": {"assignments": [{
            "id": "c9c81e80-f2f2-436d-a6cf-48882b0f72ea",
            "name": "field", "type": "string", "value": "ok",
        }]},
    }
    cleaned = clean_workflow(wf)
    assert set(cleaned.keys()) == {"active", "nodes", "connections", "settings"}
    assert cleaned["settings"] == {"executionOrder": "v1"}
    node = cleaned["nodes"][0]
    assert node["disabled"] is True
    assert "cid" not in node and "creator" not in node
    assert set(node["parameters"]["sheetId"].keys()) == {"__rl", "mode", "value"}
    assert "id" not in node["parameters"]["assignments"]["assignments"][0]


def test_redaction_preserves_quotes_expressions_types_and_sticky_fallback(tmp_path):
    wf = _sample_wf(1)
    wf["name"] = "Clean Title Fallback"
    wf["connections"] = {}
    wf["nodes"].append({
        "id": "note-short", "name": "Note", "type": "n8n-nodes-base.stickyNote",
        "typeVersion": 1, "position": [0, 0], "parameters": {"content": "@youtube"},
    })
    wf["nodes"][0]["parameters"] = {
        "jsCode": "const a = 'real.user@gmail.com'; const b = 'john@example.com';",
        "mobile": True,
        "phone": "=+{{ $('Trigger').item.json.from }}",
        "phoneList": ["={{ $json.tel }}"],
    }
    ov = extract_overview(wf, tmp_path / "wf.json")
    assert ov["source_type"] == "workflow_metadata"
    assert ov["overview"] == "Clean Title Fallback"

    cleaned = clean_workflow(wf)
    p = cleaned["nodes"][0]["parameters"]
    assert p["jsCode"] == (
        f"const a = '{REDACTED}'; const b = 'john@example.com';"
    )
    assert p["mobile"] is True
    assert p["phone"] == "=+{{ $('Trigger').item.json.from }}"
    assert p["phoneList"] == ["={{ $json.tel }}"]

    with pytest.raises(ValueError, match="disjoint"):
        clean_dataset(tmp_path, tmp_path / "sub")


def test_end_to_end_pipeline_accounting_and_outputs(tmp_path):
    raw_dir, out_dir = tmp_path / "raw", tmp_path / "phase1"
    raw_dir.mkdir()
    for fixture in FIXTURES.glob("*.json"):
        shutil.copy(fixture, raw_dir / fixture.name)
    # Guard JSONL escaping against Unicode line separator (\u2028).
    b_path = raw_dir / "branching.json"
    b_data = json.loads(b_path.read_text(encoding="utf-8"))
    b_data["nodes"][1]["parameters"] = {"note": "line1\u2028line2"}
    b_path.write_text(json.dumps(b_data, ensure_ascii=False), encoding="utf-8")
    (raw_dir / "metada-100.json").write_text('{"user_username":"t"}', encoding="utf-8")
    (raw_dir / "corrupt.json").write_text("{bad json", encoding="utf-8")

    c_stats = clean_dataset(raw_dir, out_dir)
    assert c_stats["total_raw_files"] == 7 and c_stats["kept"] + c_stats["dropped"] == 7

    d_stats = dedup_dataset(out_dir, threshold=0.80)
    assert d_stats["exact_duplicates_dropped"] == 1 and d_stats["kept"] == 3

    summary = analyze_dataset(out_dir, CATALOG)
    acc = summary["accounting"]
    assert acc["total_raw_files"] == 7
    assert acc["kept_workflows"] == 3 and acc["dropped_files"] == 4
    assert (out_dir / "summary.json").stat().st_size < 100_000
    assert (out_dir / "report.md").is_file() and not (out_dir / "report.html").exists()

    with (out_dir / "dropped.csv").open(encoding="utf-8") as f:
        reasons = {r["source_file"]: r["reason"] for r in csv.DictReader(f)}
    assert reasons["corrupt.json"] == "invalid_json"
    assert reasons["metada-100.json"] == "companion_metadata"
    assert "missing_connection_destination" in reasons["malformed.json"]
    assert "exact_duplicate" in reasons.values()
