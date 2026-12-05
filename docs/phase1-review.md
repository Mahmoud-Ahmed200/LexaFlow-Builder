# Phase 1 Review — LexaFlow Builder (Frozen)

This document records the frozen Phase 1 implementation, SFT normalization rules, dataset distribution, and reproducibility verification for **LexaFlow-Builder** (Module 1 of LexaFlow). For setup and CLI usage, see [README.md](../README.md) and [preparation methods](Dataset/preparation.md).

---

## 1. Architecture & Scope

Phase 1 cleans, normalizes, deduplicates, clusters, and profiles the local `n8nworkflows.xyz` raw dataset using a zero-dependency 3-module Python pipeline:

| File | Responsibility |
| --- | --- |
| `src/builder/clean.py` | Strict JSON loading, companion metadata filtering, structural/graph validation, overview extraction (via `overview_extraction.py`), UI/cache/UUID stripping, secret redaction, and canonical topological ordering. |
| `src/builder/dedup.py` | Exact canonical workflow deduplication, structural fingerprinting (`structure_hash`), and MinHash LSH + exact Jaccard near-duplicate clustering (`cluster_id`). |
| `src/builder/analyze.py` | Corpus accounting, cluster statistics, node/operation bias & catalog coverage (`configs/n8n-node-catalog.json`), and graph complexity metrics. |
| `tests/test_pipeline.py` | 23 unit, regression, and end-to-end tests covering all Phase 1 invariants. |

Both downstream modeling tracks (**Direct JSON SFT** and **IR + Deterministic Compiler**) consume the exact same cleaned source (`data/processed/phase1/clean_workflows.jsonl`), and `record["overview"]` feeds directly into `src/builder/nl_request_generator.py`.

---

## 2. Corpus Accounting & Exclusions

All **21,068** `.json` files under `data/raw/n8nworkflows.xyz-main` are deterministically accounted for with zero silently skipped files:

$$\text{total\_raw\_files } (21,068) = \text{kept\_workflows } (9,971) + \text{dropped\_files } (11,097)$$

| Outcome / Drop Reason | Files | Notes |
| --- | ---: | --- |
| **Kept (`clean_workflows.jsonl`)** | **9,971** | Valid, SFT-normalized, unique workflows |
| `companion_metadata` | 10,643 | `metada-*.json` / `metadata.json` files without `nodes`/`connections` |
| `invalid_node_id` | 263 | Exports missing required node `id` under strict raw validation |
| `exact_duplicate` | 82 | Byte-identical canonical cleaned workflows (first path retained) |
| `missing_connection_destination;missing_connection_source` | 23 | Broken source and destination references in `connections` |
| `invalid_typeVersion` | 12 | Non-finite or non-positive `typeVersion` |
| `missing_connection_source` | 12 | Connection key absent from `nodes` |
| `malformed_connection` | 10 | Missing/invalid target `node`, `type`, or integer `index` |
| `duplicate_node_names` | 9 | Ambiguous duplicate node names within one workflow |
| `invalid_node_id;malformed_connection` | 9 | Combined missing node ID and malformed edge |
| `missing_connection_destination` | 8 | Edge points to an absent destination node |
| `invalid_node_name` | 7 | Empty or non-string node `name` |
| `duplicate_node_ids` | 5 | Duplicate node `id`s |
| Other structural errors | 14 | Invalid port objects, non-array branches, combined errors |

### Overview Extraction Coverage (`9,971` Kept Workflows)
- **README (`source_type="readme"`):** `8,337` (`83.6%`)
- **Sticky Notes (`source_type="sticky_notes"`, $\ge 25$ chars):** `1,537` (`15.4%`)
- **Workflow Metadata (`source_type="workflow_metadata"`):** `97` (`1.0%`, including 4 short `<25`-char promo sticky notes such as `@youtube` that cleanly fell back to workflow titles)
- **Empty (`source_type="none"`):** **`0`**

---

## 3. SFT Normalization, Cleaning & Redaction Invariants

Verified programmatically across all **9,971** cleaned workflows:

1. **Canonical Topological Ordering (`nodes[]`, `connections`, `parameters`):**
   - Kahn's topological sort with deterministic min-heap tie-breaking places zero-in-degree trigger nodes first (`(0 if is_trigger else 1, type, name)`), orders `main` and `ai_*` sub-node edges causally (`0` back-edges across all acyclic DAGs), and breaks directed cycles deterministically at entry nodes reachable from already-placed nodes (`len(sorted_nodes) == len(raw_functional_nodes)` enforced).
   - `connections` keys follow `nodes[]` topological order; `parameters` and `settings` keys are recursively sorted (`0` unsorted dicts).
2. **UI & Instance Noise Stripping:**
   - Top-level schema is strictly `{active: false, nodes, connections}` plus optional non-empty `settings` (`7,052` workflows; preserves `executionOrder` in `6,882` workflows while stripping `nodeGroups`, `pinData`, `staticData`, `meta`, `tags`, `versionId`, etc.).
   - `n8n-nodes-base.stickyNote` nodes are removed (`0` remaining); node UI keys (`id`, `position`, `notes`, `notesInFlow`, `notesInBoxView`, `webhookId`, `credentials`, `cid`, `creator`) are stripped (`0` remaining), while semantic execution flags (`disabled`, `onError`, `continueOnFail`, `retryOnFail`, `maxTries`, `waitBetweenTries`, `executeOnce`, `alwaysOutputData`, and AI tool `description`) are preserved.
   - Author dropdown caches (`cachedResultUrl`, `cachedResultName` — `34,235` entries) and random UI row UUIDv4s (`assignments`/`conditions`/`rules` row `id`s — `31,237` entries) are stripped inside `parameters`, while semantic UUIDs (`628` `webhook.path` UUIDs, database IDs) remain 100% intact.
   - Connection buckets deduplicate identical edges and trim **only trailing** empty `[]`/`null` slots after the last active output so `If`/`Switch` branch indices never shift.
