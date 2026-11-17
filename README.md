# LexaFlow Builder

Phase 1 tooling for inventorying, cleaning, deduplicating and analyzing local n8n
workflows. The current work follows the
[research roadmap](docs/Architecure/builder_module_stepbystep_updated.md).
There are no runtime dependencies, downloads or workflow executions.

## Setup and checks

Use Python 3.11+:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e '.[dev]' -c constraints-dev.txt
$python = '.\.venv\Scripts\python.exe'
& $python -m pytest -q
& $python -m ruff check src tests
& $python -m ruff format --check src tests
```

## Prepare and verify

Keep `data/raw`, the existing `data/processed/phase1` dataset and historical
reports. Use a **new output directory** for each preparation run:

```powershell
$raw = 'data/raw'
& $python -m builder.verify --input $raw --snapshot reports/raw-before-new.jsonl
& $python -m builder.prepare --input $raw --output data/processed/run1
& $python -m builder.prepare --input $raw --output data/processed/run2
& $python -m builder.verify --input $raw `
  --output data/processed/run1 --repeat data/processed/run2 `
  --baseline reports/raw-before-new.jsonl --report reports/verification-new.json
```

The verifier checks raw-file hashes, cleaned outputs, audit decisions, duplicate
links, distributions and byte-for-byte reproducibility. It also checks pipeline
source hashes, so verify runs with the code that produced them. A preparation run
is complete only after the command succeeds and `summary.json` exists.

The optional `--archive <original.zip>` verification argument compares archive
contents with the baseline, including files renamed during extraction.

For inventory without cleaning:

```powershell
& $python -m builder.inventory --input tests/fixtures --output reports/inventory-new `
  --catalog configs/inventory-catalog.json --manifest configs/fixture-sources.json
```

The inventory catalog maps types to roles. The preparation catalog,
`configs/n8n-node-catalog.json`, records versions for only four types; it is not a
complete n8n registry. Optional source manifests attach claims only when file
hashes match. Detailed JSON can contain case-sensitive labels that Windows
PowerShell 5 `ConvertFrom-Json` cannot read; use Python or a JSON viewer.

## Code and outputs

| Module | Responsibility |
| --- | --- |
| `prepare.py` | Cleaning, normalization, deduplication, audit and reports. |
| `analysis.py` | Operations, dependencies, graph patterns and distributions. |
| `verify.py` | Input snapshots, output integrity and reproducibility checks. |
| `reader.py` | Bounded deterministic JSON discovery and read-error records. |
| `jsonio.py` | Strict JSON parsing and lossless numeric fingerprints. |
| `validator.py` | Node identities, connection shapes and graph references. |
| `inventory.py` | Standalone inventory CLI and aggregate statistics. |
| `provenance.py` | Optional hash-bound source manifests and review labels. |

Each prepared run contains `workflows/<group-hash>.json`, `audit.jsonl`,
`summary.json`, `report.md` and `report.html`. Open the HTML for charts, the
Markdown for analysis, and the audit for source paths and cleaning decisions.

See [preparation methods and limitations](docs/Dataset/preparation.md), the
[historical Phase 1 review](docs/phase1-review.md), and the
[cleanup verification](docs/cleanup-review.md).
