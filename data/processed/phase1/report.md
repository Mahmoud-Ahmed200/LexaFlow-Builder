# Phase 1 dataset analysis

## Population and exclusions

| Outcome | Files |
| --- | ---: |
| companion_metadata | 10,643 |
| exact_duplicate | 56 |
| invalid | 372 |
| near_duplicate | 11 |
| retained | 9,986 |

## Findings

- Retained 9,986 unique workflow candidates with 161,558 non-annotation nodes and 950 distinct node types.
- The ten most frequent types account for 51.2% of node occurrences. This concentration describes the corpus; it does not by itself justify balancing or more downloads.
- 583 types occur in fewer than five retained workflows. Evaluate rare-type coverage separately; repeated nodes in one workflow are not independent examples.
- Main-edge cycles occur in 2,576 workflows; branching in 6,796; disconnected components in 1,916. Stratify later evaluations by these properties.
- 946 observed types are outside the small saved runtime catalog. This is an evidence gap, not proof they are unsupported by n8n.
- Keep duplicate groups together when constructing later splits. Parameter-changing, renamed and reordered variants may remain; do not infer independent tasks from unique hashes.

## Methods and limits

All JSON files are audited. Recognizable companion metadata is excluded from workflow denominators. Invalid or empty workflows are excluded without repair; originals remain available at their audit paths.

Exact duplicates use strict canonical original JSON, including numeric tokens. Conservative near duplicates ignore presentation/instance metadata and sticky-note content, but retain node order, names, ports, connections, parameters, settings, unknown fields, credential bindings, pin/static data and webhook IDs. Workflow names are retained in the fingerprint when $workflow is referenced. Fingerprints precede redaction; numeric values are serialized without float rounding. First source in sorted path order is retained. This is not semantic-equivalence testing.

Nodes exclude sticky notes but include disabled nodes. Operations use node-specific selectors (HTTP method, Code language/mode, Set mode, etc.), explicit resource/operation pairs, or a type-specific unresolved default. No missing default is guessed. Rare operations use workflow counts, not repeated occurrences within one workflow. Pairs count unordered co-occurrence; subgraphs count distinct typed/ported two-edge paths once per workflow, across all connection types, without parameter-equivalence claims. Branching/merging/cycles use main edges; components use all connection types. A branch includes multiple connected outputs even when they reconverge immediately. Loop Over Items (splitInBatches) nodes and their enabled subset are counted independently from cycles; other custom loop implementations are unresolved.
Complexity is a declared static heuristic: complex = more than 20 non-note nodes, a main cycle, a recognized loop node, or at least three branching nodes; simple = at most five nodes, no branching, and one component; intermediate = the remainder. Functional categories are node-role labels, overlapping at workflow level, not inferred business tasks. Custom/community types remain unclassified rather than guessed.

Credential bindings, pinned data, instance metadata and static runtime state are removed. Known secret fields, authentication patterns and emails are redacted. Parameters and expressions otherwise remain intact; redaction can require reconfiguration or code repair. Unknown secrets, personal data and embedded code cannot be exhaustively detected. Every output remains a local review candidate, not a share-safe or training-ready example.

Dependency labels identify required setup or review, not installed/available resources. Catalog version checks cover only listed types. No import, execution, parameter-schema, expression-reference or port-bound verification was performed. No workflows were executed. Source descriptions, authors and licenses are not copied or inferred; original companion files remain linked by directory in the audit. Requirements alignment and rights review remain future work.

See `summary.json` for complete before/after distributions, rare operations, catalog coverage and run hashes; `audit.jsonl` for every decision; `report.html` for charts.

## Coverage and focused gaps

- Complexity counts: {'complex': 4375, 'intermediate': 4872, 'simple': 739}.
- Recognized loop-node workflows: 1,843; enabled-loop workflows: 1,837; cycles: 2,576. These overlapping populations must not be conflated.
- 2,172 operation labels and 584 integration types occur in fewer than five retained workflows. Inspect these task families before choosing an experiment scope; no new collection is justified solely by rarity.
- 71,077 workflow-operation incidences contain unresolved defaults/selectors. This is an annotation uncertainty, not an invalid-operation count.
- 14,829 typed two-edge patterns recur across multiple workflows. Repetition can make naive random splits optimistic; grouping belongs to a later phase.
- Code, community packages, external services, credentials and redacted parameters require separate setup/review. Their static presence does not establish successful execution.

| Functional category | Workflow incidences | Simple | Intermediate | Complex |
| --- | ---: | ---: | ---: | ---: |
| ai | 5851 | 232 | 2992 | 2627 |
| code | 6074 | 233 | 2808 | 3033 |
| communication | 5029 | 197 | 2682 | 2150 |
| community_or_unclassified | 1509 | 79 | 681 | 749 |
| control_flow | 7412 | 92 | 3099 | 4221 |
| database | 343 | 8 | 98 | 237 |
| files | 1125 | 40 | 471 | 614 |
| http | 5931 | 358 | 2561 | 3012 |
| integration_other | 7178 | 398 | 3434 | 3346 |
| transformation | 6226 | 230 | 2814 | 3182 |
| trigger | 7715 | 507 | 3545 | 3663 |
