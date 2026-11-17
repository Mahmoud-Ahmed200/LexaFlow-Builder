import json
import zipfile
from pathlib import Path

import pytest
from test_prepare import workflow

from builder.prepare import run
from builder.verify import changed_paths, snapshot, verify, verify_archive


def test_verification_detects_changed_raw_and_changed_outputs(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    source = raw / "workflow.json"
    source.write_text(json.dumps(workflow()))
    (raw / "readme.md").write_text("Companion description")
    baseline = tmp_path / "before.jsonl"
    assert snapshot(raw, baseline) == 2
    first, second = tmp_path / "first", tmp_path / "second"
    for out in (first, second):
        run(raw, out, Path("configs/n8n-node-catalog.json"))
    result = verify(raw, first, baseline=baseline, repeat=second)
    assert result["original_files_rehashed"] == 2
    assert result["retained_verified"] == 1
    assert result["repeat_files_byte_identical"] == 5
    assert result["execution_verified"] is False
    (raw / "readme.md").write_text("Changed description")
    with pytest.raises(ValueError, match="Original changed"):
        verify(raw, first, baseline=baseline)
    target = next((first / "workflows").iterdir())
    target.write_text("{}")
    with pytest.raises(ValueError, match="Cleaned hash mismatch"):
        verify(raw, first)


def test_changed_paths_reports_locations_without_values():
    a = {"code": "SECRET", "numbers": [1, 2]}
    b = {"code": "REDACTED", "numbers": [1, 3]}
    assert list(changed_paths(a, b)) == [("code",), ("numbers", 1)]


def test_verifier_rechecks_metadata_malformed_json_and_exclusion_reasons(tmp_path):
    root = tmp_path / "raw"
    root.mkdir()
    (root / "workflow.json").write_text(json.dumps(workflow()))
    (root / "empty.json").write_text('{"nodes":[],"connections":{}}')
    (root / "bad.json").write_text("{bad")
    (root / "metada-123.json").write_text('{"nodeTypes":{}}')
    out = tmp_path / "out"
    run(root, out, Path("configs/n8n-node-catalog.json"))
    assert verify(root, out)["exclusions_and_metadata_revalidated"]
    audit = [
        json.loads(line) for line in (out / "audit.jsonl").read_text().splitlines()
    ]
    next(r for r in audit if r["status"] == "invalid")["errors"] = ["invented_reason"]
    (out / "audit.jsonl").write_text("".join(json.dumps(r) + "\n" for r in audit))
    with pytest.raises(ValueError, match="Exclusion errors mismatch"):
        verify(root, out)


def test_original_archive_comparison_handles_renames_and_checks_multiplicity(tmp_path):
    root = tmp_path / "raw"
    root.mkdir()
    (root / "safe_name.json").write_bytes(b"{}")
    (root / "readme.md").write_bytes(b"text")
    manifest = tmp_path / "snapshot.jsonl"
    snapshot(root, manifest)
    archive = tmp_path / "original.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("unsafe:name.json", b"{}")
        z.writestr("readme.md", b"text")
    result = verify_archive(archive, manifest)
    assert result["files_byte_equivalent"] == 2
    assert result["renamed_path_files"] == 1
    with zipfile.ZipFile(archive, "a") as z:
        z.writestr("extra.json", b"{}")
    with pytest.raises(ValueError, match="multisets differ"):
        verify_archive(archive, manifest)
