"""Unit tests for Step 3 v2 NL-workflow pair construction (CPU-only, stdlib)."""

from __future__ import annotations

import csv
import hashlib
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
    TRIGGER_OPENER_FAMILIES,
    GenerationResult,
    _build_structured_decoding_kwargs,
    assign_opener_family,
    build_generation_messages,
    build_workflow_digest,
    classify_primary_trigger,
    extract_expected_services,
    extract_workflow_schedules,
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
    """Workflow with active triggers, dead error->noOp, orphan, disabled, AI, loop."""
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
            _node("Chat Entry", "@n8n/n8n-nodes-langchain.chatTrigger"),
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
            _node("Memory", "@n8n/n8n-nodes-langchain.memoryBufferWindow"),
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
            "Check Empty": {"main": [[], [_edge("Draft Agent")]]},
            "Gemini Model": {
                "ai_languageModel": [[_edge("Draft Agent", "ai_languageModel")]]
            },
            "Memory": {"ai_memory": [[_edge("Draft Agent", "ai_memory")]]},
            "Draft Agent": {"main": [[_edge("Route Priority")]]},
            "Route Priority": {
                "main": [[_edge("Send Gmail")], [_edge("Custom Script")]]
            },
            "Send Gmail": {"main": [[_edge("Combine", "main", 0)]]},
            "Custom Script": {"main": [[_edge("Disabled Notion")]]},
            "Disabled Notion": {"main": [[_edge("Combine", "main", 1)]]},
            "Combine": {"main": [[_edge("Batch Loop")]]},
            "Batch Loop": {"main": [[_edge("Post Slack")], [_edge("Loop Step")]]},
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
# Section 1: Filtered Executable Graph, Pruning & Unified Coverage Tests
# ---------------------------------------------------------------------------


def test_digest_v2_excludes_disconnected_disabled_and_dead_error_noop():
    wf = _sample_branching_ai_workflow()
    # workflow.active is False — must STILL produce full active digest & triggers!
    assert wf["active"] is False
    digest = build_workflow_digest(wf)

    assert len(digest) <= MAX_DIGEST_CHARS
    assert "n8n-nodes-base." not in digest
    assert "@n8n/n8n-nodes-langchain." not in digest
    assert "DO_NOT_DUMP_JSCODE_BODY" not in digest
    assert "LONG PROMPT" not in digest

    # v2 filtering: NO Disconnected section, NO disabled nodes, NO dead error->noOp.
    assert "Disconnected:" not in digest
    assert "Orphan Start" not in digest
    assert "(disabled)" not in digest
    assert "Disabled Notion" not in digest
    assert "Error Flow" not in digest
    assert "Error Catch" not in digest
    assert "Error Log" not in digest

    # Active graph preserved cleanly.
    assert "1 event, 1 interactive" in digest
    assert "[true]: (none) | [false] -> Draft Agent" in digest
    assert '0: priority=="high"' in digest
    assert '1: priority=="low"' in digest
    assert "gemini-2.0-flash" in digest
    assert "Google Gemini" in digest
    assert "Draft Agent <- lm: Gemini Model" in digest
    assert "memory: Memory" in digest
    assert "[loop]" in digest and "[done]" in digest and "(loop back)" in digest
    assert "httpRequest [POST]" in digest
    assert "gmail [send]" in digest


def test_functional_error_trigger_preserved_while_noop_error_pruned():
    wf_dead = {
        "active": False,
        "nodes": [
            _node("Sheets", "n8n-nodes-base.googleSheetsTrigger"),
            _node("Send", "n8n-nodes-base.gmail", {"sendTo": "a@example.com"}),
            _node("Done", "n8n-nodes-base.noOp"),
            _node("ErrTrig", "n8n-nodes-base.errorTrigger"),
            _node("ErrNoOp", "n8n-nodes-base.noOp"),
        ],
        "connections": {
            "Sheets": {"main": [[_edge("Send")]]},
            "Send": {"main": [[_edge("Done")]]},
            "ErrTrig": {"main": [[_edge("ErrNoOp")]]},
        },
    }
    d_dead = build_workflow_digest(wf_dead)
    assert "Error Flow" not in d_dead
    assert "ErrTrig" not in d_dead
    assert "Done" not in d_dead
    assert "Sheets -> Send" in d_dead

    wf_real = {
        "active": False,
        "nodes": [
            _node("Sheets", "n8n-nodes-base.googleSheetsTrigger"),
            _node("Send", "n8n-nodes-base.gmail", {"sendTo": "a@example.com"}),
            _node("ErrTrig", "n8n-nodes-base.errorTrigger"),
            _node("SlackAlert", "n8n-nodes-base.slack", {"text": "Failed"}),
        ],
        "connections": {
            "Sheets": {"main": [[_edge("Send")]]},
            "ErrTrig": {"main": [[_edge("SlackAlert")]]},
        },
    }
    d_real = build_workflow_digest(wf_real)
    assert "Error Flow (error trigger):" in d_real
    assert "ErrTrig (errorTrigger) -> SlackAlert (slack [post])" in d_real


