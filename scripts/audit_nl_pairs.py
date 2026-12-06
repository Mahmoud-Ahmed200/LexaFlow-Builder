"""Standalone read-only audit & cluster-aware 150-pair sampler for NL pairs."""

from __future__ import annotations

import argparse
import csv
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

# Allow running directly as `python scripts/audit_nl_pairs.py` without PYTHONPATH.
_REPO_ROOT = Path(__file__).resolve().parent.parent
_SRC_DIR = _REPO_ROOT / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from builder.analyze import graph_metrics  # noqa: E402
from builder.nl_pairs import (  # noqa: E402
    AI_GATEWAY_DISPLAY,
    MCP_TRIGGER,
    PROTECTED_V1_DIR,
    REDACTED_MARKER,
    _analyze_graph,
    _clean_node_type,
    _extract_model_name,
    _word_count,
    assign_opener_family,
    build_workflow_digest,
    classify_actual_opener_family,
    classify_primary_trigger,
    extract_workflow_schedules,
    extract_workflow_timezone,
    is_valid_coverage,
    load_clean_workflows,
)

REGRESSION_IDS: tuple[str, ...] = (
    "wf-05948",
    "wf-00881",
    "wf-08060",
    "wf-01964",
    "wf-09236",
    "wf-04960",
    "wf-00001",
    "wf-06321",
)

REPRESENTATIVE_QUOTAS: dict[str, int] = {
    "simple": 20,
    "intermediate": 40,
    "complex": 40,
}

TARGETED_QUOTAS: tuple[tuple[str, int], ...] = (
    ("regression_pinned", 8),
    ("multi_schedule", 6),
    ("loops", 6),
    ("branches", 6),
    ("error_handling", 6),
    ("large_40plus", 6),
    ("mcp_trigger", 6),
    ("low_coverage", 6),
)

# ---------------------------------------------------------------------------
# Hard-Leak & Manual-Review Risk-Flag Patterns
# ---------------------------------------------------------------------------

_HARD_LEAK_PATTERNS: dict[str, re.Pattern[str]] = {
    "internal_or_plural_node_phrase": re.compile(
        r"\b(?:set|code|if|switch|merge|noop|no-op|trigger|tool|"
        r"configuration|settings|response|http\s*request)\s+nodes?\b",
        re.I,
    ),
    "disconnected_or_disabled_mention": re.compile(
        r"\b(?:disconnected|disabled)\s+"
        r"(?:nodes?|branches?|steps?|triggers?|components?)\b|"
        r"\b(?:include|includes|including|contains)\s+disconnected\b",
        re.I,
    ),
    "ui_button_click": re.compile(
        r"\b(?:click|clicking)\s+['\"\u2018\u2019]?"
        r"(?:test|execute)\s+workflow['\"\u2018\u2019]?",
        re.I,
    ),
    "digest_meta_term": re.compile(
        r"\b(?:graph\s+digest|logical\s+blocks|terminal\s+outputs|"
        r"topology\s+highlights|ai\s+attachments)\b",
        re.I,
    ),
    "markdown_formatting": re.compile(r"```|\*\*|(?:^|\s)#{2,6}\s"),
    "documentation_voice": re.compile(
        r"^\s*(?:this|the)\s+workflow\b|"
        r"\bthis\s+workflow\s+(?:is\s+(?:designed|intended|built|structured|"
        r"triggered|logically)|automates|enables|provides|allows|handles|"
        r"uses|ensures|should\s+streamline|streamlines)\b|"
        r"\bthe\s+workflow\s+(?:is\s+(?:designed|intended|built|structured|"
        r"logically\s+divided)|automates|enables|provides|allows)\b",
        re.I,
    ),
    "assistant_chatter": re.compile(
        r"\bhere(?:\s+is|'s)\b|(?:^|\b)(?:sure|certainly|of course),",
        re.I,
    ),
    "redaction_marker": re.compile(re.escape(REDACTED_MARKER)),
    "n8n_internal_type_or_prefix": re.compile(
        r"n8n-nodes-|@n8n/|\btypeVersion\b|\bchainLlm\b|\blmChat[A-Za-z0-9_]*\b|"
        r"\bnoOp\b|\bsplitInBatches\b|\b(?:httpRequest|respondToWebhook|"
        r"outputParserStructured|memoryBufferWindow|scheduleTrigger|"
        r"manualTrigger|errorTrigger|googleSheetsTrigger|gmailTrigger|"
        r"formTrigger|chatTrigger|mcpTrigger|executeWorkflowTrigger)\b"
    ),
}

