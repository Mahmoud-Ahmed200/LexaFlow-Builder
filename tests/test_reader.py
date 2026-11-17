"""Synthetic inventory regression tests; workflows are never executed."""

import json
from pathlib import Path

import pytest
from test_inventory import workflow

from builder.inventory import inventory


def test_read_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("builder.inventory.version", lambda _: "0.1.0")
    (tmp_path / "file.json").write_text("{}")

    def denied(*args, **kwargs):
        raise PermissionError()

    monkeypatch.setattr(Path, "open", denied)
    assert inventory(tmp_path)[0][0]["parsing_status"] == "read_error"


def test_discovery_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def failing_walk(root, followlinks, onerror):
        onerror(PermissionError(13, "denied", str(root / "blocked")))
        return iter([])

    monkeypatch.setattr("builder.reader.os.walk", failing_walk)
    records, summary = inventory(tmp_path)
    assert records[0]["parsing_status"] == "directory_error"
    assert summary["files_scanned"] == 0
    assert summary["discovery_errors"] == ["blocked"]


def test_unsafe_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "file.json").write_text("{}")
    monkeypatch.setattr(Path, "is_symlink", lambda self: self.name == "file.json")
    assert inventory(tmp_path)[0][0]["parsing_status"] == "unsafe_path"


def test_numeric_overflow_is_contained(tmp_path: Path) -> None:
    (tmp_path / "overflow.json").write_text('{"nodes":[],"number":1e9999}')
    assert inventory(tmp_path)[0][0]["parsing_status"] == "invalid_json"


def test_duplicate_keys_are_audited_and_batch_continues(tmp_path):
    (tmp_path / "bad.json").write_text(
        '{"nodes":[],"nodes":[{"token":"PRIVATE_SENTINEL"}]}'
    )
    (tmp_path / "good.json").write_text(json.dumps(workflow()))
    records, summary = inventory(tmp_path)
    assert records[0]["parsing_status"] == "duplicate_json_key"
    assert records[0]["sha256"] is not None
    assert records[0]["canonical_sha256"] is None
    assert records[0]["validation_status"] == "not_checked"
    assert summary["files_scanned"] == 2 and summary["parsed_successfully"] == 1
    assert "PRIVATE_SENTINEL" not in json.dumps(records)


def test_canonicalization_limit_does_not_discard_parsed_workflow(tmp_path, monkeypatch):
    (tmp_path / "workflow.json").write_text(json.dumps(workflow()))

    def exhausted(raw):
        raise RecursionError()

    monkeypatch.setattr("builder.reader.canonical_sha256", exhausted)
    records, summary = inventory(tmp_path)
    assert records[0]["parsing_status"] == "parsed"
    assert records[0]["canonical_sha256"] is None
    assert "canonicalization_unavailable" in records[0]["warnings"]
    assert summary["parsed_without_canonical_hash"] == 1


@pytest.mark.parametrize("location", [None, "outside", "relative", "escape"])
def test_discovery_error_without_relative_filename(tmp_path, monkeypatch, location):
    filename = {
        None: None,
        "outside": str(tmp_path.parent / "PRIVATE_OUTSIDE"),
        "relative": "PRIVATE_RELATIVE",
        "escape": str(tmp_path / ".." / "PRIVATE_ESCAPE"),
    }[location]
    (tmp_path / "valid.json").write_text(json.dumps(workflow()))

    def failing_walk(root, followlinks, onerror):
        onerror(OSError(13, "PRIVATE_ERROR", filename))
        return iter([(str(root), [], ["valid.json"])])

    monkeypatch.setattr("builder.reader.os.walk", failing_walk)
    records, summary = inventory(tmp_path)
    assert summary["files_scanned"] == summary["parsed_successfully"] == 1
    assert summary["discovery_errors"] == ["."]
    assert records[-1]["source_path"] == "."
    assert "PRIVATE" not in json.dumps(records)
