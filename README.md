# LexaFlow Builder

Module 1 (**Workflow Builder**) of the **LexaFlow** graduation research project: generating, testing, and repairing n8n workflows with compact Large Language Models.

## Pipeline Status

| Stage | Status | Output |
| --- | --- | --- |
| **Phase 1 — Clean, Dedup, Cluster & Profile** | Frozen | `data/processed/phase1/clean_workflows.jsonl` (9,971 workflows) |
| **Step 3 (v2) — Graph-Grounded NL–Workflow Pairs** | Complete | `data/pairs_v2/nl_pairs.jsonl` (9,785 pairs; 0 hard leaks; [audit summary](reports/step3_v2/audit_summary.md)) |
| **Step 4 — Cluster-Aware Splits & SFT Formatting** | Upcoming | Train / validation / test splits (Direct JSON & IR tracks) |

## Repository Layout

```text
LexaFlow-Builder/
├── configs/
│   └── n8n-node-catalog.json
├── data/                         # Local-only (gitignored except data/README.md)
│   ├── README.md
│   ├── raw/                      # Frozen raw workflow corpus
│   ├── processed/phase1/         # Frozen Phase 1 outputs (clean_workflows.jsonl)
│   ├── pairs/                    # Protected v1 baseline directory
│   └── pairs_v2/                 # Canonical Step 3 v2 outputs (nl_pairs.jsonl, nl_pairs_failed.csv)
├── docs/                         # Architecture & dataset documentation
├── notebooks/
│   └── step3_nl_pairs_colab.ipynb
├── reports/
│   ├── Dataset/dataset.md
│   └── step3_v2/                 # Tracked Step 3 v2 manifest & audit reports
│       ├── audit_sample_150.md
│       ├── audit_summary.md
│       └── generation_manifest.json
├── scripts/
│   └── audit_nl_pairs.py         # Read-only auditor & 150-pair audit pack sampler
├── src/builder/
│   ├── __init__.py
│   ├── clean.py                  # Phase 1: validation, cleaning, secret redaction, topo sort
│   ├── dedup.py                  # Phase 1: exact dedup, structure_hash, MinHash LSH clustering
│   ├── analyze.py                # Phase 1: profiling & bias report
│   ├── overview_extraction.py    # README & sticky-note overview parser
│   └── nl_pairs.py               # Step 3 v2: filtered digest, openers, validation, vLLM runner
├── tests/
│   ├── fixtures/
│   ├── test_audit_nl_pairs.py
│   ├── test_nl_pairs.py
│   ├── test_overview_extraction.py
│   └── test_pipeline.py
├── pyproject.toml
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

**Batch GPU generation (Colab Pro A100 / L4 via offline vLLM; see [step3_nl_pairs_colab.ipynb](notebooks/step3_nl_pairs_colab.ipynb)):**

```bash
python -m builder.nl_pairs \
  --input data/processed/phase1/clean_workflows.jsonl \
  --output data/pairs_v2/nl_pairs.jsonl \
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
  --pairs data/pairs_v2/nl_pairs.jsonl `
  --failed data/pairs_v2/nl_pairs_failed.csv `
  --export-audit-sample reports/step3_v2/audit_sample_150.md
```

## Documentation & Reports

- [Phase 1 Freeze Review](docs/phase1-review.md)
- [Dataset Preparation Guide](docs/Dataset/preparation.md)
- [Dataset Report](reports/Dataset/dataset.md)
- [Step 3 v2 Audit Summary](reports/step3_v2/audit_summary.md)
- [Builder Research Roadmap](docs/Architecure/builder_module_stepbystep_updated.md)
