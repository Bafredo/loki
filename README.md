# Loki Reconciliation Foundation

This repository contains the week 1-2 foundation for the reconciliation project:

- strict ingestion for inventory and event CSVs
- raw-record preservation with checksums and source line tracking
- schema and domain validation
- canonical event modeling with deterministic ordering
- data profiling and reviewer-facing outputs
- an architecture note for the next build stages

## Inputs

- `original_inventory.csv`
- `original_events.csv`
- `original_policy.json`

## Run

```bash
python3 -m loki_recon
```

This writes normalized outputs into `outputs/`:

- `raw_records.jsonl`
- `canonical_events.jsonl`
- `rejected_records.jsonl`
- `profile.json`
- `summary.json`
- `architecture_note.md`

## Test

```bash
python3 -m unittest discover
```

## Current scope

This is intentionally not the full reconciliation engine yet. It is the auditable foundation that the later weeks can build on:

- raw evidence is preserved
- invalid rows are rejected safely
- accepted events are normalized into a deterministic canonical stream
- basic state transitions and anomaly handling are in place

## Known limits

- Persistence, review workflow, and final operational reports are not built yet.
- The canonical stream is designed to feed a later engine rather than replace it.
- Additional source files can be added later without changing the underlying model.
