"""Phase 1 cleaning: validate, extract overview, strip UI noise, redact secrets."""

from __future__ import annotations

import argparse
import base64
import binascii
import csv
import hashlib
import heapq
import json
import math
import os
import re
from pathlib import Path
from typing import Any

from builder.overview_extraction import (
    _extract_sticky_note_description,
    extract_overview_text,
)

NOTE_TYPE = "n8n-nodes-base.stickyNote"
REDACTED = "__REQUIRES_CONFIGURATION__"

NODE_DROP = {
    "id", "position", "notes", "notesInFlow", "notesInBoxView",
    "webhookId", "credentials", "cid", "creator",
}
PARAM_CACHE_DROP = {"cachedResultUrl", "cachedResultName"}
UI_ROW_CONTAINERS = {"assignments", "conditions", "rules"}
CORE_TRIGGERS = {
    "manualTrigger", "scheduleTrigger", "cron", "webhook", "errorTrigger",
    "executeWorkflowTrigger", "formTrigger", "start", "emailReadImap",
}

_METADATA_RE = re.compile(r"(?:metada|metadata)(?:-\d+)?\.json", re.I)
_README_RE = re.compile(r"readme(?:-\d+)?\.md", re.I)
_UUID_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I
)
_SECRET_KEY_RE = re.compile(
    r"^(?:password|passwd|secret|clientsecret|apikey|accesstoken|refreshtoken|"
    r"authorization|proxyauthorization|cookie|setcookie|privatekey|token|"
    r"xapikey|authkey|credential|credentials|phone|phonenumber)$",
    re.I,
)
_PATTERNS: list[tuple[str, tuple[str, ...], re.Pattern[str]]] = [
    ("private_key", ("private key",), re.compile(
        r"-----BEGIN [^-]*PRIVATE KEY-----.*?-----END [^-]*PRIVATE KEY-----", re.S
    )),
    ("provider_token", (
        "sk-", "aiza", "ghp_", "gho_", "ghu_", "ghs_", "ghr_", "xox", "akia",
    ), re.compile(
        r"\b(?:sk-(?:proj-)?[A-Za-z0-9_-]{16,}|AIza[A-Za-z0-9_-]{30,}|"
        r"gh[pousr]_[A-Za-z0-9]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}|"
        r"AKIA[A-Z0-9]{16})\b"
    )),
    ("bearer", ("bearer",), re.compile(r"\bBearer\s+[A-Za-z0-9._~+/-]{12,}=*", re.I)),
    ("basic_auth", ("basic",), re.compile(r"\bBasic\s+[A-Za-z0-9+/]{8,}={0,2}", re.I)),
    ("phone", ("+", "whatsapp:"), re.compile(
        r"(?i)(?:(?<![\w+./-])\+\d{10,15}\b|(?<=WhatsApp: )\d{9,15}\b)"
    )),
    ("email", ("@",), re.compile(
        r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]{1,64}@"
        r"(?!example\.(?:com|org|net)\b)[A-Za-z0-9-]{1,63}(?:\.[A-Za-z0-9-]{1,63}){1,5}\b",
        re.I,
    )),
    ("url_auth", ("://",), re.compile(r"(?<=://)[^/\s:@]+:[^/\s@]+@")),
    ("query_secret", ("key=", "token=", "secret=", "password="), re.compile(
        r"(?i)(?<=[?&])((?:api[_-]?key|token|access_token|secret|password)=)"
        r"[^&#\s\"']+"
    )),
    ("literal_secret", ("key", "password", "secret", "token", "authorization"),
     re.compile(
         r"(?i)((?:api[_-]?key|password|client[_-]?secret|access[_-]?token|"
         r"secret|token|authorization)\s*[:=]\s*['\"])[^'\"\r\n]+(['\"])"
     )),
]


class DuplicateKeyError(ValueError):
    """Raised when a JSON object contains repeated keys."""


def is_trigger_type(node_type: str) -> bool:
    """Return True if node_type is an n8n trigger node."""
    short = node_type.rsplit(".", 1)[-1]
    return short in CORE_TRIGGERS or short.lower().endswith("trigger")


def strict_loads(raw: str | bytes) -> Any:
    """Parse JSON strictly, rejecting duplicate keys and non-finite numbers."""
    def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        obj: dict[str, Any] = {}
        for key, val in pairs:
            if key in obj:
                raise DuplicateKeyError("duplicate_json_key")
            obj[key] = val
        return obj

    def finite_float(text: str) -> float:
        num = float(text)
        if not math.isfinite(num):
            raise ValueError("nonfinite_number")
        return num

    def reject_constant(_: str) -> None:
        raise ValueError("nonstandard_constant")

    return json.loads(
        raw, object_pairs_hook=unique_object,
        parse_constant=reject_constant, parse_float=finite_float,
    )


