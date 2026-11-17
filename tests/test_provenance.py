"""Manifest validation, stale-source handling and complete audit reporting."""

import copy
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from builder.inventory import inventory, write_outputs
from builder.provenance import load_manifest


def write_manifest(path, entries):
    path.write_text(
        json.dumps({"schema_version": 1, "files": entries}), encoding="utf-8"
    )


@pytest.fixture
def source_case(tmp_path):
    root = tmp_path / "input"
    root.mkdir()
    fixture = Path(__file__).parent / "fixtures" / "manual_trigger.json"
    source = root / "workflow.json"
    source.write_bytes(fixture.read_bytes())
    manifest = tmp_path / "sources.json"
    entry = dict(
        source_path="workflow.json",
        sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        provenance=dict(source_id="local-fixture", description_origin="unknown"),
        review=dict(status="unreviewed", exclusion_reasons=[]),
    )
    write_manifest(manifest, [entry])
    return root, source, manifest, entry


def test_matching_manifest_and_exclusions_preserve_originals(source_case, tmp_path):
    root, source, manifest, entry = source_case
    before = source.read_bytes()
    entry["review"] = dict(status="excluded", exclusion_reasons=["missing_description"])
    write_manifest(manifest, [entry])
    records, summary = inventory(root, manifest=manifest)
    record = records[0]
    assert record["schema_version"] == summary["schema_version"] == 2
    assert record["provenance_status"] == "matched"
    assert record["provenance"]["source_id"] == "local-fixture"
    assert record["provenance"]["license"] is None
    assert record["review"] == entry["review"]
    assert summary["files_scanned"] == summary["parsed_successfully"] == 1
    assert summary["review_status_counts"] == {"excluded": 1}
    assert summary["exclusion_reason_counts"] == {"missing_description": 1}
    assert (
        summary["configuration"]["manifest_sha256"]
        == hashlib.sha256(manifest.read_bytes()).hexdigest()
    )
    out = tmp_path / "out"
    write_outputs(out, records, summary)
    first = {p.name: p.read_bytes() for p in out.iterdir()}
    write_outputs(out, *inventory(root, manifest=manifest))
    assert first == {p.name: p.read_bytes() for p in out.iterdir()}
    assert b"local-fixture" not in first["report.md"]
    assert b"missing_description" not in first["report.md"]
    assert source.read_bytes() == before


def test_hash_mismatch_does_not_attach_stale_claims(source_case):
    root, source, manifest, entry = source_case
    entry["review"]["status"] = "included"
    write_manifest(manifest, [entry])
    source.write_bytes(source.read_bytes() + b"\n")
    record = inventory(root, manifest=manifest)[0][0]
    assert record["provenance_status"] == "hash_mismatch"
    assert record["manifest_entry_sha256"] == entry["sha256"]
    assert all(value is None for value in record["provenance"].values())
    assert record["review"]["status"] == "unreviewed"
    assert "manifest_hash_mismatch" in record["warnings"]
    assert record["validation_status"] == "warnings"


def test_missing_unmatched_and_unhashed_entries(source_case):
    root, source, manifest, entry = source_case
    records, summary = inventory(root, max_bytes=1, manifest=manifest)
    assert records[0]["provenance_status"] == "hash_unavailable"
    assert summary["review_status_counts"] == {"unreviewed": 1}
    entry["source_path"] = "not_discovered.json"
    write_manifest(manifest, [entry])
    records, summary = inventory(root, manifest=manifest)
    assert len(records) == summary["files_scanned"] == 1
    assert records[0]["provenance_status"] == "missing_entry"
    assert summary["manifest_unmatched_paths"] == ["not_discovered.json"]
    assert summary["provenance_status_counts"] == {"missing_entry": 1}


def test_no_manifest_is_explicit(source_case):
    root, _, _, _ = source_case
    records, summary = inventory(root)
    assert records[0]["provenance_status"] == "not_supplied"
    assert summary["configuration"]["manifest_sha256"] is None
    assert summary["manifest_entries"] == 0


def test_repository_fixture_manifest_matches_current_bytes():
    records, summary = inventory(
        Path("tests/fixtures"), manifest=Path("configs/fixture-sources.json")
    )
    assert len(records) == 2
    assert summary["provenance_status_counts"] == {"matched": 2}
    assert summary["review_status_counts"] == {"unreviewed": 2}
    assert summary["manifest_unmatched_paths"] == []


