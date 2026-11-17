import argparse
import hashlib
import json
import zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from builder.analysis import NOTE, accumulate, new_distribution
from builder.jsonio import (
    DuplicateJsonKeyError,
    canonical_sha256,
    lossless_dumps,
    strict_loads,
)
from builder.prepare import (
    clean,
    fingerprint,
    graph_stats,
    metadata_name,
    normalized,
    write_json,
)
from builder.validator import validate


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def rows(path):
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def check(condition, message):
    if not condition:
        raise ValueError(message)


def changed_paths(original, cleaned, prefix=()):
    """Locate changed leaves without logging potentially sensitive values."""
    if isinstance(original, dict) and isinstance(cleaned, dict):
        for key in sorted(set(original) | set(cleaned)):
            if key not in original or key not in cleaned:
                yield prefix + (key,)
            else:
                yield from changed_paths(original[key], cleaned[key], prefix + (key,))
    elif (
        isinstance(original, list)
        and isinstance(cleaned, list)
        and len(original) == len(cleaned)
    ):
        for i, (a, b) in enumerate(zip(original, cleaned, strict=True)):
            yield from changed_paths(a, b, prefix + (i,))
    elif original != cleaned:
        yield prefix


def snapshot(root, output):
    """Hash every regular input file, including descriptions and images."""
    root, output = root.resolve(), output.resolve()
    check(not output.is_relative_to(root), "Snapshot must be outside input")
    output.parent.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in root.rglob("*") if p.is_file())
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        for i, path in enumerate(files):
            check(
                not path.is_symlink() and path.resolve().is_relative_to(root),
                "Linked input",
            )
            row = dict(
                path=path.relative_to(root).as_posix(),
                size=path.stat().st_size,
                sha256=digest(path),
            )
            stream.write(json.dumps(row, sort_keys=True) + "\n")
            if i % 10000 == 0:
                print(f"Hashed {i} input files", flush=True)
    return len(files)


def verify_archive(archive, baseline):
    """Compare bytes even when extraction changed Windows-incompatible paths."""
    before = {r["path"]: r for r in rows(baseline)}
    expected = Counter(r["sha256"] for r in before.values())
    observed = Counter()
    same_path = 0
    with zipfile.ZipFile(archive) as source:
        for info in source.infolist():
            if info.is_dir():
                continue
            with source.open(info) as stream:
                actual = hashlib.file_digest(stream, "sha256").hexdigest()
            observed[actual] += 1
            if info.filename in before:
                check(
                    actual == before[info.filename]["sha256"],
                    "Archive/source byte mismatch",
                )
                same_path += 1
    check(expected == observed, "Archive/source file-content multisets differ")
    return dict(
        archive_sha256=digest(archive),
        files_byte_equivalent=len(before),
        same_path_files=same_path,
        renamed_path_files=len(before) - same_path,
        byte_mismatches=0,
    )


