"""Public-contract tests for the frozen, group-disjoint dataset split."""

from __future__ import annotations

import csv
import hashlib
import json
import os
import random
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pytest

from builder.analyze import node_operation
from builder.split import allocate_groups, build_splits

SPLITS = ("train", "validation", "test")
TIERS = ("simple", "intermediate", "complex")
RATIOS = (0.8, 0.1, 0.1)
PROJECT = Path(__file__).resolve().parent.parent


def _jsonl(path, rows):
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )


def _read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def _csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def _read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _action(operation, name="Action", kind="slack"):
    return {
        "name": name,
        "type": f"n8n-nodes-base.{kind}",
        "typeVersion": 1,
        "parameters": {"resource": "message", "operation": operation},
    }


def _workflow(operations=("post",)):
    nodes = [
        {"name": "Start", "type": "n8n-nodes-base.manualTrigger",
         "typeVersion": 1, "parameters": {}},
        *[_action(op, f"Action-{i}") for i, op in enumerate(operations)],
    ]
    return {
        "active": False,
        "settings": {"executionOrder": "v1"},
        "nodes": nodes,
        "connections": {
            left["name"]: {"main": [[
                {"node": right["name"], "type": "main", "index": 0}
            ]]}
            for left, right in zip(nodes, nodes[1:], strict=False)
        },
    }


