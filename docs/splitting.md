# Reproducible workflow splits

This stage assigns the prepared workflows to **train, validation, and test**.
The default target is **80% / 10% / 10% of workflows**, with **seed 42**.
The current run is recorded in [`reports/splits_v2/report.md`](../reports/splits_v2/report.md).

Splitting uses the saved `split_group_id` from preparation. It never rebuilds
groups or edits workflow targets. Both request variants remain in the same pair
record and therefore the same split. Future Direct JSON and IR experiments must
reuse these assignments.

## Run it

From the repository root, with Python 3.11 or newer:

```bash
python -m pip install -e ".[dev]" -c constraints-dev.txt
python -m builder.split --input data/pre_split --output data/splits --seed 42 --ratios 0.8 0.1 0.1
```

On Windows, the second command can also use the project's virtual environment
directly:

```powershell
.\.venv\Scripts\python.exe -m builder.split --input data/pre_split --output data/splits --seed 42 --ratios 0.8 0.1 0.1
```

The splitter uses the Python standard library and the existing project modules.
It does not need the optional tokenizer dependencies, a GPU, or model weights.

The output directory must be new. To check reproducibility without replacing a
completed run, use `--output data/splits_rerun` with the same inputs and seed.
Invalid inputs fail before any split output is written.

## Required inputs

Place the completed preparation files under `data/pre_split/`:

| File | Role |
| --- | --- |
| `manifest.json` | Frozen preparation status, checksums, and experiment scope. |
| `nl_pairs_ready.jsonl` | Eligible concise and detailed requests. |
| `eligible_workflows.jsonl` | Their unchanged workflow targets and provenance. |
| `split_groups.csv` | Saved group map from the complete source corpus. |
| `eligibility.csv` | Per-workflow eligibility, complexity, and token measurements. |
| `pair_changes.csv` | IDs and evidence for previously corrected descriptions. |

Use the **prepared eligible set**, not the original 9,785 accepted generation
records. The existing preparation report explains why other records were held.
The split command verifies the consumed files against the preparation checksums,
checks ID/metadata joins, and checks that the ready set matches the eligibility
records. The original source and preparation files remain unchanged.

The small project archive excludes dataset payloads. The separate split-data
archive contains the completed outputs. Extract both archives into the same
parent directory to combine their `LexaFlow-Builder/` folders. Reproducing the
run also requires the earlier `data/pre_split/` preparation inputs.

## How allocation works

1. Join each eligible workflow to its **existing full-corpus split group**.
2. Shuffle sorted group IDs using the fixed seed, then process groups from
   largest to smallest. The seeded order breaks equal-size ties.
3. Assign each entire group to the split that best reduces the current
   deviation from the requested workflow counts and complexity counts.
4. Verify complete assignment and isolation before writing output files.

The greedy objective uses squared count deviations scaled by their target
counts, considering the total and the simple/intermediate/complex tiers.
It is a small heuristic, not an exact optimizer. Ratios target **workflow
counts**, not the number of groups or the expanded number of request variants.
Group membership takes priority over exact percentages. Input row order does
not change the allocation.

The preparation map was computed before filtering, so held or failed workflows
could connect related eligible workflows. Keeping the saved map preserves those
connections. Its original MinHash search is approximate; disjoint saved groups
do not establish that every possible related template has been discovered.

## Output files

| Path inside `data/splits/` | Contents |
| --- | --- |
| `train/pairs.jsonl` and `train/workflows.jsonl` | Training pair records and matching target records. |
| `validation/pairs.jsonl` and `validation/workflows.jsonl` | Development/model-selection records. |
| `test/pairs.jsonl` and `test/workflows.jsonl` | Reserved final evaluation records. |
| `assignments.csv` | One row per eligible workflow with its group, split, and complexity. |
| `challenges.csv` | Training-relative challenge flags and operation labels. |
| `manifest.json` | Configuration, provenance, counts, checks, and output hashes. |
| `report.md` | Readable accounting and distribution tables for the run. |

Within a split, join `pairs.jsonl` and `workflows.jsonl` by `id`. Each pair still
contains `concise_request` and `detailed_request`; each target record retains
its original provenance and the actual target under **`workflow`**. A later
model formatter should use the chosen request as input and that `workflow`
object as the target. Provenance and overview fields are metadata.

Small copies of the assignment tables, manifest, and report are kept under
`reports/splits_v2/` for review and version control. JSONL payloads remain under
the existing ignored `data/` directory.

## Challenge flags

These describe the resulting splits; they do not force special examples into
the test set. Frequencies and observed combinations are calculated from
**training workflows only**.

| Flag | Meaning |
| --- | --- |
| `unseen_node_combination` | The target's sorted set of node types does not occur in training. |
| `rare_operation` | At least one fully recorded operation signature occurs in 1–5 training workflows. |
| `unseen_operation` | At least one fully recorded operation signature occurs in zero training workflows. |
| `unresolved_operation` | At least one signature has missing, dynamic, or otherwise unresolved selectors. |
| `complexity` | The existing simple/intermediate/complex classification. |

Operation signatures reuse `builder.analyze.node_operation`; missing defaults
are not guessed. Signatures containing `<unrecorded>`, `<unresolved>`,
`<dynamic>`, `<nonliteral>`, or `<nonstandard>` are flagged as unresolved and
excluded from the rare/unseen operation calculation. A fully recorded signature
is counted once per training workflow, even if several nodes use it. Node
combinations use the node types present in the target JSON and do not encode
edge structure or parameter semantics. Flags can overlap. They are useful
reporting slices, not proof of semantic novelty or execution difficulty.

## Verification and use of the test set

The run checks complete coverage of eligible IDs, pair/target agreement, and
zero cross-split overlap in saved groups, original clusters, structural hashes,
and normalized request text. The manifest also reports complexity, provenance,
historical generation metrics, reviewed-edit counts, and token lengths by split.
Historical coverage is a wording heuristic, not a correctness score.

Tests exercise deterministic allocation, grouping, joins, preserved records,
challenge definitions, invalid inputs, output protection, and the command-line
entry point. Run the project checks with:

```bash
python -m pytest -q
python -m ruff check src tests scripts
```

Preparation included static review and description corrections before these
assignments were made. The test set is reserved from this point onward for
final model evaluation. Develop prompts and choose models on train/validation,
and make augmentation or training-distribution changes inside train only.

This stage creates dataset partitions. Model-specific chat formatting, an IR
representation, a small reviewed development benchmark, training, and live n8n
execution are subsequent tasks. The provisional Qwen3-8B 8K scope from
preparation still applies; changing the final training format requires checking
that format's token lengths before training.