def test_noop_bridge_bypass_and_parallel_leaf_pruning():
    # Bridge: A -> noOp1 -> noOp2 -> B  =>  A -> B
    # Parallel leaf (wf-09236): B -> [Respond, noOp] => B -> Respond
    wf = {
        "active": False,
        "nodes": [
            _node("Hook", "n8n-nodes-base.webhook", {"responseMode": "responseNode"}),
            _node("Stub1", "n8n-nodes-base.noOp"),
            _node("Stub2", "n8n-nodes-base.noOp"),
            _node("Convert", "n8n-nodes-base.convertToFile", {"operation": "toBinary"}),
            _node("Do anything to log", "n8n-nodes-base.noOp"),
            _node(
                "Respond",
                "n8n-nodes-base.respondToWebhook",
                {"respondWith": "binary"},
            ),
        ],
        "connections": {
            "Hook": {"main": [[_edge("Stub1")]]},
            "Stub1": {"main": [[_edge("Stub2")]]},
            "Stub2": {"main": [[_edge("Convert")]]},
            "Convert": {"main": [[_edge("Respond"), _edge("Do anything to log")]]},
        },
    }
    digest = build_workflow_digest(wf)
    assert "Stub1" not in digest and "Stub2" not in digest
    assert "Do anything to log" not in digest
    assert "noOp" not in digest
    assert "Hook -> Convert -> Respond" in digest


def test_disconnected_component_and_disconnected_ai_subnodes_excluded_from_coverage():
    wf = {
        "active": False,
        "nodes": [
            _node("Start", "n8n-nodes-base.manualTrigger"),
            _node("Send Slack", "n8n-nodes-base.slack", {"text": "Hi"}),
            # Disconnected sub-component with its own AI host + sub-node:
            _node("Orphan Agent", "@n8n/n8n-nodes-langchain.agent"),
            _node("Orphan OpenAI", "@n8n/n8n-nodes-langchain.lmChatOpenAi"),
            _node("Orphan Notion", "n8n-nodes-base.notion"),
            # Disabled service on main path:
            _node("Off Airtable", "n8n-nodes-base.airtable", disabled=True),
        ],
        "connections": {
            "Start": {"main": [[_edge("Send Slack")]]},
            "Send Slack": {"main": [[_edge("Off Airtable")]]},
            "Orphan OpenAI": {
                "ai_languageModel": [[_edge("Orphan Agent", "ai_languageModel")]]
            },
            "Orphan Agent": {"main": [[_edge("Orphan Notion")]]},
        },
    }
    digest = build_workflow_digest(wf)
    assert "Orphan Agent" not in digest
    assert "Orphan OpenAI" not in digest
    assert "Orphan Notion" not in digest
    assert "Off Airtable" not in digest

    # Unified filtered graph: ONLY Slack is expected; OpenAI/Notion/Airtable excluded!
    svcs = [fam for fam, _, _ in extract_expected_services(wf)]
    assert svcs == ["slack"]

    pair = {
        "concise_request": (
            "Manually trigger an automation to post a quick notification to Slack."
        ),
        "detailed_request": (
            "Run this automation manually on demand to send a status notification "
            "message directly into the designated Slack channel for the team."
        ),
    }
    errs, cov = validate_nl_pair(pair, wf)
    assert errs == [] and cov == 1.0


def test_disabled_main_chain_preserves_enabled_action_and_service_coverage():
    wf = {
        "nodes": [
            _node("Start", "n8n-nodes-base.manualTrigger"),
            _node("Off Notion", "n8n-nodes-base.notion", disabled=True),
            _node("Off Airtable", "n8n-nodes-base.airtable", disabled=True),
            _node("Post Slack", "n8n-nodes-base.slack", {"text": "Hi"}),
        ],
        "connections": {
            "Start": {"main": [[_edge("Off Notion")]]},
            "Off Notion": {"main": [[_edge("Off Airtable")]]},
            "Off Airtable": {"main": [[_edge("Post Slack")]]},
        },
    }
    digest = build_workflow_digest(wf)
    assert "Start -> Post Slack" in digest
    assert "Off Notion" not in digest and "Off Airtable" not in digest
    assert [f for f, _, _ in extract_expected_services(wf)] == ["slack"]