def test_manifest_attaches_to_invalid_json_by_original_bytes(source_case):
    root, source, manifest, entry = source_case
    source.write_text("{bad", encoding="utf-8")
    entry["sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()
    write_manifest(manifest, [entry])
    record = inventory(root, manifest=manifest)[0][0]
    assert record["parsing_status"] == "invalid_json"
    assert record["provenance_status"] == "matched"
    assert record["canonical_sha256"] is None


@pytest.mark.parametrize(
    "path",
    [
        "/absolute.json",
        "../escape.json",
        "a/../b.json",
        "C:/file.json",
        "folder\\file.json",
        "./file.json",
        "a//b.json",
        "file.txt",
        "",
    ],
)
def test_manifest_rejects_unsafe_paths(source_case, path):
    _, _, manifest, entry = source_case
    entry["source_path"] = path
    write_manifest(manifest, [entry])
    with pytest.raises(ValueError):
        load_manifest(manifest)


@pytest.mark.parametrize(
    "change",
    [
        "extra_entry",
        "extra_provenance",
        "missing_source",
        "bad_hash",
        "blank_text",
        "bad_origin",
        "bad_status",
        "excluded_without_reason",
        "included_with_reason",
        "unsafe_reason",
        "duplicate_reason",
        "nonstring_reason",
        "review_extra",
    ],
)
def test_manifest_rejects_invalid_claim_shapes(source_case, change):
    _, _, manifest, entry = source_case
    if change == "extra_entry":
        entry["parameters"] = {}
    elif change == "extra_provenance":
        entry["provenance"]["token"] = "PRIVATE_SENTINEL"
    elif change == "missing_source":
        del entry["provenance"]["source_id"]
    elif change == "bad_hash":
        entry["sha256"] = "bad"
    elif change == "blank_text":
        entry["provenance"]["license"] = " "
    elif change == "bad_origin":
        entry["provenance"]["description_origin"] = "invented"
    elif change == "bad_status":
        entry["review"]["status"] = []
    elif change == "excluded_without_reason":
        entry["review"]["status"] = "excluded"
    elif change == "included_with_reason":
        entry["review"] = dict(status="included", exclusion_reasons=["invalid_json"])
    elif change in {"unsafe_reason", "duplicate_reason", "nonstring_reason"}:
        reasons = {
            "unsafe_reason": ["contains spaces"],
            "duplicate_reason": ["invalid_json", "invalid_json"],
            "nonstring_reason": [{}],
        }[change]
        entry["review"] = dict(status="excluded", exclusion_reasons=reasons)
    else:
        entry["review"]["extra"] = True
    write_manifest(manifest, [entry])
    with pytest.raises(ValueError):
        load_manifest(manifest)


@pytest.mark.parametrize("case", ["version", "boolean_version", "extra", "files"])
def test_manifest_rejects_invalid_envelopes(source_case, case):
    _, _, manifest, _ = source_case
    value = json.loads(manifest.read_text())
    if case in {"version", "boolean_version"}:
        value["schema_version"] = 2 if case == "version" else True
    elif case == "extra":
        value["extra"] = True
    else:
        value["files"] = {}
    manifest.write_text(json.dumps(value))
    with pytest.raises(ValueError):
        load_manifest(manifest)


@pytest.mark.parametrize(
    "case", ["same", "case_collision", "duplicate_key", "oversize"]
)
def test_manifest_rejects_ambiguous_or_oversized_content(
    source_case, monkeypatch, case
):
    _, _, manifest, entry = source_case
    second = copy.deepcopy(entry)
    if case == "case_collision":
        second["source_path"] = entry["source_path"].upper()
    write_manifest(manifest, [entry, second])
    if case == "duplicate_key":
        manifest.write_text('{"schema_version":1,"schema_version":1,"files":[]}')
    elif case == "oversize":
        monkeypatch.setattr("builder.provenance.MANIFEST_MAX_BYTES", 1)
    with pytest.raises(ValueError):
        load_manifest(manifest)


def test_manifest_inside_input_is_rejected(source_case):
    root, _, manifest, _ = source_case
    nested = root / "sources.json"
    nested.write_bytes(manifest.read_bytes())
    with pytest.raises(ValueError):
        inventory(root, manifest=nested)


def test_nested_source_paths_match(source_case):
    root, source, manifest, entry = source_case
    nested = root / "team"
    nested.mkdir()
    source.rename(nested / source.name)
    entry["source_path"] = "team/workflow.json"
    write_manifest(manifest, [entry])
    records, summary = inventory(root, manifest=manifest)
    assert records[0]["source_path"] == "team/workflow.json"
    assert summary["provenance_status_counts"] == {"matched": 1}


def test_directory_diagnostics_are_not_manifest_coverage(source_case, monkeypatch):
    root, _, manifest, _ = source_case

    def failing_walk(root, followlinks, onerror):
        onerror(PermissionError(13, "PRIVATE_ERROR", str(root / "blocked")))
        return iter([(str(root), [], ["workflow.json"])])

    monkeypatch.setattr("builder.reader.os.walk", failing_walk)
    records, summary = inventory(root, manifest=manifest)
    assert len(records) == 2 and summary["files_scanned"] == 1
    assert summary["provenance_status_counts"] == {"matched": 1}
    assert summary["review_status_counts"] == {"unreviewed": 1}
    assert records[1]["parsing_status"] == "directory_error"
    assert records[1]["provenance_status"] == "not_supplied"
    assert not records[1]["warnings"]


def test_cli_manifest_and_failure_before_output(source_case, tmp_path):
    root, source, manifest, _ = source_case
    out = tmp_path / "out"
    args = [
        sys.executable,
        "-m",
        "builder.inventory",
        "--input",
        str(root),
        "--output",
        str(out),
        "--manifest",
        str(manifest),
    ]
    result = subprocess.run(args, capture_output=True, check=False)
    assert result.returncode == 0, result.stderr
    record = json.loads((out / "inventory.jsonl").read_text())
    assert record["provenance_status"] == "matched"
    manifest.write_text('{"PRIVATE_SENTINEL": "bad"}')
    original = source.read_bytes()
    old_summary = (out / "summary.json").read_bytes()
    result = subprocess.run(args, capture_output=True, check=False)
    assert result.returncode == 2
    assert b"PRIVATE_SENTINEL" not in result.stderr
    assert source.read_bytes() == original
    assert (out / "summary.json").read_bytes() == old_summary


def test_cli_rejects_manifest_in_output(source_case, tmp_path):
    root, _, manifest, _ = source_case
    out = tmp_path / "out"
    out.mkdir()
    nested = out / "summary.json"
    original = manifest.read_bytes()
    nested.write_bytes(original)
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "builder.inventory",
            "--input",
            str(root),
            "--output",
            str(out),
            "--manifest",
            str(nested),
        ],
        capture_output=True,
        check=False,
    )
    assert result.returncode == 2
    assert nested.read_bytes() == original
