# Phase 1 review — LexaFlow Builder

This is a historical handoff report. Its separate-checkout restrictions and
artifact paths describe that review session, not the current checkout. For current
commands and cleanup evidence, see [README](../README.md) and
[cleanup verification](cleanup-review.md).

This review follows only Tasks 1–4 of
[`builder_module_stepbystep_updated.md`](Architecure/builder_module_stepbystep_updated.md).
The source repository spells its roadmap directory `Architecure`; the requested
`architecutre` path did not exist. No Phase 2 pairs, scope selection, splits,
training or execution infrastructure were implemented.

**Location limitation:** the repository at `D:\GP\LexaFlow-Builder` is outside
this session's writable workspace. The reviewed implementation and outputs are
in this checkout. Applying the reviewed changes back to that repository remains
a separate local step; this report does not claim that its `src/` was modified.

## What existed and what was checked

- The active `src/` contained metadata and bytecode caches, but no Python source.
- Six source files existed under `Archive/src/`, duplicated under
  `Archive/Another/src/builder/`. They were syntactically intact.
- `inventory.py` imported a missing active `builder.provenance`; that source was
  found in `Archive/archive/provenance.py`. The three required configs existed
  under `Archive/Another/configs/`, while active `configs/` was empty.
- The six existing Phase 1 test files and their two fixtures were reused. All
  **114 baseline tests passed** after restoring the existing modules/configs.
- `tmp/test_phase2_outputs.py` contained useful one-off corpus checks. These
  checks were expanded into the reusable `builder.verify` command.
- `tmp/phase2-interrupted` and `tmp/phase2-v1-interrupted` contained 2,569 JSON
  files, without completed audits/reports. They are not complete datasets.
- `data/processed/phase2-v2` contained 9,969 cleaned workflows plus an audit,
  summary and two reports. Its old counts are preserved below for comparison.
- `reports/Dataset/dataset.md` and `docs/Dataset/preparation.md` contained old
  findings and obsolete phase numbering. The guide is updated; the historical
  results are retained as history.
- The cleanup ZIP and archival scripts contain earlier small collection pilots,
  execution experiments and model-planning material. They are inventoried in
  `reports/existing-work.json`. Their collectors and execution harnesses are not
  dependencies of this Phase 1 pipeline and were not reactivated.

The original repository had uncommitted deletions/edits before this review. No
reset, checkout, dataset download or deletion of original work was performed.

## Task 1 — Existing dataset and provenance

| Requirement | Implementation and evidence |
| --- | --- |
| Confirm raw inventory | `reports/raw-before.jsonl` records size and SHA-256 for all **42,358 files**. There are **21,068 JSON**, **10,643 Markdown**, **10,634 WebP**, **12 PNG**, and **one extensionless** file. |
| Distinguish workflows and metadata | Strict parsing plus recognizable companion filenames (`metadata.json`, `metada-<id>.json`) and metadata shape. JSON-like non-workflow content outside these companion names is excluded as invalid, not silently ignored. |
| Preserve source links | Every audit row retains the relative original path and byte hash; the summary records the input root. Cleaned rows point to output hashes; duplicates point to a retained original. Companion metadata/descriptions are linked explicitly. |
| Preserve original archive evidence | All **42,358 files** have byte-equivalent counterparts in the existing ZIP: **40,741 same-path**, **1,617 renamed-path** matches, **zero byte mismatches**. Renamed-file hash multiplicities match, so repeated content cannot hide a missing/extra file. See `reports/source-evidence.json` and `reports/archive-path-map.json`. |
| No further collection | The pipeline uses only existing local files. No workflows were downloaded. |

The original ZIP is `D:\GP\Original Data\n8nworkflows.xyz-main.zip`, SHA-256
`c5424be61c03502de6ead6bb20c0c80c6c408f8f5734f0377450b905de67c11a`.
The corpus README describes an archive of n8n templates; companion metadata
contains `url`/`url_n8n` links. This provides traceability to the collected files,
not independent verification of authorship, rights, descriptions, retrieval time
or a pinned upstream commit. Those unknowns are not filled in speculatively.

