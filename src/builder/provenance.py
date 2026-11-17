import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

from builder.jsonio import strict_loads

PROVENANCE_FIELDS = (
    "source_id",
    "source_url",
    "license",
    "revision",
    "retrieved_at",
    "n8n_version",
    "description_origin",
)
DESCRIPTION_ORIGINS = {
    "author_provided",
    "human_authored",
    "model_generated",
    "unknown",
}
REVIEW_STATUSES = {"unreviewed", "included", "excluded"}
MANIFEST_MAX_BYTES = 10_000_000


@dataclass(frozen=True)
class Manifest:
    entries: dict[str, dict]
    sha256: str


def _text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip()) and len(value) <= 2048


def _entry(value: object) -> dict:
    if not isinstance(value, dict) or set(value) != {
        "source_path",
        "sha256",
        "provenance",
        "review",
    }:
        raise ValueError("Invalid manifest entry fields")
    path = value["source_path"]
    if (
        not _text(path)
        or "\\" in path
        or ":" in path
        or any(part in {"", ".", ".."} for part in path.split("/"))
        or not path.lower().endswith(".json")
    ):
        raise ValueError("Manifest paths must be relative POSIX JSON paths")
    digest = value["sha256"]
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("Manifest entries require lowercase SHA-256 hashes")
    supplied = value["provenance"]
    if (
        not isinstance(supplied, dict)
        or set(supplied) - set(PROVENANCE_FIELDS)
        or not _text(supplied.get("source_id"))
        or any(v is not None and not _text(v) for v in supplied.values())
    ):
        raise ValueError("Invalid provenance fields")
    origin = supplied.get("description_origin")
    if origin is not None and origin not in DESCRIPTION_ORIGINS:
        raise ValueError("Invalid description origin")
    provenance = dict.fromkeys(PROVENANCE_FIELDS) | supplied
    review = value["review"]
    if not isinstance(review, dict) or set(review) != {"status", "exclusion_reasons"}:
        raise ValueError("Invalid review fields")
    status, reasons = review["status"], review["exclusion_reasons"]
    if (
        not isinstance(status, str)
        or status not in REVIEW_STATUSES
        or not isinstance(reasons, list)
        or any(
            not isinstance(reason, str)
            or not re.fullmatch(r"[a-z][a-z0-9_]{0,63}", reason)
            for reason in reasons
        )
        or len(reasons) != len(set(reasons))
        or (status == "excluded") != bool(reasons)
    ):
        raise ValueError("Excluded reviews require unique reason codes")
    return dict(source_path=path, sha256=digest, provenance=provenance, review=review)


def load_manifest(path: Path) -> Manifest:
    with path.open("rb") as stream:
        raw = stream.read(MANIFEST_MAX_BYTES + 1)
    if len(raw) > MANIFEST_MAX_BYTES:
        raise ValueError("Manifest exceeds size limit")
    try:
        value = strict_loads(raw)
    except (UnicodeError, RecursionError) as error:
        raise ValueError("Invalid manifest JSON") from error
    if (
        not isinstance(value, dict)
        or set(value) != {"schema_version", "files"}
        or type(value["schema_version"]) is not int
        or value["schema_version"] != 1
        or not isinstance(value["files"], list)
    ):
        raise ValueError("Expected source manifest schema version 1")
    entries, seen_paths = {}, set()
    for item in value["files"]:
        entry = _entry(item)
        key = entry["source_path"]
        # Prevent ambiguous manifests on case-insensitive filesystems.
        if key.casefold() in seen_paths:
            raise ValueError("Repeated manifest source path")
        seen_paths.add(key.casefold())
        entries[key] = entry
    return Manifest(entries, hashlib.sha256(raw).hexdigest())


def attach_provenance(record: dict, manifest: Manifest | None) -> None:
    record.update(
        provenance=dict.fromkeys(PROVENANCE_FIELDS),
        review={"status": "unreviewed", "exclusion_reasons": []},
        provenance_status="not_supplied",
        manifest_entry_sha256=None,
    )
    if manifest is None:
        return
    entry = manifest.entries.get(record["source_path"])
    if entry is None:
        status = "missing_entry"
    else:
        record["manifest_entry_sha256"] = entry["sha256"]
        status = (
            "hash_unavailable"
            if record["sha256"] is None
            else "hash_mismatch"
            if record["sha256"] != entry["sha256"]
            else "matched"
        )
    record["provenance_status"] = status
    if status == "matched":
        record["provenance"] = dict(entry["provenance"])
        record["review"] = dict(
            status=entry["review"]["status"],
            exclusion_reasons=list(entry["review"]["exclusion_reasons"]),
        )
    else:
        record["warnings"].append("manifest_" + status)