def is_companion_metadata(filename: str, value: Any) -> bool:
    """Identify companion n8nworkflows.xyz metadata files (not workflows)."""
    return (
        isinstance(value, dict) and _METADATA_RE.fullmatch(filename) is not None
        and "nodes" not in value and "connections" not in value
        and ("nodeTypes" in value or "user_username" in value)
    )


def _is_finite_number(val: Any) -> bool:
    return type(val) in (int, float) and (type(val) is int or math.isfinite(val))


def validate_workflow(value: Any) -> list[str]:
    """Validate raw n8n workflow structure and graph; return sorted error codes."""
    if not isinstance(value, dict):
        return ["root_not_object"]
    errors: set[str] = set()
    nodes = value.get("nodes")
    if not isinstance(nodes, list):
        errors.add("nodes_not_array")
        nodes = []
    elif not nodes:
        errors.add("empty_workflow")

    names, ids, functional = [], [], 0
    for node in nodes:
        if not isinstance(node, dict):
            errors.add("node_not_object")
            continue
        for field in ("id", "name", "type"):
            val = node.get(field)
            if not isinstance(val, str) or not val.strip():
                errors.add(f"invalid_node_{field}")
            elif field == "name":
                names.append(val)
            elif field == "id":
                ids.append(val)
        ver, pos = node.get("typeVersion"), node.get("position")
        if not _is_finite_number(ver) or ver <= 0:
            errors.add("invalid_typeVersion")
        if (
            not isinstance(pos, list) or len(pos) != 2
            or not all(_is_finite_number(x) for x in pos)
        ):
            errors.add("invalid_position")
        if not isinstance(node.get("parameters"), dict):
            errors.add("invalid_parameters")
        functional += node.get("type") != NOTE_TYPE

    if len(ids) != len(set(ids)):
        errors.add("duplicate_node_ids")
    if len(names) != len(set(names)):
        errors.add("duplicate_node_names")

    name_set, conns = set(names), value.get("connections")
    if not isinstance(conns, dict):
        errors.add("connections_not_object")
    else:
        for src, ports in conns.items():
            if src not in name_set:
                errors.add("missing_connection_source")
            if not isinstance(ports, dict):
                errors.add("connection_ports_not_object")
                continue
            for port, outputs in ports.items():
                if not isinstance(port, str) or not port.strip():
                    errors.add("invalid_connection_type")
                if not isinstance(outputs, list):
                    errors.add("outputs_not_array")
                    continue
                for bucket in outputs:
                    if bucket is None:
                        continue
                    if not isinstance(bucket, list):
                        errors.add("branch_not_array_or_null")
                        continue
                    for edge in bucket:
                        if (
                            not isinstance(edge, dict)
                            or not isinstance(edge.get("node"), str)
                            or not isinstance(edge.get("type"), str)
                            or not edge["type"].strip()
                            or type(edge.get("index")) is not int
                            or edge["index"] < 0
                        ):
                            errors.add("malformed_connection")
                        elif edge["node"] not in name_set:
                            errors.add("missing_connection_destination")

    if not errors and functional == 0:
        errors.add("annotation_only")
    return sorted(errors)


def _replace_basic_auth(match: re.Match[str]) -> str:
    token = match[0].split()[1]
    try:
        decoded = base64.b64decode(token + "=" * (-len(token) % 4), validate=True)
    except (ValueError, binascii.Error):
        return match[0]
    if b":" not in decoded or any(b < 32 or b == 127 for b in decoded):
        return match[0]
    return REDACTED


def _redact_string(text: str) -> str:
    if len(text) < 5:
        return text
    lower = text.lower()
    for label, markers, pattern in _PATTERNS:
        if not any(m in lower for m in markers):
            continue
        before = text
        if label == "literal_secret":
            text = pattern.sub(lambda m: m[1] + REDACTED + m[2], text)
        elif label == "query_secret":
            text = pattern.sub(lambda m: m[1] + REDACTED, text)
        elif label == "basic_auth":
            text = pattern.sub(_replace_basic_auth, text)
        else:
            text = pattern.sub(REDACTED, text)
        if text != before:
            lower = text.lower()
    return text


def _is_dynamic_expr(val: str) -> bool:
    return "{{" in val and "}}" in val