_INVENTED_LOG_OR_ERROR_RE = re.compile(
    r"\b(?:optionally\s+log(?:s|ging)?|log\s+the\s+event|"
    r"handle\s+(?:the\s+|any\s+)?errors?|error\s+handling|"
    r"handle\s+it\s+gracefully)\b",
    re.I,
)
_SEQUENTIAL_ONLY_RE = re.compile(
    r"\b(?:in\s+sequence|sequentially|one\s+after\s+another)\b",
    re.I,
)
_PARALLEL_CUE_RE = re.compile(
    r"\b(?:parallel|simultaneous(?:ly)?|concurrent(?:ly)?|independently|"
    r"at\s+the\s+same\s+time)\b",
    re.I,
)
_RESPONSE_CUE_RE = re.compile(
    r"\b(?:respond|responds|responding|response|return|returns|returning|"
    r"reply|replies|replying|send\s+back|webhook\s+response)\b",
    re.I,
)
_TZ_ABBREV_RE = re.compile(
    r"\b(?:utc|gmt|cet|cest|est|edt|cst|cdt|mst|mdt|pst|pdt|ist|jst|aest|bst|"
    r"eet|eest|wib|sgt|hkt|kst|brt|art|timezone|time\s+zone)\b",
    re.I,
)

_MODEL_FAMILY_TOKENS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("deepseek", ("deepseek", "deep seek")),
    ("gemini", ("gemini",)),
    ("gemma", ("gemma",)),
    ("llama", ("llama",)),
    ("mistral", ("mistral", "mixtral")),
    ("claude", ("claude", "sonnet", "haiku", "opus")),
    ("gpt", ("gpt", "chatgpt", "o1", "o3", "o4")),
    ("grok", ("grok",)),
    ("qwen", ("qwen",)),
)

_WEEKDAY_WORDS: dict[int, tuple[str, ...]] = {
    0: ("sun", "sunday"),
    1: ("mon", "monday"),
    2: ("tue", "tues", "tuesday"),
    3: ("wed", "wednesday"),
    4: ("thu", "thur", "thurs", "thursday"),
    5: ("fri", "friday"),
    6: ("sat", "saturday"),
}


# ---------------------------------------------------------------------------
# Safety Guard & Data Loading
# ---------------------------------------------------------------------------


def assert_safe_export_path(
    export_path: Path,
    *,
    protected_inputs: tuple[Path | None, ...],
) -> None:
    """Refuse to overwrite input files or anything inside `data/pairs/`."""
    resolved = export_path.resolve()
    v1_dir = PROTECTED_V1_DIR.resolve()
    if resolved == v1_dir or resolved.is_relative_to(v1_dir):
        raise ValueError(
            f"Refusing to write inside protected v1 directory '{PROTECTED_V1_DIR}': "
            f"{export_path}"
        )
    parts_lower = [p.lower() for p in export_path.parts]
    for i in range(len(parts_lower) - 1):
        if parts_lower[i] == "data" and parts_lower[i + 1] == "pairs":
            raise ValueError(
                f"Refusing to write inside protected v1 directory 'data/pairs': "
                f"{export_path}"
            )
    for inp in protected_inputs:
        if inp is not None and resolved == inp.resolve():
            raise ValueError(
                f"Refusing to overwrite input file '{inp}' with export path "
                f"'{export_path}'"
            )


def load_pairs_jsonl(path: Path) -> tuple[list[dict[str, Any]], int]:
    """Load generated NL pairs JSONL, counting any malformed JSON lines."""
    rows: list[dict[str, Any]] = []
    malformed = 0
    with path.open("r", encoding="utf-8") as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                malformed += 1
                continue
            if isinstance(obj, dict):
                rows.append(obj)
            else:
                malformed += 1
    return rows, malformed


def load_failed_csv(path: Path | None) -> list[dict[str, str]]:
    """Load optional failed CSV rows."""
    if path is None or not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


# ---------------------------------------------------------------------------
# Risk-Flag Triage Evaluation (Manual-Review Heuristics)
# ---------------------------------------------------------------------------


def _time_mentioned(text_lower: str, hh_mm: str) -> bool:
    hour_s, min_s = hh_mm.split(":", 1)
    hour = int(hour_s)
    minute = int(min_s)
    # Match 24-hour format (14:10, 09:00, 9:00) or 12-hour format (2:10 pm, 1 pm).
    h12 = hour % 12 or 12
    candidates = [f"{hour:02d}:{minute:02d}", f"{hour}:{minute:02d}"]
    if minute == 0:
        candidates.extend(
            [
                f"{h12} {'am' if hour < 12 else 'pm'}",
                f"{h12}:00 {'am' if hour < 12 else 'pm'}",
                f"{h12}{'am' if hour < 12 else 'pm'}",
                f"{hour:02d}:00",
                f"{hour}:00",
            ]
        )
    else:
        candidates.extend(
            [
                f"{h12}:{minute:02d} {'am' if hour < 12 else 'pm'}",
                f"{h12}:{minute:02d}{'am' if hour < 12 else 'pm'}",
            ]
        )
    return any(c in text_lower for c in candidates)


