"""Exercise pre-split preparation without loading a real model/tokenizer."""

from __future__ import annotations

import csv
import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from builder.dedup import compute_structure_hash

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "prepare_presplit.py"
SPEC = importlib.util.spec_from_file_location("prepare_presplit", SCRIPT)
assert SPEC and SPEC.loader
prep = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(prep)


def _node(name, kind, parameters=None, **kwargs):
    return {"name": name, "type": f"n8n-nodes-base.{kind}", "typeVersion": 1,
            "parameters": parameters or {}, **kwargs}


def _edge(name):
    return {"node": name, "type": "main", "index": 0}


def _workflow(trigger="manualTrigger"):
    return {
        "active": False,
        "nodes": [_node("Start", trigger),
                  _node("Fetch", "httpRequest", {"url": "<API_URL>"})],
        "connections": {"Start": {"main": [[_edge("Fetch")]]}},
    }


def _inputs(tmp_path, workflows, failed=()):
    sources, pairs = [], []
    for idx, workflow in enumerate(workflows, 1):
        rid = f"wf-{idx:05d}"
        record = {"id": rid, "cluster_id": "c-frozen",
                  "structure_hash": compute_structure_hash(workflow),
                  "source_file": f"{rid}.json", "workflow": workflow}
        sources.append(record)
        if rid not in failed:
            pairs.append({"id": rid, "cluster_id": record["cluster_id"],
                          "structure_hash": record["structure_hash"],
                          "concise_request": "Manually fetch data.",
                          "detailed_request": "Run manually to fetch API data.",
                          "structural_coverage": 0.9, "retries": 0,
                          "model": "original"})
    clean, pair_path, failed_path, decisions = (
        tmp_path / name
        for name in ("clean.jsonl", "pairs.jsonl", "failed.csv", "review.json")
    )
    prep.write_jsonl(clean, sources)
    prep.write_jsonl(pair_path, pairs)
    prep.write_csv(failed_path, ["id", "cluster_id"], [
        {"id": rid, "cluster_id": "c-frozen"} for rid in failed
    ])
    review = {"input_sha256": prep.sha256(pair_path),
              "source_workflows_sha256": prep.sha256(clean),
              "evidence_scope": "Small target-grounded test fixture", "decisions": []}
    decisions.write_text(json.dumps(review), encoding="utf-8")
    return (clean, pair_path, failed_path, decisions), sources, pairs, review


def _edit(pair, field, after):
    return {"id": pair["id"], "action": "edit", "reason": "Match the target trigger",
            "evidence": "Target trigger inspected", "edits": {
                field: {"before": pair[field], "after": after}}}


def _csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def test_preparation_holds_known_bad_targets_and_preserves_source_identity(tmp_path):
    valid, skeleton, missing, disabled, hidden, held, child, failed = (
        _workflow() for _ in range(8)
    )
    for node in skeleton["nodes"]:
        node["parameters"] = {}
    missing["nodes"][1]["parameters"]["url"] = "={{ $('Missing').item.json.url }}"
    disabled["nodes"].insert(1, _node("Bypass", "set", {"value": 1}, disabled=True))
    disabled["connections"] = {
        "Start": {"main": [[_edge("Bypass")]]},
        "Bypass": {"main": [[_edge("Fetch")]]},
    }
    hidden["nodes"].append(_node("Unreachable", "set", {"value": 1}))
    hidden["connections"]["Unreachable"] = {"main": [[_edge("Fetch")]]}
    child["nodes"][0]["type"] = "n8n-nodes-base.executeWorkflowTrigger"
    paths, sources, pairs, review = _inputs(
        tmp_path, [valid, skeleton, missing, disabled, hidden, held, child, failed],
        failed=("wf-00008",),
    )
    review["decisions"] = [
        _edit(pairs[0], "concise_request", "Manually fetch API data."),
        _edit(pairs[1], "concise_request", "Edit must not survive the skeleton hold."),
        {"id": "wf-00006", "action": "hold", "reason": "Unresolved review issue",
         "evidence": "Fixture review", "edits": {}},
        {"id": "wf-00007", "action": "edit", "reason": "Match subworkflow trigger",
         "evidence": "executeWorkflowTrigger in target", "edits": {
             field: {"before": pairs[6][field],
                     "after": "When called as a subworkflow, fetch for manual review."}
             for field in prep.TEXT_FIELDS}},
    ]
    paths[3].write_text(json.dumps(review), encoding="utf-8")
    before = {path: path.read_bytes() for path in paths}
    output = tmp_path / "prepared"
    manifest = prep.prepare_presplit(*paths, "stub", output, 100,
                                    count_tokens=lambda request, answer: 100)
    assert all(path.read_bytes() == content for path, content in before.items())
    ready = prep.read_jsonl(output / "nl_pairs_ready.jsonl")
    assert [row["id"] for row in ready] == ["wf-00001", "wf-00007"]
    assert ready[0] == {**pairs[0], "concise_request": "Manually fetch API data."}
    assert prep.read_jsonl(output / "eligible_workflows.jsonl") == [
        sources[0], sources[6]]
    assert prep.read_jsonl(output / "held_pairs.jsonl") == pairs[1:6]
    eligibility = {row["id"]: row for row in _csv(output / "eligibility.csv")}
    for rid, reason in [("wf-00002", "all_parameters_empty"),
                        ("wf-00003", "active_missing_literal_reference"),
                        ("wf-00004", "disabled_digest_changed"),
                        ("wf-00005", "enabled_actions_outside_digest"),
                        ("wf-00006", "review_hold"),
                        ("wf-00008", "generation_failed")]:
        assert reason in eligibility[rid]["reasons"]
    groups = _csv(output / "split_groups.csv")
    assert len(groups) == 8 and len({row["split_group_id"] for row in groups}) == 1
    assert {row["cluster_id"] for row in groups} == {"c-frozen"}
    changes = _csv(output / "pair_changes.csv")
    assert len(changes) == 3 and {r["id"] for r in changes} == {"wf-00001", "wf-00007"}
    assert manifest["status"] == "ready_for_group_split"
    assert manifest["split_allocation_performed"] is False
    assert manifest["counts"]["ready_pairs"] == 2
    assert len(manifest["output_sha256"]) == 6
    assert all(prep.sha256(output / name) == digest
               for name, digest in manifest["output_sha256"].items())