def test_disabled_bypass_preserves_upstream_branch_and_only_first_output():
    wf = {
        "nodes": [
            _node("Start", "n8n-nodes-base.manualTrigger"),
            _node("Check", "n8n-nodes-base.if"),
            _node("Off Switch", "n8n-nodes-base.switch", disabled=True),
            _node("Post Slack", "n8n-nodes-base.slack", {"text": "Hi"}),
            _node("Unused Gmail", "n8n-nodes-base.gmail"),
            _node("Unused Notion", "n8n-nodes-base.notion"),
        ],
        "connections": {
            "Start": {"main": [[_edge("Check")]]},
            "Check": {"main": [[], [_edge("Off Switch")]]},
            "Off Switch": {
                "main": [[_edge("Post Slack")], [_edge("Unused Gmail")]],
                "error": [[_edge("Unused Notion")]],
            },
        },
    }
    digest = build_workflow_digest(wf)
    assert "Check: [true]: (none) | [false] -> Post Slack" in digest
    assert "Off Switch" not in digest
    assert "Unused Gmail" not in digest and "Unused Notion" not in digest
    assert [f for f, _, _ in extract_expected_services(wf)] == ["slack"]


def test_disabled_node_does_not_forward_its_second_main_input():
    wf = {
        "nodes": [
            _node("Start", "n8n-nodes-base.manualTrigger"),
            _node("Off Merge", "n8n-nodes-base.merge", disabled=True),
            _node("Unreached Slack", "n8n-nodes-base.slack"),
        ],
        "connections": {
            "Start": {"main": [[_edge("Off Merge", idx=1)]]},
            "Off Merge": {"main": [[_edge("Unreached Slack")]]},
        },
    }
    digest = build_workflow_digest(wf)
    assert "Summary: 1 nodes" in digest
    assert "Unreached Slack" not in digest
    assert extract_expected_services(wf) == []


def test_disabled_bypass_does_not_enable_ai_attachments():
    wf = {
        "nodes": [
            _node("Start", "n8n-nodes-base.manualTrigger"),
            _node("Off Agent", "@n8n/n8n-nodes-langchain.agent", disabled=True),
            _node("Unused OpenAI", "@n8n/n8n-nodes-langchain.lmChatOpenAi"),
            _node("Live Agent", "@n8n/n8n-nodes-langchain.agent"),
            _node(
                "Off Gemini", "@n8n/n8n-nodes-langchain.lmChatGoogleGemini",
                disabled=True,
            ),
            _node("Post Slack", "n8n-nodes-base.slack", {"text": "Hi"}),
        ],
        "connections": {
            "Start": {"main": [[_edge("Off Agent")]]},
            "Off Agent": {"main": [[_edge("Live Agent")]]},
            "Unused OpenAI": {
                "ai_languageModel": [[_edge("Off Agent", "ai_languageModel")]],
            },
            "Off Gemini": {
                "ai_languageModel": [[_edge("Live Agent", "ai_languageModel")]],
            },
            "Live Agent": {"main": [[_edge("Post Slack")]]},
        },
    }
    digest = build_workflow_digest(wf)
    assert "Start -> Live Agent -> Post Slack" in digest
    assert "Off Agent" not in digest
    assert "Unused OpenAI" not in digest and "Off Gemini" not in digest
    assert [f for f, _, _ in extract_expected_services(wf)] == ["slack"]


def test_zero_trigger_fallback_produces_non_empty_digest():
    wf = {
        "active": False,
        "nodes": [
            _node("Read RSS", "n8n-nodes-base.rssFeedRead"),
            _node("Post Slack", "n8n-nodes-base.slack", {"text": "News"}),
            _node("Off Node", "n8n-nodes-base.gmail", disabled=True),
        ],
        "connections": {"Read RSS": {"main": [[_edge("Post Slack")]]}},
    }
    digest = build_workflow_digest(wf)
    assert "Summary: 2 nodes" in digest
    assert "Read RSS -> Post Slack" in digest
    assert "Off Node" not in digest
    assert [f for f, _, _ in extract_expected_services(wf)] == ["rss", "slack"]

    # Zero triggers AND zero edges fallback:
    wf_no_edges = {
        "active": False,
        "nodes": [_node("Solo Slack", "n8n-nodes-base.slack", {"text": "Hi"})],
        "connections": {},
    }
    d2 = build_workflow_digest(wf_no_edges)
    assert "Summary: 1 nodes" in d2 and "Solo Slack" in d2


# ---------------------------------------------------------------------------
# Section 2: Complete Schedules, MCP, AI Gateways & Manual-Trigger Tests
# ---------------------------------------------------------------------------


