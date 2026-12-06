"""Unit tests for Step 3 NL-workflow pair construction (CPU-only, stdlib)."""

from __future__ import annotations

import csv
import json
import sys
import types
from pathlib import Path
from typing import Any

import pytest

from builder.nl_pairs import (
    MAX_DIGEST_CHARS,
    MAX_OVERVIEW_CHARS,
    NL_PAIR_JSON_SCHEMA,
    REDACTED_MARKER,
    SYSTEM_PROMPT,
    GenerationResult,
    _build_structured_decoding_kwargs,
    build_generation_messages,
    build_workflow_digest,
    load_clean_workflows,
    main,
    process_records,
    select_stratified_records,
    strip_thinking_blocks,
    validate_nl_pair,
)


def _node(
    name: str,
    ntype: str,
    params: dict[str, Any] | None = None,
    *,
    disabled: bool = False,
) -> dict[str, Any]:
    out: dict[str, Any] = {
        "name": name,
        "type": ntype,
        "typeVersion": 1,
        "parameters": params or {},
    }
    if disabled:
        out["disabled"] = True
    return out


def _edge(dst: str, port: str = "main", idx: int = 0) -> dict[str, Any]:
    return {"node": dst, "type": port, "index": idx}


def _sample_branching_ai_workflow() -> dict[str, Any]:
    """Workflow with event/interactive/error triggers, If, Switch, AI, loop."""
    return {
        "active": False,
        "nodes": [
            # Place Sink early in nodes[] to prove connections govern flow order.
            _node("Post Slack", "n8n-nodes-base.slack", {"text": "Done"}),
            _node(
                "New Row",
                "n8n-nodes-base.googleSheetsTrigger",
                {"event": "rowAdded", "pollTimes": {"item": [{"mode": "everyMinute"}]}},
            ),
            _node(
                "Chat Entry",
                "@n8n/n8n-nodes-langchain.chatTrigger",
            ),
            _node("Error Catch", "n8n-nodes-base.errorTrigger"),
            _node("Error Log", "n8n-nodes-base.noOp"),
            _node("Orphan Start", "n8n-nodes-base.start"),
            _node(
                "Check Empty",
                "n8n-nodes-base.if",
                {
                    "conditions": {
                        "combinator": "and",
                        "conditions": [
                            {
                                "leftValue": "={{ $json.email }}",
                                "operator": {"operation": "notEmpty", "type": "string"},
                                "rightValue": "",
                            }
                        ],
                    }
                },
            ),
            _node(
                "Gemini Model",
                "@n8n/n8n-nodes-langchain.lmChatGoogleGemini",
                {"modelName": "models/gemini-2.0-flash"},
            ),
            _node(
                "Memory",
                "@n8n/n8n-nodes-langchain.memoryBufferWindow",
            ),
            _node(
                "Draft Agent",
                "@n8n/n8n-nodes-langchain.agent",
                {"text": "LONG PROMPT " + ("x" * 600)},
            ),
            _node(
                "Route Priority",
                "n8n-nodes-base.switch",
                {
                    "rules": {
                        "values": [
                            {
                                "conditions": {
                                    "combinator": "and",
                                    "conditions": [
                                        {
                                            "leftValue": "={{ $json.priority }}",
                                            "operator": {"operation": "equals"},
                                            "rightValue": "high",
                                        }
                                    ],
                                }
                            },
                            {
                                "conditions": {
                                    "combinator": "and",
                                    "conditions": [
                                        {
                                            "leftValue": "={{ $json.priority }}",
                                            "operator": {"operation": "equals"},
                                            "rightValue": "low",
                                        }
                                    ],
                                }
                            },
                        ]
                    }
                },
            ),
            _node(
                "Send Gmail",
                "n8n-nodes-base.gmail",
                {"sendTo": "={{ $json.email }}", "subject": "Hi", "message": "Body"},
            ),
            _node(
                "Custom Script",
                "n8n-nodes-base.code",
                {"jsCode": "const secret = 'DO_NOT_DUMP_JSCODE_BODY'; return items;"},
            ),
            _node(
                "Disabled Notion",
                "n8n-nodes-base.notion",
                {"operation": "create"},
                disabled=True,
            ),
            _node("Batch Loop", "n8n-nodes-base.splitInBatches"),
            _node("Loop Step", "n8n-nodes-base.httpRequest", {"method": "POST"}),
            _node("Combine", "n8n-nodes-base.merge", {"mode": "combine"}),
        ],
        "connections": {
            "New Row": {"main": [[_edge("Check Empty")]]},
            "Chat Entry": {"main": [[_edge("Check Empty")]]},
            "Error Catch": {"main": [[_edge("Error Log")]]},
            "Check Empty": {
                "main": [
                    [],  # Sparse empty true slot must stay explicit!
                    [_edge("Draft Agent")],
                ]
            },
            "Gemini Model": {
                "ai_languageModel": [[_edge("Draft Agent", "ai_languageModel")]]
            },
            "Memory": {"ai_memory": [[_edge("Draft Agent", "ai_memory")]]},
            "Draft Agent": {"main": [[_edge("Route Priority")]]},
            "Route Priority": {
                "main": [
                    [_edge("Send Gmail")],
                    [_edge("Custom Script")],
                ]
            },
            "Send Gmail": {"main": [[_edge("Combine", "main", 0)]]},
            "Custom Script": {"main": [[_edge("Disabled Notion")]]},
            "Disabled Notion": {"main": [[_edge("Combine", "main", 1)]]},
            "Combine": {"main": [[_edge("Batch Loop")]]},
            "Batch Loop": {
                "main": [
                    [_edge("Post Slack")],
                    [_edge("Loop Step")],
                ]
            },
            "Loop Step": {"main": [[_edge("Batch Loop")]]},
        },
    }


