
"""Extract high-level workflow requirements from n8n README files and Sticky Notes.

Extraction priority:
1. README's Workflow Overview section.
2. Workflow JSON Sticky Notes when the README has no useful overview.
3. Workflow name as a title fallback.

Detailed implementation sections, node parameters, credentials, expressions,
and reproduction instructions are intentionally excluded.

Usage:
    python -m builder.overview_extraction /path/to/readme.md
    python -m builder.overview_extraction /path/to/workflow-folder --output overview.jsonl
    python -m builder.overview_extraction /path/to/dataset --output overview.jsonl
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterable


# ---------------------------------------------------------------------
# Markdown patterns
# ---------------------------------------------------------------------

_HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s+(.+?)\s*#*\s*$")

_OVERVIEW_HEADING_RE = re.compile(
    r"^\s*(?:\d+(?:\.\d+)*[.)]?\s*)?workflow\s+overview\s*$",
    re.I,
)

_LABEL_RE = re.compile(
    r"^\s*\*\*(?P<label>[^*]+?)\s*:\*\*\s*(?P<value>.*)$"
)

_BULLET_RE = re.compile(
    r"^\s*(?:[-*+] |\d+[.)] )(?P<text>.*)$"
)

_INLINE_MD_RE = re.compile(r"[`*_~]")

_EXCLUDED_STICKY_HEADINGS = {
    "setup",
    "setup steps",
    "customization",
    "customisation",
    "general notes",
    "resources",
    "reproducing the workflow",
}

_EXCLUDED_README_HEADINGS = (
    "block-by-block analysis",
    "nodes involved",
    "node details",
    "input/output connections",
    "summary table",
    "reproducing the workflow",
    "general notes",
)


# ---------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------

@dataclass
class WorkflowOverview:
    """High-level, implementation-independent workflow description."""

    title: str = ""
    overview: str = ""
    target_use_cases: list[str] = field(default_factory=list)
    logical_blocks: list[str] = field(default_factory=list)
    source_type: str = "none"

    def to_request(self) -> str:
        """Compose a deterministic text representation of the context."""

        parts: list[str] = []

        if self.overview:
            parts.append(self.overview)

        if self.target_use_cases:
            parts.append(
                "Relevant use cases: "
                + "; ".join(self.target_use_cases)
                + "."
            )

        if self.logical_blocks:
            parts.append(
                "The workflow should: "
                + "; ".join(self.logical_blocks)
                + "."
            )

        return "\n\n".join(parts).strip()

    def to_dict(self, include_request: bool = True) -> dict:
        result = asdict(self)

        if include_request:
            result["request"] = self.to_request()

        return result

    def has_content(self) -> bool:
        """Return whether useful descriptive information was extracted."""

        return bool(
            self.overview.strip()
            or self.target_use_cases
            or self.logical_blocks
        )


# ---------------------------------------------------------------------
# General helpers
# ---------------------------------------------------------------------

def _clean_markdown(text: str) -> str:
    """Remove lightweight Markdown formatting while preserving wording."""

    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = _INLINE_MD_RE.sub("", text)

    return re.sub(r"\s+", " ", text).strip()


def _unique(items: Iterable[str]) -> list[str]:
    """Deduplicate strings while preserving their original order."""

    seen: set[str] = set()
    output: list[str] = []

    for item in items:
        normalized = re.sub(r"\s+", " ", item).strip()
        key = normalized.casefold()

        if normalized and key not in seen:
            seen.add(key)
            output.append(normalized)

    return output


def _remove_numbering(text: str) -> str:
    """Remove numbering such as '1.1' or '2)' from a heading."""

    return re.sub(
        r"^\s*\d+(?:\.\d+)*[.)]?\s*",
        "",
        text,
    ).strip()


def _clean_block_heading(text: str) -> str:
    """Keep conceptual block names, excluding parenthetical details."""

    text = _remove_numbering(text)

    # Parentheses often contain implementation details such as:
    # (Form -> Video ID), (RapidAPI -> Gemini Audio), etc.
    text = re.sub(r"\s*\([^)]*\)", "", text)

    return _clean_markdown(text)


def _is_excluded_section_heading(text: str) -> bool:
    normalized = _remove_numbering(text).casefold()

    return any(
        normalized.startswith(excluded)
        for excluded in _EXCLUDED_README_HEADINGS
    )


# ---------------------------------------------------------------------
# README extraction
# ---------------------------------------------------------------------

def _find_overview_range(
    lines: list[str],
) -> tuple[int, int, int] | None:
    """Return (start, end, heading_level) for Workflow Overview."""

    for index, line in enumerate(lines):
        match = _HEADING_RE.match(line)

        if not match:
            continue

        heading_text = match.group(2).strip()

        if not _OVERVIEW_HEADING_RE.match(heading_text):
            continue

        level = len(match.group(1))
        end = len(lines)

        for next_index in range(index + 1, len(lines)):
            next_heading = _HEADING_RE.match(lines[next_index])

            if next_heading and len(next_heading.group(1)) <= level:
                end = next_index
                break

        return index + 1, end, level

    return None


def extract_overview_text(
    markdown: str,
    source_name: str = "",
) -> WorkflowOverview:
    """Extract overview paragraphs, use cases, and conceptual blocks.

    Supports:
    - Workflow Overview paragraphs.
    - Target Use Cases and Logical Blocks labels.
    - Numbered conceptual headings such as '1.1 Input Reception'.
    - Nested implementation headings, which are ignored.
    """

    lines = (
        markdown.replace("\r\n", "\n")
        .replace("\r", "\n")
        .split("\n")
    )

    title = ""

    for line in lines:
        heading = _HEADING_RE.match(line)

        if heading:
            title = _clean_markdown(heading.group(2))
            break

    section = _find_overview_range(lines)

    if section is None:
        return WorkflowOverview(
            title=title or Path(source_name).stem,
            source_type="none",
        )

    start, end, section_level = section
    section_lines = lines[start:end]

    overview_paragraphs: list[str] = []
    use_cases: list[str] = []
    logical_blocks: list[str] = []

    active_label = "overview"
    current_block_index: int | None = None

    for raw_line in section_lines:
        line = raw_line.strip()

        if not line or re.fullmatch(r"[-*_]{3,}", line):
            continue

        heading = _HEADING_RE.match(line)

        if heading:
            heading_level = len(heading.group(1))
            heading_text = heading.group(2).strip()

            # Only direct children of Workflow Overview are considered
            # conceptual logical blocks.
            if heading_level == section_level + 1:
                if _is_excluded_section_heading(heading_text):
                    break

                block_name = _clean_block_heading(heading_text)

                if block_name:
                    logical_blocks.append(block_name)
                    current_block_index = len(logical_blocks) - 1
                    active_label = "logical_blocks"

            # Ignore deeper headings because they usually describe
            # individual nodes or implementation details.
            continue

        label_match = _LABEL_RE.match(line)

        if label_match:
            label = label_match.group("label").strip().lower()
            value = _clean_markdown(label_match.group("value"))

            current_block_index = None

            if "target use case" in label or "use case" in label:
                active_label = "use_cases"

                if value:
                    use_cases.append(value)

            elif "logical block" in label:
                active_label = "logical_blocks"

                if value:
                    logical_blocks.append(_remove_numbering(value))
                    current_block_index = len(logical_blocks) - 1

            elif "overview" in label:
                active_label = "overview"

                if value:
                    overview_paragraphs.append(value)

            else:
                active_label = "ignore"

            continue

        bullet = _BULLET_RE.match(line)

        if bullet:
            item = _clean_markdown(bullet.group("text"))

            if not item:
                continue

            if active_label == "use_cases":
                use_cases.append(item)

            elif active_label == "logical_blocks":
                item = _remove_numbering(item)
                logical_blocks.append(item)
                current_block_index = len(logical_blocks) - 1

            elif active_label == "overview":
                overview_paragraphs.append(item)

            continue

        # Ignore images, HTML, and other non-prose lines.
        if line.startswith(("<", "!", "|")):
            continue

        cleaned = _clean_markdown(line)

        if not cleaned:
            continue

        if active_label == "overview":
            overview_paragraphs.append(cleaned)

        elif active_label == "use_cases" and use_cases:
            use_cases[-1] += " " + cleaned

        elif (
            active_label == "logical_blocks"
            and current_block_index is not None
        ):
            # Preserve a short conceptual description when it appears
            # directly under a logical block heading.
            logical_blocks[current_block_index] += " " + cleaned

    overview = " ".join(_unique(overview_paragraphs))

    use_cases = _unique(use_cases)
    logical_blocks = _unique(logical_blocks)

    result = WorkflowOverview(
        title=title or Path(source_name).stem,
        overview=overview,
        target_use_cases=use_cases,
        logical_blocks=logical_blocks,
        source_type="readme",
    )

    if not result.has_content():
        result.source_type = "none"

    return result


def extract_overview_file(path: Path) -> WorkflowOverview:
    """Extract the README overview from a Markdown file."""

    markdown = path.read_text(encoding="utf-8-sig")

    return extract_overview_text(markdown, str(path))


# ---------------------------------------------------------------------
# Sticky Notes extraction
# ---------------------------------------------------------------------

def _extract_sticky_note_description(content: str) -> str:
    """Extract descriptive text from one Sticky Note.

    Preferred section:
        How it works

    If absent, use the first descriptive paragraph before setup,
    customization, or other excluded sections.
    """

    lines = content.replace("\r\n", "\n").split("\n")

    how_it_works_start: int | None = None
    how_it_works_level: int | None = None

    for index, line in enumerate(lines):
        heading = _HEADING_RE.match(line)

        if not heading:
            continue

        heading_text = _remove_numbering(heading.group(2)).casefold()

        if heading_text in {"how it works", "workflow overview", "overview"}:
            how_it_works_start = index + 1
            how_it_works_level = len(heading.group(1))
            break

    if how_it_works_start is not None:
        selected_lines: list[str] = []

        for line in lines[how_it_works_start:]:
            heading = _HEADING_RE.match(line)

            if heading and len(heading.group(1)) <= how_it_works_level:
                break

            selected_lines.append(line)

        paragraphs = []

        for line in selected_lines:
            line = line.strip()

            if not line or line.startswith(("-", "*", "+", "<", "!")):
                continue

            cleaned = _clean_markdown(line)

            if cleaned:
                paragraphs.append(cleaned)

        return " ".join(_unique(paragraphs))

    # Fallback for Sticky Notes without a "How it works" heading.
    paragraphs = []

    for line in lines:
        line = line.strip()

        if not line:
            continue

        heading = _HEADING_RE.match(line)

        if heading:
            heading_text = _remove_numbering(
                heading.group(2)
            ).casefold()

            if heading_text in _EXCLUDED_STICKY_HEADINGS:
                break

            continue

        if line.startswith(("-", "*", "+", "<", "!")):
            continue

        cleaned = _clean_markdown(line)

        if cleaned:
            paragraphs.append(cleaned)

    return " ".join(_unique(paragraphs))


def extract_sticky_notes(
    workflow_path: Path,
) -> WorkflowOverview:
    """Extract high-level descriptions from n8n Sticky Note nodes."""

    try:
        workflow = json.loads(
            workflow_path.read_text(encoding="utf-8-sig")
        )
    except (OSError, json.JSONDecodeError):
        return WorkflowOverview(source_type="none")

    if not isinstance(workflow, dict):
        return WorkflowOverview(source_type="none")

    workflow_name = str(workflow.get("name") or "").strip()

    descriptions: list[str] = []

    nodes = workflow.get("nodes", [])

    if not isinstance(nodes, list):
        nodes = []

    for node in nodes:
        if not isinstance(node, dict):
            continue

        if node.get("type") != "n8n-nodes-base.stickyNote":
            continue

        parameters = node.get("parameters", {})

        if not isinstance(parameters, dict):
            continue

        content = parameters.get("content", "")

        if not isinstance(content, str) or not content.strip():
            continue

        description = _extract_sticky_note_description(content)

        if description:
            descriptions.append(description)

    descriptions = _unique(descriptions)

    # Prefer the longest description. In many workflows, the main
    # Sticky Note contains a complete explanation while the remaining
    # notes repeat parts of that explanation.
    if descriptions:
        main_description = max(descriptions, key=len)

        return WorkflowOverview(
            title=workflow_name,
            overview=main_description,
            source_type="sticky_notes",
        )

    return WorkflowOverview(
        title=workflow_name,
        source_type="none",
    )


# ---------------------------------------------------------------------
# Combining README and workflow JSON
# ---------------------------------------------------------------------

def find_workflow_json(folder: Path) -> Path | None:
    """Find the main n8n workflow JSON in a workflow folder.

    Metadata JSON files are excluded. A valid workflow should contain
    a nodes list.
    """

    preferred = folder / "workflow.json"

    if preferred.is_file():
        return preferred

    candidates = sorted(folder.glob("*.json"))

    for candidate in candidates:
        if "metadata" in candidate.name.casefold():
            continue

        try:
            data = json.loads(
                candidate.read_text(encoding="utf-8-sig")
            )
        except (OSError, json.JSONDecodeError):
            continue

        if isinstance(data, dict) and isinstance(data.get("nodes"), list):
            return candidate

    return None


def build_workflow_context(
    readme_path: Path,
    workflow_path: Path | None = None,
) -> WorkflowOverview:
    """Build the best available context from README and workflow JSON.

    README overview takes priority. Sticky Notes are used only when
    the README does not contain meaningful overview information.
    """

    readme_result = extract_overview_file(readme_path)

    if readme_result.has_content():
        return readme_result

    if workflow_path is None:
        workflow_path = find_workflow_json(readme_path.parent)

    if workflow_path is None or not workflow_path.is_file():
        return readme_result

    sticky_result = extract_sticky_notes(workflow_path)

    if sticky_result.has_content():
        # Keep the README title when available; otherwise use the
        # workflow's own name.
        sticky_result.title = (
            readme_result.title or sticky_result.title
        )

        return sticky_result

    # Preserve the title even when neither source has useful context.
    return WorkflowOverview(
        title=readme_result.title or sticky_result.title,
        source_type="none",
    )


# ---------------------------------------------------------------------
# Dataset discovery
# ---------------------------------------------------------------------

def discover_readmes(root: Path) -> list[Path]:
    """Find Markdown README files recursively."""

    return sorted(
        path
        for path in root.rglob("*.md")
        if path.is_file()
    )


# ---------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Extract high-level workflow overviews from README "
            "files and n8n Sticky Notes."
        )
    )

    parser.add_argument(
        "input",
        type=Path,
        help="A README file or a directory containing workflow folders",
    )

    parser.add_argument(
        "--output",
        type=Path,
        help="Output JSONL path (default: stdout)",
    )

    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Pretty-print JSON when processing one README",
    )

    args = parser.parse_args(argv)

    if not args.input.exists():
        parser.error(f"Input path does not exist: {args.input}")

    if args.input.is_file():
        if args.input.suffix.lower() != ".md":
            parser.error("Input file must be a Markdown README (.md)")

        files = [args.input]
    else:
        files = discover_readmes(args.input)

    if not files:
        parser.error(
            f"No Markdown README files found under: {args.input}"
        )

    records = []

    for readme in files:
        result = build_workflow_context(readme)

        record = {
            "source": str(readme),
            **result.to_dict(),
        }

        records.append(record)

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)

        with args.output.open("w", encoding="utf-8") as handle:
            for record in records:
                handle.write(
                    json.dumps(record, ensure_ascii=False) + "\n"
                )

    elif args.pretty and len(records) == 1:
        print(
            json.dumps(
                records[0],
                ensure_ascii=False,
                indent=2,
            )
        )

    else:
        for record in records:
            print(json.dumps(record, ensure_ascii=False))

    readme_count = sum(
        record["source_type"] == "readme"
        for record in records
    )

    sticky_count = sum(
        record["source_type"] == "sticky_notes"
        for record in records
    )

    empty_count = sum(
        not record["request"]
        for record in records
    )

    print(
        f"Processed {len(records)} README(s): "
        f"{readme_count} from README, "
        f"{sticky_count} from Sticky Notes, "
        f"{empty_count} without extracted context.",
        file=sys.stderr,
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

