from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta
import csv
import hashlib
import json
from pathlib import Path
from typing import Any

from .models import (
    CanonicalEvent,
    EventCandidate,
    InventoryItem,
    PipelineResult,
    RawRecord,
    RejectedRecord,
    ValidationIssue,
)

ALLOWED_ACTIONS = {"CHECKOUT", "RETURN", "RESTORE", "MARK_MAINTENANCE", "STAFF_RETURN"}
ACTION_ORDER = {
    "RESTORE": 0,
    "STAFF_RETURN": 1,
    "RETURN": 2,
    "MARK_MAINTENANCE": 3,
    "CHECKOUT": 4,
}
STAFF_PREFIX = "staff"


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _parse_timestamp(text: str) -> datetime | None:
    if not text:
        return None
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def _issue(code: str, message: str, severity: str = "error", field_name: str | None = None) -> ValidationIssue:
    return ValidationIssue(code=code, severity=severity, message=message, field_name=field_name)


def _read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError(f"{path} is missing a header row")
        rows = [row for row in reader]
        return list(reader.fieldnames), rows


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True))
            handle.write("\n")


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def load_policy(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def ingest_inventory(path: Path, policy: dict[str, Any]) -> tuple[list[InventoryItem], list[RejectedRecord], list[RawRecord]]:
    _, rows = _read_csv(path)
    accepted: list[InventoryItem] = []
    rejected: list[RejectedRecord] = []
    raw_records: list[RawRecord] = []
    seen_item_ids: set[str] = set()

    for line_number, row in enumerate(rows, start=2):
        text = json.dumps(row, sort_keys=True)
        checksum = _sha256_text(text)
        item_id = (row.get("item_id") or "").strip()
        issues: list[ValidationIssue] = []
        fatal = False

        required = ["item_id", "item_type", "condition", "start_status"]
        for field_name in required:
            if not (row.get(field_name) or "").strip():
                issues.append(_issue("missing_required_field", f"{field_name} is required", field_name=field_name))
                fatal = True

        item_type = (row.get("item_type") or "").strip()
        condition = (row.get("condition") or "").strip()
        status = (row.get("start_status") or "").strip()
        holder = (row.get("start_holder") or "").strip() or None
        due = (row.get("start_due") or "").strip() or None

        if item_id and item_id in seen_item_ids:
            issues.append(_issue("duplicate_item_id", f"duplicate inventory item_id '{item_id}'", field_name="item_id"))
            fatal = True
        if condition not in policy.get("condition_rank", {}):
            issues.append(_issue("invalid_condition", f"unknown inventory condition '{condition}'", field_name="condition"))
            fatal = True
        if status not in {"available", "checked_out", "maintenance", "retired"}:
            issues.append(_issue("invalid_inventory_status", f"unknown start_status '{status}'", field_name="start_status"))
            fatal = True
        if item_type not in policy.get("loan_hours_by_type", {}):
            issues.append(_issue("unknown_item_type_policy_gap", f"item type '{item_type}' has no loan policy", severity="warning", field_name="item_type"))
        if status == "checked_out":
            if not holder:
                issues.append(_issue("missing_holder", "checked_out items require a start_holder", field_name="start_holder"))
                fatal = True
            if not due:
                issues.append(_issue("missing_due", "checked_out items require a start_due", field_name="start_due"))
                fatal = True
            if due and _parse_timestamp(due) is None:
                issues.append(_issue("invalid_due_timestamp", f"invalid due timestamp '{due}'", field_name="start_due"))
                fatal = True
        elif holder or due:
            issues.append(_issue("unexpected_loan_fields", "loan fields should be blank unless the item starts checked out", severity="warning"))

        record = RawRecord(
            source=path.name,
            line_number=line_number,
            record_id=item_id or f"line-{line_number}",
            raw=row,
            checksum=checksum,
            status="rejected" if fatal else ("accepted_with_warning" if any(issue.severity == "warning" for issue in issues) else "accepted"),
            issues=issues,
        )
        raw_records.append(record)

        if fatal:
            rejected.append(
                RejectedRecord(
                    record_type="inventory",
                    record_id=item_id or f"line-{line_number}",
                    source=path.name,
                    source_line=line_number,
                    raw_checksum=checksum,
                    raw=row,
                    decision="rejected",
                    reason_codes=[issue.code for issue in issues if issue.severity == "error"],
                    issues=issues,
                )
            )
            continue

        seen_item_ids.add(item_id)
        accepted.append(
            InventoryItem(
                item_id=item_id,
                item_type=item_type,
                condition=condition,
                status=status,
                holder=holder,
                due=due,
                source_line=line_number,
                raw_checksum=checksum,
                issues=issues,
            )
        )

    return accepted, rejected, raw_records


def ingest_events(path: Path) -> tuple[list[EventCandidate], list[RejectedRecord], list[RawRecord]]:
    _, rows = _read_csv(path)
    candidates: list[EventCandidate] = []
    rejected: list[RejectedRecord] = []
    raw_records: list[RawRecord] = []
    seen_event_ids: set[str] = set()

    for source_position, row in enumerate(rows, start=1):
        line_number = source_position + 1
        text = json.dumps(row, sort_keys=True)
        checksum = _sha256_text(text)
        event_id = (row.get("event_id") or "").strip()
        timestamp_text = (row.get("timestamp") or "").strip()
        actor_id = (row.get("actor_id") or "").strip()
        action = (row.get("action") or "").strip().upper()
        item_id = (row.get("item_id") or "").strip()
        condition_report = (row.get("condition_report") or "").strip() or None
        note = (row.get("note") or "").strip()
        issues: list[ValidationIssue] = []
        fatal = False

        for field_name in ["event_id", "timestamp", "actor_id", "action", "item_id"]:
            if not (row.get(field_name) or "").strip():
                issues.append(_issue("missing_required_field", f"{field_name} is required", field_name=field_name))
                fatal = True

        if event_id and event_id in seen_event_ids:
            issues.append(_issue("duplicate_event_id", f"duplicate event_id '{event_id}'", field_name="event_id"))
            fatal = True

        parsed_timestamp = _parse_timestamp(timestamp_text)
        if timestamp_text and parsed_timestamp is None:
            issues.append(_issue("invalid_timestamp", f"invalid timestamp '{timestamp_text}'", field_name="timestamp"))
            fatal = True
        if action and action not in ALLOWED_ACTIONS:
            issues.append(_issue("invalid_action", f"unsupported action '{action}'", field_name="action"))
            fatal = True
        if condition_report and condition_report not in {"new", "good", "worn", "scratched", "damaged", "unusable"}:
            issues.append(_issue("invalid_condition_report", f"unknown condition '{condition_report}'", field_name="condition_report"))
            fatal = True

        record = RawRecord(
            source=path.name,
            line_number=line_number,
            record_id=event_id or f"line-{line_number}",
            raw=row,
            checksum=checksum,
            status="rejected" if fatal else ("accepted_with_warning" if any(issue.severity == "warning" for issue in issues) else "accepted"),
            issues=issues,
        )
        raw_records.append(record)

        if fatal:
            rejected.append(
                RejectedRecord(
                    record_type="event",
                    record_id=event_id or f"line-{line_number}",
                    source=path.name,
                    source_line=line_number,
                    raw_checksum=checksum,
                    raw=row,
                    decision="rejected",
                    reason_codes=[issue.code for issue in issues if issue.severity == "error"],
                    issues=issues,
                )
            )
            continue

        seen_event_ids.add(event_id)
        candidates.append(
            EventCandidate(
                event_id=event_id,
                timestamp_text=timestamp_text,
                timestamp=parsed_timestamp,
                actor_id=actor_id,
                action=action,
                item_id=item_id,
                condition_report=condition_report,
                note=note,
                source_line=line_number,
                raw_checksum=checksum,
                source_position=source_position,
                issues=issues,
            )
        )

    return candidates, rejected, raw_records


def _sort_candidates(candidates: list[EventCandidate]) -> list[EventCandidate]:
    return sorted(
        candidates,
        key=lambda c: (
            c.timestamp or datetime.max,
            ACTION_ORDER.get(c.action, 99),
            c.source_position,
            c.event_id,
        ),
    )


def _condition_rank(condition: str, policy: dict[str, Any]) -> int:
    return int(policy.get("condition_rank", {}).get(condition, 999))


def _blank_state() -> dict[str, Any]:
    return {"status": None, "holder": None, "due": None, "condition": None}


def reconcile(
    inventory: list[InventoryItem],
    candidates: list[EventCandidate],
    policy: dict[str, Any],
    source_name: str,
) -> tuple[list[CanonicalEvent], list[RejectedRecord], dict[str, Any]]:
    inventory_by_id = {item.item_id: item for item in inventory}
    item_state: dict[str, dict[str, Any]] = {}
    active_counts: Counter[str] = Counter()
    for item in inventory:
        item_state[item.item_id] = {
            "status": item.status,
            "holder": item.holder,
            "due": item.due,
            "condition": item.condition,
            "item_type": item.item_type,
        }
        if item.status == "checked_out" and item.holder:
            active_counts[item.holder] += 1

    canonical_events: list[CanonicalEvent] = []
    rejected_events: list[RejectedRecord] = []
    deterministic_reordered = 0

    for sorted_index, candidate in enumerate(_sort_candidates(candidates), start=1):
        item = inventory_by_id.get(candidate.item_id)
        state_before = item_state.get(candidate.item_id, _blank_state()).copy()
        reason_codes: list[str] = []
        warnings: list[str] = []
        decision = "accepted"
        state_after = state_before.copy()
        item_type = item.item_type if item else None

        if candidate.source_position != sorted_index:
            warnings.append("reordered_deterministically")
            deterministic_reordered += 1

        if item is None:
            decision = "rejected"
            reason_codes.append("unknown_item")
        elif candidate.action in {"RESTORE", "MARK_MAINTENANCE", "STAFF_RETURN"} and not candidate.actor_id.startswith(STAFF_PREFIX):
            decision = "rejected"
            reason_codes.append("staff_only_action")
        elif candidate.action == "CHECKOUT":
            if item_state[candidate.item_id]["status"] != "available":
                decision = "rejected"
                reason_codes.append("item_not_available")
            elif item_type not in policy.get("loan_hours_by_type", {}):
                decision = "rejected"
                reason_codes.append("missing_loan_policy")
            elif candidate.actor_id.startswith("s") and active_counts[candidate.actor_id] >= int(policy.get("max_active_items_per_student", 2)):
                decision = "rejected"
                reason_codes.append("active_item_limit_exceeded")
        elif candidate.action == "RETURN":
            if item_state[candidate.item_id]["status"] != "checked_out":
                decision = "rejected"
                reason_codes.append("return_without_active_loan")
        elif candidate.action == "MARK_MAINTENANCE":
            if item_state[candidate.item_id]["status"] == "checked_out":
                decision = "rejected"
                reason_codes.append("cannot_mark_checked_out_item_maintenance")
        elif candidate.action == "RESTORE":
            if item_state[candidate.item_id]["status"] != "maintenance":
                decision = "rejected"
                reason_codes.append("restore_requires_maintenance")
        if candidate.condition_report is not None and candidate.condition_report not in policy.get("condition_rank", {}):
            decision = "rejected"
            reason_codes.append("invalid_condition_report")

        if decision == "accepted":
            if candidate.action == "CHECKOUT":
                hours = int(policy["loan_hours_by_type"][item_type])
                due = (candidate.timestamp + timedelta(hours=hours)).isoformat(timespec="minutes") if candidate.timestamp else None
                state_after.update(
                    {
                        "status": "checked_out",
                        "holder": candidate.actor_id,
                        "due": due,
                    }
                )
                active_counts[candidate.actor_id] += 1
            elif candidate.action in {"RETURN", "STAFF_RETURN"}:
                if candidate.actor_id.startswith(STAFF_PREFIX) and candidate.action == "STAFF_RETURN":
                    pass
                if candidate.condition_report and _condition_rank(candidate.condition_report, policy) >= int(policy.get("auto_maintenance_condition_rank", 4)):
                    state_after.update({"status": "maintenance", "holder": None, "due": None, "condition": candidate.condition_report})
                else:
                    state_after.update({"status": "available", "holder": None, "due": None, "condition": candidate.condition_report or state_after["condition"]})
                if state_before.get("holder"):
                    active_counts[state_before["holder"]] = max(0, active_counts[state_before["holder"]] - 1)
            elif candidate.action == "MARK_MAINTENANCE":
                state_after.update({"status": "maintenance", "condition": candidate.condition_report or state_after["condition"]})
            elif candidate.action == "RESTORE":
                state_after.update({"status": "available", "condition": candidate.condition_report or state_after["condition"]})

            item_state[candidate.item_id] = {
                "status": state_after["status"],
                "holder": state_after["holder"],
                "due": state_after["due"],
                "condition": state_after["condition"],
                "item_type": item_type,
            }

            if candidate.action in {"RETURN", "STAFF_RETURN"} and candidate.condition_report:
                rank = _condition_rank(candidate.condition_report, policy)
                if rank >= int(policy.get("auto_maintenance_condition_rank", 4)):
                    warnings.append("auto_maintenance_triggered")
            if candidate.action == "CHECKOUT" and candidate.timestamp and candidate.timestamp_text != candidate.timestamp.isoformat(timespec="minutes"):
                warnings.append("timestamp_normalized")
            if warnings:
                decision = "accepted_with_warning"
            canonical_events.append(
                CanonicalEvent(
                    event_id=candidate.event_id,
                    canonical_action=candidate.action.lower(),
                    event_time=candidate.timestamp.isoformat(timespec="minutes") if candidate.timestamp else candidate.timestamp_text,
                    actor_id=candidate.actor_id,
                    item_id=candidate.item_id,
                    item_type=item_type,
                    condition_report=candidate.condition_report,
                    note=candidate.note,
                    source=source_name,
                    source_line=candidate.source_line,
                    source_position=candidate.source_position,
                    raw_checksum=candidate.raw_checksum,
                    decision=decision,
                    reason_codes=reason_codes,
                    state_before=state_before,
                    state_after=state_after.copy(),
                    ordering_key=(
                        candidate.timestamp.isoformat(timespec="minutes") if candidate.timestamp else candidate.timestamp_text,
                        ACTION_ORDER.get(candidate.action, 99),
                        candidate.source_position,
                        candidate.event_id,
                    ),
                    warnings=warnings,
                )
            )
        else:
            rejected_events.append(
                RejectedRecord(
                    record_type="event",
                    record_id=candidate.event_id,
                    source=source_name,
                    source_line=candidate.source_line,
                    raw_checksum=candidate.raw_checksum,
                    raw={
                        "event_id": candidate.event_id,
                        "timestamp": candidate.timestamp_text,
                        "actor_id": candidate.actor_id,
                        "action": candidate.action,
                        "item_id": candidate.item_id,
                        "condition_report": candidate.condition_report or "",
                        "note": candidate.note,
                    },
                    decision="rejected",
                    reason_codes=reason_codes,
                    issues=[_issue(code, code.replace("_", " ")) for code in reason_codes],
                )
            )

    profile = build_profile(
        inventory=inventory,
        canonical_events=canonical_events,
        rejected_events=rejected_events,
        deterministic_reordered=deterministic_reordered,
    )
    return canonical_events, rejected_events, profile


def build_profile(
    inventory: list[InventoryItem],
    canonical_events: list[CanonicalEvent],
    rejected_events: list[RejectedRecord],
    deterministic_reordered: int,
) -> dict[str, Any]:
    action_counts = Counter(event.canonical_action for event in canonical_events)
    decision_counts = Counter(event.decision for event in canonical_events)
    rejection_counts = Counter()
    for record in rejected_events:
        rejection_counts.update(record.reason_codes)
    for event in canonical_events:
        rejection_counts.update(event.reason_codes)
    item_counts = Counter(item.item_type for item in inventory)
    inventory_status_counts = Counter(item.status for item in inventory)

    timestamps = [event.event_time for event in canonical_events]
    profile = {
        "inventory": {
            "total_rows": len(inventory),
            "status_counts": dict(sorted(inventory_status_counts.items())),
            "item_type_counts": dict(sorted(item_counts.items())),
        },
        "events": {
            "canonical_total": len(canonical_events),
            "accepted": decision_counts.get("accepted", 0),
            "accepted_with_warning": decision_counts.get("accepted_with_warning", 0),
            "rejected": len(rejected_events),
            "action_counts": dict(sorted(action_counts.items())),
            "reason_counts": dict(sorted(rejection_counts.items())),
            "deterministic_reorders": deterministic_reordered,
            "time_range": {
                "earliest": min(timestamps) if timestamps else None,
                "latest": max(timestamps) if timestamps else None,
            },
            "top_items": dict(sorted(Counter(event.item_id for event in canonical_events).most_common())),
        },
        "abnormal_record_count": len(rejected_events) + sum(1 for event in canonical_events if event.warnings),
    }
    return profile


def render_architecture_note() -> str:
    return """# Architecture Note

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
"""


def run_pipeline(inventory_path: Path, events_path: Path, policy_path: Path, output_dir: Path | None = None) -> PipelineResult:
    policy = load_policy(policy_path)
    inventory, inventory_rejected, inventory_raw = ingest_inventory(inventory_path, policy)
    candidates, event_rejected, event_raw = ingest_events(events_path)
    canonical_events, rejected_events_from_replay, profile = reconcile(inventory, candidates, policy, events_path.name)
    rejected_events = [*inventory_rejected, *event_rejected, *rejected_events_from_replay]
    architecture_note = render_architecture_note()

    result = PipelineResult(
        inventory=inventory,
        inventory_rejected=inventory_rejected,
        raw_events=[*inventory_raw, *event_raw],
        canonical_events=canonical_events,
        rejected_events=rejected_events,
        profile=profile,
        architecture_note=architecture_note,
    )

    if output_dir is not None:
        output_dir.mkdir(parents=True, exist_ok=True)
        _write_jsonl(output_dir / "raw_records.jsonl", [record.to_dict() for record in result.raw_events])
        _write_jsonl(output_dir / "canonical_events.jsonl", [event.to_dict() for event in result.canonical_events])
        _write_jsonl(output_dir / "rejected_records.jsonl", [record.to_dict() for record in result.rejected_events])
        _write_json(output_dir / "profile.json", result.profile)
        (output_dir / "architecture_note.md").write_text(architecture_note, encoding="utf-8")
        _write_json(
            output_dir / "summary.json",
            {
                "inventory_accepted": len(inventory),
                "inventory_rejected": len(inventory_rejected),
                "canonical_events": len(canonical_events),
                "rejected_records": len(rejected_events),
                "abnormal_record_count": result.profile["abnormal_record_count"],
            },
        )

    return result
