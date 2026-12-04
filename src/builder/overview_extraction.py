"""Extract high-level natural-language requirements from n8n workflow READMEs.

Only the README's ``Workflow Overview`` section is used. Detailed implementation
sections (nodes, parameters, connections, expressions, and reproduction steps) are
intentionally excluded to reduce target leakage in NL-to-workflow training data.

Supported README structure (headings may use ``##`` or ``###``)::

    ### 1. Workflow Overview
    Description paragraph(s)
    **Target Use Cases:**
    - ...
    **Logical Blocks:**
    - **1.1 Name:** Description...

Usage::

    python -m builder.overview_extraction /path/to/readme.md
    python -m builder.overview_extraction /path/to/dataset --output overview.jsonl
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

_HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s+(.+?)\s*#*\s*$")
_OVERVIEW_HEADING_RE = re.compile(r"^\s*(?:\d+(?:\.\d+)*[.)]?\s*)?workflow\s+overview\s*$", re.I)
_NEXT_SECTION_RE = re.compile(r"^\s*(?:\d+(?:\.\d+)*[.)]?\s*)?(?:block-by-block\s+analysis|nodes?\s+involved|node\s+details|input/output\s+connections|summary\s+table|reproducing\s+the\s+workflow|general\s+notes)\b", re.I)
_LABEL_RE = re.compile(r"^\s*\*\*(?P<label>[^*]+?)\s*:\*\*\s*(?P<value>.*)$")
_BULLET_RE = re.compile(r"^\s*(?:[-*+] |\d+[.)] )(?P<text>.*)$")
_INLINE_MD_RE = re.compile(r"[`*_~]")


@dataclass
class WorkflowOverview:
    """High-level, implementation-independent description of a workflow."""

    title: str = ""
    overview: str = ""
    target_use_cases: list[str] | None = None
    logical_blocks: list[str] | None = None

    def to_request(self) -> str:
        """Compose a user-style request without exposing implementation details."""
        parts: list[str] = []
        if self.overview:
            parts.append(self.overview)
        if self.target_use_cases:
            parts.append("Relevant use cases: " + "; ".join(self.target_use_cases) + ".")
        if self.logical_blocks:
            parts.append("The workflow should: " + "; ".join(self.logical_blocks) + ".")
        return "\n\n".join(parts).strip()

    def to_dict(self, include_request: bool = True) -> dict:
        result = asdict(self)
        if include_request:
            result["request"] = self.to_request()
        return result


def _clean_markdown(text: str) -> str:
    """Remove lightweight Markdown formatting while preserving the wording."""
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = _INLINE_MD_RE.sub("", text)
    return re.sub(r"\s+", " ", text).strip()


def _find_overview_range(lines: list[str]) -> tuple[int, int] | None:
    """Return body line range for the heading named 'Workflow Overview'."""
    for index, line in enumerate(lines):
        match = _HEADING_RE.match(line)
        if not match or not _OVERVIEW_HEADING_RE.match(match.group(2).strip()):
            continue
        level = len(match.group(1))
        end = len(lines)
        for next_index in range(index + 1, len(lines)):
            next_heading = _HEADING_RE.match(lines[next_index])
            if next_heading and len(next_heading.group(1)) <= level:
                end = next_index
                break
        return index + 1, end
    return None


def extract_overview_text(markdown: str, source_name: str = "") -> WorkflowOverview:
    """Extract overview, use cases and logical blocks from README Markdown.

    The parser is intentionally conservative: it does not attempt to infer
    requirements from implementation sections if the overview section is absent.
    """
    lines = markdown.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    title = ""
    for line in lines:
        heading = _HEADING_RE.match(line)
        if heading:
            title = _clean_markdown(heading.group(2))
            break

    section_range = _find_overview_range(lines)
    if section_range is None:
        return WorkflowOverview(title=title or Path(source_name).stem)

    start, end = section_range
    section_lines = lines[start:end]
    overview_paragraphs: list[str] = []
    use_cases: list[str] = []
    logical_blocks: list[str] = []
    active_label = "overview"

    for raw_line in section_lines:
        line = raw_line.strip()
        if not line or re.fullmatch(r"[-*_]{3,}", line):
            continue

        # Stop if an unheaded numbered implementation subsection starts within
        # the overview block; this prevents accidentally consuming detailed data.
        if _NEXT_SECTION_RE.match(line):
            break

        label_match = _LABEL_RE.match(line)
        if label_match:
            label = label_match.group("label").strip().lower()
            value = _clean_markdown(label_match.group("value"))
            if "target use case" in label or "use case" in label:
                active_label = "use_cases"
                if value:
                    use_cases.append(value)
            elif "logical block" in label:
                active_label = "logical_blocks"
                if value:
                    value = re.sub(r"^\d+(?:\.\d+)*[.)]?\s+", "", value)
                    logical_blocks.append(value)
            elif "overview" in label:
                active_label = "overview"
                if value:
                    overview_paragraphs.append(value)
            else:
                # Ignore unknown labelled material rather than treating it as
                # user requirements by default.
                active_label = "ignore"
            continue

        bullet = _BULLET_RE.match(line)
        if bullet:
            item = _clean_markdown(bullet.group("text"))
            if active_label == "logical_blocks":
                item = re.sub(r"^\d+(?:\.\d+)*[.)]?\s+", "", item)
            if not item:
                continue
            if active_label == "use_cases":
                use_cases.append(item)
            elif active_label == "logical_blocks":
                logical_blocks.append(item)
            elif active_label == "overview":
                overview_paragraphs.append(item)
            continue

        # Ignore nested headings and HTML/image lines in the overview.
        if line.startswith("#") or line.startswith("<") or line.startswith("!"):
            continue
        cleaned = _clean_markdown(line)
        if active_label == "overview":
            overview_paragraphs.append(cleaned)
        elif active_label == "use_cases" and use_cases:
            use_cases[-1] += " " + cleaned
        elif active_label == "logical_blocks" and logical_blocks:
            logical_blocks[-1] += " " + cleaned

    # Deduplicate while preserving order.
    def unique(items: Iterable[str]) -> list[str]:
        seen: set[str] = set()
        output: list[str] = []
        for item in items:
            normalized = re.sub(r"\s+", " ", item).strip()
            key = normalized.casefold()
            if normalized and key not in seen:
                seen.add(key)
                output.append(normalized)
        return output

    return WorkflowOverview(
        title=title or Path(source_name).stem,
        overview=" ".join(unique(overview_paragraphs)),
        target_use_cases=unique(use_cases),
        logical_blocks=unique(logical_blocks),
    )


def extract_overview_file(path: Path) -> WorkflowOverview:
    return extract_overview_text(path.read_text(encoding="utf-8-sig"), str(path))


def discover_readmes(root: Path) -> list[Path]:
    """Find Markdown files whose names look like workflow README files."""
    candidates = sorted(p for p in root.rglob("*.md") if p.is_file())
    # In this dataset, each workflow folder normally contains one README.
    # Keep all Markdown files so unusual naming conventions are not missed.
    return candidates


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Extract high-level workflow overviews from README Markdown files.")
    parser.add_argument("input", type=Path, help="A README .md file or a directory containing workflow folders")
    parser.add_argument("--output", type=Path, help="Output JSONL path (default: stdout)")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON when processing one README")
    args = parser.parse_args(argv)

    if not args.input.exists():
        parser.error(f"Input path does not exist: {args.input}")

    files = [args.input] if args.input.is_file() else discover_readmes(args.input)
    if not files:
        parser.error(f"No Markdown README files found under: {args.input}")

    records = []
    for readme in files:
        result = extract_overview_file(readme)
        record = {"source": str(readme), **result.to_dict()}
        records.append(record)

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("w", encoding="utf-8") as handle:
            for record in records:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    elif args.pretty and len(records) == 1:
        print(json.dumps(records[0], ensure_ascii=False, indent=2))
    else:
        for record in records:
            print(json.dumps(record, ensure_ascii=False))

    extracted = sum(bool(record["request"]) for record in records)
    print(f"Processed {len(records)} README(s); {extracted} produced non-empty requests.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