def test_schedule_extraction_all_formats_and_regression_targets():
    # 1. wf-05948 shape: missing field, 4 unsorted times
    wf_5948 = {
        "active": False,
        "nodes": [
            _node(
                "Schedule Trigger",
                "n8n-nodes-base.scheduleTrigger",
                {
                    "rule": {
                        "interval": [
                            {"triggerAtHour": 14, "triggerAtMinute": 10},
                            {"triggerAtHour": 18, "triggerAtMinute": 10},
                            {"triggerAtHour": 20, "triggerAtMinute": 10},
                            {"triggerAtHour": 11, "triggerAtMinute": 40},
                        ]
                    }
                },
            ),
            _node("Send", "n8n-nodes-base.slack"),
        ],
        "connections": {"Schedule Trigger": {"main": [[_edge("Send")]]}},
    }
    d_5948 = build_workflow_digest(wf_5948)
    assert "daily at 11:40, 14:10, 18:10, 20:10" in d_5948

    # 2. wf-00881 shape: consecutive hourly 13:00-23:00 inclusive
    wf_881 = {
        "active": False,
        "nodes": [
            _node(
                "Pick next video",
                "n8n-nodes-base.scheduleTrigger",
                {"rule": {"interval": [{"triggerAtHour": h} for h in range(13, 24)]}},
            ),
            _node("Drive", "n8n-nodes-base.googleDrive"),
        ],
        "connections": {"Pick next video": {"main": [[_edge("Drive")]]}},
    }
    d_881 = build_workflow_digest(wf_881)
    assert "hourly 13:00-23:00 (inclusive)" in d_881

    # 3. wf-08060 shape: Mon-Fri at 6 exact times (>3 weekdays never truncated)
    wf_8060 = {
        "active": False,
        "nodes": [
            _node(
                "Market Hours",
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
                                "triggerAtHour": 12,
                            },
                            {
                                "field": "weeks",
                                "triggerAtDay": [1, 2, 3, 4, 5],
                                "triggerAtHour": 14,
                            },
                            {
                                "field": "weeks",
                                "triggerAtDay": [1, 2, 3, 4, 5],
                                "triggerAtHour": 16,
                            },
                            {
                                "field": "weeks",
                                "triggerAtDay": [1, 2, 3, 4, 5],
                                "triggerAtHour": 18,
                                "triggerAtMinute": 19,
                            },
                            {
                                "field": "weeks",
                                "triggerAtDay": [1, 2, 3, 4, 5],
                                "triggerAtHour": 19,
                                "triggerAtMinute": 20,
                            },
                        ]
                    }
                },
            ),
            _node("Send", "n8n-nodes-base.telegram"),
        ],
        "connections": {"Market Hours": {"main": [[_edge("Send")]]}},
    }
    d_8060 = build_workflow_digest(wf_8060)
    assert "Mon-Fri at 10:00, 12:00, 14:00, 16:00, 18:19, 19:20" in d_8060

    # 4. Separate day/time bindings (no cross-product) + scalar int triggerAtDay
    #    + cronExpression verbatim + seconds + monthDays + timezone + 2 schedule nodes
    wf_multi = {
        "active": False,
        "settings": {"timezone": "Europe/Amsterdam"},
        "nodes": [
            _node(
                "Sched A",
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
                            {"field": "weeks", "triggerAtDay": 6, "triggerAtHour": 18},
                            {"field": "seconds", "secondsInterval": 30},
                            {
                                "field": "monthDays",
                                "triggerAtDayOfMonth": 15,
                                "triggerAtHour": 9,
                            },
                        ]
                    }
                },
            ),
            _node(
                "Cron B",
                "n8n-nodes-base.cron",
                {
                    "triggerTimes": {
                        "item": [
                            {"mode": "custom", "cronExpression": "0 9 * * 1-5"},
                            {
                                "mode": "everyWeek",
                                "weekday": "monday",
                                "hour": 8,
                                "minute": 30,
                            },
                            {"mode": "everyX", "value": 5, "unit": "minutes"},
                        ]
                    }
                },
            ),
            _node("Run", "n8n-nodes-base.slack"),
        ],
        "connections": {
            "Sched A": {"main": [[_edge("Run")]]},
            "Cron B": {"main": [[_edge("Run")]]},
        },
    }
    d_multi = build_workflow_digest(wf_multi)
    assert "timezone: Europe/Amsterdam" in d_multi
    assert "Mon-Fri at 10:00, 14:00" in d_multi
    assert "Sat at 18:00" in d_multi
    assert "every 30 seconds" in d_multi
    assert "monthly day 15 at 09:00" in d_multi
    assert "cron '0 9 * * 1-5'" in d_multi
    assert "Mon at 08:30" in d_multi
    assert "every 5 minutes" in d_multi
    assert len(extract_workflow_schedules(wf_multi)) == 2


