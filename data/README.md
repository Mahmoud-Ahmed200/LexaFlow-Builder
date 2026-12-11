# Local Dataset Directory (`data/`)

All dataset payloads in `data/` are **local-only and ignored by Git** (only this `data/README.md` is tracked).

## Folder Layout

| Path | Status | Contents |
| --- | --- | --- |
| `data/raw/` | Frozen (read-only) | Raw n8n workflow JSONs, companion metadata files, and READMEs (`n8nworkflows.xyz-main/`). |
| `data/processed/phase1/` | Frozen (Phase 1) | Frozen cleaned target corpus (`clean_workflows.jsonl`, 9,971 workflows), `dropped.csv`, `summary.json`, and `report.md`. |
| `data/pairs/` | Canonical Step 3 | Canonical NL–workflow pair outputs: `nl_pairs.jsonl` (9,785 passing pairs) and `nl_pairs_failed.csv` (186 permanent failures). |
| `data/pre_split/` | Prepared | Eligible pairs/targets, full-corpus groups, review changes, and eligibility records. |
| `data/splits/` | Allocated | Train/validation/test pairs and targets, assignments, challenge flags, manifest, and report. |

Tracked Step 3 v2 metadata and audit artifacts (`generation_manifest.json`, `audit_sample_150.md`, and `audit_summary.md`) live under `reports/step3_v2/`.

## Prepared first experiment

`pre_split/` contains 7,392 eligible pairs and matching workflow targets, plus the full-corpus split-group map. The splitting module consumes this prepared set; subsequent model experiments use `splits/`. Its manifest records the provisional Qwen3-8B 8K scope; no target JSON was truncated.

The 2,393 held accepted pairs remain in `held_pairs.jsonl`; `eligibility.csv` records reasons for all 9,971 source IDs. The original 186 generation failures remain in `pairs/nl_pairs_failed.csv`. Reviewed edits appear in `pair_changes.csv`. All original source and generation files are preserved.

See [the completed review](../reports/pre_split/review.md) and [preparation guide](../docs/pre_split_v2.md). Dataset payloads are delivered separately from the small project archive. The existing Git ignore policy is unchanged.

## Train, validation, and test

Run `python -m builder.split --input data/pre_split --output data/splits`.
The defaults are seed 42 and an 80/10/10 target by workflow count. Every saved
split group stays together. Each split directory contains `pairs.jsonl` and
`workflows.jsonl`, joined by `id`; the two request variants stay in one pair
record. The actual model target is the workflow record's `workflow` field.

Use `assignments.csv` to reuse the partition for later representations. The
manifest records hashes, counts, checks, and the inherited experiment scope.
Small copies of run metadata are tracked under `reports/splits_v2/`; full JSONL
payloads remain local-only. See [the splitting guide](../docs/splitting.md).
