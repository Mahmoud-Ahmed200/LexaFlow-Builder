"""Independent examples for the Phase 1 analysis definitions."""

from test_prepare import workflow

from builder.analysis import (
    accumulate,
    category,
    complexity,
    new_distribution,
    operation,
    runtime_requirements,
)
from builder.prepare import graph_stats
from builder.validator import validate


def test_node_specific_operation_selectors_and_unknown_defaults():
    node = workflow()["nodes"][0]
    node.update(type="n8n-nodes-base.httpRequest", parameters={"method": "POST"})
    assert operation(node).endswith("method=POST")
    node["parameters"] = {"method": "={{ $json.method }}"}
    assert operation(node).endswith("method=<dynamic>")
    node["parameters"] = {}
    assert operation(node).endswith("method=<unrecorded>")
    node["type"] = "custom.any"
    assert operation(node) == "custom.any | <node_specific_default_unresolved>"
    node.update(
        type="n8n-nodes-base.gmail",
        parameters={"resource": "message", "operation": "send"},
    )
    assert operation(node).endswith("resource=message, operation=send")


def test_multi_output_reconvergence_is_a_branch_not_fanout():
    w = workflow()
    edge = dict(node="N1", type="main", index=0)
    w["connections"] = {"N0": {"main": [[edge], [edge]]}}
    stats = graph_stats(w, validate(w))
    assert stats["branching"] and stats["multi_output"] and not stats["fanout"]
    assert not stats["cycle"]


def test_loop_presence_cycle_and_disabled_state_are_separate():
    w = workflow()
    w["nodes"][1]["type"] = "n8n-nodes-base.splitInBatches"
    w["nodes"][1]["disabled"] = True
    stats = graph_stats(w, validate(w))
    assert stats["loop_nodes"] == 1 and stats["enabled_loop_nodes"] == 0
    assert not stats["cycle"] and complexity(stats) == "complex"
    w["nodes"][1]["type"] = "n8n-nodes-base.set"
    w["connections"]["N1"] = {"main": [[dict(node="N0", type="main", index=0)]]}
    stats = graph_stats(w, validate(w))
    assert stats["cycle"] and stats["loop_nodes"] == 0


def test_connected_patterns_differ_from_cooccurrence_and_count_workflows():
    w = workflow()
    w["connections"] = {
        "N0": {"main": [[dict(node="N1", type="main", index=0)]]},
        "N1": {"main": [[dict(node="N2", type="main", index=0)]]},
    }
    dist = new_distribution()
    result = validate(w)
    accumulate(dist, w, graph_stats(w, result), result)
    assert sum(dist["subgraphs"].values()) == 1
    assert sum(dist["operations"].values()) == 3
    assert sum(dist["operation_workflows"].values()) == 1
    assert dist["complexity"] == {"simple": 1}
    assert dist["categories"] == {"transformation": 1}
    w["connections"] = {}
    disconnected = new_distribution()
    result = validate(w)
    accumulate(disconnected, w, graph_stats(w, result), result)
    assert not disconnected["subgraphs"]
    assert disconnected["complexity"] == {"intermediate": 1}


def test_runtime_identifiers_without_secret_values():
    w = workflow()
    w["nodes"][0].update(
        type="custom-package.task",
        credentials={"serviceApi": {"id": "PRIVATE"}},
        parameters={
            "jsCode": (
                "const x = require ('axios'); const a = $env.TOKEN; "
                "const b = $vars['DOMAIN'];"
            )
        },
    )
    deps = runtime_requirements(w)
    assert deps["credential_types"] == ["serviceApi"]
    assert deps["packages"] == ["custom-package"]
    assert deps["environment"] == ["TOKEN"]
    assert deps["variables"] == ["DOMAIN"]
    assert deps["code_modules"] == ["axios"]
    assert "PRIVATE" not in str(deps)
    assert category("custom-package.task") == "community_or_unclassified"
