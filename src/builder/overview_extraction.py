import argparse
import json
import re
from pathlib import Path


def clean_text(text):
    """Remove Markdown formatting while preserving readable text."""
    text = re.sub(r'!\[([^\]]*)\]\([^)]+\)', r'\1', text)
    text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
    text = re.sub(r'`([^`]+)`', r'\1', text)
    text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)
    text = re.sub(r'\*(.*?)\*', r'\1', text)
    text = re.sub(r'__(.*?)__', r'\1', text)
    text = re.sub(r'_(.*?)_', r'\1', text)
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


def read_workflow(folder):
    workflow_path = folder / "workflow.json"

    if not workflow_path.exists():
        return None

    try:
        with workflow_path.open(encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return None


def get_sticky_notes(workflow):
    """Return all Sticky Note contents from an n8n workflow."""
    if not workflow:
        return []

    notes = []

    for node in workflow.get("nodes", []):
        node_type = node.get("type", "").lower()

        if "sticky" not in node_type:
            continue

        content = node.get("parameters", {}).get("content", "")

        if content.strip():
            notes.append(content)

    return notes


def get_markdown_title(readme):
    """Get the first Markdown H1, or the first meaningful line."""
    for line in readme.splitlines():
        line = line.strip()

        if line.startswith("# "):
            return clean_text(line[2:])

    for line in readme.splitlines():
        line = line.strip()

        if line and not line.startswith(("http://", "https://", "[")):
            return clean_text(line)

    return None


def get_section(lines, heading_pattern):
    """Get a Markdown section until the next heading of equal or higher level."""
    start = None
    heading_level = None

    for i, line in enumerate(lines):
        match = re.match(r'^(#{1,6})\s+(.+)$', line.strip())

        if match and re.search(heading_pattern, match.group(2), re.I):
            start = i + 1
            heading_level = len(match.group(1))
            break

    if start is None:
        return []

    end = len(lines)

    for i in range(start, len(lines)):
        match = re.match(r'^(#{1,6})\s+(.+)$', lines[i].strip())

        if match and len(match.group(1)) <= heading_level:
            end = i
            break

    return lines[start:end]


def extract_readme_overview(readme):
    """Extract Purpose and Primary use case from Workflow Overview."""
    lines = readme.splitlines()

    section = get_section(
        lines,
        r'Workflow Overview'
    )

    if not section:
        return "", []

    section_text = "\n".join(section)

    overview_parts = []

    labels = [
        r'Purpose',
        r'Primary use case',
    ]

    for label in labels:
        pattern = (
            r'\*{0,2}\s*' + label +
            r'\s*:\s*\*{0,2}\s*(.*?)(?=\n\s*\n|\n\s*#{1,6}\s|\Z)'
        )

        match = re.search(
            pattern,
            section_text,
            flags=re.I | re.S
        )

        if match:
            value = clean_text(match.group(1))

            if value:
                overview_parts.append(value)

    # Fallback: use introductory paragraphs before the first
    # conceptual subheading, excluding setup/implementation sections.
    if not overview_parts:
        intro = []

        for line in section:
            if re.match(r'^#{3,6}\s+', line.strip()):
                break

            if line.strip():
                intro.append(line.strip())

        value = clean_text(" ".join(intro))

        if value:
            overview_parts.append(value)

    # Extract conceptual block headings only.
    logical_blocks = []

    for line in section:
        match = re.match(r'^(#{3,6})\s+(.+)$', line.strip())

        if not match:
            continue

        heading = clean_text(match.group(2))

        # Remove numbering such as 1.1 or 1.2.
        heading = re.sub(r'^\d+(?:\.\d+)*\s+', '', heading)

        # Remove parenthetical implementation details.
        heading = re.sub(r'\s*\([^)]*\)', '', heading)

        heading = heading.strip(" -:→")

        if heading:
            logical_blocks.append(heading)

    return " ".join(overview_parts), logical_blocks


def extract_sticky_overview(notes):
    """Find a high-level description in the main Sticky Note."""
    for content in notes:
        lines = content.splitlines()

        for i, line in enumerate(lines):
            if re.match(r'^#{1,6}\s+How it works\s*$', line.strip(), re.I):
                paragraphs = []

                for following in lines[i + 1:]:
                    if re.match(r'^#{1,6}\s+', following.strip()):
                        break

                    if following.strip():
                        paragraphs.append(following.strip())

                result = clean_text(" ".join(paragraphs))

                if result:
                    return result

        # Alternative: Sticky Note with Overview section.
        for i, line in enumerate(lines):
            if re.match(r'^#{1,6}\s+.*Overview.*$', line.strip(), re.I):
                paragraphs = []

                for following in lines[i + 1:]:
                    if re.match(r'^#{1,6}\s+', following.strip()):
                        break

                    if following.strip():
                        paragraphs.append(following.strip())

                result = clean_text(" ".join(paragraphs))

                if result:
                    return result

    return ""


def extract_sticky_blocks(notes):
    """Extract conceptual titles from secondary Sticky Notes."""
    blocks = []

    for content in notes:
        lines = content.splitlines()

        headings = []

        for line in lines:
            match = re.match(r'^#{1,6}\s+(.+)$', line.strip())

            if match:
                heading = clean_text(match.group(1))

                if re.search(
                    r'overview|setup|prerequisites|customization|'
                    r'before running|security|checklist',
                    heading,
                    re.I
                ):
                    continue

                headings.append(heading)

        if headings:
            # Use the first meaningful heading of this note.
            heading = headings[0]
            heading = re.sub(r'^\d+(?:\.\d+)*\s+', '', heading)
            heading = re.sub(r'\s*\([^)]*\)', '', heading)
            heading = heading.strip(" -:→")

            if heading and heading not in blocks:
                blocks.append(heading)

    return blocks


def extract_workflow_context(folder):
    """Build one high-level context record for a workflow folder."""
    workflow = read_workflow(folder)

    readme_path = folder / "readme.md"

    readme = (
        readme_path.read_text(encoding="utf-8", errors="replace")
        if readme_path.exists()
        else ""
    )

    notes = get_sticky_notes(workflow)

    workflow_name = (
        workflow.get("name")
        if workflow and isinstance(workflow.get("name"), str)
        else None
    )

    readme_title = get_markdown_title(readme)
    sticky_title = None

    if notes:
        first_heading = re.search(r'^#{1,6}\s+(.+)$', notes[0], re.M)
        if first_heading:
            sticky_title = clean_text(first_heading.group(1))

    title = workflow_name or readme_title or sticky_title or folder.name

    readme_overview, readme_blocks = extract_readme_overview(readme)
    sticky_overview = extract_sticky_overview(notes)
    sticky_blocks = extract_sticky_blocks(notes)

    # Prefer the README overview when available.
    # Otherwise, use the main Sticky Note.
    overview = readme_overview or sticky_overview

    # Prefer README conceptual headings; use Sticky Notes as fallback.
    logical_blocks = readme_blocks or sticky_blocks

    sources = []

    if readme_title or readme_overview or readme_blocks:
        sources.append("readme")

    if notes and (sticky_overview or sticky_blocks):
        sources.append("sticky_notes")

    source_type = "+".join(sources) if sources else "none"

    return {
        "workflow_id": folder.name,
        "title": title,
        "overview": overview,
        "logical_blocks": logical_blocks,
        "source_type": source_type
    }


def discover_workflow_folders(input_dir):
    """Find folders containing workflow.json."""
    return sorted(
        folder.parent
        for folder in input_dir.rglob("workflow.json")
    )


def extract_dataset(input_dir, output_file):
    input_dir = Path(input_dir)
    output_file = Path(output_file)

    folders = discover_workflow_folders(input_dir)

    output_file.parent.mkdir(parents=True, exist_ok=True)

    records = []

    with output_file.open("w", encoding="utf-8") as f:
        for folder in folders:
            record = extract_workflow_context(folder)
            records.append(record)

            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    return records


def main():
    parser = argparse.ArgumentParser(
        description="Extract high-level context from n8n workflows."
    )

    parser.add_argument("input", help="Directory containing workflow folders")
    parser.add_argument("--output", required=True, help="Output JSONL file")

    args = parser.parse_args()

    records = extract_dataset(args.input, args.output)

    print(f"Processed workflows: {len(records)}")
    print(f"Output: {args.output}")

    counts = {}

    for record in records:
        source = record["source_type"]
        counts[source] = counts.get(source, 0) + 1

    print("Source distribution:", counts)


if __name__ == "__main__":
    main()

