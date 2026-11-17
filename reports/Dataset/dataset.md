# Dataset status

The current Phase 1 audit is described in the [review](../../docs/phase1-review.md) and [run guide](../../README.md). Reviewed source and verified outputs are supplied in the review checkout/package; the source repository was not overwritten.

**Historical results below:** these describe the earlier pipeline and phase numbering, not the current verified Phase 1 implementation.


## Phase 2: existing raw corpus

The local Phase 2 run is complete under `data/processed/phase2-v2/`.
Open `report.html` there for charts or `report.md` for findings. See
[running instructions and limits](../docs/preparation.md).

| Outcome | JSON files |
| --- | ---: |
| Retained cleaned workflows | 9,969 |
| Exact canonical duplicates removed | 56 |
| Conservative near duplicates removed | 16 |
| Invalid workflows excluded | 372 |
| Sanitization review exclusions | 12 |
| Companion metadata | 10,643 |
| Total audited | 21,068 |

The retained workflows contain 161,180 non-annotation nodes across 949 types.
The ten most frequent types account for 51.2% of occurrences; 582 types appear
in fewer than five workflows. There are 2,572 workflows with main-edge cycles,
6,769 with branching, and 1,912 with disconnected components.

These are static local review candidates. Credentials are detached and detected
secrets redacted; complete sanitation, runtime compatibility and execution
correctness are not certified. Near deduplication removes metadata/presentation
variants conservatively; broader task-family grouping remains future work.
The saved catalog covers only four types. Unknown types are retained and flagged.
Raw files are unchanged; every JSON is accounted for in `audit.jsonl`.

Setup/review flags overlap: 6,647 retained workflows need credential setup,
1,508 use community packages, and 6,114 contain code needing review. Missing
node IDs are a major strict-validation exclusion (275 excluded files lack a
valid first-node ID). Some older exports may be recoverable through a separately
reviewed metadata repair; exclusion does not prove n8n would reject an import.

Implementation: one `builder.prepare` command reusing the strict reader and graph
validator, one focused test file, and a run guide. No dependencies were added and
no historical code was deleted. The JSON reader's stray leading `0` was fixed.
The old inventory still imports missing `builder.provenance`, causing three
legacy test collection errors; Phase 2 does not use that module.

Verification: 52 focused tests passed; repository-wide Ruff lint and formatting
checks passed. A separate full-corpus check passed in 617.17 seconds: all 21,068
raw JSON hashes match the audit, all 9,969 retained outputs match their hashes
and pass structural validation, credential bindings/pinned/static data are absent,
and every duplicate representative resolves to a retained record. Pipeline source
hashes also match the saved run. No execution correctness is inferred.

## Historical pilot status

The following describes earlier pilots, not the new raw corpus. Historical reports, plots, traces and
reproduction code are preserved in `archive/before-cleanup.zip`. Cleanup changes
organization, not findings.

## Original sources

| Source | Records | Location |
| --- | --- | --- |
| Nusquama pilot | 60 complete; 140 unsuccessful selections | `data/pilots/nusquama-200/` |
| Primary-source comparisons | Seven IDs; one configuration-richer export | `data/pilots/nusquama-recovery/` |
| n8n documentation batch | Four source exports | `data/pilots/milestone2-docs/` |

There are **64 source records**. Recovery snapshots and components are separate
artifacts, not additional originals. JSON, descriptions, metadata, rights evidence,
immutable URLs, hashes and request ledgers remain in their original locations.
Hash-based filenames avoid Windows path problems; each `source.json` maps them
back to upstream paths.

Nusquama commit: `5f81dcb74906ec76e1260249dfaf43fd9deb8ac3`.
Documentation commit: `55ba133078f5865e4ef13eab86b25249e8b0b6e8`.
Recorded cumulative payload: 29,443,526/50,000,000 bytes. The unsuccessful
selections ended at discovery: 139 final HTTP403 and one final HTTP429. Precise
causes were not retained; these are not 140 malformed workflow files.

## Curation

[Consolidated reviews](../data/annotations/reviews.json) retain all 60 agent
assessments, findings, original source hashes and historical review references:

| Group | Count |
| --- | --- |
| Promising for validation | 12 |
| Repair or annotation correction | 27 |
| Unresolved setup/scope | 12 |
| Excluded as correct positive targets | 9 |

The next task is accurate requirements for the **12 complete source candidates**.
Static review remains distinct from human review and execution success.

All four documentation exports passed structural/provenance checks. No byte or
canonical JSON duplicates were found against the initial 60. The current tutorial
Markdown describes weather while its retained export uses NASA/PostBin: that
mismatch remains unresolved. The two form examples share a task family. Semantic
near-duplicate detection and final dataset splits remain unfinished.

## Verification scope

[Five component records](../data/annotations/components.jsonl) retain generated,
corrected requirements and eligibility holds. Runnable fixtures are in
`tests/execution/components/`; reviewed hashes/source URLs are in
`configs/component-sources.json`.

- Four transformations cover paragraph cleanup, Calendar-like string mappings,
  YouTube ID mapping and RSS normalization.
- One IF fragment checks case-sensitive uppercase-C substring routing.
- Five components passed 21/21 isolated scenarios. The separate authored baseline
  passed 8/8. Actual traces remain in the archive. File relocation is not a new run.
- **Zero complete collected workflows have been execution-verified.**
- **Zero examples are labeled training-ready.**

The runtime catalog remains Manual Trigger1, Set3.4, IF2.2 and SplitOut1. Retained
source-component coverage is Set, SplitOut and IF; input/trigger/output fixture
glue is authored. The raw corpus contains 123 active node types, but structural
breadth is not executable coverage. Forms, Switch, provider actions, general loops,
binary processing and downloaded Code remain outside the controlled runner.

## Reuse and next work

The user's Nusquama educational-use confirmation remains accepted; per-record
documentary terms are not independently established. The documentation batch's
full Apache 2.0 plus Commons Clause evidence and attribution/modification notice
remain under `data/pilots/milestone2-docs/evidence/`, supporting the recorded local
noncommercial research scope. Training/distribution terms remain a separate decision.

Before the main instruction/workflow dataset: align requirements with complete
source JSON; record setup and unsupported claims; review applicable reuse scope
and sanitation; group variants/components before splits; and reserve independently
authored evaluation tasks. The five components are regression fixtures, not the
main corpus or an independent benchmark.

Historical report references inside annotations resolve within the snapshot's
original layout. It includes `reports/nusquama-analysis/report.html` and
`reports/milestone2/report.md`. Original dataset paths and source URLs remain usable.