def test_mcp_trigger_tagging_and_mcp_plus_webhook():
    wf_mcp_only = {
        "active": False,
        "nodes": [
            _node("Gmail MCP", "@n8n/n8n-nodes-langchain.mcpTrigger"),
            _node("Send Tool", "n8n-nodes-base.gmailTool", {"operation": "send"}),
        ],
        "connections": {
            "Send Tool": {"ai_tool": [[_edge("Gmail MCP", "ai_tool")]]},
        },
    }
    d1 = build_workflow_digest(wf_mcp_only)
    assert "1 [mcp-server]" in d1
    assert "Flow ([mcp-server] trigger):" in d1
    assert "Gmail MCP <- tool: Send Tool" in d1
    assert classify_primary_trigger(wf_mcp_only) == "mcp"

    # Workflow legitimately containing BOTH mcpTrigger and webhook:
    wf_both = {
        "active": False,
        "nodes": [
            _node("MCP Server", "@n8n/n8n-nodes-langchain.mcpTrigger"),
            _node("Tool", "n8n-nodes-base.gmailTool", {"operation": "get"}),
            _node("Hook", "n8n-nodes-base.webhook", {"httpMethod": "POST"}),
            _node("Notify", "n8n-nodes-base.slack"),
        ],
        "connections": {
            "Tool": {"ai_tool": [[_edge("MCP Server", "ai_tool")]]},
            "Hook": {"main": [[_edge("Notify")]]},
        },
    }
    d2 = build_workflow_digest(wf_both)
    assert "1 event, 1 [mcp-server]" in d2
    assert "Hook" in d2 and "MCP Server" in d2


def test_openrouter_gateway_dedup_and_model_preservation():
    # wf-04960 shape: 5 lmChatOpenRouter nodes -> OpenRouter counted ONCE in coverage,
    # while BOTH OpenRouter and all 5 underlying models surface in digest.
    models = [
        ("Gemini Model", "google/gemini-2.0-flash-001"),
        ("Gemma Model", "google/gemma-3n-e4b-it"),
        ("Llama Model", "meta-llama/llama-3.2-1b-instruct"),
        ("Mistral Model", "mistralai/mistral-nemo"),
        ("Deepseek Model", "deepseek/deepseek-r1"),
    ]
    nodes: list[dict[str, Any]] = [
        _node("Chat", "@n8n/n8n-nodes-langchain.chatTrigger"),
        _node("Merge", "n8n-nodes-base.merge"),
        _node("Final Agent", "@n8n/n8n-nodes-langchain.agent"),
    ]
    conns: dict[str, Any] = {"Chat": {"main": [[]]}}
    for idx, (mname, mval) in enumerate(models[:4], start=1):
        aname = f"Answer Agent #{idx}"
        nodes.append(
            _node(mname, "@n8n/n8n-nodes-langchain.lmChatOpenRouter", {"model": mval})
        )
        nodes.append(_node(aname, "@n8n/n8n-nodes-langchain.chainLlm"))
        conns["Chat"]["main"][0].append(_edge(aname))
        conns[mname] = {"ai_languageModel": [[_edge(aname, "ai_languageModel")]]}
        conns[aname] = {"main": [[_edge("Merge", "main", idx - 1)]]}
    nodes.append(
        _node(
            models[4][0],
            "@n8n/n8n-nodes-langchain.lmChatOpenRouter",
            {"model": models[4][1]},
        )
    )
    conns[models[4][0]] = {
        "ai_languageModel": [[_edge("Final Agent", "ai_languageModel")]]
    }
    conns["Merge"] = {"main": [[_edge("Final Agent")]]}

    wf = {
        "active": False,
        "settings": {"timezone": "Europe/Amsterdam"},
        "nodes": nodes,
        "connections": conns,
    }
    digest = build_workflow_digest(wf)
    assert "OpenRouter" in digest
    for _, mval in models:
        assert mval in digest
    assert "timezone: Europe/Amsterdam" in digest

    svcs = [fam for fam, _, _ in extract_expected_services(wf)]
    assert svcs == ["openrouter"]


def test_subworkflow_invocation_is_not_manual_execution():
    workflow = {
        "nodes": [
            _node("Entry", "n8n-nodes-base.executeWorkflowTrigger"),
            _node("Notify", "n8n-nodes-base.slack", {"text": "Ready"}),
        ],
        "connections": {"Entry": {"main": [[_edge("Notify")]]}},
    }
    digest = build_workflow_digest(workflow)
    assert "triggers: 1 [subworkflow]" in digest
    assert "Flow ([subworkflow] trigger):" in digest
    assert "invoked by another workflow" in digest
    assert "manual" not in digest
    assert classify_primary_trigger(workflow) == "event"
    families = {assign_opener_family(f"wf-{i:05d}", workflow)[0] for i in range(20)}
    assert "event_first" in families
    assert "manual_first" not in families
    assert families <= set(TRIGGER_OPENER_FAMILIES["event"])

    workflow["nodes"][0]["type"] = "n8n-nodes-base.manualTrigger"
    manual_digest = build_workflow_digest(workflow)
    assert "triggers: 1 manual" in manual_digest
    assert "[subworkflow]" not in manual_digest
    assert "invoked by another workflow" not in manual_digest
    assert classify_primary_trigger(workflow) == "manual"
    manual_families = {
        assign_opener_family(f"wf-{i:05d}", workflow)[0] for i in range(20)
    }
    assert "manual_first" in manual_families