def _make_record(
    rid: str,
    workflow: dict[str, Any],
    *,
    title: str = "Sample Automation",
    overview: str = "Processes incoming records and notifies the team.",
    source_type: str = "readme",
    cluster_id: str = "c-00001",
) -> dict[str, Any]:
    return {
        "id": rid,
        "source_file": f"{rid}.json",
        "source_sha256": "a" * 64,
        "structure_hash": f"sh-{rid}",
        "cluster_id": cluster_id,
        "overview": {
            "title": title,
            "overview": overview,
            "target_use_cases": ["Operations teams"],
            "logical_blocks": ["Intake", "Processing"],
            "source_type": source_type,
        },
        "workflow": workflow,
    }


# ---------------------------------------------------------------------------
# Component A: Graph-First Digest Tests
# ---------------------------------------------------------------------------


def test_digest_graph_first_roles_branches_loops_ai_and_safety():
    wf = _sample_branching_ai_workflow()
    digest = build_workflow_digest(wf)

    assert len(digest) <= MAX_DIGEST_CHARS
    # Stripped prefixes, zero raw jsCode or long prompts dumped.
    assert "n8n-nodes-base." not in digest
    assert "@n8n/n8n-nodes-langchain." not in digest
    assert "DO_NOT_DUMP_JSCODE_BODY" not in digest
    assert "LONG PROMPT" not in digest

    # Trigger roles separated explicitly.
    assert "1 event, 1 interactive, 1 error" in digest
    assert "Error Flow (error trigger):" in digest
    assert "Error Catch (errorTrigger) -> Error Log (noOp)" in digest
    assert "Disconnected:" in digest and "Orphan Start (start)" in digest

    # Graph semantics: sparse If false slot, Switch rules, AI, loop, disabled.
    assert "[true]: (none) | [false] -> Draft Agent" in digest
    assert '0: priority=="high"' in digest
    assert '1: priority=="low"' in digest
    assert "gemini-2.0-flash" in digest
    assert "Draft Agent <- lm: Gemini Model" in digest
    assert "memory: Memory" in digest
    assert "(disabled)" in digest
    assert "[loop]" in digest and "[done]" in digest and "(loop back)" in digest
    assert "Combine (merge <-" in digest
    assert "httpRequest [POST]" in digest
    assert "gmail [send]" in digest