def evaluate_risk_flags(
    pair: dict[str, Any],
    source_record: dict[str, Any],
) -> list[str]:
    """Compute manual-review triage risk flags for one pair against its source JSON."""
    flags: list[str] = []
    wf = source_record["workflow"]
    concise = str(pair.get("concise_request") or "")
    detailed = str(pair.get("detailed_request") or "")
    detailed_low = detailed.lower()
    both_low = f"{concise}\n{detailed}".lower()

    g = _analyze_graph(wf)

    # 1. Omitted / mismatched timezone.
    tz = extract_workflow_timezone(wf)
    if tz:
        city = tz.split("/")[-1].replace("_", " ").lower()
        if (
            tz.lower() not in detailed_low
            and city not in detailed_low
            and not _TZ_ABBREV_RE.search(detailed)
        ):
            flags.append(f"timezone_omitted_or_mismatched({tz})")

    # 2. Incomplete multi-interval / multi-weekday / cron schedules.
    schedules = extract_workflow_schedules(wf)
    for sched in schedules:
        times = sched.get("times") or []
        weekdays = sched.get("weekdays") or ()
        crons = sched.get("cron_expressions") or []

        if len(times) >= 2:
            # Consecutive hourly range (e.g., 13:00-23:00): allow start & end mention.
            parsed_t = [(int(t[:2]), int(t[3:5])) for t in times]
            is_hourly_run = (
                len(parsed_t) >= 4
                and all(m == 0 for _, m in parsed_t)
                and all(
                    parsed_t[i][0] == parsed_t[i - 1][0] + 1
                    for i in range(1, len(parsed_t))
                )
            )
            if is_hourly_run:
                has_bounds = _time_mentioned(
                    detailed_low, times[0]
                ) and _time_mentioned(detailed_low, times[-1])
                has_hourly_word = any(
                    w in detailed_low
                    for w in ("hourly", "every hour", "each hour", "through", "to ")
                )
                if not (has_bounds and has_hourly_word):
                    flags.append(
                        f"incomplete_schedule(hourly {times[0]}-{times[-1]})"
                    )
            else:
                missing_t = [
                    t for t in times if not _time_mentioned(detailed_low, t)
                ]
                if missing_t:
                    flags.append(
                        f"incomplete_schedule(missing times: {','.join(missing_t[:4])})"
                    )

        if len(weekdays) >= 3:
            is_mon_fri = set(weekdays) == {1, 2, 3, 4, 5}
            has_weekday_shortcut = is_mon_fri and bool(
                re.search(
                    r"\b(?:weekdays?|monday\s+(?:through|to|-|–)\s+friday|"
                    r"mon\s*(?:-|–|to)\s*fri)\b",
                    detailed_low,
                )
            )
            if not has_weekday_shortcut:
                missing_days = [
                    d
                    for d in weekdays
                    if not any(
                        re.search(rf"\b{w}\b", detailed_low)
                        for w in _WEEKDAY_WORDS[d]
                    )
                ]
                if missing_days:
                    flags.append(
                        f"incomplete_schedule(missing {len(missing_days)} weekdays)"
                    )

        for expr in crons:
            if expr.lower() not in detailed_low and "cron" not in detailed_low:
                flags.append(f"incomplete_schedule(cron '{expr}')")

    # 3. Missing explicit AI gateway (OpenRouter/Ollama/Groq) or model family.
    missing_ai: list[str] = []
    seen_gateways: set[str] = set()
    seen_models: set[str] = set()
    for name in g.topo_order:
        node = g.nodes_by_name[name]
        short = _clean_node_type(node["type"])
        if short in {"lmChatOpenRouter", "lmChatOllama", "lmOllama", "lmChatGroq"}:
            gw = AI_GATEWAY_DISPLAY[short]
            if gw not in seen_gateways:
                seen_gateways.add(gw)
                if gw.lower() not in detailed_low:
                    missing_ai.append(gw)
        model = _extract_model_name(node.get("parameters") or {})
        if model:
            mlow = model.lower()
            for fam, tokens in _MODEL_FAMILY_TOKENS:
                if fam in mlow and fam not in seen_models:
                    seen_models.add(fam)
                    if not any(
                        re.search(rf"\b{re.escape(tok)}", detailed_low)
                        for tok in tokens
                    ):
                        missing_ai.append(fam)
    if missing_ai:
        flags.append(f"missing_provider_or_model({','.join(missing_ai[:4])})")

    # 4. MCP trigger misdescribed as generic webhook (when no real webhook exists).
    active_shorts = {_clean_node_type(g.nodes_by_name[n]["type"]) for n in g.topo_order}
    if MCP_TRIGGER in active_shorts and "webhook" not in active_shorts:
        if re.search(r"\bwebhooks?\b", both_low):
            flags.append("mcp_called_webhook")

    # 5. Potential invented logging/error-handling (especially on noOp workflows).
    has_functional_error = bool(g.error_triggers) or bool(g.error_out)
    if (g.had_pruned_noop or g.had_pruned_dead_error) and not has_functional_error:
        if _INVENTED_LOG_OR_ERROR_RE.search(both_low):
            flags.append("potential_invented_side_effect(noOp/dead-error)")

    # 6. Parallel fan-out + merge described sequentially.
    has_parallel = any(
        len(tgts) >= 2
        for n in g.exec_nodes
        for _, tgts in g.main_out.get(n, [])
    )
    if has_parallel and g.merge_nodes:
        if _SEQUENTIAL_ONLY_RE.search(detailed) and not _PARALLEL_CUE_RE.search(
            detailed
        ):
            flags.append("parallel_vs_sequential_risk")

    # 7. Missing response behavior for active respondToWebhook workflows.
    if "respondToWebhook" in active_shorts:
        if not _RESPONSE_CUE_RE.search(detailed):
            flags.append("missing_response_behavior")

    return flags


