# LexaFlow Builder — Phase 1 Dataset Report

This report summarizes the frozen Phase 1 cleaned dataset generated from `data/raw/n8nworkflows.xyz-main`. For full methodology, SFT normalization invariants, and SHA-256 verification hashes, see the [Phase 1 Freeze Review](../../docs/phase1-review.md), [Preparation Guide](../../docs/Dataset/preparation.md), and [README](../../README.md).

---

## 1. Corpus Accounting & Drop Reasons

- **Total raw JSON files:** `21,068`
- **Kept cleaned workflows (`clean_workflows.jsonl`):** `9,971`
- **Dropped files (`dropped.csv`):** `11,097` (`0` silently skipped)
- **Overview sources across kept workflows:** `{'readme': 8337, 'sticky_notes': 1537, 'workflow_metadata': 97}` (`0` empty)

| Drop Reason (Top 15) | Files |
| --- | ---: |
| `companion_metadata` | 10,643 |
| `invalid_node_id` | 263 |
| `exact_duplicate` | 82 |
| `missing_connection_destination;missing_connection_source` | 23 |
| `invalid_typeVersion` | 12 |
| `missing_connection_source` | 12 |
| `malformed_connection` | 10 |
| `duplicate_node_names` | 9 |
| `invalid_node_id;malformed_connection` | 9 |
| `missing_connection_destination` | 8 |
| `invalid_node_name` | 7 |
| `duplicate_node_ids` | 5 |
| `branch_not_array_or_null;invalid_node_id;malformed_connection` | 2 |
| `connection_ports_not_object` | 2 |
| `branch_not_array_or_null` | 1 |

---

## 2. Deduplication & Similarity Clustering

- **Exact duplicates dropped:** `82`
- **Unique `structure_hash` values:** `9,466` (`248` shared structural groups covering `753` workflows)
- **Total near-duplicate clusters (`cluster_id`, Jaccard $\ge 0.80$):** `9,234` (`381` multi-workflow clusters covering `1,118` workflows; `8,853` singletons; `0` `structure_hash` splits across clusters)

---

## 3. Node & Operation Bias Analysis

- **Functional nodes:** `161,143` across **`950` distinct node types**
- **Top-10 node type concentration:** `51.23%` of all node occurrences
- **Rare types ($<5$ workflows):** `583` | **Rare operations ($<5$ workflows):** `2,172` (out of `2,947` distinct operation labels)
- **Catalog coverage (`configs/n8n-node-catalog.json`):** `4/4` catalog types observed (`946` observed types outside the 4-node baseline catalog)

| Top 10 Node Types | Occurrences | Workflows |
| --- | ---: | ---: |
| `n8n-nodes-base.code` | 17,739 | 5,920 |
| `n8n-nodes-base.httpRequest` | 14,805 | 5,308 |
| `n8n-nodes-base.set` | 12,493 | 5,493 |
| `n8n-nodes-base.if` | 9,276 | 4,831 |
| `n8n-nodes-base.googleSheets` | 8,517 | 3,493 |
| `@n8n/n8n-nodes-langchain.agent` | 5,400 | 3,506 |
| `@n8n/n8n-nodes-langchain.lmChatOpenAi` | 3,997 | 2,456 |
| `n8n-nodes-base.gmail` | 3,658 | 2,198 |
| `n8n-nodes-base.scheduleTrigger` | 3,403 | 3,052 |
| `n8n-nodes-base.telegram` | 3,267 | 1,260 |

| Functional Category | Workflows | Simple | Intermediate | Complex |
| --- | ---: | ---: | ---: | ---: |
| `trigger` | 9,887 | 727 | 4,821 | 4,339 |
| `control_flow` | 7,398 | 92 | 3,094 | 4,212 |
| `integration_other` | 7,023 | 380 | 3,352 | 3,291 |
| `transformation` | 6,213 | 229 | 2,811 | 3,173 |
| `code` | 6,066 | 233 | 2,803 | 3,030 |
| `http` | 5,921 | 358 | 2,558 | 3,005 |
| `ai` | 5,570 | 146 | 2,864 | 2,560 |
| `communication` | 4,939 | 183 | 2,633 | 2,123 |
| `community_or_unclassified` | 1,490 | 79 | 667 | 744 |
| `files` | 1,123 | 40 | 471 | 612 |
| `database` | 342 | 8 | 98 | 236 |

---

## 4. Graph Complexity & Percentiles

- **Complexity tiers:** `{'simple': 738, 'intermediate': 4867, 'complex': 4366}`
- **Length bins (functional nodes):** `{'1-5': 825, '6-10': 2825, '11-20': 4180, '21-50': 1922, '51+': 219}`

| Metric | Min | P25 | Median | P75 | P90 | P95 | P99 | Max | Mean |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Node count** | 1 | 9 | 13 | 19 | 29 | 37 | 72 | 324 | 16.16 |
| **Edge count** | 0 | 8 | 13 | 19 | 30 | 40 | 74 | 423 | 16.32 |
| **DAG depth** | 0 | 4 | 7 | 10 | 13 | 17 | 26 | 74 | 7.58 |

- **Structural patterns (`9,971` workflows):**
  - Branching: `6,783` (`3,460` fanout, `5,193` multi-output)
  - Merging: `5,442`
  - Main-edge cycles: `2,569`
  - `splitInBatches` loop nodes: `1,838` (`1,832` enabled)
  - Disconnected components: `1,911` (`1,405` multi-trigger/error-handler flows; `506` containing unlinked orphan blocks)
  - Disabled nodes present: `405`