def scrub_secrets(value: Any, *, in_connections: bool = False) -> Any:
    """Redact literal secrets/PII while preserving dynamic expressions and types."""
    if isinstance(value, dict):
        result: dict[str, Any] = {}
        named_secret = bool(_SECRET_KEY_RE.fullmatch(
            re.sub(r"[^a-z]", "", str(value.get("name", "")).lower())
        ))
        for key, item in value.items():
            if _redact_string(key) != key:
                raise ValueError("sensitive_dictionary_key")
            norm_key = re.sub(r"[^a-z]", "", key.lower())
            is_secret = not in_connections and (
                bool(_SECRET_KEY_RE.fullmatch(norm_key))
                or (named_secret and key == "value")
            )
            if (
                is_secret
                and isinstance(item, str)
                and item.strip()
                and not _is_dynamic_expr(item)
            ):
                result[key] = REDACTED
            else:
                result[key] = scrub_secrets(
                    item, in_connections=in_connections or key == "connections"
                )
        return result
    if isinstance(value, list):
        return [scrub_secrets(item, in_connections=in_connections) for item in value]
    return _redact_string(value) if isinstance(value, str) else value


def _clean_params(value: Any, *, in_ui_rows: bool = False) -> Any:
    """Sort dict keys and strip dropdown cache fields + UI row UUIDs."""
    if isinstance(value, dict):
        out: dict[str, Any] = {}
        for key in sorted(value):
            if key in PARAM_CACHE_DROP:
                continue
            val = value[key]
            if (
                in_ui_rows
                and key == "id"
                and isinstance(val, str)
                and _UUID_RE.fullmatch(val)
            ):
                continue
            out[key] = _clean_params(
                val, in_ui_rows=in_ui_rows or key in UI_ROW_CONTAINERS
            )
        return out
    if isinstance(value, list):
        return [_clean_params(item, in_ui_rows=in_ui_rows) for item in value]
    return value


def _topological_sort_nodes(
    nodes: list[dict[str, Any]], connections: dict[str, Any]
) -> list[dict[str, Any]]:
    """Order nodes deterministically: triggers first, causal graph order, cycle-safe."""
    by_name = {n["name"]: n for n in nodes}
    rank = {
        n["name"]: (0 if is_trigger_type(n["type"]) else 1, n["type"], n["name"])
        for n in nodes
    }
    adj: dict[str, set[str]] = {name: set() for name in by_name}
    preds: dict[str, set[str]] = {name: set() for name in by_name}
    indeg = {name: 0 for name in by_name}

    for src, ports in connections.items():
        if src not in by_name:
            continue
        for outputs in ports.values():
            for bucket in outputs:
                if not bucket:
                    continue
                for edge in bucket:
                    dst = edge["node"]
                    if dst in by_name and dst != src and dst not in adj[src]:
                        adj[src].add(dst)
                        preds[dst].add(src)
                        indeg[dst] += 1

    heap: list[tuple[tuple[int, str, str], str]] = [
        (rank[name], name) for name, deg in indeg.items() if deg == 0
    ]
    heapq.heapify(heap)
    placed: set[str] = set()
    ordered: list[dict[str, Any]] = []

    while len(ordered) < len(nodes):
        if not heap:
            # Break cycles deterministically at entry nodes reachable from placed nodes.
            unplaced = [nm for nm in by_name if nm not in placed]
            entry = min(
                unplaced,
                key=lambda nm: (0 if (preds[nm] & placed) else 1, *rank[nm]),
            )
            heapq.heappush(heap, (rank[entry], entry))
        _, cur = heapq.heappop(heap)
        if cur in placed:
            continue
        placed.add(cur)
        ordered.append(by_name[cur])
        for nxt in adj[cur]:
            if nxt not in placed:
                indeg[nxt] -= 1
                if indeg[nxt] <= 0:
                    heapq.heappush(heap, (rank[nxt], nxt))

    if len(ordered) != len(nodes):
        raise ValueError("topological_sort_node_count_mismatch")
    return ordered


def _overview_dict(
    title: str = "",
    overview: str = "",
    use_cases: list[str] | None = None,
    blocks: list[str] | None = None,
    source_type: str = "none",
) -> dict[str, Any]:
    return {
        "title": _redact_string(title),
        "overview": _redact_string(overview),
        "target_use_cases": [_redact_string(x) for x in (use_cases or [])],
        "logical_blocks": [_redact_string(x) for x in (blocks or [])],
        "source_type": source_type,
    }


