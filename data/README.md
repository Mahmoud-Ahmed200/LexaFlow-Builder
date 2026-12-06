# Local Dataset Directory (`data/`)

All dataset payloads in `data/` are **local-only and ignored by Git** (only this `data/README.md` is tracked).

## Folder Layout

| Path | Status | Contents |
| --- | --- | --- |
| `data/raw/` | Frozen (read-only) | Raw n8n workflow JSONs, companion metadata files, and READMEs (`n8nworkflows.xyz-main/`). |
| `data/processed/phase1/` | Frozen (Phase 1) | Canonical SFT-ready corpus (`clean_workflows.jsonl`, 9,971 workflows), `dropped.csv`, `summary.json`, and `report.md`. |
| `data/pairs/` | Protected baseline | Preserved baseline NL-pair directory (protected by runtime write guards in `src/builder/nl_pairs.py` and `scripts/audit_nl_pairs.py`). |
| `data/pairs_v2/` | Canonical Step 3 v2 | Final v2 NL–workflow pair outputs: `nl_pairs.jsonl` (9,785 passing pairs) and `nl_pairs_failed.csv` (186 permanent failures). |

Tracked Step 3 v2 metadata and audit artifacts (`generation_manifest.json`, `audit_sample_150.md`, and `audit_summary.md`) live under `reports/step3_v2/`.
