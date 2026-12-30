"""Alert persistence, 30-second deduplication, and serialization."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import ALERT_DEDUP_WINDOW_SECONDS
from ..models import AlertRecord


def _parse_iso(ts: str) -> datetime:
    dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def serialize_alert(record: AlertRecord) -> dict[str, Any]:
    """Convert ORM AlertRecord into frontend-compatible JSON dict."""
    try:
        evidence = json.loads(record.evidence_json) if record.evidence_json else {}
    except json.JSONDecodeError:
        evidence = {"detail": record.evidence_json}
    return {
        "id": record.id,
        "type": record.type,
        "droneId": record.drone_id,
        "severity": record.severity,
        "status": record.status,
        "timestamp": record.timestamp,
        "description": record.description,
        "evidence": evidence if isinstance(evidence, dict) else {"value": evidence},
    }


def _next_seq_num(db: Session) -> int:
    max_seq = db.scalar(select(func.max(AlertRecord.seq_num)))
    return (int(max_seq) + 1) if max_seq is not None else 1001


def create_alert_if_not_duplicate(
    db: Session,
    finding: dict[str, Any],
    packet_timestamp: str,
    dedup_window_seconds: float = ALERT_DEDUP_WINDOW_SECONDS,
) -> AlertRecord | None:
    """Persist a finding unless the same (drone_id, type) fired inside the dedup window.

    Never auto-resolves alerts.
    """
    drone_id = str(finding["droneId"])
    alert_type = str(finding["type"])
    pkt_dt = _parse_iso(packet_timestamp)

    recent = db.scalars(
        select(AlertRecord)
        .where(AlertRecord.drone_id == drone_id, AlertRecord.type == alert_type)
        .order_by(AlertRecord.seq_num.desc())
        .limit(1)
    ).first()

    if recent is not None:
        try:
            recent_dt = _parse_iso(recent.timestamp)
            if abs((pkt_dt - recent_dt).total_seconds()) < dedup_window_seconds:
                return None
        except Exception:
            pass

    seq_num = _next_seq_num(db)
    evidence_obj = finding.get("evidence")
    if not isinstance(evidence_obj, dict):
        evidence_obj = {"detail": evidence_obj}

    record = AlertRecord(
        id=f"ALT-{seq_num}",
        seq_num=seq_num,
        type=alert_type,
        drone_id=drone_id,
        severity=str(finding.get("severity", "Medium")),
        status="New",
        timestamp=pkt_dt.astimezone(timezone.utc).isoformat(),
        description=str(finding.get("description", "")),
        evidence_json=json.dumps(evidence_obj),
    )
    db.add(record)
    db.flush()
    return record


def get_unresolved_high_crit_drones(db: Session) -> set[str]:
    """Return drone IDs that have at least one unresolved Critical or High alert."""
    rows = db.scalars(
        select(AlertRecord.drone_id).where(
            AlertRecord.status != "Resolved",
            AlertRecord.severity.in_(["Critical", "High"]),
        )
    ).all()
    return set(rows)


def list_alerts(
    db: Session,
    severity: str | None = None,
    status: str | None = None,
    alert_type: str | None = None,
) -> list[dict[str, Any]]:
    stmt = select(AlertRecord).order_by(AlertRecord.seq_num.desc())
    if severity and severity.lower() != "all":
        stmt = stmt.where(AlertRecord.severity == severity)
    if status and status.lower() != "all":
        stmt = stmt.where(AlertRecord.status == status)
    if alert_type and alert_type.lower() != "all":
        stmt = stmt.where(AlertRecord.type == alert_type)
    records = db.scalars(stmt).all()
    return [serialize_alert(r) for r in records]
