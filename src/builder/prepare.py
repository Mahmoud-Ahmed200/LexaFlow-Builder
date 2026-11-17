import argparse
import base64
import binascii
import copy
import hashlib
import html
import json
import platform
import re
from collections import Counter, deque
from pathlib import Path

from builder.analysis import (
    LOOP,
    NOTE,
    accumulate,
    new_distribution,
    runtime_requirements,
)
from builder.jsonio import lossless_dumps, strict_loads
from builder.reader import read_files
from builder.validator import validate

REDACTED = "__REQUIRES_CONFIGURATION__"
SECRET_KEY = re.compile(
    r"^(?:password|passwd|secret|clientsecret|apikey|accesstoken|refreshtoken|"
    r"authorization|proxyauthorization|cookie|setcookie|privatekey|token|"
    r"xapikey|authkey|credential|credentials|phone|phonenumber|mobile)$",
    re.I,
)
PATTERNS = [
    (
        "private_key",
        re.compile(
            r"-----BEGIN [^-]*PRIVATE KEY-----.*?-----END [^-]*PRIVATE KEY-----", re.S
        ),
    ),
    (
        "provider_token",
        re.compile(
            r"\b(?:sk-(?:proj-)?[A-Za-z0-9_-]{16,}|AIza[A-Za-z0-9_-]{30,}|gh[pousr]_[A-Za-z0-9]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}|AKIA[A-Z0-9]{16})\b"
        ),
    ),
    ("bearer", re.compile(r"\bBearer\s+[A-Za-z0-9._~+/-]{12,}=*", re.I)),
    ("basic_auth", re.compile(r"\bBasic\s+[A-Za-z0-9+/]{8,}={0,2}", re.I)),
    (
        "phone",
        re.compile(r"(?i)(?:(?<![\w+./-])\+\d{10,15}\b|(?<=(?:WhatsApp: ))\d{9,15}\b)"),
    ),
    (
        "email",
        re.compile(
            r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]{1,64}@[A-Za-z0-9-]{1,63}(?:\.[A-Za-z0-9-]{1,63}){1,5}"
        ),
    ),
    ("url_auth", re.compile(r"(?<=://)[^/\s:@]+:[^/\s@]+@")),
    (
        "query_secret",
        re.compile(
            r"(?i)(?<=[?&])((?:api[_-]?key|token|access_token|secret|password)=)[^&#\s\"']+"
        ),
    ),
    (
        "literal_secret",
        re.compile(
            r"(?i)((?:api[_-]?key|password|client[_-]?secret|access[_-]?token|secret|token|authorization)\s*[:=]\s*['\"])[^'\"\r\n]+(['\"])"
        ),
    ),
]
TOP_DROP = {
    "id",
    "name",
    "meta",
    "tags",
    "pinData",
    "staticData",
    "versionId",
    "versionCounter",
    "createdAt",
    "updatedAt",
    "triggerCount",
    "shared",
    "ownedBy",
    "isArchived",
    "description",
}
NODE_DROP = {"id", "position", "notes", "notesInFlow", "webhookId"}
PATTERN_MARKERS = {
    "private_key": ("private key",),
    "provider_token": (
        "sk-",
        "aiza",
        "ghp_",
        "gho_",
        "ghu_",
        "ghs_",
        "ghr_",
        "xox",
        "akia",
    ),
    "bearer": ("bearer",),
    "basic_auth": ("basic",),
    "phone": ("+", "whatsapp:"),
    "url_auth": ("://",),
    "query_secret": ("?", "&"),
    "literal_secret": ("=", ":"),
}


def fingerprint(value):
    return hashlib.sha256(lossless_dumps(value).encode()).hexdigest()


def metadata_name(name):
    return re.fullmatch(r"(?:metada|metadata)(?:-\d+)?\.json", name.lower()) is not None


