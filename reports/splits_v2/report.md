# LexaFlow grouped data splits

Algorithm: `group-greedy-complexity-v1`. Seed: 42.
Saved full-corpus groups were allocated once; targets and request variants were preserved. No workflow was executed and no SFT chat or IR was created.

## Allocation

| Split | Workflows | Groups | Variants | Simple | Intermediate | Complex |
|---|---:|---:|---:|---:|---:|---:|
| train | 5914 | 5436 | 11828 | 524 | 3135 | 2255 |
| validation | 739 | 681 | 1478 | 65 | 392 | 282 |
| test | 739 | 680 | 1478 | 65 | 392 | 282 |

Workflow shares — train: 80.00% requested / 80.01% actual; validation: 10.00% requested / 10.00% actual; test: 10.00% requested / 10.00% actual.

Whole groups make the requested ratios approximate. The single greedy allocation balances overall workflow counts and the three complexity tiers.

## Retained quality metadata and token lengths

| Split | Corrected pairs | Historical coverage mean | Median | P95 | Max |
|---|---:|---:|---:|---:|---:|
| train | 42 | 0.972005 | 2256 | 6146 | 8185 |
| validation | 7 | 0.962097 | 2181 | 6179 | 8155 |
| test | 3 | 0.974449 | 2186 | 6020 | 8135 |

Lengths use the longer of each workflow's two complete chat variants. Coverage is the unchanged generation-time heuristic, not semantic accuracy.

## Source distributions

| Source root | Train | Validation | Test | Total |
|---|---:|---:|---:|---:|
| n8nworkflows.xyz-main | 5914 | 739 | 739 | 7392 |

| Overview source | Train | Validation | Test | Total |
|---|---:|---:|---:|---:|
| readme | 4882 | 608 | 596 | 6086 |
| sticky_notes | 1020 | 131 | 143 | 1294 |
| workflow_metadata | 12 | 0 | 0 | 12 |


## Training-relative challenge tags

| Split | Unseen combination | Rare op. | Unseen op. | Unresolved |
|---|---:|---:|---:|---:|
| train | 0 | 569 | 0 | 5903 |
| validation | 685 | 52 | 28 | 738 |
| test | 676 | 66 | 28 | 739 |

Operation frequency counts distinct training workflows: rare = 1–5, unseen = 0. Node combinations are sorted sets of target node types. Tags overlap, are descriptive, and were not used to force holdouts. Recorded operation signatures do not infer defaults or establish semantic novelty.
Signatures containing unrecorded, unresolved, dynamic, nonliteral, or nonstandard selectors are excluded from rare/unseen counts and flagged separately as unresolved. Rare/unseen refers to fully recorded signatures.

## Integrity and scope

All five data/evidence files matched their pre-split checksums. Overlaps are zero for workflow IDs, saved groups, frozen clusters, structure hashes, each normalized request variant, and both variants combined. Request normalization uses Unicode NFKC, case folding, and collapsed whitespace.

The manifest includes provenance, source/teacher distributions, historical coverage, retained edit counts, and existing token profiles. Historical coverage is not semantic accuracy. Token lengths inherit the exact pre-split tokenizer/chat format and must be recomputed if the training format changes.

MinHash candidate retrieval is approximate; grouped splitting is not an exhaustive semantic leakage guarantee. The earlier static eligibility scope still applies. This step performs allocation and bookkeeping only.