# ---------------------------------------------------------------------------
# Audit Computation
# ---------------------------------------------------------------------------


def _float_percentiles(values: list[float]) -> dict[str, float]:
    if not values:
        return {}
    s = sorted(values)
    n = len(s)

    def _pct(p: float) -> float:
        return round(s[min(n - 1, int(round(p * (n - 1))))], 3)

    return {
        "min": round(s[0], 3),
        "p25": _pct(0.25),
        "median": _pct(0.50),
        "p75": _pct(0.75),
        "p90": _pct(0.90),
        "p95": _pct(0.95),
        "max": round(s[-1], 3),
        "mean": round(sum(s) / n, 3),
    }


def run_audit(
    clean_records: list[dict[str, Any]],
    pair_rows: list[dict[str, Any]],
    failed_rows: list[dict[str, str]],
) -> dict[str, Any]:
    """Compute source-to-output integrity, leaks, openers, and triage risk flags."""
    source_by_id = {r["id"]: r for r in clean_records}
    source_ids = set(source_by_id.keys())

    pair_id_counts = Counter(str(r.get("id") or "") for r in pair_rows)
    duplicate_pair_ids = sorted(k for k, v in pair_id_counts.items() if k and v > 1)
    pairs_by_id: dict[str, dict[str, Any]] = {}
    for row in pair_rows:
        rid = str(row.get("id") or "")
        if rid and rid not in pairs_by_id:
            pairs_by_id[rid] = row

    failed_ids = {str(r.get("id") or "").strip() for r in failed_rows if r.get("id")}
    pair_ids = set(pairs_by_id.keys())

    missing_from_pairs = sorted(source_ids - pair_ids)
    unaccounted_missing = sorted(source_ids - pair_ids - failed_ids)
    unknown_pair_ids = sorted(pair_ids - source_ids)
    unknown_failed_ids = sorted(failed_ids - source_ids)
    overlap_ids = sorted(pair_ids & failed_ids)

    empty_concise = 0
    empty_detailed = 0
    invalid_cov_ids: list[str] = []

    expected_openers: Counter[str] = Counter()
    actual_openers: Counter[str] = Counter()
    concise_words: list[float] = []
    detailed_words: list[float] = []
    char_ratios: list[float] = []
    coverages: list[float] = []
    cov_zero = cov_lt_half = cov_one = 0

    hard_leak_counts: Counter[str] = Counter()
    hard_leak_samples: dict[str, list[str]] = {k: [] for k in _HARD_LEAK_PATTERNS}
    risk_flag_counts: Counter[str] = Counter()
    risk_flag_samples: dict[str, list[str]] = {}
    flags_by_id: dict[str, list[str]] = {}

    for rec in clean_records:
        fam, _ = assign_opener_family(rec["id"], rec["workflow"])
        expected_openers[fam] += 1

    for rid, pair in pairs_by_id.items():
        concise = str(pair.get("concise_request") or "").strip()
        detailed = str(pair.get("detailed_request") or "").strip()
        if not concise:
            empty_concise += 1
        if not detailed:
            empty_detailed += 1
        cov = pair.get("structural_coverage")
        if not is_valid_coverage(cov):
            invalid_cov_ids.append(rid)
        else:
            cf = float(cov)
            coverages.append(cf)
            if cf == 0.0:
                cov_zero += 1
            if cf < 0.5:
                cov_lt_half += 1
            if cf == 1.0:
                cov_one += 1

        if concise and detailed:
            concise_words.append(float(_word_count(concise)))
            detailed_words.append(float(_word_count(detailed)))
            char_ratios.append(len(detailed) / max(len(concise), 1))
            src_rec = source_by_id.get(rid)
            tkind = (
                classify_primary_trigger(src_rec["workflow"])
                if src_rec is not None
                else None
            )
            actual_openers[
                classify_actual_opener_family(detailed, trigger_kind=tkind)
            ] += 1

        for leak_name, pat in _HARD_LEAK_PATTERNS.items():
            if pat.search(concise) or pat.search(detailed):
                hard_leak_counts[leak_name] += 1
                if len(hard_leak_samples[leak_name]) < 5:
                    hard_leak_samples[leak_name].append(rid)

        src = source_by_id.get(rid)
        if src is not None:
            rflags = evaluate_risk_flags(pair, src)
            flags_by_id[rid] = rflags
            for fl in rflags:
                key = fl.split("(", 1)[0]
                risk_flag_counts[key] += 1
                bucket = risk_flag_samples.setdefault(key, [])
                if len(bucket) < 5:
                    bucket.append(rid)

    def _dist(c: Counter[str], total: int) -> dict[str, dict[str, Any]]:
        denom = max(total, 1)
        return {
            k: {"count": v, "pct": round(100.0 * v / denom, 2)}
            for k, v in sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))
        }

    return {
        "integrity": {
            "source_count": len(clean_records),
            "generated_rows": len(pair_rows),
            "generated_unique_ids": len(pair_ids),
            "failed_rows": len(failed_rows),
            "failed_unique_ids": len(failed_ids),
            "missing_from_pairs_count": len(missing_from_pairs),
            "unaccounted_missing_count": len(unaccounted_missing),
            "unknown_pair_ids_count": len(unknown_pair_ids),
            "unknown_failed_ids_count": len(unknown_failed_ids),
            "duplicate_pair_ids_count": len(duplicate_pair_ids),
            "succeeded_failed_overlap_count": len(overlap_ids),
            "empty_concise_count": empty_concise,
            "empty_detailed_count": empty_detailed,
            "invalid_coverage_count": len(invalid_cov_ids),
            "sample_unaccounted_missing": unaccounted_missing[:10],
            "sample_overlap_ids": overlap_ids[:10],
            "sample_duplicate_ids": duplicate_pair_ids[:10],
        },
        "quality": {
            "expected_opener_distribution": _dist(
                expected_openers, len(clean_records)
            ),
            "actual_opener_distribution": _dist(
                actual_openers, sum(actual_openers.values())
            ),
            "concise_word_count": _float_percentiles(concise_words),
            "detailed_word_count": _float_percentiles(detailed_words),
            "detailed_to_concise_char_ratio": _float_percentiles(char_ratios),
            "structural_coverage": {
                **_float_percentiles(coverages),
                "eq_0_0": cov_zero,
                "lt_0_5": cov_lt_half,
                "eq_1_0": cov_one,
            },
        },
        "hard_leaks": {
            k: {
                "count": hard_leak_counts[k],
                "sample_ids": hard_leak_samples[k],
            }
            for k in _HARD_LEAK_PATTERNS
        },
        "manual_review_triage_flags": {
            "note": (
                "Heuristic triage flags for manual review only, not automated "
                "ground-truth accuracy verdicts."
            ),
            "flags": {
                k: {
                    "count": risk_flag_counts[k],
                    "sample_ids": risk_flag_samples.get(k, []),
                }
                for k in sorted(risk_flag_counts)
            },
        },
        "_flags_by_id": flags_by_id,
    }


