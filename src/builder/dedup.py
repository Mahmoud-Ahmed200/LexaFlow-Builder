"""Phase 1 deduplication: exact structural hashes and near-duplicate clustering."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

_MASK64 = (1 << 64) - 1
_PRIME64 = (1 << 61) - 1


def canonical_workflow_hash(workflow: dict[str, Any]) -> str:
    """Exact hash of a cleaned workflow JSON (nodes, parameters, connections)."""
    payload = json.dumps(
        workflow, sort_keys=True, separators=(",", ":"),
        ensure_ascii=True, allow_nan=False,
    )
    return hashlib.sha256(payload.encode("ascii")).hexdigest()


Edge = tuple[str, str, int, str, str, int]


def extract_edges(workflow: dict[str, Any]) -> list[Edge]:
    """Return edges as (src, src_port, out_idx, dst, dst_port, in_idx)."""
    return [
        (src, port, out_idx, edge["node"], edge["type"], edge["index"])
        for src, ports in workflow.get("connections", {}).items()
        for port, outputs in ports.items()
        for out_idx, bucket in enumerate(outputs)
        if bucket
        for edge in bucket
    ]


def compute_structure_hash(workflow: dict[str, Any]) -> str:
    """Canonical structural hash over node types, degrees, and typed edges."""
    type_by_name = {n["name"]: n["type"] for n in workflow["nodes"]}
    in_deg: Counter[str] = Counter()
    out_deg: Counter[str] = Counter()
    typed_edges = []

    for src, s_port, out_idx, dst, d_port, in_idx in extract_edges(workflow):
        if src in type_by_name and dst in type_by_name:
            out_deg[src] += 1
            in_deg[dst] += 1
            typed_edges.append(
                (type_by_name[src], s_port, out_idx, type_by_name[dst], d_port, in_idx)
            )

    profiles = sorted(
        (n["type"], in_deg[n["name"]], out_deg[n["name"]]) for n in workflow["nodes"]
    )
    payload = json.dumps(
        {"nodes": profiles, "edges": sorted(typed_edges)},
        separators=(",", ":"),
        ensure_ascii=True,
    )
    return hashlib.sha256(payload.encode("ascii")).hexdigest()


def structural_features(workflow: dict[str, Any]) -> frozenset[str]:
    """Multiplicity-aware feature set of node types and typed edges."""
    type_by_name = {n["name"]: n["type"] for n in workflow["nodes"]}
    n_cnt: Counter[str] = Counter()
    e_cnt: Counter[tuple[str, str, str]] = Counter()
    feats: set[str] = set()

    for node in workflow["nodes"]:
        kind = node["type"]
        n_cnt[kind] += 1
        feats.add(f"N:{kind}#{n_cnt[kind]}")

    for src, s_port, _, dst, _, _ in extract_edges(workflow):
        if src in type_by_name and dst in type_by_name:
            key = (type_by_name[src], s_port, type_by_name[dst])
            e_cnt[key] += 1
            feats.add(f"E:{key[0]}|{key[1]}>{key[2]}#{e_cnt[key]}")
    return frozenset(feats)


def jaccard(a: frozenset[str], b: frozenset[str]) -> float:
    """Exact Jaccard similarity between two feature sets."""
    if not a and not b:
        return 1.0
    union = len(a | b)
    return len(a & b) / union if union else 0.0


def cluster_workflows(
    workflows: list[dict[str, Any]],
    structure_hashes: list[str],
    *,
    threshold: float = 0.80,
    num_hashes: int = 64,
    bands: int = 16,
    transitive: bool = False,
) -> list[str]:
    """Cluster with the frozen root rule, or join all verified links for splits.

    ``transitive=True`` keeps detected A-B and B-C near-duplicate links in one
    group even when A-C is below the threshold. Candidate retrieval remains LSH.
    """
    n = len(workflows)
    if n == 0:
        return []
    rng = random.Random(42)
    params = [
        (rng.randrange(1, _PRIME64), rng.randrange(0, _PRIME64))
        for _ in range(num_hashes)
    ]
    rows_per_band = num_hashes // bands
    features = [structural_features(wf) for wf in workflows]
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    # 1. Exact structural matches share a cluster.
    by_struct: dict[str, int] = {}
    for idx, sh in enumerate(structure_hashes):
        first = by_struct.setdefault(sh, idx)
        if first != idx:
            union(first, idx)

    # 2. MinHash LSH over unique structural representatives.
    buckets: dict[tuple[int, tuple[int, ...]], list[int]] = defaultdict(list)
    for rep in sorted({find(i) for i in range(n)}):
        fset = features[rep]
        if len(fset) < 2:
            continue
        base = [
            int.from_bytes(
                hashlib.blake2b(t.encode("utf-8"), digest_size=8).digest(), "little"
            ) & _MASK64
            for t in fset
        ]
        sig = tuple(min((a * h + b) % _PRIME64 for h in base) for a, b in params)
        for band in range(bands):
            s = band * rows_per_band
            buckets[(band, sig[s : s + rows_per_band])].append(rep)

    # 3. Verify candidates; preserve the frozen root check unless joining splits.
    checked: set[tuple[int, int]] = set()
    for members in buckets.values():
        if len(members) < 2:
            continue
        for pos, i in enumerate(members):
            fi, li = features[i], len(features[i])
            for j in members[pos + 1 :]:
                pair = (i, j) if i < j else (j, i)
                if pair in checked:
                    continue
                checked.add(pair)
                fj = features[j]
                if min(li, len(fj)) / max(li, len(fj)) < threshold:
                    continue
                if jaccard(fi, fj) >= threshold:
                    ri, rj = find(i), find(j)
                    if ri != rj and (
                        transitive
                        or jaccard(features[ri], features[rj]) >= threshold
                    ):
                        union(ri, rj)

    cluster_map: dict[int, str] = {}
    return [
        cluster_map.setdefault(find(i), f"c-{len(cluster_map) + 1:05d}")
        for i in range(n)
    ]


def compute_split_groups(
    records: list[dict[str, Any]], *, threshold: float = 0.80,
) -> dict[str, str]:
    """Return split groups without changing frozen workflow IDs or cluster IDs.

    Join transitive verified similarity links and existing cluster memberships.
    Call on the frozen source corpus before eligibility filtering, so excluding
    a bridge example does not separate its related workflows. This prepares
    groups only; it does not allocate train/validation/test splits.
    """
    ordered = sorted(records, key=lambda rec: rec["id"])
    if len({rec["id"] for rec in ordered}) != len(ordered):
        raise ValueError("Workflow IDs must be unique when computing split groups")
    hashes = [
        rec.get("structure_hash") or compute_structure_hash(rec["workflow"])
        for rec in ordered
    ]
    linked = cluster_workflows(
        [rec["workflow"] for rec in ordered], hashes,
        threshold=threshold, transitive=True,
    )
    parent = list(range(len(ordered)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def join(i: int, j: int) -> None:
        a, b = find(i), find(j)
        parent[max(a, b)] = min(a, b)

    first_link: dict[str, int] = {}
    first_cluster: dict[str, int] = {}
    for i, (rec, link) in enumerate(zip(ordered, linked, strict=True)):
        join(i, first_link.setdefault(link, i))
        if cluster := rec.get("cluster_id"):
            join(i, first_cluster.setdefault(cluster, i))

    labels: dict[int, str] = {}
    return {
        rec["id"]: labels.setdefault(find(i), f"sg-{len(labels) + 1:05d}")
        for i, rec in enumerate(ordered)
    }


def dedup_dataset(phase1_dir: Path, *, threshold: float = 0.80) -> dict[str, int]:
    """Drop exact duplicates into dropped.csv and assign structure_hash + cluster_id."""
    jsonl_path = phase1_dir / "clean_workflows.jsonl"
    dropped_path = phase1_dir / "dropped.csv"
    with jsonl_path.open("r", encoding="utf-8", newline="\n") as f:
        records = [json.loads(line) for line in f if line.strip()]
    records.sort(key=lambda r: r["source_file"])

    kept, exact_dups, seen_exact = [], [], set()
    for rec in records:
        key = canonical_workflow_hash(rec["workflow"])
        if key in seen_exact:
            exact_dups.append((rec["source_file"], "exact_duplicate"))
        else:
            seen_exact.add(key)
            kept.append(rec)

    struct_hashes = [compute_structure_hash(rec["workflow"]) for rec in kept]
    cluster_ids = cluster_workflows(
        [rec["workflow"] for rec in kept], struct_hashes, threshold=threshold
    )

    with jsonl_path.open("w", encoding="utf-8", newline="\n") as out_f:
        for idx, (rec, sh, cid) in enumerate(
            zip(kept, struct_hashes, cluster_ids, strict=True), start=1
        ):
            rec.update(id=f"wf-{idx:05d}", structure_hash=sh, cluster_id=cid)
            line = json.dumps(rec, ensure_ascii=False, allow_nan=False)
            out_f.write(
                line.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029") + "\n"
            )

    rows, seen_files = [], set()
    if dropped_path.exists():
        with dropped_path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.reader(f)
            next(reader, None)
            for row in reader:
                if row:
                    rows.append(row)
                    seen_files.add(row[0])
    for src_file, reason in exact_dups:
        if src_file not in seen_files:
            rows.append([src_file, reason])
            seen_files.add(src_file)

    rows.sort(key=lambda r: (r[0], r[1]))
    with dropped_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["source_file", "reason"])
        writer.writerows(rows)

    sizes = Counter(cluster_ids)
    return {
        "kept": len(kept),
        "exact_duplicates_dropped": len(exact_dups),
        "unique_structure_hashes": len(set(struct_hashes)),
        "total_clusters": len(sizes),
        "multi_workflow_clusters": sum(v > 1 for v in sizes.values()),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Deduplicate and cluster workflows.")
    parser.add_argument("--dir", type=Path, default=Path("data/processed/phase1"))
    parser.add_argument("--threshold", type=float, default=0.80)
    args = parser.parse_args(argv)
    print(json.dumps(dedup_dataset(args.dir, threshold=args.threshold), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
