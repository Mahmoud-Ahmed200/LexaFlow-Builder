"""Allocate saved pre-split groups without changing targets or creating SFT data."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
import statistics
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from builder.analyze import node_operation

SPLITS = ("train", "validation", "test")
TIERS = ("simple", "intermediate", "complex")
TEXT_FIELDS = ("concise_request", "detailed_request")
DEFAULT_RATIOS = (0.8, 0.1, 0.1)
INPUT_FILES = (
    "nl_pairs_ready.jsonl", "eligible_workflows.jsonl", "split_groups.csv",
    "eligibility.csv", "pair_changes.csv",
)
ALGORITHM_VERSION = "group-greedy-complexity-v1"
UNCERTAIN_OPERATIONS = (
    "<unrecorded>", "<unresolved>", "<dynamic>", "<nonliteral>", "<nonstandard>",
)
CHALLENGE_FLAGS = (
    "unseen_node_combination", "rare_operation", "unseen_operation",
    "unresolved_operation",
)


def _sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _read_rows(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8", newline="") as stream:
        if path.suffix == ".csv":
            return list(csv.DictReader(stream))
        return [json.loads(line) for line in stream if line.strip()]


def _unique(rows: list[dict[str, Any]], label: str) -> dict[str, Any]:
    result = {row["id"]: row for row in rows}
    if len(result) != len(rows) or any(not key for key in result):
        raise ValueError(f"Duplicate or empty IDs in {label}")
    return result


def _ratios(ratios: tuple[float, ...]) -> tuple[float, ...]:
    try:
        values = tuple(float(value) for value in ratios)
    except (TypeError, ValueError) as exc:
        raise ValueError("Ratios must be three positive finite numbers") from exc
    if (len(values) != 3 or any(not math.isfinite(v) or v <= 0 for v in values)
            or not math.isclose(sum(values), 1.0, rel_tol=0, abs_tol=1e-9)):
        raise ValueError("Ratios must be three positive finite numbers summing to 1")
    return values


def allocate_groups(
    rows: list[dict[str, Any]], *, ratios: tuple[float, ...] = DEFAULT_RATIOS,
    seed: int = 42,
) -> dict[str, str]:
    """Greedily balance total workflows and complexity, preserving saved groups.

    Minimize each assignment's increase in sum((count-target)^2/max(target, 1))
    across overall and tier counts. A seeded shuffle breaks equal-size group
    ties, followed by stable largest-first order. Split ties use SPLITS order.
    """
    ratios = _ratios(ratios)
    _unique(rows, "allocation rows")
    groups: dict[str, Counter[str]] = defaultdict(Counter)
    for row in rows:
        if not row.get("split_group_id") or row.get("complexity") not in TIERS:
            raise ValueError("Each allocation row needs a saved group and valid tier")
        groups[row["split_group_id"]].update(("all", row["complexity"]))
    if len(groups) < len(SPLITS):
        raise ValueError("At least three eligible groups are required")
    totals = Counter({"all": len(rows)})
    totals.update(row["complexity"] for row in rows)
    dimensions = ("all", *TIERS)
    targets = {split: {key: totals[key] * ratio for key in dimensions}
               for split, ratio in zip(SPLITS, ratios, strict=True)}
    current = {split: Counter() for split in SPLITS}
    order = sorted(groups)
    random.Random(seed).shuffle(order)
    order.sort(key=lambda group: -groups[group]["all"])
    allocation = {}
    for position, group in enumerate(order):
        empty = [split for split in SPLITS if not current[split]["all"]]
        candidates = empty if len(order) - position == len(empty) else SPLITS

        def increase(split: str) -> float:
            return sum(
                groups[group][key]
                * (2 * (current[split][key] - targets[split][key]) + groups[group][key])
                / max(targets[split][key], 1)
                for key in dimensions
            )

        selected = min(candidates, key=increase)
        allocation[group] = selected
        current[selected].update(groups[group])
    return allocation


def _load_input(input_dir: Path) -> tuple[Any, ...]:
    manifest_path = input_dir / "manifest.json"
    previous = json.loads(manifest_path.read_text(encoding="utf-8"))
    if previous.get("status") != "ready_for_group_split":
        raise ValueError("Input manifest is not ready_for_group_split")
    hashes = {name: _sha256(input_dir / name) for name in INPUT_FILES}
    for name, digest in hashes.items():
        if previous.get("output_sha256", {}).get(name) != digest:
            raise ValueError(f"Pre-split checksum mismatch: {name}")
    hashes["manifest.json"] = _sha256(manifest_path)
    pairs = _unique(_read_rows(input_dir / INPUT_FILES[0]), "pairs")
    workflows = _unique(_read_rows(input_dir / INPUT_FILES[1]), "workflows")
    groups = _unique(_read_rows(input_dir / INPUT_FILES[2]), "saved groups")
    eligibility = _unique(_read_rows(input_dir / INPUT_FILES[3]), "eligibility")
    changes = _read_rows(input_dir / INPUT_FILES[4])
    ready_ids = {rid for rid, row in eligibility.items() if row["status"] == "ready"}
    if pairs.keys() != workflows.keys() or pairs.keys() != ready_ids:
        raise ValueError("Pair, target and ready eligibility ID sets must match")
    if groups.keys() != eligibility.keys():
        raise ValueError("Full-corpus group and eligibility coverage must match")
    counts = previous.get("counts", {})
    for key, count in (("ready_pairs", len(pairs)), ("source_workflows", len(groups))):
        if key in counts and counts[key] != count:
            raise ValueError(f"Pre-split count mismatch: {key}")
    frozen_clusters: dict[str, str] = {}
    for rid, group in groups.items():
        cluster, gid = group["cluster_id"], group["split_group_id"]
        if not cluster or not gid or frozen_clusters.setdefault(cluster, gid) != gid:
            raise ValueError(f"Frozen cluster crosses saved groups: {rid}")
        if any(eligibility[rid][key] != group[key]
               for key in ("cluster_id", "split_group_id")):
            raise ValueError(f"Eligibility/saved-group mismatch: {rid}")
    structural_groups: dict[str, str] = {}
    rows = []
    for rid in sorted(pairs):
        pair, target, eligibility_row = pairs[rid], workflows[rid], eligibility[rid]
        if any(pair.get(key) != target.get(key) or not pair.get(key)
               for key in ("cluster_id", "structure_hash")):
            raise ValueError(f"Pair/target metadata mismatch: {rid}")
        if pair["cluster_id"] != groups[rid]["cluster_id"]:
            raise ValueError(f"Pair/saved-group cluster mismatch: {rid}")
        gid, sh = groups[rid]["split_group_id"], pair["structure_hash"]
        if structural_groups.setdefault(sh, gid) != gid:
            raise ValueError(f"Structure hash crosses saved groups: {rid}")
        if any(not isinstance(pair.get(field), str) or not pair[field].strip()
               for field in TEXT_FIELDS):
            raise ValueError(f"Missing request variant: {rid}")
        try:
            lengths = [int(eligibility_row[key]) for key in
                       ("concise_tokens", "detailed_tokens", "max_tokens")]
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"Missing token profile: {rid}") from exc
        if min(lengths) <= 0 or lengths[2] != max(lengths[:2]):
            raise ValueError(f"Inconsistent token profile: {rid}")
        rows.append({"id": rid, "cluster_id": pair["cluster_id"],
                     "structure_hash": sh, "split_group_id": gid,
                     "complexity": eligibility_row["complexity"]})
    changed_fields = set()
    for change in changes:
        rid, field = change["id"], change["field"]
        if (rid not in pairs or field not in TEXT_FIELDS
                or pairs[rid][field] != change["after"]
                or change["before"] == change["after"]
                or (rid, field) in changed_fields):
            raise ValueError(f"Pair edit evidence mismatch: {rid}/{field}")
        changed_fields.add((rid, field))
    return previous, hashes, pairs, workflows, eligibility, changes, rows


def _normal_request(text: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def _overlap_checks(
    rows: list[dict[str, Any]], pairs: dict[str, Any],
) -> dict[str, int]:
    signatures: dict[str, dict[str, set[str]]] = {
        key: defaultdict(set) for key in ("ids", "split_groups", "clusters",
                                         "structure_hashes", "concise_requests",
                                         "detailed_requests", "all_requests")
    }
    for row in rows:
        split, pair = row["split"], pairs[row["id"]]
        for label, field in (("ids", "id"), ("split_groups", "split_group_id"),
                             ("clusters", "cluster_id"),
                             ("structure_hashes", "structure_hash")):
            signatures[label][row[field]].add(split)
        for label, field in zip(("concise_requests", "detailed_requests"),
                                TEXT_FIELDS, strict=True):
            text = _normal_request(pair[field])
            signatures[label][text].add(split)
            signatures["all_requests"][text].add(split)
    result = {label: sum(len(splits) > 1 for splits in values.values())
              for label, values in signatures.items()}
    if any(result.values()):
        raise ValueError(f"Cross-split overlap: {result}")
    return result


def _challenges(rows: list[dict[str, Any]], workflows: dict[str, Any]) -> list[dict]:
    operations, combinations, unresolved = {}, {}, {}
    for row in rows:
        nodes = workflows[row["id"]]["workflow"]["nodes"]
        signatures = {node_operation(node) for node in nodes}
        operations[row["id"]] = {
            label for label in signatures
            if not any(marker in label for marker in UNCERTAIN_OPERATIONS)
        }
        unresolved[row["id"]] = signatures != operations[row["id"]]
        combinations[row["id"]] = tuple(sorted({node["type"] for node in nodes}))
    train_ids = [row["id"] for row in rows if row["split"] == "train"]
    frequency = Counter(op for rid in train_ids for op in sorted(operations[rid]))
    train_combinations = {combinations[rid] for rid in train_ids}
    result = []
    for row in rows:
        rid = row["id"]
        rare = sorted(op for op in operations[rid] if 1 <= frequency[op] <= 5)
        unseen = sorted(op for op in operations[rid] if frequency[op] == 0)
        result.append({
            "id": rid, "split": row["split"], "complexity": row["complexity"],
            "unseen_node_combination": int(combinations[rid] not in train_combinations),
            "rare_operation": int(bool(rare)), "unseen_operation": int(bool(unseen)),
            "unresolved_operation": int(unresolved[rid]),
            "rare_operation_labels": json.dumps(rare, ensure_ascii=False),
            "unseen_operation_labels": json.dumps(unseen, ensure_ascii=False),
        })
    return result


def _token_stats(values: list[int]) -> dict[str, int | float]:
    ordered = sorted(values)
    return {"min": ordered[0], "median": statistics.median(ordered),
            "mean": round(statistics.mean(ordered), 2),
            "p95": ordered[round((len(ordered) - 1) * 0.95)], "max": ordered[-1]}


def _profile(
    rows: list[dict[str, Any]], pairs: dict[str, Any], workflows: dict[str, Any],
    eligibility: dict[str, Any], changes: list[dict[str, Any]],
) -> dict[str, Any]:
    ids = {row["id"] for row in rows}
    sources = [workflows[rid].get("source_file", "").replace("\\", "/")
               for rid in sorted(ids)]
    edits = [change for change in changes if change["id"] in ids]
    return {
        "workflows": len(rows), "groups": len({row["split_group_id"] for row in rows}),
        "pair_variants": len(rows) * 2,
        "complexity": {tier: sum(row["complexity"] == tier for row in rows)
                       for tier in TIERS},
        "source_roots": dict(sorted(Counter(
            source.split("/", 1)[0] if "/" in source else "<root>"
            for source in sources).items())),
        "overview_sources": dict(sorted(Counter(
            workflows[rid].get("overview", {}).get("source_type", "none")
            for rid in sorted(ids)).items())),
        "teacher_models": dict(sorted(Counter(pairs[rid].get("model", "unknown")
                                               for rid in sorted(ids)).items())),
        "retries": dict(sorted(Counter(str(pairs[rid].get("retries", 0))
                                       for rid in sorted(ids)).items())),
        "mean_historical_coverage": round(statistics.mean(
            float(pairs[rid]["structural_coverage"]) for rid in sorted(ids)), 6),
        "corrected_pairs": len({change["id"] for change in edits}),
        "corrected_fields": len(edits),
        "tokens": {field: _token_stats([int(eligibility[rid][field])
                                       for rid in sorted(ids)])
                   for field in ("concise_tokens", "detailed_tokens", "max_tokens")},
    }


def _write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _report(manifest: dict[str, Any]) -> str:
    lines = [
        "# LexaFlow grouped data splits", "",
        f"Algorithm: `{manifest['algorithm_version']}`. Seed: {manifest['seed']}.",
        "Saved full-corpus groups were allocated once; targets and request variants "
        "were preserved. No workflow was executed and no SFT chat or IR was created.",
        "", "## Allocation", "",
        "| Split | Workflows | Groups | Variants | Simple | Intermediate | Complex |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for split in SPLITS:
        stats = manifest["splits"][split]
        tiers = " | ".join(str(stats["complexity"][tier]) for tier in TIERS)
        lines.append(f"| {split} | {stats['workflows']} | {stats['groups']} | "
                     f"{stats['pair_variants']} | {tiers} |")
    total_workflows = manifest["total"]["workflows"]
    shares = "; ".join(
        f"{split}: {100 * manifest['ratios'][split]:.2f}% requested / "
        f"{100 * manifest['splits'][split]['workflows'] / total_workflows:.2f}% actual"
        for split in SPLITS
    )
    lines.extend(["", f"Workflow shares — {shares}."])
    lines.extend([
        "", "Whole groups make the requested ratios approximate. The single greedy "
        "allocation balances overall workflow counts and the three complexity tiers.",
        "", "## Retained quality metadata and token lengths", "",
        "| Split | Corrected pairs | Historical coverage mean | Median | P95 | Max |",
        "|---|---:|---:|---:|---:|---:|",
    ])
    for split in SPLITS:
        stats = manifest["splits"][split]
        lengths = stats["tokens"]["max_tokens"]
        lines.append(f"| {split} | {stats['corrected_pairs']} | "
                     f"{stats['mean_historical_coverage']:.6f} | "
                     f"{lengths['median']:g} | "
                     f"{lengths['p95']} | {lengths['max']} |")
    lines.extend([
        "", "Lengths use the longer of each workflow's two complete chat variants. "
        "Coverage is the unchanged generation-time heuristic, not semantic accuracy.",
        "", "## Source distributions", "",
    ])
    for key, heading in (("source_roots", "Source root"),
                         ("overview_sources", "Overview source")):
        lines.extend([f"| {heading} | Train | Validation | Test | Total |",
                      "|---|---:|---:|---:|---:|"])
        for label, total in sorted(manifest["total"][key].items()):
            counts = " | ".join(str(manifest["splits"][split][key].get(label, 0))
                                for split in SPLITS)
            label = label.replace("|", "\\|")
            lines.append(f"| {label} | {counts} | {total} |")
        lines.append("")
    lines.extend([
        "", "## Training-relative challenge tags", "",
        "| Split | Unseen combination | Rare op. | Unseen op. | Unresolved |",
        "|---|---:|---:|---:|---:|",
    ])
    for split in SPLITS:
        counts = manifest["challenge_counts"][split]
        lines.append(f"| {split} | {counts['unseen_node_combination']} | "
                     f"{counts['rare_operation']} | {counts['unseen_operation']} | "
                     f"{counts['unresolved_operation']} |")
    lines.extend([
        "", "Operation frequency counts distinct training workflows: rare = 1–5, "
        "unseen = 0. Node combinations are sorted sets of target node types. Tags "
        "overlap, are descriptive, and were not used to force holdouts. Recorded "
        "operation signatures do not infer defaults or establish semantic novelty.",
        "Signatures containing unrecorded, unresolved, dynamic, nonliteral, or "
        "nonstandard selectors are excluded from rare/unseen counts and flagged "
        "separately as unresolved. Rare/unseen refers to fully recorded signatures.",
        "", "## Integrity and scope", "",
        "All five data/evidence files matched their pre-split checksums. Overlaps "
        "are zero for workflow IDs, saved groups, frozen clusters, structure hashes, "
        "each normalized request variant, and both variants combined. Request "
        "normalization uses Unicode NFKC, case folding, and collapsed whitespace.",
        "", "The manifest includes provenance, source/teacher distributions, "
        "historical coverage, retained edit counts, and existing token profiles. "
        "Historical "
        "coverage is not semantic accuracy. Token lengths inherit the exact pre-split "
        "tokenizer/chat format and must be recomputed if the training format changes.",
        "", "MinHash candidate retrieval is approximate; grouped splitting is not an "
        "exhaustive semantic leakage guarantee. The earlier static eligibility scope "
        "still applies. This step performs allocation and bookkeeping only.", "",
    ])
    return "\n".join(lines)


def build_splits(
    input_dir: Path, output_dir: Path, *, ratios: tuple[float, ...] = DEFAULT_RATIOS,
    seed: int = 42,
) -> dict[str, Any]:
    """Verify frozen pre-split inputs, allocate saved groups, and write new outputs."""
    if output_dir.exists():
        raise ValueError("Choose a new output directory; existing results are kept")
    ratios = _ratios(ratios)
    (previous, hashes, pairs, workflows,
     eligibility, changes, rows) = _load_input(input_dir)
    allocation = allocate_groups(rows, ratios=ratios, seed=seed)
    assignments = [{**row, "split": allocation[row["split_group_id"]]} for row in rows]
    overlap_checks = _overlap_checks(assignments, pairs)
    challenge_rows = _challenges(assignments, workflows)
    split_rows = {split: [row for row in assignments if row["split"] == split]
                  for split in SPLITS}
    challenge_counts = {
        split: {field: sum(row[field] for row in challenge_rows
                           if row["split"] == split)
                for field in CHALLENGE_FLAGS}
        for split in SPLITS
    }
    manifest = {
        "algorithm_version": ALGORITHM_VERSION, "seed": seed,
        "ratios": dict(zip(SPLITS, ratios, strict=True)), "input_sha256": hashes,
        "pre_split": {key: previous.get(key) for key in (
            "status", "counts", "input_sha256", "evidence_scope", "quality_scope",
            "grouping", "tokenizer", "coverage_note")},
        "total": _profile(assignments, pairs, workflows, eligibility, changes),
        "splits": {split: _profile(split_rows[split], pairs, workflows,
                                   eligibility, changes) for split in SPLITS},
        "overlap_checks": overlap_checks, "challenge_counts": challenge_counts,
        "limits": [
            "Single seeded greedy allocation; whole groups make ratios approximate.",
            "Saved groups include held/failed bridges; no groups were recomputed.",
            "MinHash retrieval is approximate, not exhaustive semantic deduplication.",
            "Challenge tags describe recorded signatures relative to training only; "
            "they overlap and do not establish semantic novelty.",
            "Uncertain operation selectors are flagged separately, excluded from "
            "rare/unseen operation counts; defaults are never inferred.",
            "Historical coverage is unchanged; no semantic or runtime certification.",
            "Token profiles inherit the pre-split tokenizer and complete chat format.",
            "No SFT chat examples, IR, training, or workflow execution were created.",
        ],
    }
    report = _report(manifest)
    output_dir.mkdir(parents=True)
    for split in SPLITS:
        folder = output_dir / split
        folder.mkdir()
        for filename, source in (("pairs.jsonl", pairs),
                                 ("workflows.jsonl", workflows)):
            path = folder / filename
            with path.open("w", encoding="utf-8", newline="\n") as stream:
                for row in split_rows[split]:
                    line = json.dumps(source[row["id"]], ensure_ascii=False)
                    stream.write(line + "\n")
    _write_csv(output_dir / "assignments.csv", assignments, [
        "id", "cluster_id", "structure_hash", "split_group_id", "split", "complexity"])
    _write_csv(output_dir / "challenges.csv", challenge_rows, [
        "id", "split", "complexity", "unseen_node_combination", "rare_operation",
        "unseen_operation", "unresolved_operation", "rare_operation_labels",
        "unseen_operation_labels"])
    (output_dir / "report.md").write_text(report, encoding="utf-8", newline="\n")
    manifest["output_sha256"] = {
        path.relative_to(output_dir).as_posix(): _sha256(path)
        for path in sorted(output_dir.rglob("*")) if path.is_file()
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--ratios", type=float, nargs=3, default=DEFAULT_RATIOS)
    args = parser.parse_args(argv)
    manifest = build_splits(args.input, args.output, ratios=args.ratios, seed=args.seed)
    print(json.dumps({"total": manifest["total"]["workflows"],
                      "splits": {split: manifest["splits"][split]["workflows"]
                                 for split in SPLITS}}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