# ---------------------------------------------------------------------------
# Cluster-Aware 150-Pair Audit Pack Exporter
# ---------------------------------------------------------------------------


def build_audit_sample(
    clean_records: list[dict[str, Any]],
    pairs_by_id: dict[str, dict[str, Any]],
    *,
    seed: int = 42,
) -> dict[str, Any]:
    """Deterministically build 100 representative + 50 targeted unique audit entries."""
    source_by_id = {r["id"]: r for r in clean_records}
    matched_ids = sorted(rid for rid in source_by_id if rid in pairs_by_id)

    tier_by_id: dict[str, str] = {}
    pop_tier_counts: Counter[str] = Counter()
    for rec in clean_records:
        tier = str(graph_metrics(rec["workflow"])["complexity"])
        tier_by_id[rec["id"]] = tier
        pop_tier_counts[tier] += 1

    rng = random.Random(seed)
    reserved_regression = {rid for rid in REGRESSION_IDS if rid in pairs_by_id}

    # --- Part A: 100 Representative Pairs (20 simple / 40 int / 40 complex) ---
    rep_entries: list[dict[str, Any]] = []
    selected_ids: set[str] = set()
    used_clusters: set[str] = set()
    rep_shortfalls: dict[str, str] = {}

    for tier in ("simple", "intermediate", "complex"):
        quota = REPRESENTATIVE_QUOTAS[tier]
        # Prefer non-regression pool first so regression IDs anchor Part B cleanly.
        tier_pool = [
            rid
            for rid in matched_ids
            if tier_by_id[rid] == tier and rid not in reserved_regression
        ]
        rng.shuffle(tier_pool)
        picked_tier: list[str] = []

        # Pass 1: distinct cluster_ids only.
        for rid in tier_pool:
            if len(picked_tier) >= quota:
                break
            cid = str(source_by_id[rid].get("cluster_id") or "")
            if cid and cid in used_clusters:
                continue
            picked_tier.append(rid)
            selected_ids.add(rid)
            if cid:
                used_clusters.add(cid)

        # Pass 2: allow same-cluster fallback if distinct clusters exhausted.
        if len(picked_tier) < quota:
            for rid in tier_pool:
                if len(picked_tier) >= quota:
                    break
                if rid not in selected_ids:
                    picked_tier.append(rid)
                    selected_ids.add(rid)

        if len(picked_tier) < quota:
            rep_shortfalls[tier] = f"{len(picked_tier)}/{quota}"

        for rid in picked_tier:
            rep_entries.append(
                {"id": rid, "section": "representative", "bucket": f"tier:{tier}"}
            )

    # --- Part B: 50 Targeted Pairs (strictly disjoint from Part A) ---
    def _targeted_tags(rid: str) -> set[str]:
        wf = source_by_id[rid]["workflow"]
        pair = pairs_by_id[rid]
        g = _analyze_graph(wf)
        st = graph_metrics(wf)
        tags: set[str] = set()

        schedules = extract_workflow_schedules(wf)
        if any(
            len(s.get("times") or []) >= 2
            or len(s.get("weekdays") or ()) >= 3
            or bool(s.get("cron_expressions"))
            for s in schedules
        ) or len(schedules) >= 2:
            tags.add("multi_schedule")
        if st["loop_nodes"] > 0 or st["cycle"]:
            tags.add("loops")
        if st["branching"]:
            tags.add("branches")
        if g.error_triggers or g.error_out:
            tags.add("error_handling")
        if len(wf.get("nodes") or []) >= 40:
            tags.add("large_40plus")
        if any(
            _clean_node_type(g.nodes_by_name[n]["type"]) == MCP_TRIGGER
            for n in g.topo_order
        ):
            tags.add("mcp_trigger")
        cov = pair.get("structural_coverage")
        if is_valid_coverage(cov) and float(cov) < 0.75:
            tags.add("low_coverage")
        return tags

    tag_cache = {
        rid: _targeted_tags(rid) for rid in matched_ids if rid not in selected_ids
    }
    targeted_entries: list[dict[str, Any]] = []
    targeted_counts: dict[str, int] = {}
    targeted_shortfalls: dict[str, str] = {}

    for bucket_name, quota in TARGETED_QUOTAS:
        picked: list[str] = []
        if bucket_name == "regression_pinned":
            for rid in REGRESSION_IDS:
                if (
                    rid in pairs_by_id
                    and rid not in selected_ids
                    and len(picked) < quota
                ):
                    picked.append(rid)
                    selected_ids.add(rid)
        else:
            pool = [
                rid
                for rid in matched_ids
                if rid not in selected_ids and bucket_name in tag_cache.get(rid, set())
            ]
            rng.shuffle(pool)
            # Prefer distinct cluster_ids inside targeted buckets too.
            for rid in pool:
                if len(picked) >= quota:
                    break
                cid = str(source_by_id[rid].get("cluster_id") or "")
                if cid and cid in used_clusters:
                    continue
                picked.append(rid)
                selected_ids.add(rid)
                if cid:
                    used_clusters.add(cid)
            if len(picked) < quota:
                for rid in pool:
                    if len(picked) >= quota:
                        break
                    if rid not in selected_ids:
                        picked.append(rid)
                        selected_ids.add(rid)

        targeted_counts[bucket_name] = len(picked)
        if len(picked) < quota:
            targeted_shortfalls[bucket_name] = f"{len(picked)}/{quota}"
        for rid in picked:
            targeted_entries.append(
                {"id": rid, "section": "targeted", "bucket": bucket_name}
            )

    all_entries = rep_entries + targeted_entries
    all_ids = [e["id"] for e in all_entries]
    assert len(all_ids) == len(set(all_ids)), "Duplicate IDs in audit sample"

    pop_total = max(len(clean_records), 1)
    pop_weights = {
        t: round(pop_tier_counts[t] / pop_total, 4)
        for t in ("simple", "intermediate", "complex")
    }
    return {
        "entries": all_entries,
        "representative_count": len(rep_entries),
        "targeted_count": len(targeted_entries),
        "total_count": len(all_entries),
        "unique_cluster_count": len(used_clusters),
        "representative_shortfalls": rep_shortfalls,
        "targeted_counts": targeted_counts,
        "targeted_shortfalls": targeted_shortfalls,
        "population_tier_weights": pop_weights,
        "tier_by_id": tier_by_id,
    }


