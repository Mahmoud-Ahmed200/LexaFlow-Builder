"""Phase 1 profiling & bias analysis -> compact summary.json (<100 KB) + report.md."""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter, deque
from pathlib import Path
from typing import Any

from builder.dedup import extract_edges

LOOP_TYPE = "n8n-nodes-base.splitInBatches"
CORE_GROUPS: dict[str, set[str]] = {
    "trigger": set(
        "manualTrigger scheduleTrigger cron webhook errorTrigger "
        "executeWorkflowTrigger formTrigger start".split()
    ),
    "control_flow": set(
        "if switch merge splitInBatches wait executeWorkflow "
        "stopAndError noOp filter limit".split()
    ),
    "transformation": set(
        "set splitOut aggregate sort removeDuplicates itemLists dateTime crypto "
        "html htmlExtract markdown xml compression renameKeys compareDatasets "
        "summarize executionData".split()
    ),
    "code": {"code", "function", "functionItem", "executeCommand"},
    "http": {"httpRequest", "httpRequestTool", "respondToWebhook"},
    "files": set(
        "readWriteFile readBinaryFile readBinaryFiles writeBinaryFile moveBinaryData "
        "convertToFile extractFromFile spreadsheetFile localFileTrigger ftp ssh".split()
    ),
    "database": {"postgres", "mySql", "microsoftSql", "mongoDb", "redis", "sqlite"},
    "communication": set(
        "gmail gmailTrigger slack slackTrigger telegram telegramTrigger discord "
        "emailSend emailReadImap microsoftOutlook whatsApp twilio".split()
    ),
}
_OP_SELECTORS: dict[str, tuple[str, ...]] = {
    "httpRequest": ("method",), "httpRequestTool": ("method",),
    "webhook": ("httpMethod", "responseMode"), "code": ("language", "mode"),
    "set": ("mode",), "switch": ("mode",), "merge": ("mode", "combineBy"),
    "executeWorkflow": ("source", "mode"), "wait": ("resume",),
    "respondToWebhook": ("respondWith",), "agent": ("agent",),
}
_FIXED_OPS: dict[str, str] = {
    "manualTrigger": "manual_trigger", "scheduleTrigger": "schedule_trigger",
    "cron": "schedule_trigger", "if": "condition_routing",
    "splitInBatches": "loop_over_items", "splitOut": "split_items",
    "function": "javascript_all_items", "functionItem": "javascript_each_item",
    "filter": "filter_items", "aggregate": "aggregate_items",
    "noOp": "pass_through", "executeCommand": "shell_command",
}


def node_category(node_type: str) -> str:
    """Map an n8n node type to its functional role category."""
    short = node_type.rsplit(".", 1)[-1]
    if short in CORE_GROUPS["trigger"] or short.lower().endswith("trigger"):
        return "trigger"
    if node_type.startswith("@n8n/n8n-nodes-langchain."):
        return "ai"
    if not node_type.startswith("n8n-nodes-base."):
        return "community_or_unclassified"
    for group, names in CORE_GROUPS.items():
        if short in names:
            return group
    return "integration_other"


def node_operation(node: dict[str, Any]) -> str:
    """Extract explicit node-specific operation label without guessing defaults."""
    kind, params = node["type"], node.get("parameters", {})
    short = (
        kind.rsplit(".", 1)[-1]
        if kind.startswith(("n8n-nodes-base.", "@n8n/n8n-nodes-langchain."))
        else "<custom>"
    )

    def fmt(key: str) -> str:
        if key not in params:
            return f"{key}=<unrecorded>"
        val = params[key]
        if isinstance(val, str) and ("{{" in val or val.startswith("=")):
            val = "<dynamic>"
        elif not isinstance(val, (str, bool, int, float)):
            val = "<nonliteral>"
        elif not re.fullmatch(r"[A-Za-z0-9_.:/ -]{1,80}", str(val)):
            val = "<nonstandard>"
        return f"{key}={val}"

    if short in _OP_SELECTORS:
        label = ", ".join(fmt(k) for k in _OP_SELECTORS[short])
    elif "operation" in params or "resource" in params:
        label = ", ".join(fmt(k) for k in ("resource", "operation"))
    else:
        label = _FIXED_OPS.get(short, "<unresolved>")
    return f"{kind} | {label}"


