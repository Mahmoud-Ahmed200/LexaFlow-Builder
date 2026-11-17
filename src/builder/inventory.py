import argparse
import json
import logging
from collections import Counter
from importlib.metadata import version
from pathlib import Path

from builder.jsonio import CANONICAL_STRATEGY, strict_loads
from builder.provenance import attach_provenance, load_manifest
from builder.reader import read_files
from builder.validator import validate


def _duplicate_groups(records: list[dict], field: str) -> tuple[int, dict]:
    groups: dict[str, list[str]] = {}
    for record in records:
        key = record[field]
        if key:
            groups.setdefault(key, []).append(record["source_path"])
    return len(groups), {k: v for k, v in sorted(groups.items()) if len(v) > 1}


def inventory(
    root: Path,
    max_bytes: int = 10_000_000,
    catalog: dict[str, str] | None = None,
    *,
    manifest: Path | None = None,
) -> tuple[list[dict], dict]:
    root = root.resolve()
    if not root.is_dir() or max_bytes <= 0:
        raise ValueError("Input must be a directory and max_bytes must be positive")
    source_manifest = None
    if manifest is not None:
        manifest = manifest.resolve()
        if manifest.is_relative_to(root):
            raise ValueError("Manifest must be outside the workflow input directory")
        source_manifest = load_manifest(manifest)
    records = []
    for path, digest, status, value, canonical in read_files(root, max_bytes):
        record = dict(
            schema_version=2,
            source_path=path,
            sha256=digest,
            canonical_sha256=canonical,
            parsing_status=status,
            raw_duplicate_group=None,
            canonical_duplicate_group=None,
        )
        record.update(validate(value, catalog))
        if status != "parsed":
            record.update(errors=[status], warnings=[])
        if status == "parsed" and canonical is None:
            record["warnings"].append("canonicalization_unavailable")
        # Discovery diagnostics do not refer to an inspected file.
        attach_provenance(
            record, None if status == "directory_error" else source_manifest
        )
        record["validation_status"] = (
            "not_checked"
            if status != "parsed"
            else "errors"
            if record["errors"]
            else "warnings"
            if record["warnings"]
            else "structurally_valid"
        )
        records.append(record)
    distinct_raw, duplicates = _duplicate_groups(records, "sha256")
    distinct_canonical, canonical_duplicates = _duplicate_groups(
        records, "canonical_sha256"
    )
    for record in records:
        if record["sha256"] in duplicates:
            record["raw_duplicate_group"] = "sha256:" + record["sha256"]
        if record["canonical_sha256"] in canonical_duplicates:
            record["canonical_duplicate_group"] = (
                CANONICAL_STRATEGY + ":" + record["canonical_sha256"]
            )
    summary = dict(
        schema_version=2,
        tool_version=version("lexaflow"),
        configuration=dict(
            max_bytes=max_bytes,
            catalog=catalog,
            target_n8n_version=None,
            duplicate_strategy="raw_sha256",
            canonical_duplicate_strategy=CANONICAL_STRATEGY,
            manifest_schema_version=1 if source_manifest else None,
            manifest_sha256=source_manifest.sha256 if source_manifest else None,
        ),
        files_scanned=sum(r["parsing_status"] != "directory_error" for r in records),
        records=len(records),
        parsed_successfully=sum(r["parsing_status"] == "parsed" for r in records),
        structural_errors=sum(
            r["parsing_status"] == "parsed" and bool(r["errors"]) for r in records
        ),
        files_with_warnings=sum(bool(r["warnings"]) for r in records),
        distinct_original_files=distinct_raw,
        exact_duplicate_groups=duplicates,
        distinct_canonical_json=distinct_canonical,
        canonical_duplicate_groups=canonical_duplicates,
        parsed_without_canonical_hash=sum(
            r["parsing_status"] == "parsed" and r["canonical_sha256"] is None
            for r in records
        ),
        unhashed_records=sum(r["sha256"] is None for r in records),
    )
    files = [r for r in records if r["parsing_status"] != "directory_error"]
    summary["provenance_status_counts"] = dict(
        sorted(Counter(r["provenance_status"] for r in files).items())
    )
    summary["review_status_counts"] = dict(
        sorted(Counter(r["review"]["status"] for r in files).items())
    )
    summary["exclusion_reason_counts"] = dict(
        sorted(
            Counter(
                reason for r in files for reason in r["review"]["exclusion_reasons"]
            ).items()
        )
    )
    summary["manifest_entries"] = len(source_manifest.entries) if source_manifest else 0
    summary["manifest_unmatched_paths"] = (
        sorted(set(source_manifest.entries) - {r["source_path"] for r in files})
        if source_manifest
        else []
    )
    for metric in ("node_types", "trigger_types", "unknown_types"):
        counts: Counter = Counter()
        for record in records:
            counts.update(record[metric])
        summary[metric] = dict(sorted(counts.items(), key=lambda x: (-x[1], x[0])))
    summary["node_count_distribution"] = dict(
        sorted(
            Counter(
                str(r["node_count"]) for r in records if r["node_count"] is not None
            ).items()
        )
    )
    versions: Counter = Counter()
    for record in records:
        for item in record["node_versions"]:
            versions[(item["type"], item["typeVersion"])] += item["count"]
    summary["node_versions"] = [
        dict(type=k, typeVersion=v, count=c)
        for (k, v), c in sorted(versions.items(), key=lambda x: str(x[0]))
    ]
    summary["connections"] = sum(r["connection_count"] for r in records)
    summary["output_slots"] = sum(len(r["branches"]) for r in records)
    summary["nonempty_output_slots"] = sum(
        bool(b["size"]) for r in records for b in r["branches"]
    )
    summary["fanout_slots"] = sum(
        (b["size"] or 0) > 1 for r in records for b in r["branches"]
    )
    summary["discovery_errors"] = [
        r["source_path"] for r in records if r["parsing_status"] == "directory_error"
    ]
    return records, summary