def test_manual_trigger_ui_label_normalization():
    wf = {
        "active": False,
        "nodes": [
            _node("When clicking ‘Test workflow’", "n8n-nodes-base.manualTrigger"),
            _node("When clicking 'Execute workflow'", "n8n-nodes-base.manualTrigger"),
            _node("Run", "n8n-nodes-base.slack"),
        ],
        "connections": {
            "When clicking ‘Test workflow’": {"main": [[_edge("Run")]]},
            "When clicking 'Execute workflow'": {"main": [[_edge("Run")]]},
        },
    }
    digest = build_workflow_digest(wf)
    assert "When clicking" not in digest
    assert "Test workflow" not in digest
    assert "Execute workflow" not in digest
    assert "Manual trigger (manualTrigger)" in digest
    assert "Manual trigger 2 (manualTrigger)" in digest


def test_digest_giant_workflow_smart_truncation_under_cap():
    nodes: list[dict[str, Any]] = [
        _node(
            "Schedule",
            "n8n-nodes-base.scheduleTrigger",
            {"rule": {"interval": [{"field": "days", "triggerAtHour": 9}]}},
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
    assert "Schedule" in digest and "daily at 09:00" in digest
    assert "hubspot" in digest.lower()
    assert "googleSheets" in digest
    assert "gmail" in digest.lower()
    assert "slack" in digest.lower()
    assert "gpt-4o" in digest


# ---------------------------------------------------------------------------
# Section 3 & 4: Opener Diversity, Hardened Prompt & Validators Tests
# ---------------------------------------------------------------------------


def test_deterministic_sha256_opener_assignment_and_trigger_compatibility():
    wf_hook = {
        "active": False,
        "nodes": [
            _node("Hook", "n8n-nodes-base.webhook"),
            _node("Send", "n8n-nodes-base.slack"),
        ],
        "connections": {"Hook": {"main": [[_edge("Send")]]}},
    }
    wf_sched = {
        "active": False,
        "nodes": [
            _node("Sched", "n8n-nodes-base.scheduleTrigger"),
            _node("Send", "n8n-nodes-base.slack"),
        ],
        "connections": {"Sched": {"main": [[_edge("Send")]]}},
    }
    # Deterministic SHA-256 index verification:
    expected_idx = (
        int.from_bytes(hashlib.sha256(b"wf-00042").digest()[:8], "big")
        % len(TRIGGER_OPENER_FAMILIES["webhook"])
    )
    fam, _ = assign_opener_family("wf-00042", wf_hook)
    assert fam == TRIGGER_OPENER_FAMILIES["webhook"][expected_idx]

    # Never assigns schedule_first to any non-schedule workflow:
    for i in range(50):
        f_hook, _ = assign_opener_family(f"wf-{i:05d}", wf_hook)
        assert f_hook != "schedule_first"

    # Assigns schedule_first among schedule workflows:
    sched_fams = {assign_opener_family(f"wf-{i:05d}", wf_sched)[0] for i in range(30)}
    assert "schedule_first" in sched_fams

    # Family-level validator catches opener mismatch AND trigger-incompatible opener:
    bad_mismatch = {
        "concise_request": (
            "When a webhook arrives, forward the payload summary to Slack."
        ),
        "detailed_request": (
            "Set up an automation that listens for incoming webhook payloads and "
            "immediately posts a clean formatted summary message into Slack."
        ),
    }
    errs, _ = validate_nl_pair(bad_mismatch, wf_hook, expected_opener="build")
    assert any("opener_family_mismatch" in e for e in errs)

    bad_trigger = {
        "concise_request": (
            "When a webhook arrives, forward the payload summary to Slack."
        ),
        "detailed_request": (
            "Every day at 09:00, wait for incoming webhook payloads and forward a "
            "clean formatted summary message directly into the team Slack channel."
        ),
    }
    errs2, _ = validate_nl_pair(bad_trigger, wf_hook)
    assert any("trigger_incompatible_opener" in e for e in errs2)


def test_prompt_static_system_scrubbed_overview_opener_and_retry_hint():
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
    ov_part = m1[1]["content"].split("\n\nOpener style", 1)[0]
    assert len(ov_part) <= MAX_OVERVIEW_CHARS
    assert "Opener style (" in m1[1]["content"]
    assert "Correction required" in m2[1]["content"]


def test_validate_narrowed_doc_voice_plural_leaks_and_neo4j_negative():
    wf = {
        "active": False,
        "nodes": [
            _node("Hook", "n8n-nodes-base.webhook"),
            _node("Send", "n8n-nodes-base.httpRequest", {"method": "POST"}),
        ],
        "connections": {"Hook": {"main": [[_edge("Send")]]}},
    }

    # Natural mid-sentence "the workflow" AND domain term "video and topic nodes" PASS!
    good_pair = {
        "concise_request": (
            "When a webhook arrives, upsert video and topic nodes into Neo4j."
        ),
        "detailed_request": (
            "Build an automation that starts the workflow on an incoming webhook, "
            "extracts metadata from the payload, and sends an HTTP POST request to "
            "upsert video and topic nodes into Neo4j cleanly."
        ),
    }
    errs, cov = validate_nl_pair(good_pair, wf, expected_opener="build")
    assert errs == [] and cov == 1.0

    # Leading doc-voice, plural leaks, UI clicks, disconnected, markdown, meta-terms:
    bad_pair = {
        "concise_request": (
            "The workflow runs when clicking 'Test workflow' with **code nodes**."
        ),
        "detailed_request": (
            "## Overview\nThis workflow automates tasks using configuration nodes, "
            "HTTP request nodes, and disconnected nodes from the graph digest and "
            "AI attachments while sending POST updates."
        ),
    }
    bad_errs, _ = validate_nl_pair(bad_pair, wf)
    joined = " | ".join(bad_errs)
    assert "documentation_voice" in joined
    assert "leaked_internal_node_phrase" in joined
    assert "leaked_ui_button_click" in joined
    assert "leaked_disconnected_or_disabled" in joined
    assert "leaked_digest_meta_term" in joined
    assert "markdown_bold" in joined
    assert "markdown_heading" in joined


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
    pair_generic = {
        "concise_request": (
            "When a webhook arrives, summarize the payload with an AI assistant "
            "and notify me."
        ),
        "detailed_request": (
            "When a webhook request comes in, pass the incoming payload to an "
            "LLM assistant to generate a concise summary and send the resulting "
            "notification to the team right away."
        ),
    }
    errors, cov = validate_nl_pair(pair_generic, wf)
    assert cov == 0.0
    assert any("low_structural_coverage" in e and "Google Gemini" in e for e in errors)


def test_structured_decoding_kwargs_msgspec_034_compat():
    # Simulate vLLM 0.34.0 msgspec.Struct (*args, **kwargs signature).
    class _MsgspecStructuredSP:
        def __init__(self, *args: Any, **kwargs: Any):
            if "structured_outputs" not in kwargs or "max_tokens" in kwargs:
                raise TypeError("unexpected kwargs")

    mod_new = types.SimpleNamespace(
        StructuredOutputsParams=lambda *, json: ("structured", json),
    )
    kw_new = _build_structured_decoding_kwargs(_MsgspecStructuredSP, mod_new)
    assert kw_new == {"structured_outputs": ("structured", NL_PAIR_JSON_SCHEMA)}

    # Fallback to GuidedDecodingParams when structured_outputs raises TypeError:
    class _MsgspecGuidedSP:
        def __init__(self, *args: Any, **kwargs: Any):
            if "guided_decoding" not in kwargs or "max_tokens" in kwargs:
                raise TypeError("structured_outputs unsupported")

    mod_both = types.SimpleNamespace(
        StructuredOutputsParams=lambda *, json: ("structured", json),
        GuidedDecodingParams=lambda *, json: ("guided", json),
    )
    kw_old = _build_structured_decoding_kwargs(_MsgspecGuidedSP, mod_both)
    assert kw_old == {"guided_decoding": ("guided", NL_PAIR_JSON_SCHEMA)}


# ---------------------------------------------------------------------------
# Section 4: Runner, Resume, Manifest, Loader, Stratification & CLI Tests
# ---------------------------------------------------------------------------


def test_strip_thinking_blocks():
    raw = (
        "<think>\nReasoning...\n</think>\n"
        '{"concise_request": "a", "detailed_request": "b"}'
    )
    assert json.loads(strip_thinking_blocks(raw))["concise_request"] == "a"


def test_process_records_retries_resume_manifest_and_input_guard(tmp_path: Path):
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

    # Input overwrite protection guard:
    input_file = tmp_path / "clean_workflows.jsonl"
    with pytest.raises(ValueError, match="overwrite input file"):
        process_records(
            [r1],
            lambda b, a: [],
            output_path=input_file,
            input_path=input_file,
            model_name="Qwen/Qwen3-14B",
        )

    def _valid_for(rid: str, *, escape_sep: bool = False) -> str:
        fam, _ = assign_opener_family(rid, wf)
        starts = {
            "schedule_first": (
                "Every day on a schedule, read all pending rows from Google Sheets "
                "and post a formatted status summary message to Slack for the team."
            ),
            "create": (
                "Create an automation that runs on a recurring schedule to read "
                "pending rows from Google Sheets and post a summary message to Slack."
            ),
            "build": (
                "Build a flow that runs on a recurring schedule to read pending "
                "rows from Google Sheets and post a summary message to Slack."
            ),
            "i_need": (
                "I need an automation that runs on a recurring schedule to read "
                "pending rows from Google Sheets and post a summary message to Slack."
            ),
            "automatically": (
                "Automatically read the latest pending rows from Google Sheets on "
                "a recurring schedule and post a formatted summary message to Slack."
            ),
            "set_up": (
                "Set up an automation that runs on a recurring schedule to read "
                "pending rows from Google Sheets and post a summary message to Slack."
            ),
        }
        detailed = starts[fam]
        if escape_sep:
            detailed = detailed.replace(" to Slack", "\u2028to Slack")
        return json.dumps(
            {
                "concise_request": (
                    "On a schedule, read rows from Google Sheets and post updates "
                    "to Slack."
                ),
                "detailed_request": detailed,
            },
            ensure_ascii=False,
        )

    def mock_run1(
        batch: list[list[dict[str, str]]],
        attempt: int,
    ) -> list[GenerationResult]:
        if attempt == 0:
            return [
                GenerationResult(
                    f"<think>ok</think>{_valid_for('wf-00001', escape_sep=True)}",
                    "stop",
                ),
                GenerationResult('{"concise_request": "cut off...', "length"),
            ]
        return [GenerationResult("{bad json", "stop") for _ in batch]

    out_path = tmp_path / "pairs" / "nl_pairs.jsonl"
    failed_path = out_path.with_name("nl_pairs_failed.csv")
    manifest_path = out_path.with_name("generation_manifest.json")

    stats1 = process_records(
        [r1, r2],
        mock_run1,
        output_path=out_path,
        model_name="Qwen/Qwen3-14B",
        chunk_size=10,
        max_retries=1,
    )
    assert stats1["succeeded"] == 1 and stats1["failed"] == 1
    assert manifest_path.is_file()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["model_id"] == "Qwen/Qwen3-14B"
    assert "expected_opener_distribution" in manifest
    assert "actual_opener_distribution" in manifest
    assert "\u2028" not in out_path.read_text(encoding="utf-8")

    # Resume: skip wf-00001, retry wf-00002 -> succeeds & clears failed CSV!
    stats2 = process_records(
        [r1, r2],
        lambda batch, _a: [
            GenerationResult(_valid_for("wf-00002"), "stop") for _ in batch
        ],
        output_path=out_path,
        model_name="Qwen/Qwen3-14B",
        chunk_size=10,
        max_retries=1,
    )
    assert stats2["skipped_existing"] == 1 and stats2["succeeded"] == 1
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
    p.write_text(json.dumps(good) + "\n{bad\n", encoding="utf-8")
    recs, malformed = load_clean_workflows(p)
    assert len(recs) == 1 and malformed == 1

    dup = tmp_path / "dup.jsonl"
    dup.write_text(json.dumps(good) + "\n" + json.dumps(good) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate workflow id"):
        load_clean_workflows(dup)


def test_cli_ids_file_pin_ids_show_ids_and_no_vllm_import(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
):
    wf = _sample_branching_ai_workflow()
    inp = tmp_path / "clean.jsonl"
    recs = [
        _make_record("wf-00001", wf),
        _make_record("wf-00002", wf, source_type="sticky_notes"),
        _make_record("wf-06321", wf),
    ]
    inp.write_text("\n".join(json.dumps(r) for r in recs) + "\n", encoding="utf-8")

    ids_file = tmp_path / "ids.txt"
    ids_file.write_text("# comment\nwf-00001\nwf-06321\n", encoding="utf-8")

    rc = main(
        [
            "--input",
            str(inp),
            "--ids-file",
            str(ids_file),
            "--limit",
            "2",
            "--stratified",
            "--pin-ids",
            "wf-06321,wf-00001",
            "--show-ids",
            "wf-00001,wf-06321",
            "--dry-run",
        ]
    )
    assert rc == 0
    assert "vllm" not in sys.modules
    out = capsys.readouterr().out
    assert "Static System Prompt (shown once)" in out
    assert "==================== wf-00001 ====================" in out
    assert "==================== wf-06321 ====================" in out
    assert "Assigned opener family:" in out
    assert "pinned=['wf-06321', 'wf-00001']" in out


def test_select_stratified_records_deterministic_and_unique():
    simple_wf = {
        "active": False,
        "nodes": [
            _node("T", "n8n-nodes-base.manualTrigger"),
            _node("S", "n8n-nodes-base.slack"),
        ],
        "connections": {"T": {"main": [[_edge("S")]]}},
    }
    branch_wf = _sample_branching_ai_workflow()
    records = [_make_record("wf-00001", branch_wf), _make_record("wf-06321", simple_wf)]
    for i in range(2, 20):
        records.append(_make_record(f"wf-{i:05d}", simple_wf if i % 2 else branch_wf))

    s1, rep1 = select_stratified_records(records, limit=10, seed=42)
    s2, rep2 = select_stratified_records(records, limit=10, seed=42)
    ids = [r["id"] for r in s1]
    assert ids == [r["id"] for r in s2]
    assert len(ids) == 10 and len(set(ids)) == 10
    assert "wf-00001" in ids and "wf-06321" in ids
    assert rep1 == rep2
