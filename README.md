# LexaFlow Builder

Module 1 (**Workflow Builder**) of the **LexaFlow** graduation research project: generating, testing, and repairing n8n workflows with compact Large Language Models.

Phase 1 provides a zero-dependency Python pipeline for cleaning, normalizing, deduplicating, clustering, and profiling the raw n8n workflow corpus into a deterministic, SFT-ready dataset (`clean_workflows.jsonl`) shared by both Direct-JSON and IR + Compiler experiments.

## Setup and Checks

Use Python 3.11+:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e '.[dev]' -c constraints-dev.txt
$python = '.\.venv\Scripts\python.exe'
& $python -m pytest tests/test_pipeline.py -q
& $python -m ruff check src/builder/clean.py src/builder/dedup.py src/builder/analyze.py tests/test_pipeline.py
```

## Run Phase 1 Pipeline

Place raw workflow folders under `data/raw/` (ignored by Git) and run the three stages sequentially:

```powershell
$python = '.\.venv\Scripts\python.exe'
& $python -m builder.clean --input data/raw --output data/processed/phase1
& $python -m builder.dedup --dir data/processed/phase1 --threshold 0.80
& $python -m builder.analyze --dir data/processed/phase1 --catalog configs/n8n-node-catalog.json
```

## Architecture and Outputs

| Module | Responsibility |
| --- | --- |
| `src/builder/clean.py` | Strict JSON loading, schema/graph validation, overview extraction, UI-noise/sticky-note/credential/cache/row-UUID stripping, secret redaction, and canonical topological ordering. |
| `src/builder/dedup.py` | Exact canonical workflow deduplication, canonical structural hashing (`structure_hash`), and MinHash LSH + exact Jaccard near-duplicate clustering (`cluster_id`). |
| `src/builder/analyze.py` | Dataset accounting, duplicate/cluster statistics, node/operation bias & catalog coverage (`configs/n8n-node-catalog.json`), and graph complexity metrics. |
| `src/builder/overview_extraction.py` | README & Sticky Note overview parser feeding NL-pair generation. |
| `src/builder/nl_request_generator.py` | Qwen prompt builder and inference utility for natural-language user request synthesis. |

### Phase 1 Outputs (`data/processed/phase1/`, Git-ignored)

- `clean_workflows.jsonl` — one SFT-normalized workflow record per line (`id`, `source_file`, `source_sha256`, `overview`, `workflow`, `structure_hash`, `cluster_id`).
- `dropped.csv` — deterministic exclusion log (`source_file,reason`) accounting for every non-retained raw JSON file.
- `summary.json` — compact (< 100 KB) aggregate distributions, percentiles, and bias metrics.
- `report.md` — concise Markdown summary of dataset accounting, clustering, node/operation bias, and graph complexity.

See the [Phase 1 Freeze Review](docs/phase1-review.md), [Preparation Guide](docs/Dataset/preparation.md), [Dataset Report](reports/Dataset/dataset.md), and [research roadmap](docs/Architecure/builder_module_stepbystep_updated.md).
