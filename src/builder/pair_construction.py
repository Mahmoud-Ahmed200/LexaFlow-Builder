
import json
from pathlib import Path


def load_generated_requests(requests_file):
    """Load generated NL requests from JSONL."""

    requests = {}

    with open(requests_file, "r", encoding="utf-8") as f:
        for line_number, line in enumerate(f, start=1):
            if not line.strip():
                continue

            record = json.loads(line)
            workflow_id = record["workflow_id"]

            if workflow_id in requests:
                raise ValueError(
                    f"Duplicate workflow ID: {workflow_id}"
                )

            requests[workflow_id] = record["nl_request"]

    return requests


def construct_pairs(requests_file, workflows_dir, output_file):
    """Pair each NL request with its original workflow JSON."""

    requests = load_generated_requests(requests_file)

    workflows_dir = Path(workflows_dir)
    output_file = Path(output_file)

    output_file.parent.mkdir(parents=True, exist_ok=True)

    paired_count = 0
    missing_workflows = []

    with open(output_file, "w", encoding="utf-8") as out:

        for workflow_id, nl_request in requests.items():

            workflow_file = (
                workflows_dir / workflow_id / "workflow.json"
            )

            if not workflow_file.exists():
                missing_workflows.append(workflow_id)
                continue

            with open(workflow_file, "r", encoding="utf-8") as f:
                workflow = json.load(f)

            pair = {
                "workflow_id": workflow_id,
                "nl_request": nl_request,
                "workflow": workflow
            }

            out.write(
                json.dumps(pair, ensure_ascii=False) + "\n"
            )

            paired_count += 1

    return {
        "total_requests": len(requests),
        "paired": paired_count,
        "missing_workflows": missing_workflows,
        "output_file": str(output_file)
    }