3. **Expression- & Type-Safe Secret Redaction:**
   - Hardcoded secrets, tokens, verified `user:pass` `Basic` auth headers, non-dummy emails (`@example.com`/`org`/`net` preserved), phone numbers, URL credentials, and literal secret assignments are replaced with `__REQUIRES_CONFIGURATION__` across both `workflow` and `overview`.
   - Dynamic n8n expressions (`{{ ... }}`), non-string values (`bool`, `list`, `dict`, `int`), single-quoted string delimiters, and `connections` node identifiers are never corrupted (`0` type corruptions, `0` wiped dynamic expressions); workflows with sensitive node names or dictionary keys are quarantined to `dropped.csv`.

---

## 4. Deduplication, Similarity Clustering & Dataset Distribution

### Deduplication & Near-Duplicate Clustering
- **Exact duplicates dropped:** `82` (canonical SHA-256 over cleaned `workflow` JSON).
- **Structural hashes (`structure_hash`):** `9,466` unique canonical node-type + degree + typed/ported edge signatures (`248` shared structural groups covering `753` workflows).
- **Near-duplicate clusters (`cluster_id`):** `9,234` clusters via 64-permutation MinHash LSH (16 bands $\times$ 4 rows) + exact Jaccard verification ($\ge 0.80$, component-root checked to prevent chaining):
  - **`381` multi-workflow clusters** covering **`1,118` workflows** (`8,853` singletons).
  - **`0` `structure_hash` splits** across `cluster_id` values.

### Node, Operation & Complexity Profile (`9,971` Workflows)
- **Functional nodes:** `161,143` across **`950` distinct node types** (`583` rare types in $<5$ workflows; top-10 types account for **`51.23%`** of all occurrences).
- **Distinct operations:** `2,947` (`2,172` rare in $<5$ workflows; `70,923` workflow-operation incidences use unrecorded/implicit n8n defaults).
- **Catalog coverage (`configs/n8n-node-catalog.json`):** `4/4` catalog types observed (`946` types outside the 4-node baseline catalog).
- **Complexity tiers:** `738` simple (`7.4%`), `4,867` intermediate (`48.8%`), `4,366` complex (`43.8%`).
- **Percentiles:**
  - **Node count:** `min=1`, `p25=9`, `median=13`, `p75=19`, `p90=29`, `p95=37`, `p99=72`, `max=324`, `mean=16.16`
  - **Edge count:** `min=0`, `p25=8`, `median=13`, `p75=19`, `p90=30`, `p95=40`, `p99=74`, `max=423`, `mean=16.32`
  - **DAG depth:** `min=0`, `p25=4`, `median=7`, `p75=10`, `p90=13`, `p95=17`, `p99=26`, `max=74`, `mean=7.58`
- **Graph patterns:** `6,783` branching (`3,460` fanout, `5,193` multi-output), `5,442` merging, `2,569` main-edge cycles, `1,838` `splitInBatches` loop workflows (`1,832` enabled), `1,911` disconnected (`1,405` multi-trigger/error-handler + `506` with triggerless orphan blocks), `405` with disabled nodes.

---

## 5. Reproducibility & Freeze Certification

- **Automated checks:** `23 passed` in `pytest tests/test_pipeline.py`; `ruff check` passed with zero errors; `nl_request_generator.build_prompt(rec["overview"])` succeeded on **`9,971 / 9,971`** records (`0` failures).
- **Two-run byte-for-byte SHA-256 verification** across independent end-to-end runs (`clean -> dedup -> analyze`):

| Output Artifact | Size | Verified SHA-256 |
| --- | ---: | --- |
| `clean_workflows.jsonl` | `139,867,663 B` (`133.39 MB`) | `6fabf132af3da31975552e1fd2b197293b4a365d06ab880f3bebb6edd469f8b0` |
| `dropped.csv` | `1,644,837 B` (`1.57 MB`) | `aa8b2c58434ea573302b058db138b4c5147a400deee33c693c222bb7286830e2` |
| `summary.json` | `13,575 B` (`13.26 KB`) | `c3f1b810d8a789a37b51152623eb837b3af4daca349c6e83405b2a30e8b47c36` |
| `report.md` | `3,306 B` (`3.23 KB`) | `8d220d28e4f2073dd02369f51d13276803eadc24e93365fc5dde4c2440ec8165` |

---

## 6. Known Boundaries & Phase 2 Handoff

- **Static vs. runtime verification:** Phase 1 guarantees strict structural/graph validity and SFT canonicalization, not live n8n execution or third-party credential availability. Minimal re-hydration for n8n UI import only requires adding a top-level `"name"` and per-node `"id"` + `"position"`.
- **Deferred to Phase 2 SFT filtering & splitting:**
  - Group splits (`train`/`val`/`test`) strictly by `cluster_id` stratified by `complexity_tiers` to prevent template leakage.
  - Apply tokenizer `max_seq_len` filtering for oversized workflows (`267` workflows have parameter strings $>10\text{ KB}$; `55` workflows exceed `100 KB` serialized JSON).
  - Optionally filter or hold out the `506` workflows containing unlinked orphan node blocks and `259` workflows with broken `$('Node')` expression references when curating gold positive SFT targets.