def scrub(value, counts, changes=None, path=()):
    """Redact known secret containers and patterns; expressions need manual review."""
    if isinstance(value, dict):
        result = {}
        named_secret = SECRET_KEY.fullmatch(
            re.sub(r"[^a-z]", "", str(value.get("name", "")).lower())
        )
        for key, item in value.items():
            # Dictionary keys can be executable identifiers. Never rename them.
            if scrub(key, Counter()) != key:
                raise ValueError("sensitive_dictionary_key")
            normalized = re.sub(r"[^a-z]", "", key.lower())
            secret = SECRET_KEY.fullmatch(normalized) or (
                named_secret and key == "value"
            )
            if path and path[0] == "connections":
                secret = False  # node/channel names are identifiers, not fields
            if secret and item and not runtime_reference(item):
                counts["secret_field"] += 1
                result[key] = REDACTED
                if changes is not None:
                    changes.append(list(path + (key,)))
            else:
                result[key] = scrub(item, counts, changes, path + (key,))
        return result
    if isinstance(value, list):
        return [
            scrub(item, counts, changes, path + (i,)) for i, item in enumerate(value)
        ]
    if isinstance(value, str):
        original = value
        lower = value.lower()
        for label, pattern in PATTERNS:
            markers = PATTERN_MARKERS.get(label)
            if markers and not any(marker in lower for marker in markers):
                continue
            if label == "email" and "@" not in value:
                continue
            if label == "literal_secret":
                value, n = pattern.subn(lambda m: m[1] + REDACTED + m[2], value)
            elif label == "query_secret":
                value, n = pattern.subn(lambda m: m[1] + REDACTED, value)
            elif label == "basic_auth":
                n = 0

                def redact_basic(match):
                    nonlocal n
                    token = match[0].split()[1]
                    try:
                        decoded = base64.b64decode(
                            token + "=" * (-len(token) % 4), validate=True
                        )
                    except (ValueError, binascii.Error):
                        return match[0]
                    # Ordinary labels such as "Basic Information" are not auth.
                    if b":" not in decoded or any(b < 32 or b == 127 for b in decoded):
                        return match[0]
                    n += 1
                    return REDACTED

                value = pattern.sub(redact_basic, value)
            else:
                value, n = pattern.subn(REDACTED, value)
            counts[label] += n
        if changes is not None and original != value:
            changes.append(list(path))
    return value


def runtime_reference(value):
    """Recognize pure runtime lookups, including node selectors and auth prefixes."""
    return (
        isinstance(value, str)
        and re.fullmatch(
            r"=?(?:(?:Bearer|Basic)\s+)?\{\{\s*"
            r"\$(?:(?:env|vars|json|secrets|node)|\(\s*['\"][^'\"\r\n]+['\"]\s*\))"
            r"(?:\.[A-Za-z_$][\w$]*(?:\(\))?|\[\s*(?:\d+|['\"][^'\"\r\n]+['\"])\s*\])*"
            r"\s*\}\}",
            value,
        )
        is not None
    )


def normalized(workflow, *, for_dedup=False):
    """Only remove known presentation/instance metadata; retain unknown fields."""
    top_drop, node_drop = TOP_DROP, NODE_DROP
    if for_dedup:
        # Runtime state and webhook identity must not cause duplicate merges.
        top_drop = top_drop - {"staticData", "pinData"}
        node_drop = node_drop - {"webhookId"}
        if "$workflow" in lossless_dumps(workflow):
            top_drop = top_drop - {"id", "name"}
    result = {
        k: copy.deepcopy(v)
        for k, v in workflow.items()
        if k not in top_drop and k != "nodes"
    }
    result["active"] = False
    result["nodes"] = []
    for original in workflow["nodes"]:
        node = {k: copy.deepcopy(v) for k, v in original.items() if k not in node_drop}
        if node["type"] == NOTE:
            node["parameters"] = {}  # annotations are not executable requirements
        result["nodes"].append(node)
    return result