def verify(root, output, *, repeat=None, baseline=None):
    root, output = root.resolve(), output.resolve()
    summary = strict_loads((output / "summary.json").read_bytes())
    audit = rows(output / "audit.jsonl")
    by_source = {r["source_path"]: r for r in audit}
    check(len(by_source) == len(audit), "Repeated audit paths")
    check(
        Counter(r["status"] for r in audit) == summary["status_counts"],
        "Audit counts mismatch",
    )
    files = sorted(p for p in root.rglob("*") if p.is_file())
    json_paths = {
        p.relative_to(root).as_posix() for p in files if p.suffix.lower() == ".json"
    }
    check(json_paths == set(by_source), "Incomplete JSON inventory")
    check(
        not any(
            r["status"] in {"directory_error", "read_error", "unsafe_path", "too_large"}
            for r in audit
        ),
        "Unreadable or uninspected inputs remain",
    )
    if baseline:
        before = {r["path"]: r for r in rows(baseline)}
        check(
            set(before) == {p.relative_to(root).as_posix() for p in files},
            "Raw file list changed",
        )
        with ThreadPoolExecutor(max_workers=8) as pool:
            for i, (path, actual) in enumerate(
                zip(files, pool.map(digest, files), strict=True)
            ):
                relative = path.relative_to(root).as_posix()
                check(
                    actual == before[relative]["sha256"],
                    f"Original changed: {relative}",
                )
                if i % 10000 == 0:
                    print(f"Rechecked {i} original files", flush=True)

    retained = [r for r in audit if r["status"] == "retained"]
    check(
        {r["output"] for r in retained}
        == {
            p.relative_to(output).as_posix()
            for p in (output / "workflows").glob("*.json")
        },
        "Missing or orphan cleaned workflows",
    )
    distribution = new_distribution()
    before_distribution = new_distribution()
    exclusion_errors = Counter()
    node_count = 0
    duplicate_counts = Counter()
    for i, record in enumerate(audit):
        path = root / record["source_path"]
        check(record["sha256"] is not None, "Unhashed input")
        source_raw = path.read_bytes()
        check(
            hashlib.sha256(source_raw).hexdigest() == record["sha256"],
            "Input changed during verification",
        )
        try:
            original = strict_loads(source_raw)
        except DuplicateJsonKeyError:
            check(
                record["status"] == "duplicate_json_key", "Wrong duplicate-key decision"
            )
            continue
        except (ValueError, UnicodeError, RecursionError):
            check(record["status"] == "invalid_json", "Wrong JSON parse decision")
            continue
        if record["status"] == "companion_metadata":
            check(
                isinstance(original, dict)
                and metadata_name(path.name)
                and "nodes" not in original
                and "connections" not in original
                and ("nodeTypes" in original or "user_username" in original),
                "False metadata classification",
            )
            continue
        validation = validate(original)
        errors = sorted(set(validation["errors"]))
        if not errors and not original["nodes"]:
            errors = ["empty_workflow"]
        elif not errors and all(n["type"] == NOTE for n in original["nodes"]):
            errors = ["annotation_only"]
        if errors:
            check(record["status"] == "invalid", "Invalid workflow was not excluded")
            check(errors == record["errors"], "Exclusion errors mismatch")
            exclusion_errors.update(errors)
            continue
        stats = graph_stats(original, validation)
        accumulate(before_distribution, original, stats, validation)
        if record["status"] == "sanitization_review":
            try:
                candidate = clean(original)[0]
            except (ValueError, RecursionError):
                continue
            check(bool(validate(candidate)["errors"]), "False sanitization exclusion")
            continue
        check(
            record["status"] in {"retained", "exact_duplicate", "near_duplicate"},
            "Unexpected decision for a valid workflow",
        )
        if "representative" in record:
            representative = by_source.get(record["representative"], {})
            check(
                representative.get("status") == "retained",
                "Duplicate has no retained representative",
            )
            check(
                record["group"] == representative["group"], "Duplicate group mismatch"
            )
            rep_raw = (root / representative["source_path"]).read_bytes()
            if record["status"] == "exact_duplicate":
                check(
                    canonical_sha256(source_raw) == canonical_sha256(rep_raw),
                    "False exact duplicate",
                )
            else:
                left = normalized(
                    strict_loads(source_raw, preserve_numbers=True),
                    for_dedup=True,
                )
                right = normalized(
                    strict_loads(rep_raw, preserve_numbers=True), for_dedup=True
                )
                check(
                    lossless_dumps(left) == lossless_dumps(right),
                    "False normalized duplicate",
                )
            duplicate_counts[record["status"]] += 1
            continue
        cleaned_path = output / record["output"]
        cleaned_raw = cleaned_path.read_bytes()
        check(
            hashlib.sha256(cleaned_raw).hexdigest() == record["cleaned_sha256"],
            "Cleaned hash mismatch",
        )
        cleaned = strict_loads(cleaned_raw)
        source_tokens = strict_loads(source_raw, preserve_numbers=True)
        cleaned_tokens = strict_loads(cleaned_raw, preserve_numbers=True)
        allowed = {tuple(p) for p in record.get("redaction_paths", [])}
        for j, (a, b) in enumerate(
            zip(source_tokens["nodes"], cleaned_tokens["nodes"], strict=True)
        ):
            if a["type"] == NOTE:
                continue
            for changed in changed_paths(
                a["parameters"], b["parameters"], ("nodes", j, "parameters")
            ):
                check(changed in allowed, "Unaudited parameter/expression change")
        check(not validate(cleaned)["errors"], "Cleaned structure is invalid")
        check(cleaned.get("active") is False, "Cleaned workflow is active")
        check(
            not any(k in cleaned for k in ("pinData", "staticData")),
            "Runtime state remains",
        )
        check(len(cleaned["nodes"]) == len(original["nodes"]), "Node removed")
        check(cleaned["connections"] == original["connections"], "Graph changed")
        for a, b in zip(original["nodes"], cleaned["nodes"], strict=True):
            check("credentials" not in b, "Credentials remain")
            for key in ("name", "type", "typeVersion"):
                check(a[key] == b[key], "Node identity/type changed")
        check(stats == record["graph"], "Graph statistics mismatch")
        accumulate(distribution, original, stats, validation)
        node_count += sum(n["type"] != NOTE for n in original["nodes"])
        if i % 2000 == 0:
            print(f"Verified {i} audit rows", flush=True)
    check(
        json.loads(json.dumps(distribution)) == summary["retained"],
        "Distribution mismatch",
    )
    check(
        json.loads(json.dumps(before_distribution))
        == summary["structurally_valid_before_dedup"],
        "Before-dedup distribution mismatch",
    )
    check(
        dict(exclusion_errors) == summary["validation_errors"],
        "Exclusion counts mismatch",
    )
    check(
        sum(distribution["nodes"].values()) == node_count, "Node denominator mismatch"
    )
    check(
        sum(distribution["operations"].values()) == node_count,
        "Operation denominator mismatch",
    )
    check(
        sum(distribution["lengths"].values()) == len(retained),
        "Length denominator mismatch",
    )
    check(
        sum(distribution["complexity"].values()) == len(retained),
        "Complexity denominator mismatch",
    )
    check(
        fingerprint([(r["source_path"], r["sha256"]) for r in audit])
        == summary["input_manifest_sha256"],
        "Input manifest mismatch",
    )
    for name, expected in summary["configuration"]["source_code_sha256"].items():
        check(
            digest(Path(__file__).with_name(name)) == expected,
            "Pipeline code changed since run",
        )
    compared = 0
    if repeat:
        first = {p.relative_to(output) for p in output.rglob("*") if p.is_file()}
        second = {p.relative_to(repeat) for p in repeat.rglob("*") if p.is_file()}
        check(first == second, "Rerun output file lists differ")
        for relative in sorted(first):
            check(
                digest(output / relative) == digest(repeat / relative),
                f"Rerun differs: {relative}",
            )
        compared = len(first)
    return dict(
        status="passed",
        input_json_files=len(audit),
        original_files_rehashed=len(files) if baseline else 0,
        retained_verified=len(retained),
        duplicate_links_verified=dict(duplicate_counts),
        non_annotation_nodes=node_count,
        distributions_recomputed=True,
        exclusions_and_metadata_revalidated=True,
        repeat_files_byte_identical=compared,
        pipeline_hashes_match=True,
        execution_verified=False,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--repeat", type=Path)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    if args.snapshot:
        print(f"Snapshot contains {snapshot(args.input, args.snapshot)} files")
        return
    if not args.output or not args.report:
        parser.error("Verification requires --output and --report")
    if args.archive and not args.baseline:
        parser.error("Archive comparison requires --baseline")
    check(
        not args.report.resolve().is_relative_to(args.input.resolve()),
        "Report must be outside input",
    )
    check(
        not args.report.resolve().is_relative_to(args.output.resolve()),
        "Report must be outside the prepared run",
    )
    check(not args.report.exists(), "Use a fresh verification report")
    result = verify(args.input, args.output, repeat=args.repeat, baseline=args.baseline)
    if args.archive:
        result["archive"] = verify_archive(args.archive, args.baseline)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    write_json(args.report, result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