def extract_overview(
    raw_workflow: dict[str, Any],
    source_path: Path,
    pre_overview: Any = None,
    readme_paths: list[Path] | None = None,
) -> dict[str, Any]:
    """Extract clean overview before stripping top-level name/description/notes."""
    wf_name = str(raw_workflow.get("name") or "").strip()
    wf_desc = str(raw_workflow.get("description") or "").strip()

    if isinstance(pre_overview, dict) and any(
        pre_overview.get(k) for k in ("overview", "target_use_cases", "logical_blocks")
    ):
        return _overview_dict(
            str(pre_overview.get("title") or wf_name).strip(),
            str(pre_overview.get("overview") or "").strip(),
            pre_overview.get("target_use_cases"),
            pre_overview.get("logical_blocks"),
            str(pre_overview.get("source_type") or "embedded"),
        )
    if isinstance(pre_overview, str) and pre_overview.strip():
        return _overview_dict(wf_name, pre_overview.strip(), source_type="embedded")

    readme_title = ""
    if readme_paths is None and source_path.parent.is_dir():
        readme_paths = sorted(
            p for p in source_path.parent.iterdir()
            if p.is_file() and _README_RE.fullmatch(p.name)
        )
    for readme in readme_paths or []:
        try:
            text = readme.read_text(encoding="utf-8-sig", errors="replace")
            parsed = extract_overview_text(text, readme.name)
        except OSError:
            continue
        if parsed.has_content():
            return _overview_dict(
                parsed.title or wf_name,
                parsed.overview,
                parsed.target_use_cases,
                parsed.logical_blocks,
                parsed.source_type,
            )
        readme_title = readme_title or parsed.title

    sticky_texts = []
    for node in raw_workflow.get("nodes", []):
        if isinstance(node, dict) and node.get("type") == NOTE_TYPE:
            content = (node.get("parameters") or {}).get("content", "")
            if isinstance(content, str) and content.strip():
                desc = _extract_sticky_note_description(content)
                if len(desc.strip()) >= 25:
                    sticky_texts.append(desc)
    title = readme_title or wf_name
    if sticky_texts:
        return _overview_dict(
            title, max(sticky_texts, key=len), source_type="sticky_notes"
        )
    if wf_desc or title:
        return _overview_dict(title, wf_desc or title, source_type="workflow_metadata")
    return _overview_dict()


def clean_workflow(raw_workflow: dict[str, Any]) -> dict[str, Any]:
    """Strip UI noise, redact literal secrets, and canonicalize topological order."""
    raw_nodes = [n for n in raw_workflow["nodes"] if n["type"] != NOTE_TYPE]
    kept_set = {n["name"] for n in raw_nodes}

    # 1. Prune sticky-note links, dedup bucket edges, trim ONLY trailing empties.
    raw_conns: dict[str, Any] = {}
    for src, ports in raw_workflow["connections"].items():
        if src not in kept_set:
            continue
        new_ports: dict[str, Any] = {}
        for port in sorted(ports):
            pruned: list[list[dict[str, Any]] | None] = []
            for bucket in ports[port]:
                if bucket is None:
                    pruned.append(None)
                else:
                    seen_edges: set[tuple[str, str, int]] = set()
                    deduped = []
                    for e in bucket:
                        if e["node"] in kept_set:
                            ekey = (e["node"], e["type"], e["index"])
                            if ekey not in seen_edges:
                                seen_edges.add(ekey)
                                deduped.append({
                                    "node": e["node"],
                                    "type": e["type"],
                                    "index": e["index"],
                                })
                    pruned.append(deduped)
            while pruned and not pruned[-1]:
                pruned.pop()
            if pruned:
                new_ports[port] = pruned
        if new_ports:
            raw_conns[src] = new_ports

    # 2. Canonicalize node order, node keys, parameters, and connections order.
    sorted_raw_nodes = _topological_sort_nodes(raw_nodes, raw_conns)
    orig_names = [n["name"] for n in sorted_raw_nodes]
    canon_nodes: list[dict[str, Any]] = []
    for node in sorted_raw_nodes:
        cnode: dict[str, Any] = {
            "name": node["name"],
            "type": node["type"],
            "typeVersion": node["typeVersion"],
            "parameters": _clean_params(node.get("parameters", {})),
        }
        for k in sorted(node):
            if k not in NODE_DROP and k not in cnode:
                cnode[k] = _clean_params(node[k])
        canon_nodes.append(cnode)

    canon_conns = {
        name: raw_conns[name] for name in orig_names if name in raw_conns
    }

    cleaned: dict[str, Any] = {
        "active": False,
        "nodes": canon_nodes,
        "connections": canon_conns,
    }
    raw_settings = raw_workflow.get("settings")
    if isinstance(raw_settings, dict) and (clean_s := _clean_params(raw_settings)):
        cleaned["settings"] = clean_s

    cleaned = scrub_secrets(cleaned)

    if len(cleaned["nodes"]) != len(raw_nodes) or not cleaned["nodes"]:
        raise ValueError("post_clean_invariant_failed")
    for expected, node in zip(orig_names, cleaned["nodes"], strict=True):
        if node["name"] != expected:
            raise ValueError("sensitive_node_identifier")
        if node["type"] == NOTE_TYPE or (NODE_DROP & node.keys()):
            raise ValueError("post_clean_invariant_failed")
    return cleaned