def _dag_depth(nodes: set[str], adjacency: dict[str, set[str]]) -> int:
    """Compute longest path length (edges) over the SCC condensation DAG."""
    if not nodes:
        return 0
    idx_gen = sccs = 0
    indices: dict[str, int] = {}
    lowlink: dict[str, int] = {}
    scc_id: dict[str, int] = {}
    stack, on_stack = [], set()

    def strongconnect(v: str) -> None:
        nonlocal idx_gen, sccs
        indices[v] = lowlink[v] = idx_gen
        idx_gen += 1
        stack.append(v)
        on_stack.add(v)
        for w in adjacency[v]:
            if w not in indices:
                strongconnect(w)
                lowlink[v] = min(lowlink[v], lowlink[w])
            elif w in on_stack:
                lowlink[v] = min(lowlink[v], indices[w])
        if lowlink[v] == indices[v]:
            while True:
                w = stack.pop()
                on_stack.remove(w)
                scc_id[w] = sccs
                if w == v:
                    break
            sccs += 1

    for v in nodes:
        if v not in indices:
            strongconnect(v)
    dag_adj: dict[int, set[int]] = {i: set() for i in range(sccs)}
    indeg = [0] * sccs
    for u in nodes:
        for w in adjacency[u]:
            su, sw = scc_id[u], scc_id[w]
            if su != sw and sw not in dag_adj[su]:
                dag_adj[su].add(sw)
                indeg[sw] += 1
    dist = [0] * sccs
    queue = deque(i for i in range(sccs) if indeg[i] == 0)
    while queue:
        u = queue.popleft()
        for w in dag_adj[u]:
            dist[w] = max(dist[w], dist[u] + 1)
            indeg[w] -= 1
            if indeg[w] == 0:
                queue.append(w)
    return max(dist, default=0)


def graph_metrics(workflow: dict[str, Any]) -> dict[str, Any]:
    """Compute structural graph complexity metrics for a cleaned workflow."""
    nodes = {n["name"]: n for n in workflow["nodes"]}
    adj: dict[str, set[str]] = {n: set() for n in nodes}
    undir: dict[str, set[str]] = {n: set() for n in nodes}
    incoming: Counter[str] = Counter()
    all_edges = extract_edges(workflow)
    main_edges = 0

    for src, s_port, _, dst, _, _ in all_edges:
        if src in nodes and dst in nodes:
            undir[src].add(dst)
            undir[dst].add(src)
            if s_port == "main":
                main_edges += 1
                if dst not in adj[src]:
                    adj[src].add(dst)
                    incoming[dst] += 1

    deg, visited = incoming.copy(), 0
    queue = deque(n for n in nodes if not deg[n])
    while queue:
        u = queue.popleft()
        visited += 1
        for v in adj[u]:
            deg[v] -= 1
            if deg[v] == 0:
                queue.append(v)

    remaining, components = set(nodes), 0
    while remaining:
        components += 1
        stk = [remaining.pop()]
        while stk:
            for nb in undir[stk.pop()] & remaining:
                remaining.remove(nb)
                stk.append(nb)

    active_slots: Counter[str] = Counter()
    fanout = False
    for src, ports in workflow.get("connections", {}).items():
        if src in nodes:
            for bucket in ports.get("main", []):
                if bucket:
                    active_slots[src] += 1
                    fanout |= len(bucket) > 1

    branch_nodes = {n for n, nbs in adj.items() if len(nbs) > 1} | {
        n for n, cnt in active_slots.items() if cnt > 1
    }
    loop_nodes = sum(n["type"] == LOOP_TYPE for n in nodes.values())
    enabled_loops = sum(
        n["type"] == LOOP_TYPE and n.get("disabled") is not True for n in nodes.values()
    )
    n_nodes, has_cycle = len(nodes), visited < len(nodes)
    level = (
        "complex"
        if (n_nodes > 20 or has_cycle or loop_nodes > 0 or len(branch_nodes) >= 3)
        else "simple"
        if (n_nodes <= 5 and not branch_nodes and components == 1)
        else "intermediate"
    )
    return {
        "nodes": n_nodes, "edges": len(all_edges), "main_edges": main_edges,
        "depth": _dag_depth(set(nodes), adj), "cycle": has_cycle,
        "branching": bool(branch_nodes), "branch_nodes": len(branch_nodes),
        "fanout": fanout, "multi_output": any(v > 1 for v in active_slots.values()),
        "merging": any(v > 1 for v in incoming.values()),
        "loop_nodes": loop_nodes, "enabled_loop_nodes": enabled_loops,
        "components": components,
        "disabled": sum(n.get("disabled") is True for n in nodes.values()),
        "complexity": level,
    }


