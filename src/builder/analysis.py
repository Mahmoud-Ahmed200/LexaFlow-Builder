import itertools
import re
from collections import Counter

NOTE = "n8n-nodes-base.stickyNote"
LOOP = "n8n-nodes-base.splitInBatches"
CORE_GROUPS = {
    "trigger": {
        "manualTrigger",
        "scheduleTrigger",
        "cron",
        "webhook",
        "errorTrigger",
        "executeWorkflowTrigger",
        "formTrigger",
        "start",
    },
    "control_flow": {
        "if",
        "switch",
        "merge",
        "splitInBatches",
        "wait",
        "executeWorkflow",
        "stopAndError",
        "noOp",
        "filter",
        "limit",
    },
    "transformation": {
        "set",
        "splitOut",
        "aggregate",
        "sort",
        "removeDuplicates",
        "itemLists",
        "dateTime",
        "crypto",
        "html",
        "htmlExtract",
        "markdown",
        "xml",
        "compression",
        "renameKeys",
        "compareDatasets",
        "summarize",
        "executionData",
    },
    "code": {"code", "function", "functionItem", "executeCommand"},
    "http": {"httpRequest", "httpRequestTool", "respondToWebhook"},
    "files": {
        "readWriteFile",
        "readBinaryFile",
        "readBinaryFiles",
        "writeBinaryFile",
        "moveBinaryData",
        "convertToFile",
        "extractFromFile",
        "spreadsheetFile",
        "localFileTrigger",
        "ftp",
        "ssh",
    },
    "database": {"postgres", "mySql", "microsoftSql", "mongoDb", "redis", "sqlite"},
    "communication": {
        "gmail",
        "gmailTrigger",
        "slack",
        "slackTrigger",
        "telegram",
        "telegramTrigger",
        "discord",
        "emailSend",
        "emailReadImap",
        "microsoftOutlook",
        "whatsApp",
        "twilio",
    },
}
CORE = set.union(
    *(
        CORE_GROUPS[k]
        for k in ("trigger", "control_flow", "transformation", "code", "http", "files")
    )
)


def category(kind):
    if kind.startswith("@n8n/n8n-nodes-langchain."):
        return "ai"
    if not kind.startswith("n8n-nodes-base."):
        return "community_or_unclassified"
    short = kind.split(".", 1)[1]
    for group, names in CORE_GROUPS.items():
        if short in names:
            return group
    return "integration_other"


def operation(node):
    """Use explicit selectors; never guess version-specific missing defaults."""
    kind, params = node["type"], node["parameters"]
    short = kind.rsplit(".", 1)[-1]

    if not kind.startswith(("n8n-nodes-base.", "@n8n/n8n-nodes-langchain.")):
        short = "<custom>"  # same suffix does not establish the same semantics

    def selector(key):
        if key not in params:
            return f"{key}=<unrecorded>"
        value = params[key]
        if isinstance(value, str) and ("{{" in value or value.startswith("=")):
            value = "<dynamic>"
        elif not isinstance(value, (str, bool, int, float)):
            value = "<nonliteral>"
        elif not re.fullmatch(r"[A-Za-z0-9_.:/ -]{1,80}", str(value)):
            value = "<nonstandard>"
        return f"{key}={value}"

    keys = {
        "httpRequest": ("method",),
        "httpRequestTool": ("method",),
        "webhook": ("httpMethod", "responseMode"),
        "code": ("language", "mode"),
        "set": ("mode",),
        "switch": ("mode",),
        "merge": ("mode", "combineBy"),
        "executeWorkflow": ("source", "mode"),
        "wait": ("resume",),
        "respondToWebhook": ("respondWith",),
        "agent": ("agent",),
    }.get(short)
    if keys:
        label = ", ".join(selector(k) for k in keys)
    elif "operation" in params or "resource" in params:
        label = ", ".join(selector(k) for k in ("resource", "operation"))
    else:
        label = {
            "manualTrigger": "manual_trigger",
            "scheduleTrigger": "schedule_trigger",
            "cron": "schedule_trigger",
            "if": "condition_routing",
            "splitInBatches": "loop_over_items",
            "splitOut": "split_items",
            "function": "javascript_all_items",
            "functionItem": "javascript_each_item",
            "filter": "filter_items",
            "aggregate": "aggregate_items",
            "noOp": "pass_through",
            "executeCommand": "shell_command",
        }.get(short, "<node_specific_default_unresolved>")
    return f"{kind} | {label}"


