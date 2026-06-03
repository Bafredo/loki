from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Any


@dataclass(slots=True)
class ValidationIssue:
    code: str
    severity: str
    message: str
    field_name: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class RawRecord:
    source: str
    line_number: int
    record_id: str
    raw: dict[str, str]
    checksum: str
    status: str
    issues: list[ValidationIssue] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["issues"] = [issue.to_dict() for issue in self.issues]
        return data


@dataclass(slots=True)
class InventoryItem:
    item_id: str
    item_type: str
    condition: str
    status: str
    holder: str | None
    due: str | None
    source_line: int
    raw_checksum: str
    issues: list[ValidationIssue] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["issues"] = [issue.to_dict() for issue in self.issues]
        return data


@dataclass(slots=True)
class EventCandidate:
    event_id: str
    timestamp_text: str
    timestamp: datetime | None
    actor_id: str
    action: str
    item_id: str
    condition_report: str | None
    note: str
    source_line: int
    raw_checksum: str
    source_position: int
    issues: list[ValidationIssue] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["timestamp"] = self.timestamp.isoformat() if self.timestamp else None
        data["issues"] = [issue.to_dict() for issue in self.issues]
        return data


@dataclass(slots=True)
class CanonicalEvent:
    event_id: str
    canonical_action: str
    event_time: str
    actor_id: str
    item_id: str
    item_type: str | None
    condition_report: str | None
    note: str
    source: str
    source_line: int
    source_position: int
    raw_checksum: str
    decision: str
    reason_codes: list[str]
    state_before: dict[str, Any]
    state_after: dict[str, Any]
    ordering_key: tuple[Any, ...]
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["ordering_key"] = list(self.ordering_key)
        return data


@dataclass(slots=True)
class RejectedRecord:
    record_type: str
    record_id: str
    source: str
    source_line: int
    raw_checksum: str
    raw: dict[str, str]
    decision: str
    reason_codes: list[str]
    issues: list[ValidationIssue]

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["issues"] = [issue.to_dict() for issue in self.issues]
        return data


@dataclass(slots=True)
class PipelineResult:
    inventory: list[InventoryItem]
    inventory_rejected: list[RejectedRecord]
    raw_events: list[RawRecord]
    canonical_events: list[CanonicalEvent]
    rejected_events: list[RejectedRecord]
    profile: dict[str, Any]
    architecture_note: str

