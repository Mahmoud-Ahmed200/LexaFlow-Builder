# LexaFlow — Codex Project Instructions

## 1. Project Overview

LexaFlow is a university graduation research project that aims to generate, test, execute, diagnose, and repair n8n automation workflows using Large Language Models.

The project consists of three major modules:

1. **Builder:** Convert natural-language requirements into correct, executable n8n workflows.
2. **Tester:** Generate hierarchical tests for nodes, workflow blocks, and complete workflows.
3. **Repairer:** Analyze execution failures and automatically repair workflows.

We are currently implementing only the **Builder** module.

## 2. Builder Research Objectives

The Builder investigates how an approximately 8B–9B parameter language model can generate n8n workflows.

We want to compare multiple approaches experimentally:

- Direct generation of complete n8n JSON.
- Generation of a compact intermediate representation (IR), followed by deterministic compilation into n8n JSON.

We will investigate how dataset composition, structural complexity, node frequency, and training strategies affect workflow generation.

**Important:** These are research hypotheses. Do not assume that one approach is superior before experiments demonstrate it.

## 3. Technology Stack

Use the following initial technologies:

- Python 3.11+ for dataset processing, evaluation, and ML code (Phase 1 uses pure Python standard library only).
- PyTorch, Hugging Face Transformers and PEFT for model experiments and NL-pair generation.
- pytest and ruff for automated testing and linting.
- n8n as the target workflow execution engine.
- Docker for a future isolated n8n environment.
- YAML or JSON for configurations.
- Git and GitHub for version control.

## 4. Phase 1 Pipeline Architecture (Frozen)

Phase 1 cleans, deduplicates, clusters, and profiles raw n8n workflows using a lean 3-module pipeline (no separate inventory, provenance, or post-hoc verification layers):

1. `src/builder/clean.py` — Load raw JSONs (`--input data/raw --output data/processed/phase1`), drop companion metadata and structurally invalid workflows into `dropped.csv`, extract `overview` (via `overview_extraction.py`), strip UI/instance metadata, sticky notes, credentials, dropdown caches, and UI row UUIDs, redact literal secrets without breaking dynamic `{{ ... }}` expressions, and sort nodes/connections/keys into canonical topological order.
2. `src/builder/dedup.py` — Drop exact cleaned duplicates into `dropped.csv`, compute `structure_hash`, and group near-duplicate templates via MinHash LSH + exact Jaccard (`cluster_id`) so downstream train/val/test splits never leak template variants.
3. `src/builder/analyze.py` — Profile `clean_workflows.jsonl` + `dropped.csv` against `configs/n8n-node-catalog.json` into a compact `summary.json` (< 100 KB) and `report.md`.

Parallel Phase 2 preparation modules in `src/builder/`:
- `overview_extraction.py` and `nl_request_generator.py` convert workflow overviews into natural-language user requests.

All raw and processed datasets (`data/raw/`, `data/processed/`) are local-only and ignored in Git.

## 5. Repository Layout

```text
LexaFlow-Builder/
├── configs/n8n-node-catalog.json
├── src/builder/
│   ├── __init__.py
│   ├── clean.py
│   ├── dedup.py
│   ├── analyze.py
│   ├── overview_extraction.py
│   └── nl_request_generator.py
├── tests/
│   ├── fixtures/
│   ├── test_pipeline.py
│   └── test_overview_extraction.py
├── data/                 # Git-ignored (raw/ and processed/)
└── pyproject.toml
```

## 6. Codex Working Instructions

For every substantial task:

1. Read this file and the relevant project documentation.
2. Inspect the current repository before changing anything.
3. Explain the proposed implementation plan.
4. Implement changes in small, logical increments without unnecessary abstractions.
5. Add appropriate tests.
6. Run available tests and report their results.
7. Summarize the files created or modified.
8. Explain assumptions, limitations, and suggested next steps.

Ask for approval before destructive commands, large dataset downloads, paid API usage, publishing external resources, starting model training, or major architectural changes.