def test_digest_giant_workflow_smart_truncation_under_cap():
    # 80-node workflow with repetitive middle steps, unique services, branches, AI.
    nodes: list[dict[str, Any]] = [
        _node(
            "Schedule",
            "n8n-nodes-base.scheduleTrigger",
            {"rule": {"interval": [{"field": "days"}]}},
        ),
        _node("Fetch HubSpot", "n8n-nodes-base.hubspot", {"operation": "getAll"}),
        _node("Loop Items", "n8n-nodes-base.splitInBatches"),
        _node(
            "OpenAI LM",
            "@n8n/n8n-nodes-langchain.lmChatOpenAi",
            {"model": {"value": "gpt-4o"}},
        ),
        _node("Score Agent", "@n8n/n8n-nodes-langchain.agent"),
        _node(
            "Qualified?",
            "n8n-nodes-base.if",
            {
                "conditions": {
                    "conditions": [
                        {
                            "leftValue": "={{ $json.score }}",
                            "operator": {"operation": "gt"},
                            "rightValue": 80,
                        }
                    ]
                }
            },
        ),
    ]
    conns: dict[str, Any] = {
        "Schedule": {"main": [[_edge("Fetch HubSpot")]]},
        "Fetch HubSpot": {"main": [[_edge("Loop Items")]]},
        "OpenAI LM": {"ai_languageModel": [[_edge("Score Agent", "ai_languageModel")]]},
        "Score Agent": {"main": [[_edge("Qualified?")]]},
    }

    prev = "Step 0"
    nodes.append(_node(prev, "n8n-nodes-base.set"))
    conns["Loop Items"] = {"main": [[_edge("Notify Slack")], [_edge(prev)]]}
    for i in range(1, 70):
        cur = f"Step {i}"
        ntype = "n8n-nodes-base.set" if i % 2 == 0 else "n8n-nodes-base.code"
        nodes.append(_node(cur, ntype, {"jsCode": "return items;"}))
        conns[prev] = {"main": [[_edge(cur)]]}
        prev = cur
    conns[prev] = {"main": [[_edge("Score Agent")]]}

    nodes.append(
        _node("Append Sheets", "n8n-nodes-base.googleSheets", {"operation": "append"})
    )
    nodes.append(
        _node("Send Alert", "n8n-nodes-base.gmail", {"sendTo": "a@example.com"})
    )
    nodes.append(_node("Notify Slack", "n8n-nodes-base.slack", {"text": "Finished"}))
    conns["Qualified?"] = {"main": [[_edge("Append Sheets")], [_edge("Send Alert")]]}
    conns["Append Sheets"] = {"main": [[_edge("Loop Items")]]}

    wf = {"active": False, "nodes": nodes, "connections": conns}
    digest = build_workflow_digest(wf)

    assert len(digest) <= MAX_DIGEST_CHARS
    assert "Schedule" in digest
    assert "hubspot" in digest.lower()
    assert "googleSheets" in digest
    assert "gmail" in digest.lower()
    assert "slack" in digest.lower()
    assert "gpt-4o" in digest
    assert "Notify Slack" in digest or "Send Alert" in digest


# ---------------------------------------------------------------------------
# Component B: Single-Call Prompt Tests
# ---------------------------------------------------------------------------


def test_prompt_static_system_scrubbed_overview_and_retry_hint():
    wf = {
        "active": False,
        "nodes": [
            _node("Trigger", "n8n-nodes-base.manualTrigger"),
            _node("Save", "n8n-nodes-base.googleSheets", {"operation": "append"}),
        ],
        "connections": {"Trigger": {"main": [[_edge("Save")]]}},
    }
    rec1 = _make_record(
        "wf-1",
        wf,
        overview=f"Uses key {REDACTED_MARKER} to sync records. " + ("detail " * 200),
    )
    rec2 = _make_record("wf-2", wf, overview="Short summary.")

    m1 = build_generation_messages(rec1)
    m2 = build_generation_messages(rec2, retry_hint="Include Google Sheets.")

    assert m1[0]["content"] == SYSTEM_PROMPT
    assert m2[0]["content"] == SYSTEM_PROMPT
    assert REDACTED_MARKER not in m1[1]["content"]
    ov_part = m1[1]["content"].split("\n\nGraph Digest:\n", 1)[0]
    assert len(ov_part) <= MAX_OVERVIEW_CHARS
    assert "Correction required" in m2[1]["content"]
    assert "Include Google Sheets." in m2[1]["content"]


