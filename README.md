# LexaFlow Builder

Module 1 (**Workflow Builder**) of the **LexaFlow** graduation research project: generating, testing, and repairing n8n workflows with compact Large Language Models.

## Pipeline Status

| Stage | Status | Output |
| --- | --- | --- |
| **Phase 1 — Clean, Dedup, Cluster & Profile** | Frozen | `data/processed/phase1/clean_workflows.jsonl` (9,971 workflows) |
| **Step 3 (v2) — Graph-Grounded NL–Workflow Pairs** | Generation frozen | `data/pairs/nl_pairs.jsonl` (9,785 accepted pairs; historical [generation audit](reports/step3_v2/audit_summary.md)) |
| **Pre-split review and preparation** | Complete for the scoped first experiment | `data/pre_split/` (7,392 eligible workflows; [completed review](reports/pre_split/review.md)) |
| **Step 4a — Group-Based Splits** | Complete | 5,914 train / 739 validation / 739 test ([split report](reports/splits_v2/report.md)) |
| **Step 4b — Model Input Formatting** | Upcoming | Direct JSON chat formatting; reuse the same assignments for later IR experiments |

## Current result

The prepared 7,392 workflows now have reproducible assignments: **5,914 train, 739 validation, and 739 test**, using an 80/10/10 workflow target and seed 42. Use `data/splits/` for subsequent experiments and retain the assignments in `reports/splits_v2/`. The 2,393 held accepted pairs and 186 original generation failures remain outside this experiment. See the [split report](reports/splits_v2/report.md) for actual counts and the [splitting guide](docs/splitting.md) for the algorithm, data contract, and reproduction commands.

Read the [completed review](reports/pre_split/review.md) for the scope and counts, and [preparation guide](docs/pre_split_v2.md) for the optional rerun command. The reference 8K token budget is provisional; static review does not certify runtime success. Historical coverage and hard-leak metrics are not semantic accuracy or cross-split leakage measurements.

## Repository Layout

```text
LexaFlow-Builder/
├── configs/
│   └── n8n-node-catalog.json
├── data/                         # Local-only (gitignored except data/README.md)
│   ├── README.md
│   ├── raw/                      # Frozen raw workflow corpus
│   ├── processed/phase1/         # Frozen Phase 1 outputs (clean_workflows.jsonl)
│   ├── pairs/                    # Canonical Step 3 NL–workflow pairs
│   ├── pre_split/                # Eligible data, holds, token counts, and full-corpus groups
│   └── splits/                   # Train, validation, and test records; local-only
├── docs/                         # Architecture & dataset documentation
├── notebooks/
│   └── LexaflowV2.ipynb
├── reports/
│   ├── Dataset/dataset.md
│   ├── pre_split/                # Completed review, decisions, evidence, and verification
│   ├── splits_v2/                # Frozen assignments, split report, manifest, validation
│   └── step3_v2/                 # Tracked Step 3 v2 manifest & audit reports
│       ├── audit_sample_150.md
│       ├── audit_summary.md
│       └── generation_manifest.json
├── scripts/
│   ├── audit_nl_pairs.py         # Read-only auditor & 150-pair audit pack sampler
│   └── prepare_presplit.py      # Apply reviewed changes and prepare the eligible set
├── src/builder/
│   ├── __init__.py
│   ├── clean.py                  # Phase 1: validation, cleaning, secret redaction, topo sort
│   ├── dedup.py                  # Phase 1: exact dedup, structure_hash, MinHash LSH clustering
│   ├── analyze.py                # Phase 1: profiling & bias report
│   ├── overview_extraction.py    # README & sticky-note overview parser
│   ├── nl_pairs.py               # Step 3 v2: filtered digest, openers, validation, vLLM runner
│   └── split.py                  # Step 4a: deterministic group-based split allocation
├── tests/
│   ├── fixtures/
│   ├── test_audit_nl_pairs.py
│   ├── test_nl_pairs.py
│   ├── test_overview_extraction.py
│   ├── test_pipeline.py
│   ├── test_prepare_presplit.py
│   └── test_split.py
├── pyproject.toml
├── requirements-preparation.txt # Optional tokenizer dependencies
└── constraints-dev.txt
```

## Setup and Checks

Use Python 3.11+:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e '.[dev]' -c constraints-dev.txt
.\.venv\Scripts\ruff.exe check src tests scripts
.\.venv\Scripts\pytest.exe -q
```

## CLI Commands

### Phase 1 Pipeline (Frozen)

```powershell
.\.venv\Scripts\python.exe -m builder.clean --input data/raw --output data/processed/phase1
.\.venv\Scripts\python.exe -m builder.dedup --dir data/processed/phase1 --threshold 0.80
.\.venv\Scripts\python.exe -m builder.analyze --dir data/processed/phase1 --catalog configs/n8n-node-catalog.json
```

### Step 3 (v2) — NL–Workflow Pair Construction

**CPU dry-run (60-workflow stratified pilot + regression inspection, zero `vllm` import):**

```powershell
.\.venv\Scripts\python.exe -m builder.nl_pairs `
  --input data/processed/phase1/clean_workflows.jsonl `
  --limit 60 --stratified --seed 42 `
  --pin-ids wf-00001,wf-06321,wf-05948,wf-00881,wf-08060,wf-01964,wf-09236,wf-04960 `
  --show-ids wf-05948,wf-00881,wf-08060,wf-01964,wf-09236,wf-04960,wf-00001,wf-06321 `
  --dry-run
```

**Batch GPU generation (Colab Pro A100 / L4 via offline vLLM; see [LexaflowV2.ipynb](notebooks/LexaflowV2.ipynb)):**

```bash
python -m builder.nl_pairs \
  --input data/processed/phase1/clean_workflows.jsonl \
  --output data/pairs/nl_pairs.jsonl \
  --model Qwen/Qwen3-14B \
  --chunk-size 250 \
  --max-retries 2 \
  --max-model-len 4096 \
  --max-output-tokens 512 \
  --gpu-memory-utilization 0.90
```

**Read-only audit & deterministic 150-pair audit pack export:**

```powershell
.\.venv\Scripts\python.exe scripts/audit_nl_pairs.py `
  --clean data/processed/phase1/clean_workflows.jsonl `
  --pairs data/pairs/nl_pairs.jsonl `
  --failed data/pairs/nl_pairs_failed.csv `
  --export-audit-sample reports/step3_v2/audit_sample_150.md
```

### Step 4a — Split the prepared workflows

```powershell
.\.venv\Scripts\python.exe -m builder.split --input data/pre_split --output data/splits --seed 42 --ratios 0.8 0.1 0.1
```

The destination must be new; use `data/splits_rerun` to reproduce a completed
run. No tokenizer or model dependencies are required. The project archive keeps
dataset payloads separate; merge the split-data archive into the same project
folder to use the completed run. See [docs/splitting.md](docs/splitting.md).

## Documentation & Reports

- [Completed Split Report](reports/splits_v2/report.md)
- [Splitting Guide](docs/splitting.md)
- [Split Validation Record](reports/splits_v2/validation.md)
- [Completed Pre-split Review](reports/pre_split/review.md)
- [Preparation and Reproduction Guide](docs/pre_split_v2.md)
- [Phase 1 Freeze Review](docs/phase1-review.md)
- [Dataset Preparation Guide](docs/Dataset/preparation.md)
- [Dataset Report](reports/Dataset/dataset.md)
- [Step 3 v2 Audit Summary](reports/step3_v2/audit_summary.md)
- [Builder Research Roadmap](docs/Architecure/builder_module_stepbystep_updated.md)