def clean(workflow, *, changes=None):
    result = normalized(workflow)
    counts = Counter()
    dependencies = set()
    for i, node in enumerate(result["nodes"]):
        credentials = node.pop("credentials", None)
        if credentials:
            dependencies.add("credentials")
            counts["credential_bindings"] += (
                len(credentials) if isinstance(credentials, dict) else 1
            )
        node["id"] = f"node-{i + 1:04d}"
        node["position"] = [240 * (i % 6), 180 * (i // 6)]
        kind = node["type"]
        if not kind.startswith(("n8n-nodes-base.", "@n8n/n8n-nodes-langchain.")):
            dependencies.add("community_package")
        if any(x in kind.lower() for x in ("code", "function", "executecommand")):
            dependencies.add("code_review")
        if any(x in kind.lower() for x in ("file", "ssh", "ftp")):
            dependencies.add("filesystem_or_host")
        if "executeWorkflow" in kind:
            dependencies.add("referenced_workflow")
    raw = lossless_dumps(result)
    for marker, label in (
        ("$env", "environment"),
        ("$vars", "variables"),
        ("$secrets", "secret_store"),
        ("http", "external_service"),
        ("require(", "code_modules"),
        ("__", "possible_placeholder"),
    ):
        if marker in raw:
            dependencies.add(label)
    if workflow.get("pinData"):
        dependencies.add("removed_pinned_data")
    if workflow.get("staticData"):
        dependencies.add("removed_runtime_state")
    result = scrub(result, counts, changes)
    # Node names are graph/expression identifiers; redaction would break references.
    for original, node in zip(workflow["nodes"], result["nodes"], strict=True):
        if original["name"] != node["name"]:
            raise ValueError("sensitive_node_identifier")
    if any(counts.values()):
        dependencies.add("redacted_configuration")
    if "$workflow" in raw:
        dependencies.add("workflow_metadata_reference_review")
    result["name"] = "Prepared workflow"
    return result, dict(+counts), sorted(dependencies)


def graph_stats(workflow, validation):
    nodes = {n["name"]: n for n in workflow["nodes"] if n["type"] != NOTE}
    adjacency = {n: set() for n in nodes}
    incoming = Counter()
    undirected = {n: set() for n in nodes}
    for edge in validation["edges"]:
        a, b = edge["source"], edge["destination"]
        if a in nodes and b in nodes:
            undirected[a].add(b)
            undirected[b].add(a)
            if edge["source_type"] == "main" and b not in adjacency[a]:
                adjacency[a].add(b)
                incoming[b] += 1
    degree = incoming.copy()
    queue = deque(n for n in nodes if not degree[n])
    visited = 0
    while queue:
        a = queue.popleft()
        visited += 1
        for b in adjacency[a]:
            degree[b] -= 1
            if degree[b] == 0:
                queue.append(b)
    remaining = set(nodes)
    components = 0
    while remaining:
        components += 1
        stack = [remaining.pop()]
        while stack:
            for neighbor in undirected[stack.pop()] & remaining:
                remaining.remove(neighbor)
                stack.append(neighbor)
    ports = Counter()
    fanout = False
    for branch in validation["branches"]:
        if branch["type"] == "main" and branch["source"] in nodes and branch["size"]:
            ports[branch["source"]] += 1
            fanout |= branch["size"] > 1
    branching_nodes = {n for n, neighbors in adjacency.items() if len(neighbors) > 1}
    branching_nodes.update(n for n, count in ports.items() if count > 1)
    return dict(
        length=len(nodes),
        cycle=visited < len(nodes),
        branching=bool(branching_nodes),
        branch_nodes=len(branching_nodes),
        fanout=fanout,
        multi_output=any(v > 1 for v in ports.values()),
        loop_nodes=sum(n["type"] == LOOP for n in nodes.values()),
        enabled_loop_nodes=sum(
            n["type"] == LOOP and n.get("disabled") is not True for n in nodes.values()
        ),
        merging=any(v > 1 for v in incoming.values()),
        components=components,
        disabled=sum(n.get("disabled") is True for n in nodes.values()),
    )


def write_json(path, value):
    path.write_text(
        lossless_dumps(value) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def chart(title, counts, limit=15):
    entries = sorted(counts.items(), key=lambda x: (-x[1], x[0]))[:limit]
    maximum = max((v for _, v in entries), default=1)
    rows = []
    for key, count in entries:
        rows.append(
            f'<div class="row"><span>{html.escape(str(key))}</span><meter min="0" max="{maximum}" value="{count}"></meter><b>{count:,}</b></div>'
        )
    return f"<h2>{html.escape(title)}</h2>" + "".join(rows)


def report(output, summary):
    counts = summary["status_counts"]
    after = summary["retained"]
    total = sum(after["nodes"].values())
    rare = sum(v < 5 for v in after["node_workflows"].values())
    top = sorted(after["nodes"].items(), key=lambda x: (-x[1], x[0]))[:10]
    concentration = sum(v for _, v in top) / max(total, 1)
    lines = [
        "# Phase 1 dataset analysis",
        "",
        "## Population and exclusions",
        "",
        "| Outcome | Files |",
        "| --- | ---: |",
    ]
    lines += [f"| {k} | {v:,} |" for k, v in sorted(counts.items())]
    lines += [
        "",
        "## Findings",
        "",
        f"- Retained {counts.get('retained', 0):,} unique workflow candidates with {total:,} non-annotation nodes and {len(after['nodes']):,} distinct node types.",
        f"- The ten most frequent types account for {concentration:.1%} of node occurrences. This concentration describes the corpus; it does not by itself justify balancing or more downloads.",
        f"- {rare:,} types occur in fewer than five retained workflows. Evaluate rare-type coverage separately; repeated nodes in one workflow are not independent examples.",
        f"- Main-edge cycles occur in {after['patterns'].get('cycle', 0):,} workflows; branching in {after['patterns'].get('branching', 0):,}; disconnected components in {after['patterns'].get('disconnected', 0):,}. Stratify later evaluations by these properties.",
        f"- {len(summary['unverified_types']):,} observed types are outside the small saved runtime catalog. This is an evidence gap, not proof they are unsupported by n8n.",
        "- Keep duplicate groups together when constructing later splits. Parameter-changing, renamed and reordered variants may remain; do not infer independent tasks from unique hashes.",
        "",
        "## Methods and limits",
        "",
        "All JSON files are audited. Recognizable companion metadata is excluded from workflow denominators. Invalid or empty workflows are excluded without repair; originals remain available at their audit paths.",
        "",
        "Exact duplicates use strict canonical original JSON, including numeric tokens. Conservative near duplicates ignore presentation/instance metadata and sticky-note content, but retain node order, names, ports, connections, parameters, settings, unknown fields, credential bindings, pin/static data and webhook IDs. Workflow names are retained in the fingerprint when $workflow is referenced. Fingerprints precede redaction; numeric values are serialized without float rounding. First source in sorted path order is retained. This is not semantic-equivalence testing.",
        "",
        "Nodes exclude sticky notes but include disabled nodes. Operations use node-specific selectors (HTTP method, Code language/mode, Set mode, etc.), explicit resource/operation pairs, or a type-specific unresolved default. No missing default is guessed. Rare operations use workflow counts, not repeated occurrences within one workflow. Pairs count unordered co-occurrence; subgraphs count distinct typed/ported two-edge paths once per workflow, across all connection types, without parameter-equivalence claims. Branching/merging/cycles use main edges; components use all connection types. A branch includes multiple connected outputs even when they reconverge immediately. Loop Over Items (splitInBatches) nodes and their enabled subset are counted independently from cycles; other custom loop implementations are unresolved.",
        "Complexity is a declared static heuristic: complex = more than 20 non-note nodes, a main cycle, a recognized loop node, or at least three branching nodes; simple = at most five nodes, no branching, and one component; intermediate = the remainder. Functional categories are node-role labels, overlapping at workflow level, not inferred business tasks. Custom/community types remain unclassified rather than guessed.",
        "",
        "Credential bindings, pinned data, instance metadata and static runtime state are removed. Known secret fields, authentication patterns and emails are redacted. Parameters and expressions otherwise remain intact; redaction can require reconfiguration or code repair. Unknown secrets, personal data and embedded code cannot be exhaustively detected. Every output remains a local review candidate, not a share-safe or training-ready example.",
        "",
        "Dependency labels identify required setup or review, not installed/available resources. Catalog version checks cover only listed types. No import, execution, parameter-schema, expression-reference or port-bound verification was performed. No workflows were executed. Source descriptions, authors and licenses are not copied or inferred; original companion files remain linked by directory in the audit. Requirements alignment and rights review remain future work.",
        "",
        "See `summary.json` for complete before/after distributions, rare operations, catalog coverage and run hashes; `audit.jsonl` for every decision; `report.html` for charts.",
    ]
    lines += [
        "",
        "## Coverage and focused gaps",
        "",
        f"- Complexity counts: {dict(after['complexity'])}.",
        f"- Recognized loop-node workflows: {after['patterns'].get('loop_node', 0):,}; enabled-loop workflows: {after['patterns'].get('enabled_loop_node', 0):,}; cycles: {after['patterns'].get('cycle', 0):,}. These overlapping populations must not be conflated.",
        f"- {len(summary['rare_operations']):,} operation labels and {len(summary['rare_integrations']):,} integration types occur in fewer than five retained workflows. Inspect these task families before choosing an experiment scope; no new collection is justified solely by rarity.",
        f"- {sum(v for k, v in after['operation_workflows'].items() if 'unresolved' in k or '<unrecorded>' in k):,} workflow-operation incidences contain unresolved defaults/selectors. This is an annotation uncertainty, not an invalid-operation count.",
        f"- {sum(v >= 2 for v in after['subgraphs'].values()):,} typed two-edge patterns recur across multiple workflows. Repetition can make naive random splits optimistic; grouping belongs to a later phase.",
        "- Code, community packages, external services, credentials and redacted parameters require separate setup/review. Their static presence does not establish successful execution.",
        "",
        "| Functional category | Workflow incidences | Simple | Intermediate | Complex |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for group, count in sorted(after["categories"].items()):
        values = [
            after["category_complexity"].get(f"{group} | {level}", 0)
            for level in ("simple", "intermediate", "complex")
        ]
        lines.append(f"| {group} | {count} | {' | '.join(map(str, values))} |")
    (output / "report.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8", newline="\n"
    )
    body = '<!doctype html><html lang="en"><meta charset="utf-8"><title>LexaFlow Phase 1</title><style>body{font:16px system-ui;max-width:1150px;margin:40px auto;padding:24px;color:#172a3a;background:#f7fafc}h1{font-size:36px}h2{margin-top:40px}.row{display:grid;grid-template-columns:minmax(280px,2fr) 1fr 75px;gap:16px;align-items:center;padding:7px 0}.row span{overflow-wrap:anywhere}meter{width:100%;height:22px}b{text-align:right}pre{white-space:pre-wrap;line-height:1.6}</style><h1>LexaFlow · Phase 1</h1><p>Local static preparation · no execution verification</p>'
    body += chart("File outcomes", counts)
    for title, field in (
        ("Node occurrences · top 15", "nodes"),
        ("Node-specific operations · top 15", "operations"),
        ("Node combinations · workflow counts", "pairs"),
        ("Graph patterns · workflow counts", "patterns"),
        ("Static complexity · workflows", "complexity"),
        ("Functional categories · overlapping workflows", "categories"),
        ("Category and complexity · workflow incidences", "category_complexity"),
        ("Repeated connected two-edge subgraphs · workflow counts", "subgraphs"),
        ("Recognized loop nodes · occurrences", "loop_types"),
    ):
        body += chart(title, after[field])
    bins = Counter()
    for length, count in after["lengths"].items():
        n = int(length)
        bins[
            "1–5"
            if n <= 5
            else "6–10"
            if n <= 10
            else "11–20"
            if n <= 20
            else "21–50"
            if n <= 50
            else "51+"
        ] += count
    body += chart("Workflow lengths · non-annotation nodes", bins)
    body += chart("Runtime setup/review · retained workflows", summary["dependencies"])
    body += chart(
        "Integration dependencies · workflow counts",
        summary["runtime_requirements"]["integrations"],
    )
    body += chart("Rare node types · fewer than five workflows", summary["rare_nodes"])
    body += chart(
        "Rare operations · fewer than five workflows", summary["rare_operations"]
    )
    body += chart(
        "Rare integrations · fewer than five workflows", summary["rare_integrations"]
    )
    body += (
        "<h2>Methods and research findings</h2><pre>"
        + html.escape("\n".join(lines))
        + "</pre></html>"
    )
    (output / "report.html").write_text(body, encoding="utf-8", newline="\n")


def run(root, output, catalog_path, max_bytes=10_000_000):
    root, output, catalog_path = (
        root.resolve(),
        output.resolve(),
        catalog_path.resolve(),
    )
    if not root.is_dir() or max_bytes <= 0:
        raise ValueError("Input must be a directory and max_bytes positive")
    if output.is_relative_to(root) or root.is_relative_to(output):
        raise ValueError("Input and output must be disjoint")
    if catalog_path.is_relative_to(output):
        raise ValueError("Catalog must be outside output")
    if output.exists() and any(output.iterdir()):
        raise ValueError(
            "Use a new or empty output directory; existing runs are preserved"
        )
    code_paths = [
        Path(__file__).with_name(name)
        for name in (
            "prepare.py",
            "reader.py",
            "validator.py",
            "jsonio.py",
            "analysis.py",
        )
    ]
    code_hashes = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in code_paths
    }
    catalog_raw = catalog_path.read_bytes()
    catalog = {
        n["type"]: n["available_type_versions"]
        for n in strict_loads(catalog_raw)["nodes"]
    }
    output.mkdir(parents=True, exist_ok=True)
    (output / "workflows").mkdir()
    before, after = new_distribution(), new_distribution()
    errors, dependencies, redactions, unverified = (Counter() for _ in range(4))
    records, seen_exact, seen_near = [], {}, {}
    requirements = {
        k: Counter()
        for k in (
            "credential_types",
            "integrations",
            "packages",
            "environment",
            "variables",
            "code_modules",
        )
    }
    for path, digest, status, value, canonical in read_files(root, max_bytes):
        if len(records) % 2000 == 0:
            print(f"Audited {len(records)} JSON files", flush=True)
        record = dict(
            source_path=path, sha256=digest, canonical_sha256=canonical, status=status
        )
        source = root / path
        records.append(record)
        if status != "parsed":
            record["reasons"] = [status]
            continue
        record["companions"] = [
            p.relative_to(root).as_posix()
            for p in sorted(source.parent.iterdir())
            if p.is_file()
            and not p.is_symlink()
            and p != source
            and (
                metadata_name(p.name)
                or re.fullmatch(r"readme(?:-\d+)?\.md", p.name.lower())
            )
        ]
        if (
            isinstance(value, dict)
            and metadata_name(source.name)
            and "nodes" not in value
            and "connections" not in value
            and ("nodeTypes" in value or "user_username" in value)
        ):
            record["status"] = "companion_metadata"
            continue
        validation = validate(value)
        if validation["errors"] or not value.get("nodes"):
            record.update(
                status="invalid",
                errors=sorted(set(validation["errors"] or ["empty_workflow"])),
            )
            errors.update(record["errors"])
            continue
        stats = graph_stats(value, validation)
        if stats["length"] == 0:
            record.update(status="invalid", errors=["annotation_only"])
            errors["annotation_only"] += 1
            continue
        accumulate(before, value, stats, validation)
        record["graph"] = stats
        record["unverified_types"] = sorted(
            {
                n["type"]
                for n in value["nodes"]
                if n["type"] not in catalog and n["type"] != NOTE
            }
        )
        record["unsupported_catalog_versions"] = sorted(
            {
                f"{n['type']}@{n['typeVersion']}"
                for n in value["nodes"]
                if n["type"] in catalog and n["typeVersion"] not in catalog[n["type"]]
            }
        )
        paths = []
        raw = source.read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("Input changed during preparation")
        try:
            lossless = strict_loads(raw, preserve_numbers=True)
            cleaned, changes, needs = clean(lossless, changes=paths)
            key = fingerprint(normalized(lossless, for_dedup=True))
        except (ValueError, RecursionError) as error:
            record.update(
                status="sanitization_review",
                reasons=[
                    str(error)
                    if str(error)
                    in {"sensitive_node_identifier", "sensitive_dictionary_key"}
                    else "normalization_or_redaction_failed"
                ],
            )
            continue
        if validate(strict_loads(lossless_dumps(cleaned)))["errors"]:
            record.update(
                status="sanitization_review", reasons=["invalid_after_cleaning"]
            )
            continue
        runtime = runtime_requirements(value)
        if any(paths):
            needs = sorted(set(needs) | {"changed_parameters_or_expressions_review"})
        record.update(
            group=key,
            redactions=changes,
            redaction_paths=paths,
            dependencies=needs,
            runtime_requirements=runtime,
            structural_status="valid",
            execution_status="not_tested",
            review_status="requires_setup_or_review"
            if needs
            or record["unverified_types"]
            or record["unsupported_catalog_versions"]
            else "static_checks_only",
        )
        if canonical is not None and canonical in seen_exact:
            record.update(
                status="exact_duplicate", representative=seen_exact[canonical]
            )
        elif key in seen_near:
            record.update(status="near_duplicate", representative=seen_near[key])
            if canonical is not None:
                seen_exact[canonical] = seen_near[key]
        else:
            if canonical is not None:
                seen_exact[canonical] = path
            seen_near[key] = path
            target = f"workflows/{key}.json"
            cleaned["name"] = f"Prepared {key[:12]}"
            write_json(output / target, cleaned)
            record.update(
                status="retained",
                output=target,
                cleaned_sha256=hashlib.sha256(
                    (output / target).read_bytes()
                ).hexdigest(),
            )
            accumulate(after, value, stats, validation)
            dependencies.update(needs)
            redactions.update(changes)
            unverified.update(record["unverified_types"])
            for field, items in runtime.items():
                requirements[field].update(items)
    summary = dict(
        schema_version=2,
        status_counts=dict(Counter(r["status"] for r in records)),
        validation_errors=dict(errors),
        structurally_valid_before_dedup=before,
        retained=after,
        dependencies=dict(dependencies),
        redactions=dict(redactions),
        unverified_types=dict(unverified),
        runtime_requirements=requirements,
        rare_integrations={
            k: v for k, v in requirements["integrations"].items() if v < 5
        },
        rare_nodes={k: v for k, v in after["node_workflows"].items() if v < 5},
        rare_operations={
            k: v for k, v in after["operation_workflows"].items() if v < 5
        },
        catalog_types_absent=sorted(set(catalog) - set(after["nodes"])),
        configuration=dict(
            input=str(root),
            max_bytes=max_bytes,
            catalog_sha256=hashlib.sha256(catalog_raw).hexdigest(),
            dedup="lossless_original_then_conservative_normalized_v2",
            python=platform.python_version(),
            analysis="static_node_conventions_and_typed_two_edge_paths_v1",
            random_seed=None,
            source_code_sha256=code_hashes,
        ),
        input_manifest_sha256=fingerprint(
            [(r["source_path"], r["sha256"]) for r in records]
        ),
    )
    with (output / "audit.jsonl").open("w", encoding="utf-8", newline="\n") as stream:
        for record in records:
            stream.write(json.dumps(record, sort_keys=True, allow_nan=False) + "\n")
    if code_hashes != {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in code_paths
    }:
        raise ValueError(
            "Pipeline source changed during run; use a fresh output after edits"
        )
    report(output, summary)
    write_json(output / "summary.json", summary)  # completion marker written last
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/raw"))
    parser.add_argument("--output", type=Path, default=Path("data/processed/phase1"))
    parser.add_argument(
        "--catalog", type=Path, default=Path("configs/n8n-node-catalog.json")
    )
    parser.add_argument("--max-bytes", type=int, default=10_000_000)
    args = parser.parse_args()
    summary = run(args.input, args.output, args.catalog, args.max_bytes)
    print(json.dumps(summary["status_counts"], sort_keys=True))


if __name__ == "__main__":
    main()