def _percentiles(values: list[int]) -> dict[str, float | int]:
    if not values:
        return {}
    s, n = sorted(values), len(values)
    pct = lambda p: s[min(n - 1, int(round(p * (n - 1))))]  # noqa: E731
    return {
        "min": s[0], "p25": pct(0.25), "median": pct(0.50), "p75": pct(0.75),
        "p90": pct(0.90), "p95": pct(0.95), "p99": pct(0.99), "max": s[-1],
        "mean": round(sum(s) / n, 2),
    }


def _top_n(counter: Counter[str], limit: int = 25) -> list[dict[str, Any]]:
    return [
        {"name": k, "count": v}
        for k, v in sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]
    ]


def analyze_dataset(phase1_dir: Path, catalog_path: Path) -> dict[str, Any]:
    """Profile clean_workflows.jsonl & dropped.csv into summary.json + report.md."""
    catalog = {
        n["type"]: set(n.get("available_type_versions", []))
        for n in json.loads(catalog_path.read_text(encoding="utf-8")).get("nodes", [])
    }
    jsonl_path = phase1_dir / "clean_workflows.jsonl"
    with jsonl_path.open("r", encoding="utf-8", newline="\n") as f:
        records = [json.loads(line) for line in f if line.strip()]

    drop_reasons: Counter[str] = Counter()
    with (phase1_dir / "dropped.csv").open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            drop_reasons[row["reason"]] += 1
    dropped_total = sum(drop_reasons.values())

    (
        node_occ, node_wf, op_occ, op_wf, categories, cat_complex,
        complexity_counts, patterns, length_bins, overview_sources,
        ver_mismatches, struct_hashes, cluster_sizes,
    ) = (Counter() for _ in range(13))
    node_counts, edge_counts, depths = [], [], []

    for rec in records:
        wf = rec["workflow"]
        st = graph_metrics(wf)
        node_counts.append(st["nodes"])
        edge_counts.append(st["edges"])
        depths.append(st["depth"])
        struct_hashes[rec.get("structure_hash", "")] += 1
        cluster_sizes[rec.get("cluster_id", "")] += 1
        overview_sources[rec.get("overview", {}).get("source_type", "none")] += 1

        n = st["nodes"]
        length_bins[
            "1-5" if n <= 5 else "6-10" if n <= 10 else "11-20" if n <= 20
            else "21-50" if n <= 50 else "51+"
        ] += 1
        complexity_counts[st["complexity"]] += 1
        for flag in ("cycle", "branching", "merging", "fanout", "multi_output"):
            if st[flag]:
                patterns[flag] += 1
        for label, cond in (
            ("disconnected", st["components"] > 1),
            ("loop_node", st["loop_nodes"] > 0),
            ("enabled_loop_node", st["enabled_loop_nodes"] > 0),
            ("disabled_nodes", st["disabled"] > 0),
        ):
            if cond:
                patterns[label] += 1

        kinds, ops = set(), set()
        for node in wf["nodes"]:
            kind, op = node["type"], node_operation(node)
            node_occ[kind] += 1
            op_occ[op] += 1
            kinds.add(kind)
            ops.add(op)
            if kind in catalog and node.get("typeVersion") not in catalog[kind]:
                ver_mismatches[f"{kind}@{node.get('typeVersion')}"] += 1
        node_wf.update(kinds)
        op_wf.update(ops)
        groups = {node_category(k) for k in kinds}
        categories.update(groups)
        cat_complex.update(f"{g} | {st['complexity']}" for g in groups)

    total_nodes = sum(node_occ.values())
    top10_occ = sum(v for _, v in node_occ.most_common(10))
    multi_clusters = [c for c in cluster_sizes.values() if c > 1]
    struct_groups = [c for c in struct_hashes.values() if c > 1]

    summary: dict[str, Any] = {
        "accounting": {
            "total_raw_files": len(records) + dropped_total,
            "kept_workflows": len(records),
            "dropped_files": dropped_total,
            "drop_reasons_top20": _top_n(drop_reasons, 20),
            "exact_duplicates_dropped": drop_reasons.get("exact_duplicate", 0),
            "companion_metadata_dropped": drop_reasons.get("companion_metadata", 0),
        },
        "overview_sources": dict(sorted(overview_sources.items())),
        "dedup_and_clusters": {
            "unique_structure_hashes": len(struct_hashes),
            "shared_structure_hash_groups": len(struct_groups),
            "workflows_in_shared_structure_groups": sum(struct_groups),
            "total_clusters": len(cluster_sizes),
            "singleton_clusters": sum(v == 1 for v in cluster_sizes.values()),
            "multi_workflow_clusters": len(multi_clusters),
            "workflows_in_multi_clusters": sum(multi_clusters),
            "largest_clusters_top10": [
                {"cluster_id": cid, "size": sz}
                for cid, sz in cluster_sizes.most_common(10) if sz > 1
            ],
        },
        "node_and_operation_bias": {
            "total_functional_nodes": total_nodes,
            "distinct_node_types": len(node_occ),
            "top10_node_share_pct": round(100.0 * top10_occ / max(total_nodes, 1), 2),
            "rare_node_types_lt5_wf": sum(v < 5 for v in node_wf.values()),
            "distinct_operations": len(op_occ),
            "rare_operations_lt5_wf": sum(v < 5 for v in op_wf.values()),
            "unresolved_operation_wf_incidences": sum(
                v for k, v in op_wf.items()
                if "<unresolved>" in k or "<unrecorded>" in k
            ),
            "top25_node_types_by_occurrences": _top_n(node_occ, 25),
            "top25_node_types_by_workflows": _top_n(node_wf, 25),
            "top25_operations_by_workflows": _top_n(op_wf, 25),
            "categories_by_workflows": dict(sorted(categories.items())),
            "category_complexity": dict(sorted(cat_complex.items())),
            "catalog_coverage": {
                "catalog_types": len(catalog),
                "observed_in_catalog": sum(k in catalog for k in node_occ),
                "observed_outside_catalog": sum(k not in catalog for k in node_occ),
                "version_mismatches_top10": _top_n(ver_mismatches, 10),
            },
        },
        "graph_complexity": {
            "node_count": _percentiles(node_counts),
            "edge_count": _percentiles(edge_counts),
            "dag_depth": _percentiles(depths),
            "length_bins": {
                k: length_bins.get(k, 0)
                for k in ("1-5", "6-10", "11-20", "21-50", "51+")
            },
            "complexity_tiers": dict(sorted(complexity_counts.items())),
            "patterns": dict(sorted(patterns.items())),
        },
    }
    (phase1_dir / "summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    (phase1_dir / "report.md").write_text(
        render_report(summary), encoding="utf-8", newline="\n"
    )
    return summary


