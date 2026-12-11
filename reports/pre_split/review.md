# LexaFlow v2: completed review and preparation before splitting

**Date:** 11 December 2026  
**Status:** Ready for group-based splitting of the scoped first experiment.  
**Next action:** Split the prepared eligible set using its saved group mapping.

## My assessment

The project has a usable foundation: the frozen workflow corpus joins cleanly
to the generation outputs, the pipeline is reproducible, and its implementation
is small enough to understand. The main remaining weakness was the relationship
between the generated request and the actual target workflow. Successful
generation and high coverage scores did not establish that relationship.

The preparation in this delivery addresses the concrete issues found during
review. It corrects grounded description errors, holds questionable targets,
sets a practical context limit, and prepares groups for splitting. This is a
reasonable stopping point for preparation of a first research experiment.
It does not establish that every retained workflow runs successfully or that
every retained request is semantically perfect.

## Final dataset accounting

| Item | Count |
| --- | ---: |
| Frozen source workflows | 9,971 |
| Original accepted v2 pairs | 9,785 |
| Original generation failures, kept excluded | 186 |
| Eligible workflows/pair records for this experiment | **7,392** |
| Original accepted pairs held separately | 2,393 |
| Retained workflows with reviewed text corrections | 52 |
| Applied request-field corrections | 70 |
| Potential training examples if both variants are used | 14,784 |

One pair record contains one concise request and one detailed request for the
same target. The two variants are not independent workflows and must stay in
the same split. The ready and held sets partition all 9,785
accepted records exactly; the 186 failures account
for the rest of the source corpus.

The original source and pair files are unchanged. Retained target JSON, workflow
IDs, cluster IDs, and structure hashes are unchanged. Only the recorded request
fields were edited.

## What was fixed in the code

1. **Disabled nodes in the generation digest.** Ordinary disabled nodes now
   allow traversal through main input/output zero so downstream enabled actions
   are not silently lost. Upstream branch slots are preserved. This follows the
   disabled-node passthrough behavior in the official n8n execution source.
   Existing generated labels affected by the change are held for this experiment.
2. **Subworkflow invocation.** `executeWorkflowTrigger` now has an explicit
   subworkflow role and invocation hint, rather than being described as a manual
   trigger. Confirmed sampled request errors were corrected; remaining detected
   manual-execution conflicts are held.
3. **Split grouping.** A separate `compute_split_groups` helper joins detected
   near-duplicate chains and preserves all frozen cluster memberships. The
   original Phase 1 clustering default remains unchanged.
4. **Audit accounting.** The sampler reports the distinct clusters actually
   selected, including pinned and fallback records.
5. **One preparation command.** `scripts/prepare_presplit.py` validates inputs,
   applies explicit review decisions, assigns eligibility, measures complete
   examples, and writes the outputs. No new application framework was added.

The final repository passes **62 tests** and Ruff. Targeted regressions cover
these fixes, frozen grouping behavior, review guards, and the token-budget
boundary. No generation model, model training, or live n8n execution was run.

## What the actual-target review found

Both descriptions in all **150 sampled records** were checked against the
uploaded workflow targets, including relevant parameters and connection lists.
The original review classifications before curation were:

| Classification | Count |
| --- | ---: |
| No contradiction found within the static review | 72 |
| Minor wording issue | 15 |
| Confirmed description/target contradiction | 40 |
| Target behavior needed further review or repair | 23 |

This was a stratified and targeted review that included difficult examples.
These counts are **not a corpus-wide error rate**, a human annotation study,
or a runtime success measurement. Opaque code internals and external services
were not exhaustively checked. A separate focused review resolved explicit
schedule and model-name conflicts against their configured target values.

Every sampled confirmed contradiction was either corrected in a retained pair
or held. Every sampled unresolved target question was held. The completed audit
records final dispositions: 84 retained without text
changes, 26 retained with corrections, and
40 held. Evidence and exact before/after text are in
`reports/pre_split/` and `data/pre_split_v2/pair_changes.csv`.

Examples of the issues handled include hourly schedules described as daily,
incorrect configured model versions, manual execution confused with subworkflow
invocation, Twitter direct messages described as public posts, and unsupported
ordering claims. Target defects such as reversed approval/condition routes,
empty executable code, or references to unavailable nodes were held instead of
changing requests to endorse those defects. An early tentative Twilio-removal
proposal was withdrawn after the actual target confirmed that Twilio exists;
no such removal was applied.

## What was held and why

These counts refer to original accepted pairs, not generation failures.
Reasons overlap, so this table must not be summed to calculate the held total.

| Reason | Accepted pairs flagged |
| --- | ---: |
| All node parameter objects are empty | 1,004 |
| At least one complete example exceeds the provisional 8K budget | 628 |
| A component has no recognized trigger | 532 |
| Meaningful enabled actions are outside the digest | 502 |
| Active node contains an unresolved literal node reference | 298 |
| Generation digest contains an explicit truncation marker | 130 |
| Disabled-node fix changes the generation digest | 99 |
| Subworkflow invocation still described as manual execution | 42 |
| Explicit hold from review of actual target and requests | 35 |