# ---------------------------------------------------------------------------
# Component C: Deterministic Quality Gate Tests
# ---------------------------------------------------------------------------


def test_validate_nl_pair_accepts_good_pair_and_respects_concise_vs_detailed():
    wf = _sample_branching_ai_workflow()
    pair = {
        # Concise omits error handler, branches, and disabled Notion — must PASS.
        "concise_request": (
            "When a new Google Sheet row or chat message arrives, draft a response "
            "with Gemini and send updates via Gmail and Slack."
        ),
        "detailed_request": (
            "Set up an automation triggered whenever a new row is added in Google "
            "Sheets or a chat message is received. Check whether an email address "
            "is missing; if it is empty, pass the input to a Gemini assistant with "
            "conversation memory and route the output based on priority. For high "
            "priority items send an email via Gmail, otherwise run custom "
            "processing, then merge both paths, loop through batches with an HTTP "
            "POST request, and notify Slack when done, with a separate error "
            "handler for failures."
        ),
    }
    errors, cov = validate_nl_pair(pair, wf)
    assert errors == []
    assert cov == 1.0


def test_validate_nl_pair_requires_provider_specific_llm_names():
    wf = {
        "active": False,
        "nodes": [
            _node("Hook", "n8n-nodes-base.webhook"),
            _node("Gemini", "@n8n/n8n-nodes-langchain.lmChatGoogleGemini"),
            _node("Agent", "@n8n/n8n-nodes-langchain.agent"),
            _node("Send", "n8n-nodes-base.slack", {"text": "hi"}),
        ],
        "connections": {
            "Hook": {"main": [[_edge("Agent")]]},
            "Gemini": {"ai_languageModel": [[_edge("Agent", "ai_languageModel")]]},
            "Agent": {"main": [[_edge("Send")]]},
        },
    }
    # Bare "AI"/"LLM" does not satisfy Gemini; omitting Slack yields 0/2 -> FAIL.
    pair_generic = {
        "concise_request": (
            "When a webhook arrives, summarize the payload with an AI assistant "
            "and notify me."
        ),
        "detailed_request": (
            "Whenever a webhook request comes in, pass the incoming payload to an "
            "LLM assistant to generate a concise summary and send the resulting "
            "notification to the team right away."
        ),
    }
    errors, cov = validate_nl_pair(pair_generic, wf)
    assert cov == 0.0
    assert any("low_structural_coverage" in e and "Google Gemini" in e for e in errors)

    # Naming Gemini and Slack explicitly -> 1.0 coverage -> PASS.
    pair_specific = {
        "concise_request": (
            "When a webhook arrives, summarize the payload using Gemini and post "
            "to Slack."
        ),
        "detailed_request": (
            "Whenever a webhook request arrives, send the incoming payload to "
            "Google Gemini to summarize the key points and post the formatted "
            "summary directly to our Slack channel for the team."
        ),
    }
    errors2, cov2 = validate_nl_pair(pair_specific, wf)
    assert errors2 == []
    assert cov2 == 1.0


def test_validate_nl_pair_rejects_voice_chatter_leakage_and_relaxes_small_wf():
    tiny_wf = {
        "active": False,
        "nodes": [
            _node("Start", "n8n-nodes-base.manualTrigger"),
            _node("Ping", "n8n-nodes-base.httpRequest", {"method": "GET"}),
        ],
        "connections": {"Start": {"main": [[_edge("Ping")]]}},
    }
    # 7 words concise & 16 words detailed: allowed because workflow has <= 2 nodes.
    small_ok = {
        "concise_request": "Manually trigger an HTTP request to check status.",
        "detailed_request": (
            "Run this manually whenever I want to send an HTTP GET request to check "
            "our service status endpoint."
        ),
    }
    errs, cov = validate_nl_pair(small_ok, tiny_wf)
    assert errs == [] and cov == 1.0

    # Documentation voice, chatter, markdown fence, n8n internals, redaction marker.
    bad_pair = {
        "concise_request": "Sure, here is how this workflow uses n8n-nodes-base.gmail.",
        "detailed_request": (
            f"```json\nThe workflow runs a Set node with chainLlm, lmChatOpenAi, "
            f"noOp, typeVersion 2, and {REDACTED_MARKER} to automate tasks cleanly "
            f"for the operations team every day.\n```"
        ),
    }
    bad_errs, _ = validate_nl_pair(bad_pair, tiny_wf)
    joined = " | ".join(bad_errs)
    assert "documentation_voice" in joined
    assert "assistant_chatter" in joined
    assert "markdown_fence" in joined
    assert "n8n_node_prefix" in joined
    assert "leaked_chainLlm" in joined
    assert "leaked_lmChat" in joined
    assert "leaked_noOp" in joined
    assert "leaked_typeVersion" in joined
    assert "redaction_marker" in joined