def render_audit_markdown(
    sample: dict[str, Any],
    clean_records: list[dict[str, Any]],
    pairs_by_id: dict[str, dict[str, Any]],
    flags_by_id: dict[str, list[str]],
    *,
    seed: int = 42,
) -> str:
    """Render the 150-pair side-by-side Markdown audit pack."""
    source_by_id = {r["id"]: r for r in clean_records}
    weights = sample["population_tier_weights"]
    tier_by_id = sample["tier_by_id"]

    lines: list[str] = [
        "# LexaFlow Builder — Manual NL-Pair Audit Pack (150 Pairs)",
        "",
        f"- **Seed:** `{seed}`",
        f"- **Total unique entries:** {sample['total_count']} "
        f"({sample['representative_count']} representative + "
        f"{sample['targeted_count']} targeted)",
        f"- **Distinct `cluster_id`s covered:** {sample['unique_cluster_count']}",
        "",
        "## Grading Summary Sheet (Representative 100)",
        "",
        "| Complexity Tier | Sample Quota | Pop. Weight | "
        "Pass | Minor Issue | Fail | Tier Pass Rate |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        (
            f"| simple | {REPRESENTATIVE_QUOTAS['simple']} | "
            f"{weights['simple']:.4f} | _TBD_ | _TBD_ | _TBD_ | _TBD_ |"
        ),
        (
            f"| intermediate | {REPRESENTATIVE_QUOTAS['intermediate']} | "
            f"{weights['intermediate']:.4f} | _TBD_ | _TBD_ | _TBD_ | _TBD_ |"
        ),
        (
            f"| complex | {REPRESENTATIVE_QUOTAS['complex']} | "
            f"{weights['complex']:.4f} | _TBD_ | _TBD_ | _TBD_ | _TBD_ |"
        ),
        "",
        "- **Unweighted Pass Rate (100 rep):** "
        "`(pass_simple + pass_intermediate + pass_complex) / 100 = _TBD_`",
        f"- **Population-Weighted Pass Rate:** "
        f"`{weights['simple']:.4f} * rate_simple + "
        f"{weights['intermediate']:.4f} * rate_intermediate + "
        f"{weights['complex']:.4f} * rate_complex = _TBD_`",
        "",
        "## Targeted Quota Coverage (50 Targeted)",
        "",
        "| Targeted Bucket | Quota | Selected | Status |",
        "| --- | ---: | ---: | --- |",
    ]
    for bname, quota in TARGETED_QUOTAS:
        cnt = sample["targeted_counts"].get(bname, 0)
        status = "OK" if cnt >= quota else f"SHORTFALL ({cnt}/{quota})"
        lines.append(f"| `{bname}` | {quota} | {cnt} | {status} |")

    if sample["representative_shortfalls"] or sample["targeted_shortfalls"]:
        lines.append("")
        lines.append(
            f"**Quota Shortfalls Reported:** "
            f"rep={sample['representative_shortfalls']}, "
            f"targeted={sample['targeted_shortfalls']}"
        )

    lines.extend(["", "---", ""])

    for idx, entry in enumerate(sample["entries"], start=1):
        rid = entry["id"]
        src = source_by_id[rid]
        pair = pairs_by_id[rid]
        wf = src["workflow"]
        g = _analyze_graph(wf)
        tz = extract_workflow_timezone(wf) or "none"
        scheds = extract_workflow_schedules(wf)
        sched_txt = (
            "; ".join(f"{s['node']}: {s['text']}" for s in scheds if s.get("text"))
            or "none"
        )
        trig_parts = [
            f"{g.display_names.get(n, n)} "
            f"({_clean_node_type(g.nodes_by_name[n]['type'])})"
            for n in (g.primary_triggers + g.error_triggers)
        ]
        trig_txt = ", ".join(trig_parts) or "none (zero-trigger fallback)"
        digest = build_workflow_digest(wf)
        rflags = flags_by_id.get(rid) or evaluate_risk_flags(pair, src)
        flags_txt = ", ".join(f"`{fl}`" for fl in rflags) if rflags else "None"
        raw_node_cnt = len(wf.get("nodes") or [])

        lines.extend(
            [
                f"### #{idx} — `{rid}` "
                f"({entry['section']} / `{entry['bucket']}` | "
                f"tier=`{tier_by_id[rid]}` | cluster=`{src.get('cluster_id', '')}` | "
                f"cov=`{pair.get('structural_coverage')}` | "
                f"retries=`{pair.get('retries')}`)",
                "",
                f"- **Nodes (filtered / raw):** {len(g.topo_order)} / {raw_node_cnt}",
                f"- **Active Triggers:** {trig_txt}",
                f"- **Raw Schedule(s):** {sched_txt}",
                f"- **Timezone:** `{tz}`",
                f"- **Triage Risk Flags:** {flags_txt}",
                "",
                "**Filtered Graph Digest:**",
                "```text",
                digest,
                "```",
                "",
                f"- **concise_request:** {pair.get('concise_request', '')}",
                f"- **detailed_request:** {pair.get('detailed_request', '')}",
                "",
                "- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** ",
                "",
            ]
        )

    return "\n".join(lines)