def write_outputs(output: Path, records: list[dict], summary: dict) -> None:
    output.mkdir(parents=True, exist_ok=True)

    def dump(value: object) -> str:
        return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False)

    (output / "inventory.jsonl").write_text(
        "".join(dump(r) + "\n" for r in records), encoding="utf-8", newline="\n"
    )
    (output / "summary.json").write_text(
        dump(summary) + "\n", encoding="utf-8", newline="\n"
    )
    # No workflow names, parameters, credentials, paths or descriptions in Markdown.
    lines = [
        "# Static workflow inventory",
        "",
        "Synthetic inputs are not benchmark evidence.",
        "",
    ]
    for key in (
        "files_scanned",
        "parsed_successfully",
        "structural_errors",
        "files_with_warnings",
        "distinct_original_files",
        "distinct_canonical_json",
        "connections",
        "output_slots",
        "nonempty_output_slots",
        "fanout_slots",
    ):
        lines.append(f"- {key}: {summary[key]}")
    for status in ("included", "excluded", "unreviewed"):
        lines.append(
            f"- review_{status}: {summary['review_status_counts'].get(status, 0)}"
        )
    lines += [
        "",
        "Review exclusions are annotations; all discovered files remain inventoried.",
        "Canonical JSON matches do not establish workflow behavioral equivalence.",
    ]
    (output / "report.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8", newline="\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--max-bytes", type=int, default=10_000_000)
    parser.add_argument(
        "--catalog", type=Path, help="JSON object mapping node type to role"
    )
    parser.add_argument(
        "--manifest", type=Path, help="Local source manifest v1, outside input/output"
    )
    args = parser.parse_args()
    try:
        root, output = args.input.resolve(), args.output.resolve()
        if output.is_relative_to(root) or root.is_relative_to(output):
            raise ValueError("Output and input directories must be disjoint")
        if args.manifest and args.manifest.resolve().is_relative_to(output):
            raise ValueError("Manifest must be outside the output directory")
        catalog = None
        if args.catalog:
            catalog = strict_loads(args.catalog.read_bytes())
            if not isinstance(catalog, dict) or not all(
                isinstance(k, str) and isinstance(v, str) for k, v in catalog.items()
            ):
                raise ValueError("Catalog must map node types to role strings")
        records, summary = inventory(
            root, args.max_bytes, catalog, manifest=args.manifest
        )
        write_outputs(output, records, summary)
    except (OSError, ValueError, UnicodeError, RecursionError):
        logging.error("Inventory failed: check input, output, catalog and manifest")
        raise SystemExit(2) from None


if __name__ == "__main__":
    main()