def runtime_requirements(workflow):
    """Record identifiers/types, never credential IDs, URLs, or secret values."""
    result = {
        k: set()
        for k in (
            "credential_types",
            "integrations",
            "packages",
            "environment",
            "variables",
            "code_modules",
        )
    }
    for node in workflow["nodes"]:
        kind = node["type"]
        credentials = node.get("credentials")
        if isinstance(credentials, dict):
            result["credential_types"].update(credentials)
        short = kind.rsplit(".", 1)[-1]
        if (
            (short not in CORE or not kind.startswith("n8n-nodes-base."))
            and kind != NOTE
            or credentials
            or short.startswith("httpRequest")
        ):
            result["integrations"].add(kind)
        if not kind.startswith(("n8n-nodes-base.", "@n8n/n8n-nodes-langchain.")):
            result["packages"].add(kind.rsplit(".", 1)[0])
        for text in strings(node.get("parameters", {})):
            for marker, field in (("env", "environment"), ("vars", "variables")):
                result[field].update(
                    re.findall(
                        rf"\${marker}(?:\.([A-Za-z_]\w*)|\[['\"]([A-Za-z_]\w*)['\"]\])",
                        text,
                    )
                )
            result["code_modules"].update(
                re.findall(
                    r"(?:require\s*\(\s*|from\s+|import\s*\(?\s*)['\"]([@\w./-]+)['\"]",
                    text,
                )
            )
            result["code_modules"].update(
                re.findall(r"(?m)^\s*(?:from|import)\s+([A-Za-z_]\w*(?:\.\w+)*)", text)
            )
    for field in ("environment", "variables"):
        result[field] = {a or b for a, b in result[field]}
    return {k: sorted(v) for k, v in result.items()}


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


def complexity(stats):
    if (
        stats["length"] > 20
        or stats["cycle"]
        or stats["loop_nodes"]
        or stats["branch_nodes"] >= 3
    ):
        return "complex"
    if stats["length"] <= 5 and not stats["branching"] and stats["components"] == 1:
        return "simple"
    return "intermediate"


def subgraphs(workflow, validation):
    """Distinct typed/ported two-edge paths through three different non-note nodes."""

    def label(edge):
        return (
            f"{edge['source_type']}:{edge['output']}->"
            f"{edge['destination_type']}:{edge['input']}"
        )

    kinds = {n["name"]: n["type"] for n in workflow["nodes"] if n["type"] != NOTE}
    outgoing = {}
    for edge in validation["edges"]:
        if edge["source"] in kinds and edge["destination"] in kinds:
            outgoing.setdefault(edge["source"], []).append(edge)
    patterns = set()
    for a, edges in outgoing.items():
        for first in edges:
            b = first["destination"]
            for second in outgoing.get(b, []):
                c = second["destination"]
                if len({a, b, c}) == 3:
                    patterns.add(
                        f"{kinds[a]} [{label(first)}] {kinds[b]} "
                        f"[{label(second)}] {kinds[c]}"
                    )
    return patterns


def new_distribution():
    return {
        k: Counter()
        for k in (
            "nodes",
            "node_workflows",
            "operations",
            "operation_workflows",
            "pairs",
            "lengths",
            "patterns",
            "complexity",
            "categories",
            "category_complexity",
            "subgraphs",
            "loop_types",
            "branch_types",
        )
    }


def accumulate(distribution, workflow, stats, validation):
    nodes = [n for n in workflow["nodes"] if n["type"] != NOTE]
    kinds = {n["type"] for n in nodes}
    distribution["nodes"].update(n["type"] for n in nodes)
    distribution["node_workflows"].update(kinds)
    distribution["pairs"].update(
        " + ".join(p) for p in itertools.combinations(sorted(kinds), 2)
    )
    operations = [operation(n) for n in nodes]
    distribution["operations"].update(operations)
    distribution["operation_workflows"].update(set(operations))
    distribution["lengths"][str(stats["length"])] += 1
    distribution["patterns"].update(
        k
        for k in ("cycle", "branching", "merging", "fanout", "multi_output")
        if stats[k]
    )
    for label, present in (
        ("disconnected", stats["components"] > 1),
        ("disabled_nodes", stats["disabled"] > 0),
        ("loop_node", stats["loop_nodes"] > 0),
        ("enabled_loop_node", stats["enabled_loop_nodes"] > 0),
    ):
        if present:
            distribution["patterns"][label] += 1
    distribution["loop_types"].update(n["type"] for n in nodes if n["type"] == LOOP)
    distribution["branch_types"].update(
        n["type"]
        for n in nodes
        if n["type"] in {"n8n-nodes-base.if", "n8n-nodes-base.switch"}
    )
    level = complexity(stats)
    distribution["complexity"][level] += 1
    groups = {category(k) for k in kinds}
    distribution["categories"].update(groups)
    distribution["category_complexity"].update(f"{g} | {level}" for g in groups)
    distribution["subgraphs"].update(subgraphs(workflow, validation))