def _write_inputs(path, pairs, sources, groups, eligibility, changes=()):
    path.mkdir(parents=True, exist_ok=True)
    _jsonl(path / "nl_pairs_ready.jsonl", pairs)
    _jsonl(path / "eligible_workflows.jsonl", sources)
    _csv(path / "split_groups.csv", ["id", "cluster_id", "split_group_id"], groups)
    _csv(path / "eligibility.csv", [
        "id", "cluster_id", "split_group_id", "status", "reasons", "complexity",
        "concise_tokens", "detailed_tokens", "max_tokens",
    ], eligibility)
    _csv(path / "pair_changes.csv", [
        "id", "field", "before", "after", "reason", "evidence",
    ], changes)
    filenames = (
        "nl_pairs_ready.jsonl", "eligible_workflows.jsonl", "split_groups.csv",
        "eligibility.csv", "pair_changes.csv",
    )
    manifest = {
        "status": "ready_for_group_split",
        "counts": {"ready_pairs": len(pairs), "source_workflows": len(groups)},
        "output_sha256": {
            name: hashlib.sha256((path / name).read_bytes()).hexdigest()
            for name in filenames
        },
    }
    (path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")


def _fixture(tmp_path, count=30):
    pairs, sources, groups, eligibility = [], [], [], []
    for i in range(count):
        rid, cluster, group = f"wf-{i:05d}", f"c-{i:05d}", f"g-{i:05d}"
        structure = f"{i + 1:064x}"  # Frozen metadata, not recomputed by splitting.
        sources.append({
            "id": rid, "cluster_id": cluster, "structure_hash": structure,
            "source_file": f"fixture/{rid}.json", "source_sha256": "a" * 64,
            "overview": {"title": f"Fixture {i}", "source_type": "readme"},
            "workflow": _workflow(),
        })
        pairs.append({
            "id": rid, "cluster_id": cluster, "structure_hash": structure,
            "concise_request": f"Post the result for account {i} to Slack.",
            "detailed_request": f"Manually send account {i}'s result to Slack: café.",
            "model": "fixture-teacher", "retries": i % 2,
            "structural_coverage": 1.0,
        })
        groups.append({"id": rid, "cluster_id": cluster, "split_group_id": group})
        eligibility.append({
            **groups[-1], "status": "ready", "reasons": "",
            "complexity": TIERS[i % 3], "concise_tokens": 100 + i,
            "detailed_tokens": 120 + i, "max_tokens": 120 + i,
        })
    path = tmp_path / "prepared"
    _write_inputs(path, pairs, sources, groups, eligibility)
    return path, pairs, sources, groups, eligibility


def _allocation_rows(sources, eligibility):
    by_id = {row["id"]: row for row in eligibility}
    return [
        {**{key: row[key] for key in ("id", "cluster_id", "structure_hash")},
         "split_group_id": by_id[row["id"]]["split_group_id"],
         "complexity": by_id[row["id"]]["complexity"]}
        for row in sources
    ]


def test_allocation_reproducible_balanced_and_seed_sensitive(tmp_path):
    _, _, sources, _, eligibility = _fixture(tmp_path, count=90)
    rows = _allocation_rows(sources, eligibility)
    original = json.dumps(rows, sort_keys=True)
    assignment = allocate_groups(rows, ratios=RATIOS, seed=42)
    shuffled = list(rows)
    random.Random(7).shuffle(shuffled)
    assert allocate_groups(shuffled, ratios=RATIOS, seed=42) == assignment
    assert allocate_groups(list(reversed(rows)), seed=42) == assignment
    assert allocate_groups(rows, seed=43) != assignment
    assert json.dumps(rows, sort_keys=True) == original
    assert set(assignment) == {row["split_group_id"] for row in rows}
    assert set(assignment.values()) == set(SPLITS)
    counts = Counter(assignment[row["split_group_id"]] for row in rows)
    for split, ratio in zip(SPLITS, RATIOS, strict=True):
        assert abs(counts[split] - len(rows) * ratio) <= 2
        for tier in TIERS:
            actual = sum(row["complexity"] == tier
                         and assignment[row["split_group_id"]] == split for row in rows)
            assert abs(actual - 30 * ratio) <= 1


def test_build_preserves_pairs_targets_and_full_corpus_bridge_groups(tmp_path):
    path, pairs, sources, groups, eligibility = _fixture(tmp_path)
    # The first pair shares a cluster, the second a structure identity. The third
    # is linked only through the supplied full-corpus map and its held bridge.
    sources[1]["cluster_id"] = sources[0]["cluster_id"]
    sources[3]["structure_hash"] = sources[2]["structure_hash"]
    for left, right in ((0, 1), (2, 3), (4, 5)):
        groups[right]["split_group_id"] = groups[left]["split_group_id"]
    for pair, source, group, row in zip(
        pairs, sources, groups, eligibility, strict=True
    ):
        pair.update({key: source[key] for key in ("cluster_id", "structure_hash")})
        group["cluster_id"] = source["cluster_id"]
        row.update(group)
    bridge = {"id": "wf-held-bridge", "cluster_id": sources[4]["cluster_id"],
              "split_group_id": groups[4]["split_group_id"]}
    groups.append(bridge)
    eligibility.append({
        **bridge, "status": "held", "reasons": "review_hold", "complexity": "simple",
        "concise_tokens": "", "detailed_tokens": "", "max_tokens": "",
    })
    _write_inputs(path, pairs, sources, groups, eligibility)
    before = {file.name: file.read_bytes() for file in path.iterdir()}
    output = tmp_path / "split"
    manifest = build_splits(path, output, ratios=RATIOS, seed=42)
    assert before == {file.name: file.read_bytes() for file in path.iterdir()}
    assert json.loads((output / "manifest.json").read_text()) == manifest
    assert (output / "report.md").is_file()
    assignments = _read_csv(output / "assignments.csv")
    assigned = {row["id"]: row for row in assignments}
    expected_ids = {row["id"] for row in pairs}
    assert len(assignments) == len(expected_ids) and set(assigned) == expected_ids
    expected_pairs = {row["id"]: row for row in pairs}
    expected_sources = {row["id"]: row for row in sources}
    group_by_id = {row["id"]: row["split_group_id"] for row in groups}
    seen = set()
    identity_splits = {key: defaultdict(set) for key in (
        "split_group_id", "cluster_id", "structure_hash",
    )}
    for split in SPLITS:
        split_pairs = _read_jsonl(output / split / "pairs.jsonl")
        split_sources = _read_jsonl(output / split / "workflows.jsonl")
        ids = {row["id"] for row in split_pairs}
        assert ids and ids.isdisjoint(seen)
        seen.update(ids)
        assert len(split_pairs) == len(ids) == len(split_sources)
        assert {row["id"]: row for row in split_pairs} == {
            rid: expected_pairs[rid] for rid in ids
        }
        assert {row["id"]: row for row in split_sources} == {
            rid: expected_sources[rid] for rid in ids
        }
        for rid in ids:
            assert assigned[rid]["split"] == split
            assert assigned[rid]["split_group_id"] == group_by_id[rid]
            for key in identity_splits:
                value = (group_by_id[rid] if key == "split_group_id"
                         else expected_sources[rid][key])
                identity_splits[key][value].add(split)
    assert seen == expected_ids and bridge["id"] not in seen
    assert all(len(splits) == 1 for values in identity_splits.values()
               for splits in values.values())
    assert assigned[sources[4]["id"]]["split"] == assigned[sources[5]["id"]]["split"]
    assert manifest["total"]["workflows"] == len(pairs)
    assert manifest["total"]["pair_variants"] == 2 * len(pairs)
    assert all(value == 0 for value in manifest["overlap_checks"].values())


@pytest.mark.parametrize("corruption", [
    "missing_target", "duplicate_pair", "duplicate_target", "pair_identity",
    "cluster_crosses_groups", "structure_crosses_groups", "checksum",
])
def test_invalid_frozen_inputs_rejected_before_output(tmp_path, corruption):
    path, pairs, sources, groups, eligibility = _fixture(tmp_path, count=12)
    if corruption == "missing_target":
        sources.pop()
    elif corruption == "duplicate_pair":
        pairs.append(dict(pairs[0]))
    elif corruption == "duplicate_target":
        sources.append(dict(sources[0]))
    elif corruption == "pair_identity":
        pairs[0]["cluster_id"] = "incorrect-cluster"
    elif corruption == "cluster_crosses_groups":
        for row in (pairs[1], sources[1], groups[1], eligibility[1]):
            row["cluster_id"] = sources[0]["cluster_id"]
    elif corruption == "structure_crosses_groups":
        pairs[1]["structure_hash"] = sources[0]["structure_hash"]
        sources[1]["structure_hash"] = sources[0]["structure_hash"]
    if corruption == "checksum":
        pairs[0]["detailed_request"] += " Altered after freezing."
        _jsonl(path / "nl_pairs_ready.jsonl", pairs)
    else:
        _write_inputs(path, pairs, sources, groups, eligibility)
    output = tmp_path / "must-not-exist"
    with pytest.raises(ValueError):
        build_splits(path, output)
    assert not output.exists()


def test_existing_output_is_not_clobbered(tmp_path):
    path, *_ = _fixture(tmp_path)
    output = tmp_path / "existing"
    output.mkdir()
    sentinel = output / "keep.txt"
    sentinel.write_bytes(b"previous split artifacts")
    with pytest.raises(ValueError):
        build_splits(path, output)
    assert list(output.iterdir()) == [sentinel]
    assert sentinel.read_bytes() == b"previous split artifacts"


@pytest.mark.parametrize("ratios", [(0.8, 0.1), (0.8, 0.1, 0.2), (0.8, 0.2, 0)])
def test_invalid_ratios_rejected(tmp_path, ratios):
    _, _, sources, _, eligibility = _fixture(tmp_path, count=6)
    with pytest.raises(ValueError):
        allocate_groups(_allocation_rows(sources, eligibility), ratios=ratios)


def test_fewer_than_three_groups_rejected(tmp_path):
    _, _, sources, _, eligibility = _fixture(tmp_path, count=2)
    with pytest.raises(ValueError):
        allocate_groups(_allocation_rows(sources, eligibility))


def test_challenges_use_training_workflow_frequencies_and_type_sets(tmp_path):
    path, pairs, sources, groups, eligibility = _fixture(tmp_path)
    assignment = allocate_groups(_allocation_rows(sources, eligibility), seed=42)
    train = [i for i, group in enumerate(groups)
             if assignment[group["split_group_id"]] == "train"]
    held_out = [i for i, group in enumerate(groups)
                if assignment[group["split_group_id"]] != "train"]
    assert len(train) >= 12 and len(held_out) >= 3
    known, novel, unresolved = held_out[:3]
    for i, source in enumerate(sources):
        operations = ["post"]
        if i in train[:5]:
            operations += ["reply", "reply"]  # Five workflows, ten nodes.
        if i == train[5]:
            operations.append("get")
        if i in train[6:12]:
            operations.append("update")
        if i in held_out and i != unresolved:
            operations.append("archive")  # Never seen in training.
        if i == known:
            operations += ["reply", "get", "update"]
        source["workflow"] = _workflow(operations)
    sources[known]["workflow"]["nodes"].reverse()
    for i, node in (
        (novel, _action("send", name="Extra", kind="gmail")),
        (unresolved, {"name": "Extra", "type": "n8n-nodes-base.httpRequest",
                      "typeVersion": 1, "parameters": {}}),
    ):
        workflow = sources[i]["workflow"]
        last = workflow["nodes"][-1]["name"]
        workflow["nodes"].append(node)
        workflow["connections"][last] = {
            "main": [[{"node": "Extra", "type": "main", "index": 0}]]
        }
    _write_inputs(path, pairs, sources, groups, eligibility)
    output = tmp_path / "challenges"
    build_splits(path, output, seed=42)
    challenges = {row["id"]: row for row in _read_csv(output / "challenges.csv")}
    row = challenges[sources[known]["id"]]
    assert row["rare_operation"] == row["unseen_operation"] == "1"
    assert set(json.loads(row["rare_operation_labels"])) == {
        node_operation(_action("reply")), node_operation(_action("get")),
    }
    assert json.loads(row["unseen_operation_labels"]) == [
        node_operation(_action("archive"))
    ]
    assert row["unseen_node_combination"] == "0"  # Same set, changed order/counts.
    assert challenges[sources[novel]["id"]]["unseen_node_combination"] == "1"
    unknown = challenges[sources[unresolved]["id"]]
    assert unknown["unresolved_operation"] == "1"
    assert unknown["rare_operation"] == unknown["unseen_operation"] == "0"
    assert json.loads(unknown["unseen_operation_labels"]) == []


def test_cli_runs_without_model_imports(tmp_path):
    path, *_ = _fixture(tmp_path, count=12)
    output = tmp_path / "cli-split"
    env = {**os.environ, "PYTHONPATH": (
        str(PROJECT / "src") + os.pathsep + os.environ.get("PYTHONPATH", "")
    )}
    result = subprocess.run([
        sys.executable, "-X", "importtime", "-m", "builder.split",
        "--input", str(path), "--output", str(output),
        "--seed", "42", "--ratios", "0.8", "0.1", "0.1",
    ], cwd=PROJECT, env=env, capture_output=True, text=True, check=True)
    manifest = json.loads((output / "manifest.json").read_text())
    assert manifest["seed"] == 42 and manifest["total"]["workflows"] == 12
    assert manifest["ratios"] == dict(zip(SPLITS, RATIOS, strict=True))
    assert not re.search(r"\b(?:torch|transformers|peft|bitsandbytes)(?:\.|\s|$)",
                         result.stderr)