def _process_file(
    path: Path, readmes: list[Path], max_bytes: int
) -> tuple[dict[str, Any] | None, str | None]:
    """Load, validate, and clean one raw JSON file; return (record_fields, reason)."""
    try:
        if path.is_symlink():
            return None, "unsafe_path"
        with path.open("rb") as stream:
            raw = stream.read(max_bytes + 1)
    except OSError:
        return None, "read_error"
    if len(raw) > max_bytes:
        return None, "too_large"

    source_sha256 = hashlib.sha256(raw).hexdigest()
    try:
        parsed = strict_loads(raw)
    except DuplicateKeyError:
        return None, "duplicate_json_key"
    except (ValueError, UnicodeError, RecursionError):
        return None, "invalid_json"

    if is_companion_metadata(path.name, parsed):
        return None, "companion_metadata"

    pre_overview, raw_wf = None, parsed
    if (
        isinstance(parsed, dict)
        and isinstance(parsed.get("workflow"), dict)
        and "nodes" not in parsed
    ):
        pre_overview, raw_wf = parsed.get("overview"), parsed["workflow"]

    if errors := validate_workflow(raw_wf):
        return None, ";".join(errors)

    overview = extract_overview(
        raw_wf, path, pre_overview=pre_overview, readme_paths=readmes
    )
    try:
        cleaned = clean_workflow(raw_wf)
    except (ValueError, RecursionError) as exc:
        return None, str(exc) or "cleaning_failed"
    return {
        "source_sha256": source_sha256,
        "overview": overview,
        "workflow": cleaned,
    }, None


def clean_dataset(
    input_dir: Path, output_dir: Path, max_bytes: int = 10_000_000
) -> dict[str, int]:
    """Clean all raw JSON files into clean_workflows.jsonl and dropped.csv."""
    root, out = input_dir.resolve(), output_dir.resolve()
    if out == root or out.is_relative_to(root) or root.is_relative_to(out):
        raise ValueError("input_dir and output_dir must be disjoint")
    out.mkdir(parents=True, exist_ok=True)

    entries: list[tuple[str, Path, list[Path]]] = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(
            d for d in dirnames if not os.path.islink(os.path.join(dirpath, d))
        )
        dir_p = Path(dirpath)
        readmes = [dir_p / f for f in sorted(filenames) if _README_RE.fullmatch(f)]
        for name in sorted(filenames):
            if name.lower().endswith(".json"):
                full = dir_p / name
                entries.append((full.relative_to(root).as_posix(), full, readmes))
    entries.sort(key=lambda item: item[0])

    kept = dropped = 0
    with (
        (out / "clean_workflows.jsonl").open("w", encoding="utf-8", newline="\n") as jf,
        (out / "dropped.csv").open("w", encoding="utf-8", newline="") as df,
    ):
        writer = csv.writer(df)
        writer.writerow(["source_file", "reason"])
        for rel, path, readmes in entries:
            payload, reason = _process_file(path, readmes, max_bytes)
            if reason is not None or payload is None:
                writer.writerow([rel, reason or "unknown"])
                dropped += 1
                continue
            kept += 1
            record = {
                "id": f"wf-{kept:05d}",
                "source_file": rel,
                **payload,
                "structure_hash": "",
                "cluster_id": "",
            }
            line = json.dumps(record, ensure_ascii=False, allow_nan=False)
            jf.write(
                line.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029") + "\n"
            )
    return {"total_raw_files": len(entries), "kept": kept, "dropped": dropped}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Clean raw n8n workflow JSONs.")
    parser.add_argument("--input", type=Path, default=Path("data/raw"))
    parser.add_argument("--output", type=Path, default=Path("data/processed/phase1"))
    parser.add_argument("--max-bytes", type=int, default=10_000_000)
    args = parser.parse_args(argv)
    stats = clean_dataset(args.input, args.output, args.max_bytes)
    print(json.dumps(stats, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
