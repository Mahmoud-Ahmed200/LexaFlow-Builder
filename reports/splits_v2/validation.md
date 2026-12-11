# Split-stage validation record

## Result

The actual run assigned all **7,392** eligible workflows exactly once:
**5,914 train**, **739 validation**, and **739 test**. The split target is
80/10/10 with seed 42. See [the generated report](report.md) for group,
complexity, provenance, token, and challenge-tag distributions.

## Verification performed

- **78 project tests passed**, including **16 new split tests**.
- **Ruff passed** for `src`, `tests`, and `scripts`.
- An independent second run with the same inputs, seed, and ratios produced
  **byte-for-byte identical copies of all 10 output files**, including the manifest.
- All six files hashed by the preparation manifest remain unchanged.
- Every split pair record equals its prepared input record, preserving both
  concise and detailed requests and all original metadata.
- Every split target record equals its prepared input record, including the
  complete workflow JSON and provenance.
- The output union equals the ready input ID set; no held or failed ID is included.
- Each target is paired with the same workflow ID as its request record.
- All saved groups remain in one split. There are no cross-split overlaps in
  workflow IDs, original clusters, structural hashes, or normalized request text
  across either request variant.
- Per-split complexity counts match the existing eligibility records.
- All output checksums match the generated manifest.

The second run was a reproducibility check, not a search over seeds or model
results. Allocation never used a model score or test performance.

## Scope of the tests

The focused tests cover deterministic allocation with reordered inputs,
seed sensitivity, feasible ratio/complexity balance, full-map grouping with held
bridge records, identity isolation, exact record preservation, coverage,
checksums and joins, validation before writes, output protection, ratio errors,
and insufficient group counts. Challenge tests cover training frequencies
0/1/5/6, repeated nodes, uncertain selectors, and order-independent node-type
sets. The CLI test checks that model libraries are not imported.

These checks validate partitioning and data integrity. They do not execute n8n
workflows or certify the semantic correctness of every target.

## Prior review and the reserved test set

The current test split is **frozen after dataset curation**. Earlier review
files identify 206 source IDs across 197 saved groups,
including held cases. Known review exposure in the eligible split is:

| Split | Directly reviewed eligible IDs | Eligible IDs in any known reviewed group |
| --- | ---: | ---: |
| train | 126 | 227 |
| validation | 16 | 20 |
| test | 17 | 26 |

The second count includes the first where applicable and can include siblings
of a reviewed workflow that was held. The counts use both 75-row audit reviews,
the merged review decisions, and all focused target-review decisions, including
`nochange` decisions. This is a record of known review exposure, not an exhaustive
claim that all other examples were unseen during development.

The allocation does not exclude reviewed groups from test. From this point,
reserve test for final model evaluation and use train/validation for model,
prompt, and training decisions. Describe it as a test set frozen after curation;
do not present it as an independently collected blind benchmark.

## Project changes for this task

Added:

- `src/builder/split.py` — standard-library allocation, checks, profiling, CLI.
- `tests/test_split.py` — focused tests with local synthetic fixtures.
- `docs/splitting.md` — data contract, algorithm, command, outputs, and limitations.
- `reports/splits_v2/assignments.csv` — frozen per-workflow membership.
- `reports/splits_v2/challenges.csv` — training-relative diagnostic slices.
- `reports/splits_v2/manifest.json` — run configuration, provenance, and checksums.
- `reports/splits_v2/report.md` — readable generated run report.
- `reports/splits_v2/validation.md` — this verification and change record.

Updated:

- `README.md` — current stage, layout, commands, results, and report links.
- `data/README.md` — split payload layout and local-data policy.
- `docs/pre_split_v2.md` — handoff from completed preparation to splitting.

No previous Python implementation, dependency declaration, notebook, source
workflow, or prepared pair was changed in this task. The new module requires no
additional runtime dependency. Full JSONL outputs are delivered separately from
the small project archive and remain under the existing ignored `data/` folder.

## Code fingerprints

`src/builder/split.py` SHA-256:
`de668b987127522346a8b3ae72a8ef056d682f5d70107c2bf5eba85b97077b16`

`tests/test_split.py` SHA-256:
`1c450882915e5e53dbf283289532366b9f1510139ba565210bd714b4fd3f18ef`

The input/output data hashes and inherited preparation scope are in
[manifest.json](manifest.json). The algorithm identifier is
`group-greedy-complexity-v1`.
