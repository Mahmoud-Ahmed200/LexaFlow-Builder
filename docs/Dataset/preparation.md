# Phase 1 dataset preparation

Use the [run commands](../../README.md) with the existing local raw dataset.
Preparation never rewrites inputs and rejects overlapping input/output paths or
nonempty output directories. Existing cleaned data is in `data/processed/phase1`;
historical analysis remains in `reports/Dataset` and
[the Phase 1 review](../phase1-review.md).

## Cleaning and duplicate identity

Strict JSON decoding rejects duplicate keys, nonstandard constants and nonfinite
numbers. Structural validation checks node identities, parameters as objects,
numeric fields, connection shapes and references. Empty and annotation-only
workflows are excluded. Unknown types and catalog versions stay flagged.

Canonical hashes ignore JSON formatting and object-key order but preserve every
field and numeric token: `1`, `1.0`, `1e0` and `1E0` deliberately differ. This is a
project fingerprint, not RFC 8785 canonicalization. Numeric tokens also preserve
close decimal values during cleaning instead of rounding them through floats.

Conservative normalized duplicate identity ignores documented presentation and
instance fields and sticky-note content. It retains node order/names, ports,
parameters, settings, unknown fields, original credential bindings, pinned data,
runtime state and webhook identity. Workflow IDs/names are retained when
`$workflow` is referenced. Fingerprints are computed **before redaction**, so
different secrets or accounts cannot merge simply because both become placeholders.
The first source in sorted path order is the representative.

Cleaned outputs remove credential bindings, pinned data and runtime state; use
deterministic node IDs/layout; and remain inactive. Secret fields, recognized
authentication literals and personal-data patterns become
`__REQUIRES_CONFIGURATION__`. Pure runtime lookups remain intact. Node names and
dictionary keys can be executable identifiers: sensitive identifiers are
excluded rather than renamed into broken references. Changed-value paths and
configuration/review requirements are recorded in the audit.

## Analysis definitions

Workflow length excludes sticky notes and includes disabled nodes. Branches,
merges and cycles use main edges; components use all connection types. Recognized
`splitInBatches` loop nodes and their enabled subset are counted separately from
graph cycles. Repeated subgraphs are distinct typed/ported connected two-edge
paths through three different non-note nodes, counted once per workflow across
all connection types. They do not establish parameter or behavioral equivalence.

Complexity is a static heuristic: complex means more than 20 non-note nodes, a
main-edge cycle, a recognized loop node or at least three branching nodes. Simple
means at most five nodes, no branching and one component; the rest are intermediate.
Functional categories overlap at workflow level. Operation labels use explicit
node-specific selectors and distinguish dynamic, missing and unresolved values;
unknown version-specific defaults are not invented.

## Limits

These checks do not establish n8n version compatibility, importability, execution
success, expression validity, parameter-schema validity or requirement satisfaction.
Port bounds, connection types and trigger roles need a verified catalog. Cycles
are allowed; branch counts and complexity labels do not measure runtime cost.
Canonical or normalized equality is not proof of behavioral equivalence.

Manifest claims and review labels are user supplied, not independently verified.
Linked descriptions do not certify accuracy, authorship or licensing. Redaction
and dependency detection are heuristic: unknown secrets may remain and changed
parameters or code can require repair. Outputs remain local review candidates.

The standalone inventory's JSON no longer repeats explanatory `limitations`
arrays or an always-null `metadata` field. These were documentation/placeholders;
inventory measurements, provenance and duplicate groups retain their meanings.
