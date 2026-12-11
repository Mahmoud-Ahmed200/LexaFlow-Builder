# Final preparation of the v2 pairs

This snapshot contains the completed preparation run. Read
[`reports/pre_split/review.md`](../reports/pre_split/review.md) for its results.
The preparation command does not allocate splits. The subsequent split stage
is now implemented; see [the splitting guide](splitting.md) and
[the recorded split run](../reports/splits_v2/report.md).

## Files to use next

Use these three files together, joining on `id`:

| File | Purpose |
| --- | --- |
| `data/pre_split/nl_pairs_ready.jsonl` | Eligible concise and detailed requests, including reviewed corrections. |
| `data/pre_split/eligible_workflows.jsonl` | Their original, unchanged workflow targets and metadata. |
| `data/pre_split/split_groups.csv` | Frozen split-group mapping for the entire 9,971-workflow source corpus. |

`eligibility.csv` explains every inclusion or hold. `pair_changes.csv` records
each applied text change and its evidence. `held_pairs.jsonl` preserves the
original accepted pairs excluded from this first experiment. `manifest.json`
contains counts, checksums, token settings, and the limits of the checks.

The earlier `data/pairs/` outputs remain the original generation record.
The historical `structural_coverage`, `model`, and `retries` fields retain their
original meaning. Coverage measures generation-time wording heuristics; it is
not a semantic accuracy score or a score recomputed after the text corrections.
The change log records the subsequent assistant-reviewed edits.

## Scope of this first experiment

The preparation command holds empty-parameter skeletons, explicit reviewed
target problems, unresolved literal node references in active graph nodes,
components with no recognized trigger, meaningful enabled actions missing from
the generation digest, cases affected by the disabled-node digest fix,
explicitly truncated digests, and remaining subworkflow/manual-execution text
conflicts. These are conservative scope decisions, not a declaration that all
held workflows are irreparable.

It also holds a workflow if either complete training example exceeds 8,192
tokens. The reference tokenizer is **Qwen/Qwen3-8B**, revision
`b968826d9c46dd6066d109eabc6255188de91218`. The budget is a provisional experiment
choice, not a decision about the eventual training model or available GPU.

Each measured example contains the fixed system prompt, one request, and the
entire compact JSON workflow target, using the tokenizer's chat template with
thinking disabled. Both concise and detailed variants are measured. Targets are
never truncated. The manifest also reports how many accepted workflows fit
4K and 16K budgets. A different tokenizer, prompt, serialization, or training
format requires measuring that actual format before training.

Unknown node types, configuration placeholders, loops, and multiple triggers
are not blanket reasons for exclusion. The command does not call a generation
model, download weights, execute n8n workflows, train a model, or allocate splits.

## Reproduce the run

The source and pair files are dataset payloads kept outside the small code
archive. Use the frozen local copies from the earlier preparation delivery. Do not rerun Phase 1 to reproduce this preparation; doing so can
change workflow identifiers.

Install the existing development dependencies and the optional tokenizer
dependencies with Python 3.11 or newer:

```bash
python -m pip install -e ".[dev]" -c constraints-dev.txt
python -m pip install -r requirements-preparation.txt
```

Download only the two pinned tokenizer files; model weights are unnecessary:

```bash
python -c "from huggingface_hub import snapshot_download; snapshot_download(repo_id='Qwen/Qwen3-8B', revision='b968826d9c46dd6066d109eabc6255188de91218', allow_patterns=['tokenizer.json','tokenizer_config.json'], local_dir='data/tokenizer_reference')"
```

Run this command from the repository root. The destination must be new, so the
example uses a different name from the bundled result:

```bash
python scripts/prepare_presplit.py --clean data/processed/phase1/clean_workflows.jsonl --pairs data/pairs/nl_pairs.jsonl --failed data/pairs/nl_pairs_failed.csv --decisions reports/pre_split/review_decisions.json --tokenizer data/tokenizer_reference --output data/pre_split_rerun --max-tokens 8192
```

The script checks the reviewed input checksums and exact original request text
before applying changes. It also checks unique IDs, complete accepted/failed
accounting, and source cluster/hash joins. It computes groups on the full source
corpus before any rows are held, preserving existing clusters and the transitive
closure of detected similarity links. MinHash candidate retrieval is approximate;
the grouping is not an exhaustive proof against all possible template leakage.

## Next phase

Assign each saved `split_group_id` wholly to train, validation, or test. Keep both
request variants of every workflow together. If an IR representation is added
later, reuse these same assignments. Do not generate a fresh group map from the
filtered subset, because removed records can connect surviving near duplicates.

An 80/10/10 target with a fixed seed is sufficient for the first experiment.
Group sizes mean the final workflow percentages may differ slightly. Record the
actual workflow counts and complexity mix, and check that the three sets of
group IDs are disjoint before formatting training examples. No new splitting
framework is necessary.
