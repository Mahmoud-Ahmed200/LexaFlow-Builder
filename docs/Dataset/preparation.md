# Phase 1 Dataset Preparation

Use the [CLI commands](../../README.md) against the local raw corpus under `data/raw/`. Preparation opens raw files strictly read-only, rejects overlapping input and output paths, and writes deterministic outputs to `data/processed/phase1/` (ignored by Git). See the [Phase 1 Freeze Review](../phase1-review.md) and [Dataset Report](../../reports/Dataset/dataset.md) for verified corpus counts.

## 1. Validation & Exclusion Rules (`clean.py`)

- **Strict JSON parsing:** Rejects malformed JSON, duplicate object keys (`duplicate_json_key`, without echoing values), non-standard constants (`NaN`, `Infinity`), and non-finite floats.
- **Companion metadata separation:** Recognizes `n8nworkflows.xyz` companion files (`metada-*.json` / `metadata.json` lacking `nodes`/`connections` and containing `nodeTypes` or `user_username`) and logs them to `dropped.csv` as `companion_metadata`.
- **Graph & schema checks:** Requires a root object with non-empty `nodes` list and `connections` dict; per-node non-empty string `id`, `name`, `type`, finite positive `typeVersion`, 2-element numeric `position`, and dict `parameters`; unique node `id`s and unique node `name`s; valid connection ports, sparse `null` or array output slots, non-negative integer edge `index`, existing source/destination node names, and at least one non-`stickyNote` node (`annotation_only`).

## 2. Overview Extraction, Cleaning & Canonicalization (`clean.py`)

1. **Overview extraction (prior to stripping metadata/notes):**
   - Extracts high-level `title`, `overview`, `target_use_cases`, and `logical_blocks` via `overview_extraction.py` in priority order: companion `readme*.md` $\to$ `stickyNote` nodes ($\ge 25$ characters) $\to$ top-level workflow `description`/`name`.
2. **UI & cache stripping:**
   - Enforces a clean top-level schema `{active: false, nodes, connections}` plus optional non-empty `settings` (preserving `executionOrder`, `timezone`, `errorWorkflow`, etc., while removing `id`, `name`, `meta`, `tags`, `pinData`, `staticData`, `versionId`, `nodeGroups`, etc.).
   - Removes `n8n-nodes-base.stickyNote` nodes (pruning any stray connections to them) and strips node-level UI/instance keys (`id`, `position`, `notes`, `notesInFlow`, `notesInBoxView`, `webhookId`, `credentials`, `cid`, `creator`) while keeping semantic execution flags (`disabled`, `onError`, `continueOnFail`, `retryOnFail`, `maxTries`, `waitBetweenTries`, `executeOnce`, `alwaysOutputData`, and AI tool `description`).
   - Inside `parameters`, strips editor dropdown caches (`cachedResultUrl`, `cachedResultName`) and random UUIDv4 row `id`s inside `assignments`, `conditions`, and `rules` containers while preserving semantic UUIDs such as `webhook.path`.
   - Deduplicates identical edges within an output slot and trims **only trailing** empty `[]`/`null` slots after the last active output so `If`/`Switch` branch indices remain intact.
3. **Secret redaction:**
   - Replaces private keys, provider tokens (`sk-`, `AIza`, `ghp_`, `xox`, `AKIA`), `Bearer` / verified decodable `user:pass` `Basic` headers, phone numbers, non-dummy emails (`@example.com`/`org`/`net` preserved), URL credentials, query secrets, literal secret assignments, and secret-named string parameters with `__REQUIRES_CONFIGURATION__`.
   - Preserves dynamic `{{ ... }}` n8n expressions, non-string parameter types, single-quoted JS string delimiters, and `connections` identifiers; quarantines workflows with sensitive node names or dictionary keys (`sensitive_node_identifier`, `sensitive_dictionary_key`) into `dropped.csv`.
4. **Canonical topological ordering:**
   - Orders `nodes[]` via deterministic Kahn topological sort (triggers first, causal `main` and `ai_*` edges, deterministic cycle-entry tie-breaking), orders `connections` keys to match `nodes[]`, and sorts `parameters`/`settings` keys alphabetically.

## 3. Deduplication & Near-Duplicate Clustering (`dedup.py`)

- **Exact deduplication:** Drops byte-identical canonical cleaned workflows into `dropped.csv` (`exact_duplicate`), retaining the first workflow in sorted `source_file` order.
- **Structural fingerprint (`structure_hash`):** SHA-256 over canonicalized `(node_type, in_degree, out_degree)` profiles and typed/ported edges, invariant to node names and parameter values.
- **Near-duplicate clustering (`cluster_id`):** Multiplicity-aware node-type and typed-edge feature sets hashed with 64 deterministic MinHash permutations (16 bands $\times$ 4 rows) and verified with exact Jaccard similarity ($\ge 0.80$, checked on component roots to prevent single-linkage chaining) so template variants stay in the same downstream split.

## 4. Profiling & Static Limits (`analyze.py`)

- Computes aggregate counts, percentiles (`node_count`, `edge_count`, SCC-condensed `dag_depth`), complexity tiers (`simple`, `intermediate`, `complex`), explicit operation selectors (never inventing missing defaults), functional role categories, and catalog coverage against `configs/n8n-node-catalog.json` into a compact `summary.json` ($< 100\text{ KB}$) and `report.md`.
- Static validation and redaction are heuristic and do not certify live n8n execution, external API availability, or complete PII removal.