def render_report(summary: dict[str, Any]) -> str:
    """Render concise Phase 1 Markdown report from summary aggregates."""
    acc, dc = summary["accounting"], summary["dedup_and_clusters"]
    bias, gc = summary["node_and_operation_bias"], summary["graph_complexity"]
    cat_cov, p = bias["catalog_coverage"], gc["patterns"]

    lines = [
        "# LexaFlow Builder — Phase 1 Dataset Report", "",
        "## 1. Accounting & Drop Reasons", "",
        f"- **Total raw JSON files:** {acc['total_raw_files']:,}",
        f"- **Kept cleaned workflows:** {acc['kept_workflows']:,}",
        f"- **Dropped files:** {acc['dropped_files']:,}",
        f"- **Overview sources:** {summary['overview_sources']}", "",
        "| Drop Reason (Top 15) | Files |", "| --- | ---: |",
        *[
            f"| `{x['name']}` | {x['count']:,} |"
            for x in acc["drop_reasons_top20"][:15]
        ],
        "", "## 2. Deduplication & Similarity Clustering", "",
        f"- **Exact duplicates dropped:** {acc['exact_duplicates_dropped']:,}",
        f"- **Unique `structure_hash` values:** {dc['unique_structure_hashes']:,} "
        f"({dc['shared_structure_hash_groups']:,} shared structural groups covering "
        f"{dc['workflows_in_shared_structure_groups']:,} workflows)",
        f"- **Total near-duplicate clusters (`cluster_id`):** {dc['total_clusters']:,} "
        f"({dc['multi_workflow_clusters']:,} multi-workflow clusters covering "
        f"{dc['workflows_in_multi_clusters']:,} workflows; "
        f"{dc['singleton_clusters']:,} singletons)",
        "", "## 3. Node & Operation Bias Analysis", "",
        f"- **Functional nodes:** {bias['total_functional_nodes']:,} across "
        f"**{bias['distinct_node_types']:,}** distinct types",
        f"- **Top-10 node type concentration:** {bias['top10_node_share_pct']}% "
        "of all node occurrences",
        f"- **Rare types (<5 workflows):** {bias['rare_node_types_lt5_wf']:,} | "
        f"**Rare operations (<5 workflows):** {bias['rare_operations_lt5_wf']:,}",
        f"- **Catalog coverage (`configs/n8n-node-catalog.json`):** "
        f"{cat_cov['observed_in_catalog']}/{cat_cov['catalog_types']} catalog types "
        f"observed ({cat_cov['observed_outside_catalog']:,} outside catalog)", "",
        "| Top 10 Node Types | Occurrences |", "| --- | ---: |",
        *[
            f"| `{x['name']}` | {x['count']:,} |"
            for x in bias["top25_node_types_by_occurrences"][:10]
        ],
        "", "| Functional Category | Workflows | Simple | Intermediate | Complex |",
        "| --- | ---: | ---: | ---: | ---: |",
        *[
            f"| {g} | {c:,} | {bias['category_complexity'].get(f'{g} | simple', 0):,} "
            f"| {bias['category_complexity'].get(f'{g} | intermediate', 0):,} "
            f"| {bias['category_complexity'].get(f'{g} | complex', 0):,} |"
            for g, c in bias["categories_by_workflows"].items()
        ],
        "", "## 4. Graph Complexity", "",
        f"- **Complexity tiers:** {gc['complexity_tiers']}",
        f"- **Length bins (nodes):** {gc['length_bins']}",
        f"- **Node count:** {gc['node_count']}",
        f"- **Edge count:** {gc['edge_count']}",
        f"- **DAG depth:** {gc['dag_depth']}",
        f"- **Graph patterns:** branching={p.get('branching', 0):,}, "
        f"merging={p.get('merging', 0):,}, cycles={p.get('cycle', 0):,}, "
        f"loop_nodes={p.get('loop_node', 0):,} "
        f"(enabled={p.get('enabled_loop_node', 0):,}), "
        f"disconnected={p.get('disconnected', 0):,}, "
        f"disabled_nodes={p.get('disabled_nodes', 0):,}", "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Analyze cleaned Phase 1 workflows.")
    parser.add_argument("--dir", type=Path, default=Path("data/processed/phase1"))
    parser.add_argument(
        "--catalog", type=Path, default=Path("configs/n8n-node-catalog.json")
    )
    args = parser.parse_args(argv)
    summary = analyze_dataset(args.dir, args.catalog)
    print(json.dumps(summary["accounting"], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
