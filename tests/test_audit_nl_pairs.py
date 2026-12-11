"""Unit tests for scripts/audit_nl_pairs.py (integrity, flags, 150-pair pack)."""

from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path
from typing import Any

import pytest

_SCRIPT_PATH = Path(__file__).resolve().parent.parent / "scripts" / "audit_nl_pairs.py"
_SPEC = importlib.util.spec_from_file_location("audit_nl_pairs", _SCRIPT_PATH)
assert _SPEC and _SPEC.loader
audit_mod = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(audit_mod)


def _node(
    name: str,
    ntype: str,
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "name": name,
        "type": ntype,
        "typeVersion": 1,
        "parameters": params or {},
    }


def _edge(dst: str, port: str = "main", idx: int = 0) -> dict[str, Any]:
    return {"node": dst, "type": port, "index": idx}


def _rec(rid: str, wf: dict[str, Any], cluster_id: str = "c-00001") -> dict[str, Any]:
    return {
        "id": rid,
        "source_file": f"{rid}.json",
        "source_sha256": "a" * 64,
        "structure_hash": f"sh-{rid}",
        "cluster_id": cluster_id,
        "overview": {"title": rid, "overview": "Desc", "source_type": "readme"},
        "workflow": wf,
    }


def _pair(
    rid: str,
    concise: str,
    detailed: str,
    *,
    cov: Any = 1.0,
    retries: int = 0,
) -> dict[str, Any]:
    return {
        "id": rid,
        "cluster_id": f"c-{rid}",
        "structure_hash": f"sh-{rid}",
        "concise_request": concise,
        "detailed_request": detailed,
        "structural_coverage": cov,
        "retries": retries,
        "model": "Qwen/Qwen3-14B",
    }


def test_integrity_counters_and_risk_flags():
    wf_sched_tz = {
        "active": False,
        "settings": {"timezone": "Europe/Amsterdam"},
        "nodes": [
            _node(
                "Sched",
                "n8n-nodes-base.scheduleTrigger",
                {
                    "rule": {
                        "interval": [
                            {
                                "field": "weeks",
                                "triggerAtDay": [1, 2, 3, 4, 5],
                                "triggerAtHour": 10,
                            },
                            {
                                "field": "weeks",
                                "triggerAtDay": [1, 2, 3, 4, 5],
                                "triggerAtHour": 14,
                            },
                        ]
                    }
                },
            ),
            _node(
                "Router",
                "@n8n/n8n-nodes-langchain.lmChatOpenRouter",
                {"model": "deepseek/deepseek-r1"},
            ),
            _node("Agent", "@n8n/n8n-nodes-langchain.agent"),
            _node("LogStub", "n8n-nodes-base.noOp"),
        ],
        "connections": {
            "Sched": {"main": [[_edge("Agent")]]},
            "Router": {"ai_languageModel": [[_edge("Agent", "ai_languageModel")]]},
            "Agent": {"main": [[_edge("LogStub")]]},
        },
    }
    wf_mcp = {
        "active": False,
        "nodes": [
            _node("MCP", "@n8n/n8n-nodes-langchain.mcpTrigger"),
            _node("Tool", "n8n-nodes-base.gmailTool", {"operation": "send"}),
        ],
        "connections": {"Tool": {"ai_tool": [[_edge("MCP", "ai_tool")]]}},
    }
    wf_resp = {
        "active": False,
        "nodes": [
            _node("Hook", "n8n-nodes-base.webhook"),
            _node("Resp", "n8n-nodes-base.respondToWebhook"),
        ],
        "connections": {"Hook": {"main": [[_edge("Resp")]]}},
    }

    clean = [
        _rec("wf-00001", wf_sched_tz, "c-1"),
        _rec("wf-00002", wf_mcp, "c-2"),
        _rec("wf-00003", wf_resp, "c-3"),
        _rec("wf-00004", wf_resp, "c-4"),  # unaccounted missing
    ]
    pairs = [
        # Triggers timezone, schedule, missing OpenRouter/deepseek, invented log:
        _pair(
            "wf-00001",
            "Every Monday at 10:00, run an AI summary and optionally log the event.",
            (
                "Set up an automation that runs every Monday at 10:00 to run an AI "
                "assistant and optionally log the event."
            ),
            cov=0.0,
        ),
        # Duplicate wf-00001 row:
        _pair("wf-00001", "dup concise", "dup detailed", cov=1.0),
        # MCP called webhook:
        _pair(
            "wf-00002",
            "Expose a webhook for Gmail sending.",
            "Build an automation triggered by a webhook to send emails through Gmail.",
            cov=1.0,
        ),
        # Missing response behavior + invalid coverage + empty concise:
        _pair(
            "wf-00003",
            "",
            "When an incoming request arrives, process the payload quietly.",
            cov=1.5,
        ),
        # Unknown ID not in source:
        _pair("wf-99999", "Unknown", "Unknown detailed request.", cov=1.0),
    ]
    failed = [
        {"id": "wf-00002", "errors": "stale_overlap"},  # overlaps succeeded!
        {"id": "wf-88888", "errors": "unknown_failed"},
    ]

    report = audit_mod.run_audit(clean, pairs, failed)
    integ = report["integrity"]
    assert integ["source_count"] == 4
    assert integ["generated_rows"] == 5
    assert integ["generated_unique_ids"] == 4
    assert integ["duplicate_pair_ids_count"] == 1
    assert integ["succeeded_failed_overlap_count"] == 1
    assert integ["missing_from_pairs_count"] == 1
    assert integ["unaccounted_missing_count"] == 1
    assert integ["unknown_pair_ids_count"] == 1
    assert integ["unknown_failed_ids_count"] == 1
    assert integ["empty_concise_count"] == 1
    assert integ["invalid_coverage_count"] == 1

    flag_keys = set(report["manual_review_triage_flags"]["flags"].keys())
    assert "timezone_omitted_or_mismatched" in flag_keys
    assert "incomplete_schedule" in flag_keys
    assert "missing_provider_or_model" in flag_keys
    assert "potential_invented_side_effect" in flag_keys
    assert "mcp_called_webhook" in flag_keys
    assert "missing_response_behavior" in flag_keys