There are **1,024 all-empty-parameter targets in the complete source corpus**;
the table shows how many also had accepted generated descriptions. Such rows
can describe useful ideas but do not provide configured targets for this first
behavior-grounded experiment.

Some other holds are conservative scope decisions. An unresolved literal
reference can occur in a context that needs inspection; it is not automatically
proof of a runtime failure. A disconnected component or long target can also
be useful in a later experiment. Their originals remain available in the
frozen inputs, while `eligibility.csv` identifies the precise hold reasons.

Loops, multiple triggers, unknown node types, and configuration placeholders
are not blanket exclusions. There is no need to repair every held workflow
or regenerate the entire corpus before the first experiment.

## Token budget and its limits

The reference tokenizer is **Qwen/Qwen3-8B**, pinned to revision
`b968826d9c46dd6066d109eabc6255188de91218`. This is a provisional sizing choice;
it does not decide which model or GPU must be used for training.

Each count includes the fixed system prompt, the request, the complete compact
JSON target, and the model chat template with thinking disabled. A workflow is
within budget only when both request variants fit. No target was truncated.

| Context budget | Original accepted workflows fitting both variants after proposed edits |
| --- | ---: |
| 4,096 tokens | 7,473 |
| 8,192 tokens | 9,157 |
| 16,384 tokens | 9,637 |

The ready set applies the **8,192-token limit plus the other review/eligibility
rules**. These fit counts therefore differ from the ready-pair count. If the
actual tokenizer, system prompt, serialization, or training representation
changes, measure that final format before training. Do not solve an over-length
example by cutting off its target JSON.

The resulting complexity distribution is:

| Complexity | Full frozen source | Eligible set |
| --- | ---: | ---: |
| simple | 738 | 654 |
| intermediate | 4,867 | 3,919 |
| complex | 4,366 | 2,819 |

This first experiment has a narrower scope than the full source corpus. Report
that scope when evaluating the trained model.

## Groups prepared for the next phase

The full corpus has 9,234 original
clusters. Its saved split mapping contains **9,201
groups**, of which **6,797** contain eligible
workflows. 20 groups join
multiple original clusters, and the largest full-corpus group has
61 workflows. No original cluster is split.

Groups were computed on all source workflows before filtering, including
generation failures and held examples that can connect surviving near duplicates.
Carry this map forward. Recomputing groups on the eligible subset can remove
those connections. MinHash candidate retrieval remains approximate, so this
does not prove that every possible related template was discovered.

For the next phase, an **80/10/10 target with a fixed seed**, assigning each saved
group wholly to one split, is sufficient. Keep concise/detailed variants and any
later Direct JSON/IR representations in the same split. Report actual workflow
counts and complexity mix, and verify disjoint group IDs. Exact percentages are
less important than keeping related examples together.

## How to use this delivery

The updated repository ZIP includes the unchanged frozen inputs, corrected
code, completed review, and prepared outputs. The next phase should read:

- `data/pre_split_v2/nl_pairs_ready.jsonl`
- `data/pre_split_v2/eligible_workflows.jsonl`
- `data/pre_split_v2/split_groups.csv`

Use `data/pre_split_v2/manifest.json` for accounting and checksums, and
`reports/pre_split/verification.json` for the final integrity checks.
`docs/pre_split_v2.md` gives the single preparation command and optional
tokenizer dependencies if a rerun is needed. A rerun is unnecessary to use the
included results. No train/validation/test assignments have been created yet.

## Evidence and provenance

The authoritative local evidence is the included original dataset, the
preparation manifest, `eligibility.csv`, `pair_changes.csv`,
`audit_completed_150.csv`, and the target-grounded review decisions.
`structural_coverage` is preserved as a historical service/wording heuristic;
it is not a semantic accuracy score. The original “0 hard leaks” result refers
to prohibited output wording, not cross-split data leakage.

Frozen source SHA-256:
`6fabf132af3da31975552e1fd2b197293b4a365d06ab880f3bebb6edd469f8b0`

Original accepted-pairs SHA-256:
`1dd49ae5854db24d2bdba4f3ccb3d65e353bf168065667f469439cf461ef8aaf`

Implementation references:

- [Official n8n workflow execution source](https://github.com/n8n-io/n8n/blob/master/packages/core/src/execution-engine/workflow-execute.ts)
- [Official n8n Schedule Trigger source](https://github.com/n8n-io/n8n/blob/master/packages/nodes-base/nodes/Schedule/ScheduleTrigger.node.ts)
- [Pinned Qwen3-8B tokenizer/model repository](https://huggingface.co/Qwen/Qwen3-8B/tree/b968826d9c46dd6066d109eabc6255188de91218)