## Task 2 — Cleaning, normalization and deduplication

| Requirement | Implementation and verification |
| --- | --- |
| Malformed/non-workflow records | `jsonio.py` rejects repeated keys, nonstandard/nonfinite numbers and invalid JSON. `reader.py` records read, size and unsafe-path errors. Every affected JSON gets a decision/reason. |
| Graph structure | `validator.py` checks root/node/parameter shapes, IDs/names, duplicates, connection buckets, source/destination existence, index shape, nonempty channel names and numeric fields. Structural checks are separate from n8n schema/import testing. |
| Unknown types stay flagged | The existing four-type catalog is deliberately treated as a sample. Unlisted types and unmatched catalog versions are recorded, not automatically deleted. |
| Credentials and sensitive values | Credential bindings are removed. Secret fields, provider tokens, authentication literals, emails, identified phone values and embedded assignments are replaced. Basic-auth detection verifies a decodable `user:password` payload, preserving ordinary “Basic Information” labels. Phone detection preserves the numeric ranges/URL identifiers found during review. Changed-value paths and setup/review requirements are saved. Sensitive identifiers are quarantined instead of renamed into broken references. |
| Preserve expressions/code | Pure runtime secret references are retained. Sample review found and fixed the `Refresh token` graph corruption and unnecessary replacement of node-selector expressions. All remaining changed parameter/code/expression locations require review; no behavior-preservation claim is made for redacted values. |
| Remove metadata conservatively | Presentation/instance fields, notes, pinned data and runtime state are removed from candidate outputs; nodes/ports/parameters/settings/unknown fields are otherwise preserved. IDs/layout are deterministic and outputs inactive. Removed runtime state is flagged. |
| Runtime requirements | Audit rows record credential types, integration types, community packages, detected environment/variable names and code modules, plus code, host/filesystem, referenced-workflow and configuration-review flags. No availability or execution is inferred. |
| Exact and conservative variants | Canonical original JSON first, then a documented normalized fingerprint. Numeric tokens, parameters, node order/names, ports, original credentials, pin/static data and webhook IDs remain in duplicate identity. Workflow IDs/names remain when `$workflow` is referenced. Redaction never determines duplicate membership. |
| Originals and audit | Inputs are opened read-only. Nonempty outputs/input-output overlap are refused. Every duplicate links to a retained representative; exclusions keep original paths and reason codes. Final verification rehashes all input files. |

The old deduplication path converted numbers to floats and dropped runtime state.
Regression tests now ensure close numeric literals and different state/account
values cannot merge. A missing canonical hash also cannot become a shared
duplicate key. The existing strict policy still excludes exports missing node
IDs/positions; recoverability is not silently assumed.

## Task 3 — Distribution and coverage

| Requirement | Output and definition |
| --- | --- |
| Node types and meaningful operations | Full before/after occurrence and workflow counts. HTTP method, Code language/mode, Set mode, Switch/Merge mode and other supported conventions are distinguished from resource/operation pairs. Missing defaults remain type-specific and unresolved. |
| Length and complexity | Non-sticky-note node lengths; simple/intermediate/complex counts. Complex means >20 nodes, a main cycle, a recognized loop node, or ≥3 branching nodes. Simple means ≤5 nodes, no branch and one component; otherwise intermediate. These are static heuristics, not runtime measurements. |
| Node combinations | Unordered node-type co-occurrences, once per workflow. |
| Repeated subgraphs | Connected, typed and port-labelled two-edge paths with three distinct nodes, once per workflow. All edge types participate. This is explicit motif coverage, not graph similarity deduplication. |
| Branches, loops and cycles separately | Main-edge fanout, connected output slots, branching/merging, recognized `splitInBatches` nodes (including an enabled subset), and main-edge cycles are separate fields. |
| Rare nodes/operations/integrations | Fewer than five retained workflows is the declared rarity threshold. Repeating an operation many times in one workflow does not create independent examples. |
| Functional category × complexity | Declared node-role categories, overlapping at workflow level, with a complete cross-tab. Community/unclassified nodes are not assigned invented business categories. |
| Visuals and findings | Standalone HTML charts and Markdown findings, complete counters in `summary.json`, a focused coverage-gap section. Unequal frequency alone is not treated as a defect or a reason to collect more data. |

