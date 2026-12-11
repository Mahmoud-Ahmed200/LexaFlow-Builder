"""Prepare a scoped, reproducible candidate corpus; do not allocate data splits.

Uses standard library processing and an optional Transformers tokenizer only.
Inputs remain unchanged. Static eligibility is not proof of correct execution.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from builder.analyze import graph_metrics  # noqa: E402
from builder.clean import is_trigger_type  # noqa: E402
from builder.dedup import compute_split_groups, extract_edges  # noqa: E402
from builder.nl_pairs import _analyze_graph, build_workflow_digest  # noqa: E402

SYSTEM_PROMPT = (
    "You are LexaFlow, an n8n workflow builder. Return only a JSON object containing "
    "active, nodes, connections, and optional settings. Follow the requested "
    "behavior and preserve configuration placeholders."
)
TEXT_FIELDS = ("concise_request", "detailed_request")
PAIR_FIELDS = {
    "id", "cluster_id", "structure_hash", "concise_request", "detailed_request",
    "structural_coverage", "retries", "model",
}
REFERENCE_PATTERNS = [
    re.compile(r"\$\(\s*(['\"])(.*?)\1\s*\)"),
    re.compile(r"\$node\[\s*(['\"])(.*?)\1\s*\]"),
    re.compile(r"\$items\(\s*(['\"])(.*?)\1"),
]
MANUAL_START = re.compile(
    r"^manually\b|\bmanual\s+(?:trigger|execution|run)\b|"
    r"\b(?:trigger(?:ed)?|start(?:ed)?|run|execut(?:e|ed))\s+manually\b",
    re.I,
)
TokenCounter = Callable[[str, str], int]


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def index_unique(rows: list[dict[str, Any]], label: str) -> dict[str, Any]:
    indexed = {row["id"]: row for row in rows}
    if len(indexed) != len(rows) or any(not rid for rid in indexed):
        raise ValueError(f"Duplicate or empty IDs in {label}")
    return indexed


def strings(value: Any) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


def static_reasons(workflow: dict[str, Any], pair: dict[str, Any] | None) -> list[str]:
    """Conservative first-experiment holds, without editing workflow targets."""
    nodes = {node["name"]: node for node in workflow["nodes"]}
    graph = _analyze_graph(workflow)
    reasons = []
    if all(not node["parameters"] for node in nodes.values()):
        reasons.append("all_parameters_empty")
    references = {
        name
        for node in graph.nodes_by_name.values()
        for text in strings(node["parameters"])
        for pattern in REFERENCE_PATTERNS
        for _, name in pattern.findall(text)
    }
    if references - nodes.keys():
        reasons.append("active_missing_literal_reference")

    adjacent: dict[str, set[str]] = {name: set() for name in nodes}
    for src, _, _, dst, _, _ in extract_edges(workflow):
        if src in nodes and dst in nodes:
            adjacent[src].add(dst)
            adjacent[dst].add(src)
    remaining = set(nodes)
    while remaining:
        component, pending = set(), [remaining.pop()]
        while pending:
            name = pending.pop()
            component.add(name)
            unseen = adjacent[name] & remaining
            remaining.difference_update(unseen)
            pending.extend(unseen)
        if not any(is_trigger_type(nodes[name]["type"]) for name in component):
            reasons.append("triggerless_component")
            break

    digest = build_workflow_digest(workflow)
    if "[truncated]" in digest:
        reasons.append("digest_truncated")
    if any(node.get("disabled") is True for node in nodes.values()):
        without_disabled = {
            **workflow,
            "nodes": [n for n in nodes.values() if n.get("disabled") is not True],
        }
        if digest != build_workflow_digest(without_disabled):
            reasons.append("disabled_digest_changed")
    hidden_actions = [
        n for name, n in nodes.items()
        if name not in graph.nodes_by_name and n.get("disabled") is not True
        and n["type"].rsplit(".", 1)[-1] != "noOp"
        and not is_trigger_type(n["type"])
    ]
    if hidden_actions:
        reasons.append("enabled_actions_outside_digest")
    triggers = [graph.nodes_by_name[name] for name in graph.primary_triggers]
    if pair and triggers and all(
        n["type"].rsplit(".", 1)[-1] == "executeWorkflowTrigger" for n in triggers
    ) and any(MANUAL_START.search(pair[f]) for f in TEXT_FIELDS):
        reasons.append("subworkflow_described_as_manual")
    return reasons


def tokenizer_counter(reference: str) -> TokenCounter:
    """Load tokenizer files, never model weights. Missing dependencies fail clearly."""
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(reference, trust_remote_code=False)

    def count(request: str, answer: str) -> int:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": request},
            {"role": "assistant", "content": answer},
        ]
        return len(tokenizer.apply_chat_template(
            messages, tokenize=True, enable_thinking=False,
            add_generation_prompt=False,
        ))

    return count


def validate_decisions(
    document: dict[str, Any], pairs: dict[str, Any], hashes: dict[str, str],
) -> dict[str, Any]:
    if document.get("input_sha256") != hashes["pairs"]:
        raise ValueError("Pairs checksum differs from the reviewed input")
    if document.get("source_workflows_sha256") != hashes["clean"]:
        raise ValueError("Workflow checksum differs from the reviewed source")
    decisions = index_unique(document["decisions"], "decisions")
    for rid, decision in decisions.items():
        if rid not in pairs or not all(decision.get(k) for k in ("reason", "evidence")):
            raise ValueError(f"Unknown or unsupported review decision: {rid}")
        edits = decision.get("edits", {})
        if decision["action"] == "hold" and not edits:
            continue
        if decision["action"] != "edit" or not edits:
            raise ValueError(f"Decision must edit request text or hold the pair: {rid}")
        for field, change in edits.items():
            if field not in TEXT_FIELDS or pairs[rid][field] != change["before"]:
                raise ValueError(f"Reviewed field no longer matches: {rid}/{field}")
            if not isinstance(change["after"], str) or not change["after"].strip():
                raise ValueError(f"Empty replacement: {rid}/{field}")
    return decisions


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_csv(path: Path, fields: list[str], rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def prepare_presplit(
    clean_path: Path, pairs_path: Path, failed_path: Path, decisions_path: Path,
    tokenizer_ref: str, output_dir: Path, max_tokens: int = 8192, *,
    count_tokens: TokenCounter | None = None,
) -> dict[str, Any]:
    """Validate and prepare all outputs before creating a new destination."""
    if output_dir.exists() or max_tokens <= 0:
        raise ValueError("Choose a new output directory and a positive token budget")
    paths = dict(clean=clean_path, pairs=pairs_path, failed=failed_path,
                 decisions=decisions_path)
    hashes = {name: sha256(path) for name, path in paths.items()}
    clean, pair_rows = read_jsonl(clean_path), read_jsonl(pairs_path)
    sources, pairs = index_unique(clean, "workflows"), index_unique(pair_rows, "pairs")
    with failed_path.open(encoding="utf-8", newline="") as stream:
        failures = index_unique(list(csv.DictReader(stream)), "generation failures")
    if (pairs.keys() & failures.keys()
            or (pairs.keys() | failures.keys()) != sources.keys()):
        raise ValueError("Pairs and generation failures must partition source IDs")
    for rid, pair in pairs.items():
        if set(pair) != PAIR_FIELDS or any(
            pair.get(k) != sources[rid].get(k) for k in ("cluster_id", "structure_hash")
        ) or any(not isinstance(pair[f], str) or not pair[f].strip()
                 for f in TEXT_FIELDS):
            raise ValueError(f"Pair fields or source join do not match: {rid}")
    for rid, failure in failures.items():
        if failure["cluster_id"] != sources[rid]["cluster_id"]:
            raise ValueError(f"Failure/source cluster mismatch: {rid}")
    review = json.loads(decisions_path.read_text(encoding="utf-8"))
    decisions = validate_decisions(review, pairs, hashes)
    groups = compute_split_groups(clean)  # Full corpus, including held/failed bridges.
    counter = count_tokens or tokenizer_counter(tokenizer_ref)
    ready, held, eligible, eligibility, changes = [], [], [], [], []
    reason_counts: Counter[str] = Counter()
    fits: Counter[str] = Counter()
    for record in clean:
        rid, workflow = record["id"], record["workflow"]
        original = pairs.get(rid)
        pair = dict(original) if original else None
        decision = decisions.get(rid, {})
        for field, edit in decision.get("edits", {}).items():
            pair[field] = edit["after"]
        reasons = static_reasons(workflow, pair)
        if decision.get("action") == "hold":
            reasons.append("review_hold")
        lengths: dict[str, int] = {}
        if pair:
            answer = json.dumps(workflow, ensure_ascii=False, separators=(",", ":"))
            lengths = {field: counter(pair[field], answer) for field in TEXT_FIELDS}
            longest = max(lengths.values())
            for budget in (4096, 8192, 16384):
                fits[str(budget)] += longest <= budget
            if longest > max_tokens:
                reasons.append("over_token_budget")
        else:
            reasons.append("generation_failed")
        reason_counts.update(reasons)
        if pair and not reasons:
            ready.append(pair)
            eligible.append(record)
            for field, edit in decision.get("edits", {}).items():
                if edit["before"] != edit["after"]:
                    changes.append({
                        "id": rid, "field": field, **edit,
                        "reason": decision["reason"],
                        "evidence": json.dumps(decision["evidence"],
                                               ensure_ascii=False),
                    })
        elif original:
            held.append(original)  # Holds override proposed edits; preserve originals.
        eligibility.append({
            "id": rid, "cluster_id": record["cluster_id"],
            "split_group_id": groups[rid],
            "status": ("generation_failed" if not pair
                       else "held" if reasons else "ready"),
            "reasons": ";".join(reasons),
            "complexity": graph_metrics(workflow)["complexity"],
            "concise_tokens": lengths.get("concise_request", ""),
            "detailed_tokens": lengths.get("detailed_request", ""),
            "max_tokens": max(lengths.values()) if lengths else "",
        })

    sizes = Counter(groups.values())
    original_clusters: dict[str, set[str]] = defaultdict(set)
    for record in clean:
        original_clusters[groups[record["id"]]].add(record["cluster_id"])
    manifest = {
        "status": "ready_for_group_split" if ready else "no_eligible_pairs",
        "split_allocation_performed": False,
        "evidence_scope": review.get("evidence_scope"),
        "quality_scope": (
            "First-experiment static exclusions plus explicit reviewed edits/holds. "
            "No claim of semantic correctness for every pair or live n8n execution. "
            "Literal-reference and graph-digest checks are conservative heuristics."
        ),
        "input_sha256": hashes,
        "counts": {"source_workflows": len(clean), "accepted_pairs": len(pairs),
                   "generation_failed": len(failures), "ready_pairs": len(ready),
                   "held_accepted_pairs": len(held), "edited_fields": len(changes),
                   "edited_pairs": len({c["id"] for c in changes})},
        "reason_counts": dict(sorted(reason_counts.items())),
        "multiple_reason_rows": sum(";" in row["reasons"] for row in eligibility),
        "grouping": {"full_corpus_groups": len(sizes),
                     "eligible_groups": len({groups[r["id"]] for r in eligible}),
                     "original_clusters": len({r["cluster_id"] for r in clean}),
                     "groups_merging_original_clusters": sum(
                         len(c) > 1 for c in original_clusters.values()),
                     "largest_full_group": max(sizes.values(), default=0),
                     "method": "Transitive verified MinHash links + frozen clusters; "
                               "candidate retrieval is approximate, not exhaustive."},
        "tokenizer": {"reference": tokenizer_ref, "max_tokens": max_tokens,
                      "system_prompt": SYSTEM_PROMPT,
                      "format": "complete system/user/assistant; thinking disabled",
                      "fit_both_variants": {
                          str(b): fits[str(b)] for b in (4096, 8192, 16384)},
                      "profile_population": "all accepted pairs after proposed edits; "
                                            "held_pairs retains unchanged originals",
                      "targets_truncated": False},
        "coverage_note": "structural_coverage is unchanged historical generation-time "
                         "heuristic coverage, not recomputed or semantic accuracy.",
    }
    local_tokenizer = Path(tokenizer_ref)
    if local_tokenizer.is_dir():
        manifest["tokenizer"]["files_sha256"] = {
            name: sha256(local_tokenizer / name)
            for name in ("tokenizer.json", "tokenizer_config.json")
            if (local_tokenizer / name).is_file()
        }
    output_dir.mkdir(parents=True)
    write_jsonl(output_dir / "nl_pairs_ready.jsonl", ready)
    write_jsonl(output_dir / "eligible_workflows.jsonl", eligible)
    write_jsonl(output_dir / "held_pairs.jsonl", held)
    write_csv(output_dir / "split_groups.csv", ["id", "cluster_id", "split_group_id"], [
        {"id": r["id"], "cluster_id": r["cluster_id"],
         "split_group_id": groups[r["id"]]}
        for r in clean
    ])
    write_csv(output_dir / "eligibility.csv", ["id", "cluster_id", "split_group_id",
              "status", "reasons", "complexity", "concise_tokens", "detailed_tokens",
              "max_tokens"], eligibility)
    write_csv(output_dir / "pair_changes.csv",
              ["id", "field", "before", "after", "reason", "evidence"], changes)
    manifest["output_sha256"] = {
        path.name: sha256(path)
        for path in sorted(output_dir.iterdir()) if path.is_file()
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("clean", "pairs", "failed", "decisions", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--tokenizer", required=True)
    parser.add_argument("--max-tokens", type=int, default=8192)
    args = parser.parse_args()
    result = prepare_presplit(args.clean, args.pairs, args.failed, args.decisions,
                              args.tokenizer, args.output, args.max_tokens)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