def test_deterministic_cluster_aware_audit_sample_and_shortfalls(tmp_path: Path):
    simple_wf = {
        "active": False,
        "nodes": [
            _node("T", "n8n-nodes-base.manualTrigger"),
            _node("S", "n8n-nodes-base.slack"),
        ],
        "connections": {"T": {"main": [[_edge("S")]]}},
    }
    mcp_wf = {
        "active": False,
        "nodes": [
            _node("MCP", "@n8n/n8n-nodes-langchain.mcpTrigger"),
            _node("Tool", "n8n-nodes-base.gmailTool"),
        ],
        "connections": {"Tool": {"ai_tool": [[_edge("MCP", "ai_tool")]]}},
    }

    clean = [
        _rec("wf-00001", simple_wf, "c-001"),
        _rec("wf-05948", mcp_wf, "c-002"),
    ]
    # Add 25 simple workflows across distinct clusters + duplicates to test preference.
    for i in range(10, 35):
        cid = f"c-{i}" if i < 25 else "c-10"
        clean.append(_rec(f"wf-{i:05d}", simple_wf, cid))

    pairs_by_id = {
        r["id"]: _pair(
            r["id"],
            "Manually send a Slack message.",
            "Build an automation that sends a formatted Slack notification on demand.",
            cov=1.0,
        )
        for r in clean
    }

    s1 = audit_mod.build_audit_sample(clean, pairs_by_id, seed=42)
    s2 = audit_mod.build_audit_sample(clean, pairs_by_id, seed=42)
    assert s1["entries"] == s2["entries"]

    ids = [e["id"] for e in s1["entries"]]
    assert len(ids) == len(set(ids))  # Zero duplicate IDs!
    assert "wf-00001" in ids and "wf-05948" in ids
    selected_clusters = {r["cluster_id"] for r in clean if r["id"] in ids}
    assert s1["unique_cluster_count"] == len(selected_clusters) == 17
    # Rare buckets report explicit shortfalls cleanly:
    assert "complex" in s1["representative_shortfalls"]
    assert "large_40plus" in s1["targeted_shortfalls"]

    md = audit_mod.render_audit_markdown(s1, clean, pairs_by_id, {}, seed=42)
    assert "Unweighted Pass Rate" in md
    assert "Population-Weighted Pass Rate" in md
    assert "SHORTFALL" in md
    assert "[ ] Pass | [ ] Minor Issue | [ ] Fail" in md
    assert "Filtered Graph Digest" in md


def test_pinned_clusters_count_and_affect_targeted_diversity(monkeypatch):
    monkeypatch.setattr(
        audit_mod, "REPRESENTATIVE_QUOTAS",
        {"simple": 0, "intermediate": 0, "complex": 0},
    )
    monkeypatch.setattr(
        audit_mod, "TARGETED_QUOTAS",
        (("regression_pinned", 1), ("mcp_trigger", 1)),
    )
    wf = {
        "nodes": [_node("MCP", "@n8n/n8n-nodes-langchain.mcpTrigger")],
        "connections": {},
    }
    clean = [
        _rec("wf-05948", wf, "c-pinned"),
        _rec("wf-00002", wf, "c-pinned"),
        _rec("wf-00003", wf, "c-new"),
    ]
    pairs = {
        r["id"]: _pair(r["id"], "Request", "Detailed request") for r in clean
    }
    sample = audit_mod.build_audit_sample(clean, pairs, seed=0)
    assert [entry["id"] for entry in sample["entries"]] == [
        "wf-05948", "wf-00003",
    ]
    assert sample["unique_cluster_count"] == 2


def test_readonly_guard_refuses_inputs(tmp_path: Path):
    clean = tmp_path / "clean.jsonl"
    pairs = tmp_path / "pairs.jsonl"
    failed = tmp_path / "failed.csv"
    for p in (clean, pairs, failed):
        p.write_text("", encoding="utf-8")

    for inp in (clean, pairs, failed):
        with pytest.raises(ValueError, match="overwrite input file"):
            audit_mod.assert_safe_export_path(
                inp,
                protected_inputs=(clean, pairs, failed),
            )

    # End-to-end CLI export to safe tmp path succeeds:
    wf = {
        "active": False,
        "nodes": [_node("T", "n8n-nodes-base.manualTrigger")],
        "connections": {},
    }
    clean.write_text(json.dumps(_rec("wf-00001", wf)) + "\n", encoding="utf-8")
    pairs.write_text(
        json.dumps(
            _pair(
                "wf-00001",
                "Manually run this simple check.",
                "Create an automation that runs manually whenever triggered on demand.",
            )
        )
        + "\n",
        encoding="utf-8",
    )
    with failed.open("w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerow(["id", "errors"])

    export_md = tmp_path / "audit_sample.md"
    rc = audit_mod.main(
        [
            "--clean",
            str(clean),
            "--pairs",
            str(pairs),
            "--failed",
            str(failed),
            "--export-audit-sample",
            str(export_md),
        ]
    )
    assert rc == 0 and export_md.is_file()