# ---------------------------------------------------------------------------
# Component D: Parsing, Retries, Resume, Loader, Stratification, and Dry-Run
# ---------------------------------------------------------------------------


def test_strip_thinking_blocks():
    raw = (
        "<think>\nReasoning about nodes...\n</think>\n"
        '{"concise_request": "a", "detailed_request": "b"}'
    )
    assert json.loads(strip_thinking_blocks(raw)) == {
        "concise_request": "a",
        "detailed_request": "b",
    }
    unclosed = (
        '<think>unfinished trace {"concise_request": "x", "detailed_request": "y"}'
    )
    assert json.loads(strip_thinking_blocks(unclosed))["concise_request"] == "x"


def test_process_records_retries_truncation_think_resume_and_clean_csv(
    tmp_path: Path,
):
    wf = {
        "active": False,
        "nodes": [
            _node("Schedule", "n8n-nodes-base.scheduleTrigger"),
            _node("Read Sheet", "n8n-nodes-base.googleSheets", {"operation": "read"}),
            _node("Send Slack", "n8n-nodes-base.slack", {"text": "Report"}),
        ],
        "connections": {
            "Schedule": {"main": [[_edge("Read Sheet")]]},
            "Read Sheet": {"main": [[_edge("Send Slack")]]},
        },
    }
    r1 = _make_record("wf-00001", wf, cluster_id="c-00001")
    r2 = _make_record("wf-00002", wf, cluster_id="c-00002")
    r3 = _make_record("wf-00003", wf, cluster_id="c-00003")

    valid_json_1 = json.dumps(
        {
            "concise_request": (
                "Every morning, read rows from Google Sheets and post a summary "
                "to Slack."
            ),
            "detailed_request": (
                "On a recurring schedule, pull the latest rows from Google Sheets, "
                "compile updates, and send a formatted summary message\u2028to Slack."
            ),
        },
        ensure_ascii=False,
    )
    valid_json_2 = json.dumps(
        {
            "concise_request": (
                "Schedule a daily sync from Google Sheets to send updates in Slack."
            ),
            "detailed_request": (
                "Run on a schedule to read the current records from Google Sheets and "
                "post a concise status message directly into the team Slack channel."
            ),
        }
    )

    seen_hints: list[str] = []

    def mock_run1(
        batch: list[list[dict[str, str]]],
        attempt: int,
    ) -> list[GenerationResult]:
        out: list[GenerationResult] = []
        for msgs in batch:
            user = msgs[1]["content"]
            if "Correction required" in user:
                seen_hints.append(user.split("Correction required", 1)[1])
            if attempt == 0:
                if len(out) == 0:
                    out.append(
                        GenerationResult(f"<think>ok</think>{valid_json_1}", "stop")
                    )
                elif len(out) == 1:
                    out.append(
                        GenerationResult('{"concise_request": "cut off...', "length")
                    )
                else:
                    out.append(GenerationResult("{not valid json", "stop"))
            else:
                # Attempt 1: wf-00002 succeeds, wf-00003 still fails permanently.
                if len(out) == 0:
                    out.append(GenerationResult(valid_json_2, "stop"))
                else:
                    out.append(GenerationResult("{still broken", "stop"))
        return out

    out_path = tmp_path / "nl_pairs.jsonl"
    failed_path = tmp_path / "nl_pairs_failed.csv"

    stats1 = process_records(
        [r1, r2, r3],
        mock_run1,
        output_path=out_path,
        model_name="Qwen/Qwen3-14B",
        chunk_size=10,
        max_retries=1,
    )
    assert stats1 == {
        "total_selected": 3,
        "skipped_existing": 0,
        "succeeded": 2,
        "failed": 1,
        "total_retries": 1,
    }
    assert any("truncated_output" in h for h in seen_hints)

    # Verify JSONL schema (no duplicated workflow JSON) and \u2028 escaping.
    raw_lines = out_path.read_text(encoding="utf-8").splitlines()
    assert len(raw_lines) == 2
    assert "\u2028" not in raw_lines[0]
    parsed_out = [json.loads(line) for line in raw_lines]
    assert set(parsed_out[0].keys()) == {
        "id",
        "cluster_id",
        "structure_hash",
        "concise_request",
        "detailed_request",
        "structural_coverage",
        "retries",
        "model",
    }
    assert parsed_out[0]["id"] == "wf-00001" and parsed_out[0]["retries"] == 0
    assert parsed_out[1]["id"] == "wf-00002" and parsed_out[1]["retries"] == 1

    # Verify permanent failure recorded in nl_pairs_failed.csv.
    with failed_path.open(encoding="utf-8", newline="") as f:
        failed_rows = list(csv.DictReader(f))
    assert [row["id"] for row in failed_rows] == ["wf-00003"]

    # Resume 1 (still failing): wf-00003 must not duplicate in failed CSV.
    process_records(
        [r1, r2, r3],
        lambda batch, _attempt: [GenerationResult("{bad", "stop") for _ in batch],
        output_path=out_path,
        model_name="Qwen/Qwen3-14B",
        chunk_size=10,
        max_retries=0,
    )
    with failed_path.open(encoding="utf-8", newline="") as f:
        assert [row["id"] for row in csv.DictReader(f)] == ["wf-00003"]

    # Resume 2 (succeeds): skip wf-00001/wf-00002; wf-00003 clears from failed CSV.
    called_batches: list[int] = []

    def mock_run2(
        batch: list[list[dict[str, str]]],
        attempt: int,
    ) -> list[GenerationResult]:
        called_batches.append(len(batch))
        return [GenerationResult(valid_json_2, "stop") for _ in batch]

    stats2 = process_records(
        [r1, r2, r3],
        mock_run2,
        output_path=out_path,
        model_name="Qwen/Qwen3-14B",
        chunk_size=10,
        max_retries=1,
    )
    assert called_batches == [1]
    assert stats2["skipped_existing"] == 2
    assert stats2["succeeded"] == 1 and stats2["failed"] == 0

    lines_after = out_path.read_text(encoding="utf-8").splitlines()
    final_ids = [json.loads(line)["id"] for line in lines_after]
    assert final_ids == ["wf-00001", "wf-00002", "wf-00003"]
    with failed_path.open(encoding="utf-8", newline="") as f:
        assert list(csv.DictReader(f)) == []