Node conventions were checked against primary documentation for
[HTTP Request](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/),
[Code](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.code/),
[Edit Fields](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.set/), and
[Loop Over Items](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.splitinbatches/).
These sources establish the selector/role conventions; they are not used to
invent defaults for historical node versions.

## Representative review against originals

`reports/sample-inspection.json` records 13 deliberately selected cases, their
original paths, graph facts, changed-value locations and sanitized excerpts.
This is an agent static review, not a human sign-off or execution test.

| Case | Review conclusion |
| --- | --- |
| Nostr reporting #2946 | 17 functional nodes; two recipient addresses redacted and seven credential bindings removed. Graph intact; three branching nodes make its static complexity complex despite medium length. |
| Product photography #6151 | An authentication header value is replaced. The endpoint/graph remain; reconfiguration is required. |
| Contacts/Notion sync #2814 | 60 functional nodes, six weak components and six branching nodes. No parameter edits in this sample. Disconnectedness is reported rather than silently repaired. |
| Figurine workflow #3628 | Has a main graph cycle but no recognized loop node. This confirms why the two metrics must be separate. |
| Gemini image/PDF examples #3078 | A loop node and graph cycle coexist; five credentials removed, no parameter edits. Credential removal is not counted as execution validation. |
| Pinterest planner #7792 | Missing IDs across its 17 nodes; exclusion follows the strict export policy. Potential recovery is not proof of import failure. |
| eBay MCP #5580 | Three functional nodes; no parameter edits. Still requires external-service/setup review. |
| WordPress internal links #16985 | Duplicate node names make references ambiguous; exclusion is appropriate. |
| Client onboarding #4448/#4377 | Canonical exact duplicate pair; audit retains the representative source rather than counting a new training example. |
| Telegram image workflow #5031 | A connection references an absent destination node; excluded rather than guessed/repaired. |
| Employee onboarding #15449/#15451 | Previously merged as a presentation variant. Their webhook identities differ, so the conservative review now retains both and keeps recipient redactions separately flagged. |
| Meta Graph token workflow #5457 | The old cleaner interpreted the connection key `Refresh token` as a secret field. The fix preserves connections and runtime token lookups; only a literal configuration value is replaced. |
| Digiflazz #8818 | Embedded API-key assignments, contact text and code require reconfiguration after redaction. The replacement stays explicit; this candidate is not described as behavior-preserving or executable. |

## Task 4 — Verification results

| Decision | Previous run | Reviewed run |
| --- | ---: | ---: |
| retained | 9,969 | 9,986 |
| exact_duplicate | 56 | 56 |
| near_duplicate | 16 | 11 |
| invalid | 372 | 372 |
| sanitization_review | 12 | 0 |
| companion_metadata | 10,643 | 10,643 |

Changed decisions: {'near_duplicate → retained': 5, 'sanitization_review → retained': 12}. Full source-level reasons are in `reports/reconciliation.json`.

- **138 tests passed**; zero failures/errors. `reports/tests.xml` contains the test evidence. Ruff lint and formatting checks passed.
- Two fresh full runs audited **21,068 JSON files** each; **9,990 output files are byte-identical**, including every cleaned workflow, audit, summary and both reports.
- Rehashed **42,358 original files** after preparation: all match the pre-run snapshot, including descriptions and images. Archive equivalence also passed.
- All **9,986 retained outputs** match audit hashes, pass structural validation, remain inactive, contain no node credential bindings/pin/static data, and preserve node identities/types and connections. Every changed non-note parameter/expression is covered by its recorded redaction path; numeric tokens are checked losslessly.
- All **67 duplicate links** resolve to retained records, with canonical or normalized equality rechecked against the originals. No orphan/missing outputs were found.
- Node, operation, length, complexity, category, motif and graph distributions were recomputed and matched the summary. Pipeline source hashes also match the run.
- **16 chart sections / 184 bars** match their summary values, labels and ordering. Browser visual review was unavailable; this is a data/HTML check.
- The previous 9,969 outputs were independently rehashed and structurally checked; all passed. All 21,068 previous source hashes match the current raw snapshot, and the archived source hashes match that old run.
- **221 metadata-only directories** exist in the original collection. They contain no workflow JSON to clean; no missing workflows were downloaded or invented.

