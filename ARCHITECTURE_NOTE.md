# Architecture Note

This foundation uses a strict three-stage flow:

1. Raw ingestion preserves every source row with a checksum, source line, and validation outcome.
2. Canonicalization converts valid rows into a deterministic event stream with state-before and state-after snapshots.
3. Profiling summarizes accepted, warning, and rejected records so downstream reconciliation can start from an auditable base.

## Design choices

- Raw rows are never discarded in memory before validation finishes.
- Deterministic ordering sorts by normalized timestamp, action priority, source position, and record id.
- Validation distinguishes schema problems from domain conflicts so bad records can be rejected safely without hiding the source evidence.
- Maintenance-triggering returns move an item into maintenance automatically when the reported condition reaches the configured threshold.

## What is intentionally out of scope

- Long-term persistence and review workflow.
- Human annotations and appeal/reopen tracking.
- Multi-source joins beyond the current inventory and event files.

## Why this supports week 3 and beyond

The result is a stable foundation for a later reconciliation engine because each accepted event already carries:

- a canonical action,
- a stable ordering key,
- the raw checksum,
- the prior state,
- the resulting state,
- and explicit reasons when a record was rejected.

That structure is sufficient for replay, auditing, later rule changes, and reviewer-facing reporting.