def format_audit_report(audit: dict[str, Any]) -> str:
    """Format a concise human-readable CLI summary of audit results."""
    integ = audit["integrity"]
    qual = audit["quality"]
    lines = [
        "=== 1. Source-to-Output Integrity ===",
        json.dumps(integ, indent=2),
        "",
        "=== 2. Expected vs. Actual Opener-Family Distribution ===",
        f"{'Opener Family':18s} | {'Expected':>16s} | {'Actual':>16s}",
        "-" * 56,
    ]
    exp_d = qual["expected_opener_distribution"]
    act_d = qual["actual_opener_distribution"]
    all_fams = sorted(
        set(exp_d) | set(act_d),
        key=lambda k: (-(act_d.get(k, {}).get("count", 0)), k),
    )
    for fam in all_fams:
        ec = exp_d.get(fam, {"count": 0, "pct": 0.0})
        ac = act_d.get(fam, {"count": 0, "pct": 0.0})
        lines.append(
            f"{fam:18s} | {ec['count']:5d} ({ec['pct']:6.2f}%) | "
            f"{ac['count']:5d} ({ac['pct']:6.2f}%)"
        )

    lines.extend(
        [
            "",
            "=== 3. Length, Ratio & Structural Coverage Stats ===",
            json.dumps(
                {
                    "concise_word_count": qual["concise_word_count"],
                    "detailed_word_count": qual["detailed_word_count"],
                    "detailed_to_concise_char_ratio": qual[
                        "detailed_to_concise_char_ratio"
                    ],
                    "structural_coverage": qual["structural_coverage"],
                },
                indent=2,
            ),
            "",
            "=== 4. Hard-Leak Counts ===",
            json.dumps(audit["hard_leaks"], indent=2),
            "",
            "=== 5. Manual-Review Triage Risk Flags (NOT Automated Verdicts) ===",
            json.dumps(audit["manual_review_triage_flags"], indent=2),
        ]
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only audit & 150-pair audit pack generator for NL pairs."
    )
    parser.add_argument("--clean", type=Path, required=True)
    parser.add_argument("--pairs", type=Path, required=True)
    parser.add_argument("--failed", type=Path, default=None)
    parser.add_argument("--export-audit-sample", type=Path, default=None)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(argv)

    if args.export_audit_sample is not None:
        assert_safe_export_path(
            args.export_audit_sample,
            protected_inputs=(args.clean, args.pairs, args.failed),
        )

    clean_records, malformed_clean = load_clean_workflows(args.clean)
    pair_rows, malformed_pairs = load_pairs_jsonl(args.pairs)
    failed_rows = load_failed_csv(args.failed)

    audit = run_audit(clean_records, pair_rows, failed_rows)
    audit["integrity"]["malformed_clean_lines"] = malformed_clean
    audit["integrity"]["malformed_pair_lines"] = malformed_pairs
    print(format_audit_report(audit))

    if args.export_audit_sample is not None:
        pairs_by_id = {
            str(r["id"]): r
            for r in pair_rows
            if isinstance(r.get("id"), str) and r["id"]
        }
        sample = build_audit_sample(clean_records, pairs_by_id, seed=args.seed)
        md = render_audit_markdown(
            sample,
            clean_records,
            pairs_by_id,
            audit["_flags_by_id"],
            seed=args.seed,
        )
        args.export_audit_sample.parent.mkdir(parents=True, exist_ok=True)
        args.export_audit_sample.write_text(md, encoding="utf-8", newline="\n")
        print(
            f"\nExported {sample['total_count']}-pair audit pack "
            f"({sample['representative_count']} rep + "
            f"{sample['targeted_count']} targeted, "
            f"{sample['unique_cluster_count']} distinct clusters) to "
            f"{args.export_audit_sample}"
        )
        if sample["representative_shortfalls"] or sample["targeted_shortfalls"]:
            print(
                f"Quota shortfalls: rep={sample['representative_shortfalls']}, "
                f"targeted={sample['targeted_shortfalls']}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