def test_load_clean_workflows_malformed_and_unique_id_checks(tmp_path: Path):
    wf = {
        "active": False,
        "nodes": [_node("A", "n8n-nodes-base.manualTrigger")],
        "connections": {},
    }
    good = _make_record("wf-00001", wf)
    p = tmp_path / "in.jsonl"
    p.write_text(
        json.dumps(good) + "\n{bad json\n" + json.dumps({"not": "a workflow"}) + "\n",
        encoding="utf-8",
    )
    recs, malformed = load_clean_workflows(p)
    assert len(recs) == 1 and recs[0]["id"] == "wf-00001" and malformed == 2

    # Duplicate ID must raise ValueError.
    dup_path = tmp_path / "dup.jsonl"
    dup_payload = json.dumps(good) + "\n" + json.dumps(good) + "\n"
    dup_path.write_text(dup_payload, encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate workflow id"):
        load_clean_workflows(dup_path)

    # Empty ID must raise ValueError.
    empty_id = {**good, "id": "  "}
    empty_path = tmp_path / "empty_id.jsonl"
    empty_path.write_text(json.dumps(empty_id) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Empty or missing workflow id"):
        load_clean_workflows(empty_path)


def test_select_stratified_records_deterministic_pinned_and_unique():
    simple_wf = {
        "active": False,
        "nodes": [
            _node("T", "n8n-nodes-base.manualTrigger"),
            _node("S", "n8n-nodes-base.slack"),
        ],
        "connections": {"T": {"main": [[_edge("S")]]}},
    }
    branch_ai_wf = _sample_branching_ai_workflow()
    giant_nodes = [_node("T", "n8n-nodes-base.scheduleTrigger")] + [
        _node(f"N{i}", "n8n-nodes-base.set") for i in range(45)
    ]
    giant_conns = {
        ("T" if i == 0 else f"N{i - 1}"): {"main": [[_edge(f"N{i}")]]}
        for i in range(45)
    }
    giant_wf = {"active": False, "nodes": giant_nodes, "connections": giant_conns}

    records: list[dict[str, Any]] = [
        _make_record("wf-00001", branch_ai_wf),
        _make_record("wf-06321", giant_wf),
    ]
    for i in range(2, 40):
        rid = f"wf-{i:05d}"
        if i % 4 == 0:
            records.append(_make_record(rid, simple_wf, source_type="sticky_notes"))
        elif i % 4 == 1:
            records.append(_make_record(rid, branch_ai_wf, overview=""))
        elif i % 4 == 2:
            records.append(_make_record(rid, giant_wf))
        else:
            records.append(_make_record(rid, simple_wf))

    sel1, rep1 = select_stratified_records(records, limit=12, seed=42)
    sel2, rep2 = select_stratified_records(records, limit=12, seed=42)
    ids1 = [r["id"] for r in sel1]
    ids2 = [r["id"] for r in sel2]

    assert ids1 == ids2
    assert len(ids1) == 12 and len(set(ids1)) == 12
    assert "wf-00001" in ids1 and "wf-06321" in ids1
    assert rep1["pinned_included"] == ["wf-00001", "wf-06321"]
    assert rep1["buckets"]["tier:simple"]["selected"] >= 1
    assert rep1["buckets"]["branching"]["selected"] >= 1
    assert rep1["buckets"]["langchain_ai"]["selected"] >= 1
    assert rep1["buckets"]["non_readme_overview"]["selected"] >= 1
    assert rep1["buckets"]["empty_readme_overview"]["selected"] >= 1
    assert rep1["buckets"]["large_40plus"]["selected"] >= 1
    assert rep2 == rep1


def test_structured_decoding_kwargs_vllm_version_compat():
    # Version 1: StructuredOutputsParams + structured_outputs
    mod_new = types.SimpleNamespace(
        StructuredOutputsParams=lambda *, json: ("structured", json),
    )

    class _SPNew:
        def __init__(self, temperature: float = 0.0, structured_outputs: Any = None):
            pass

    kw_new = _build_structured_decoding_kwargs(_SPNew, mod_new)
    assert kw_new == {"structured_outputs": ("structured", NL_PAIR_JSON_SCHEMA)}

    # Version 2: GuidedDecodingParams + guided_decoding
    mod_old = types.SimpleNamespace(
        GuidedDecodingParams=lambda *, json: ("guided", json),
    )

    class _SPOld:
        def __init__(self, temperature: float = 0.0, guided_decoding: Any = None):
            pass

    kw_old = _build_structured_decoding_kwargs(_SPOld, mod_old)
    assert kw_old == {"guided_decoding": ("guided", NL_PAIR_JSON_SCHEMA)}


def test_cli_dry_run_never_imports_vllm(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
):
    wf = _sample_branching_ai_workflow()
    inp = tmp_path / "clean.jsonl"
    recs = [
        _make_record("wf-00001", wf),
        _make_record("wf-06321", wf, source_type="sticky_notes"),
    ]
    inp.write_text("\n".join(json.dumps(r) for r in recs) + "\n", encoding="utf-8")

    rc = main(["--input", str(inp), "--limit", "2", "--stratified", "--dry-run"])
    assert rc == 0
    assert "vllm" not in sys.modules
    captured = capsys.readouterr().out
    assert "Dry-Run Summary (token counts are estimates: chars / 4)" in captured
    assert "Stratified Pilot Selection" in captured