@pytest.mark.parametrize("corruption", ["checksum", "before", "source_join"])
def test_invalid_review_or_join_fails_before_output(tmp_path, corruption):
    paths, _, pairs, review = _inputs(tmp_path, [_workflow()])
    review["decisions"] = [_edit(pairs[0], "concise_request", "Fetch API data.")]
    if corruption == "checksum":
        review["source_workflows_sha256"] = "wrong"
    elif corruption == "before":
        review["decisions"][0]["edits"]["concise_request"]["before"] = "wrong"
    else:
        pairs[0]["cluster_id"] = "wrong"
        prep.write_jsonl(paths[1], pairs)
        review["input_sha256"] = prep.sha256(paths[1])
    paths[3].write_text(json.dumps(review), encoding="utf-8")
    output = tmp_path / "must_not_exist"
    with pytest.raises(ValueError):
        prep.prepare_presplit(*paths, "stub", output, count_tokens=lambda r, a: 1)
    assert not output.exists()


def test_counts_both_complete_variants_and_holds_over_budget(tmp_path):
    paths, sources, pairs, _ = _inputs(tmp_path, [_workflow()])
    calls = []

    def count(request, answer):
        calls.append((request, answer))
        return 11 if request == pairs[0]["detailed_request"] else 10

    output = tmp_path / "over_budget"
    manifest = prep.prepare_presplit(*paths, "stub", output, 10, count_tokens=count)
    assert [call[0] for call in calls] == [pairs[0][f] for f in prep.TEXT_FIELDS]
    assert all(answer == json.dumps(sources[0]["workflow"], ensure_ascii=False,
                                    separators=(",", ":")) for _, answer in calls)
    row = _csv(output / "eligibility.csv")[0]
    assert row["max_tokens"] == "11" and row["reasons"] == "over_token_budget"
    assert prep.read_jsonl(output / "nl_pairs_ready.jsonl") == []
    assert prep.read_jsonl(output / "held_pairs.jsonl") == pairs
    assert manifest["tokenizer"]["fit_both_variants"] == {
        "4096": 1, "8192": 1, "16384": 1}


def test_static_scope_preserves_loops_unknown_actions_and_manual_review_wording():
    workflow = _workflow("executeWorkflowTrigger")
    pair = dict.fromkeys(prep.TEXT_FIELDS, "Manually fetch data.")
    assert "subworkflow_described_as_manual" in prep.static_reasons(workflow, pair)
    pair = dict.fromkeys(prep.TEXT_FIELDS, "When called, fetch data for manual review.")
    assert prep.static_reasons(workflow, pair) == []
    workflow["nodes"].append(_node("Schedule", "scheduleTrigger", {"interval": 1}))
    workflow["nodes"][1]["type"] = "community.customAction"
    workflow["connections"]["Schedule"] = {"main": [[_edge("Fetch")]]}
    workflow["connections"]["Fetch"] = {"main": [[_edge("Fetch")]]}
    assert prep.static_reasons(workflow, pair) == []
    workflow["nodes"].append(_node("Unconnected", "set", {"value": 1}))
    assert "triggerless_component" in prep.static_reasons(workflow, pair)


def test_tokenizer_uses_full_chat_without_thinking_or_generation_prompt(monkeypatch):
    observed = {}

    class StubTokenizer:
        def apply_chat_template(self, messages, **kwargs):
            observed.update(messages=messages, kwargs=kwargs)
            return [1, 2, 3]

    def load(reference, **kwargs):
        observed.update(reference=reference, load_kwargs=kwargs)
        return StubTokenizer()

    monkeypatch.setitem(sys.modules, "transformers", SimpleNamespace(
        AutoTokenizer=SimpleNamespace(from_pretrained=load)))
    assert prep.tokenizer_counter("local-tokenizer")("request", "{\"nodes\":[]}") == 3
    assert observed["reference"] == "local-tokenizer"
    assert observed["load_kwargs"] == {"trust_remote_code": False}
    assert observed["messages"] == [
        {"role": "system", "content": prep.SYSTEM_PROMPT},
        {"role": "user", "content": "request"},
        {"role": "assistant", "content": '{"nodes":[]}'},
    ]
    assert observed["kwargs"] == {"tokenize": True, "enable_thinking": False,
                                  "add_generation_prompt": False}