Current distribution and review boundary:

- **161,558 functional node occurrences**, **950 types**; the ten most frequent account for 51.2% of occurrences.
- Complexity: **739 simple**, **4,872 intermediate**, **4,375 complex** under the declared heuristic.
- **1,843 workflows with recognized loop nodes** versus **2,576 main-edge cycles**; **6,796 branching workflows**.
- **583 rare types**, **2,172 rare operation labels**, **584 rare integration types**. These are candidate coverage gaps, not automatic defects.
- **2,751 retained workflows have changed values** needing review. Review statuses: {'requires_setup_or_review': 9985, 'static_checks_only': 1}. Flags overlap and include the limited catalog's uncertainty.
- **Zero workflows were execution-verified.** Structurally checked candidates are not automatically training-ready.

The reviewed code and dataset checks satisfy Phase 1 in this checkout. Applying the handoff to the source repository is still pending because this session cannot write there.

## Changes, removals and final structure

Restored/reused: `__init__.py`, `reader.py`, `jsonio.py`, `validator.py`,
`inventory.py`, `prepare.py`, `provenance.py`, the three configs, the existing
tests and fixtures. `reader.py`, `inventory.py` and `provenance.py` retain their
existing responsibilities; no collection or execution framework was added.

Changed: cleaning/deduplication/audit/report logic in `prepare.py`; lossless
numeric serialization in `jsonio.py`; a few missing structural checks in
`validator.py`; relevant tests and the run guide. Analysis moved out of the
preparation loop into one explicit `analysis.py`; full verification lives in
one `verify.py` with its regression tests.

Removed from the active implementation: the old generic absent-operation
aggregation, duplicate embedded analysis routines, float-based normalized
fingerprints, and misleading Phase 2 preparation labels. The temporary corpus
test is replaced by a supported CLI. **No original datasets, historical archives,
reports, unrelated execution work or user edits were deleted.** Interrupted runs
created during this review are isolated under `work/interrupted/` and excluded
from the final handoff.

The final package has one `src/builder/` implementation. See the
[code map and exact run commands](../README.md). The raw corpus remains external
read-only input; there is no second raw copy or extra runtime dependency.

## Remaining limits and completion boundary

- Structural validity is established only under the documented checks. No n8n
  import, execution, parameter-schema, expression evaluation or port-bound
  verification is claimed. Full execution testing is not a Phase 1 condition.
- The catalog contains four types. Other types/versions, unresolved operation
  defaults, dynamic references and inferred dependency identifiers require
  later review. Static role categories and two-edge motifs are intentionally
  limited, explicit summaries.
- Redaction is heuristic. Unknown secrets/PII may remain; redacted behavior may
  require repair. Candidates with changed parameters, code or setup flags need
  individual review before they become positive training targets.
- Strict exclusions may include recoverable older exports. Renamed/reordered
  and parameter-changing task variants remain; task-family grouping and dataset
  splits belong to Phase 2, not this review.
- Provenance proves local file/ZIP traceability, not description correctness,
  per-template licensing or a verified upstream revision.
- Browser-based visual inspection was unavailable because the browser access
  host was unavailable. Report structure, chart labels and numeric values were
  checked directly; visual layout is not claimed to have been screenshot-verified.
- Integration into `D:\GP\LexaFlow-Builder` remains limited by this session's
  write scope. Use the supplied patch/package; review and apply it locally.
  Consequently this handoff does not claim 100% completion in the source repo.
