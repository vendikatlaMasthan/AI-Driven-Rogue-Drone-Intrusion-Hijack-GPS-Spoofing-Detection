"""Drone state synchronization, baseline seeding, and safe serialization."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..config import (
    ALL_ALERT_TYPES,
    ALL_SEVERITIES,
    INACTIVE_AFTER_SECONDS,
    LOST_AFTER_SECONDS,
    LOST_SIGNAL_DBM,
    WEAK_SIGNAL_DBM,
)
from ..models import AlertRecord, DroneRecord, TelemetryRecord
from .alert_engine import get_unresolved_high_crit_drones

BASELINE_ROGUE_ENTRY: dict[str, Any] = {
    "id": "DRN-666",
    "name": "Unknown Intruder",
    "registered": False,
    "status": "inactive",
    "connection": "lost",
    "security": "normal",
    "lat": 12.9612,
    "lon": 77.6064,
    "altitude_m": 0.0,
    "speed_mps": 0.0,
    "heading_deg": 0.0,
    "battery_pct": 53.0,
    "signal_dbm": -96.0,
    "controller": "UNVERIFIED-RF",
    "zone": "Ulsoor Restricted Zone",
}


def serialize_drone(record: DroneRecord) -> dict[str, Any]:
    """Never includes secrets, HMAC keys, or truth."""
    return {
        "id": record.id,
        "name": record.name,
        "registered": bool(record.registered),
        "status": record.status,
        "connection": record.connection,
        "security": record.security,
        "lat": round(float(record.lat), 5),
        "lon": round(float(record.lon), 5),
        "altitude_m": round(float(record.altitude_m), 1),
        "speed_mps": round(float(record.speed_mps), 1),
        "heading_deg": round(float(record.heading_deg), 1),
        "battery_pct": round(float(record.battery_pct), 1),
        "signal_dbm": None
        if record.signal_dbm is None
        else round(record.signal_dbm, 1),
        "controller": record.controller,
        "zone": record.zone,
        "anomaly_score": None
        if record.anomaly_score is None
        else round(record.anomaly_score, 4),
        "packet_count": int(record.packet_count),
        "lastSeen": record.last_seen,
    }


def _connection_from_signal(signal_dbm: float, has_gap: bool = False) -> str:
    if signal_dbm is None:
        return "online"
    if signal_dbm <= LOST_SIGNAL_DBM:
        return "lost"
    if signal_dbm < WEAK_SIGNAL_DBM or has_gap:
        return "weak"
    return "online"


def seed_baseline_drones(
    db: Session, registry_drones: dict[str, dict[str, Any]], overwrite: bool = False
) -> None:
    """Ensure DRN-001..006 and DRN-666 exist in SQLite without leaking secrets."""
    now_iso = datetime.now(timezone.utc).isoformat()
    if overwrite:
        db.execute(delete(DroneRecord))

    for drone_id, spec in registry_drones.items():
        existing = db.get(DroneRecord, drone_id)
        if existing is not None:
            continue
        wp0 = spec["waypoints"][0]
        db.add(
            DroneRecord(
                id=drone_id,
                name=spec.get("name", drone_id),
                registered=True,
                status="active",
                connection="online",
                security="normal",
                lat=float(wp0[0]),
                lon=float(wp0[1]),
                altitude_m=float(spec.get("cruise_altitude_m", 100.0)),
                speed_mps=0.0,
                heading_deg=0.0,
                battery_pct=90.0,
                signal_dbm=-54.0,
                controller=spec.get("home_station", "CTRL-BLR-01"),
                zone=spec.get("zone", "Bengaluru Sector"),
                anomaly_score=0.0,
                last_telemetry_seq=0,
                packet_count=0,
                last_seen=now_iso,
            )
        )

    if db.get(DroneRecord, BASELINE_ROGUE_ENTRY["id"]) is None:
        db.add(
            DroneRecord(
                id=BASELINE_ROGUE_ENTRY["id"],
                name=BASELINE_ROGUE_ENTRY["name"],
                registered=False,
                status=BASELINE_ROGUE_ENTRY["status"],
                connection=BASELINE_ROGUE_ENTRY["connection"],
                security=BASELINE_ROGUE_ENTRY["security"],
                lat=BASELINE_ROGUE_ENTRY["lat"],
                lon=BASELINE_ROGUE_ENTRY["lon"],
                altitude_m=BASELINE_ROGUE_ENTRY["altitude_m"],
                speed_mps=BASELINE_ROGUE_ENTRY["speed_mps"],
                heading_deg=BASELINE_ROGUE_ENTRY["heading_deg"],
                battery_pct=BASELINE_ROGUE_ENTRY["battery_pct"],
                signal_dbm=BASELINE_ROGUE_ENTRY["signal_dbm"],
                controller=BASELINE_ROGUE_ENTRY["controller"],
                zone=BASELINE_ROGUE_ENTRY["zone"],
                anomaly_score=0.0,
                last_telemetry_seq=0,
                packet_count=0,
                last_seen=now_iso,
            )
        )
    db.commit()


def update_drone_from_packet(
    db: Session,
    packet: dict[str, Any],
    registry_entry: dict[str, Any] | None,
    anomaly_score: float,
) -> DroneRecord:
    """Update or insert a drone row from a sanitized telemetry packet."""
    drone_id = str(packet["drone_id"])
    record = db.get(DroneRecord, drone_id)
    seq = int(packet["telemetry_seq"])
    signal_dbm = packet["signal_dbm"]
    gps = packet["gps"]
    cmd = packet["command"]
    ts_iso = str(packet["timestamp"])

    if record is None:
        record = DroneRecord(
            id=drone_id,
            name=(packet["source"] + " · " + drone_id)
            if "source" in packet
            else (registry_entry["name"] if registry_entry else "Unknown Intruder"),
            registered=registry_entry is not None,
            status="active",
            connection=_connection_from_signal(signal_dbm),
            security="normal",
            lat=float(gps["lat"]),
            lon=float(gps["lon"]),
            altitude_m=float(gps["alt_m"]),
            speed_mps=float(packet["speed_mps"]),
            heading_deg=float(packet.get("heading_deg", 0.0)),
            battery_pct=float(packet["battery_pct"]),
            signal_dbm=signal_dbm,
            controller=str(cmd.get("controller_id", "Unobserved")),
            zone="PX4 lab"
            if "source" in packet
            else (
                registry_entry.get("zone", "Bengaluru Sector")
                if registry_entry
                else "Ulsoor Restricted Zone"
            ),
            anomaly_score=anomaly_score,
            last_telemetry_seq=seq,
            packet_count=1,
            last_seen=ts_iso,
        )
        db.add(record)
    else:
        has_gap = record.last_telemetry_seq > 0 and seq > record.last_telemetry_seq + 1
        record.lat = float(gps["lat"])
        record.lon = float(gps["lon"])
        record.altitude_m = float(gps["alt_m"])
        record.speed_mps = float(packet["speed_mps"])
        record.heading_deg = float(packet.get("heading_deg", 0.0))
        record.battery_pct = float(packet["battery_pct"])
        record.signal_dbm = signal_dbm
        record.controller = str(cmd.get("controller_id", "Unobserved"))
        record.anomaly_score = anomaly_score
        record.status = "active"
        record.connection = _connection_from_signal(signal_dbm, has_gap=has_gap)
        if seq > record.last_telemetry_seq:
            record.last_telemetry_seq = seq
        record.packet_count = int(record.packet_count) + 1
        record.last_seen = ts_iso

    db.flush()
    recompute_security_states(db)
    return record


def recompute_security_states(db: Session) -> None:
    """Set security='suspicious' iff unresolved Critical/High alert exists for the drone."""
    suspicious_ids = get_unresolved_high_crit_drones(db)
    now = datetime.now(timezone.utc)
    for drone in db.scalars(select(DroneRecord)).all():
        drone.security = "suspicious" if drone.id in suspicious_ids else "normal"
        # Do not override registered baseline to inactive during fresh startup; only mark stale after packets exist
        if drone.packet_count > 0:
            try:
                last_dt = datetime.fromisoformat(drone.last_seen.replace("Z", "+00:00"))
                if last_dt.tzinfo is None:
                    last_dt = last_dt.replace(tzinfo=timezone.utc)
                age_s = (now - last_dt).total_seconds()
                if age_s > LOST_AFTER_SECONDS:
                    drone.connection = "lost"
                if age_s > INACTIVE_AFTER_SECONDS and drone.connection == "lost":
                    drone.status = "inactive"
            except Exception:
                pass
    db.flush()


def list_drones(db: Session) -> list[dict[str, Any]]:
    recompute_security_states(db)
    db.commit()
    records = db.scalars(select(DroneRecord).order_by(DroneRecord.id.asc())).all()
    return [serialize_drone(r) for r in records]


def get_drone_flight_path(
    db: Session, drone_id: str, limit: int = 20
) -> list[list[float]]:
    rows = db.execute(
        select(TelemetryRecord.lat, TelemetryRecord.lon)
        .where(TelemetryRecord.drone_id == drone_id)
        .order_by(TelemetryRecord.id.desc())
        .limit(limit)
    ).all()
    return [[round(float(lat), 5), round(float(lon), 5)] for lat, lon in reversed(rows)]


def get_drone_history(
    db: Session, drone_id: str, limit: int = 16
) -> list[dict[str, Any]]:
    rows = db.scalars(
        select(TelemetryRecord)
        .where(TelemetryRecord.drone_id == drone_id)
        .order_by(TelemetryRecord.id.desc())
        .limit(limit)
    ).all()
    items = []
    for r in reversed(rows):
        label = r.timestamp[11:19] if len(r.timestamp) >= 19 else r.timestamp
        items.append(
            {
                "time": label[3:] if len(label) == 8 else label,
                "altitude": round(float(r.altitude_m)),
                "speed": round(float(r.speed_mps), 1),
                "battery": round(float(r.battery_pct)),
            }
        )
    return items


def build_flight_paths_map(
    db: Session, limit: int = 20
) -> dict[str, list[list[float]]]:
    drones = db.scalars(select(DroneRecord.id)).all()
    return {did: get_drone_flight_path(db, did, limit=limit) for did in drones}


def build_stats(db: Session) -> dict[str, Any]:
    """Compute dashboard summary stats and 30-minute per-minute trend."""
    drones = db.scalars(select(DroneRecord)).all()
    alerts = db.scalars(select(AlertRecord)).all()

    total_tracked = len(drones)
    registered = sum(1 for d in drones if d.registered)
    unregistered = total_tracked - registered
    active = sum(1 for d in drones if d.status == "active")
    inactive = total_tracked - active
    suspicious = sum(1 for d in drones if d.security == "suspicious")
    normal = total_tracked - suspicious
    weak = sum(1 for d in drones if d.connection == "weak")
    lost = sum(1 for d in drones if d.connection == "lost")

    threats_by_type: dict[str, int] = {t: 0 for t in ALL_ALERT_TYPES}
    threats_by_severity: dict[str, int] = {s: 0 for s in ALL_SEVERITIES}
    for a in alerts:
        threats_by_type[a.type] = threats_by_type.get(a.type, 0) + 1
        threats_by_severity[a.severity] = threats_by_severity.get(a.severity, 0) + 1

    # Trend per minute for the last 30 minutes
    now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    buckets: dict[str, int] = {}
    ordered_keys: list[str] = []
    for offset in range(29, -1, -1):
        minute_ts = now.timestamp() - offset * 60
        key = datetime.fromtimestamp(minute_ts, tz=timezone.utc).strftime("%H:%M")
        buckets[key] = 0
        ordered_keys.append(key)

    for a in alerts:
        try:
            dt = datetime.fromisoformat(a.timestamp.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            key = dt.astimezone(timezone.utc).strftime("%H:%M")
            if key in buckets:
                buckets[key] += 1
        except Exception:
            pass

    trend_per_minute = [
        {
            "time": key,
            "threats": buckets[key],
            "normal": normal,
            "suspicious": suspicious,
        }
        for key in ordered_keys
    ]

    open_alerts = sum(1 for a in alerts if a.status != "Resolved")
    new_alerts = sum(1 for a in alerts if a.status == "New")
    critical_alerts = sum(
        1 for a in alerts if a.severity == "Critical" and a.status != "Resolved"
    )

    return {
        "totals": {
            "drones": total_tracked,
            "registered": registered,
            "unregistered": unregistered,
            "alerts": len(alerts),
            "open_alerts": open_alerts,
            "new_alerts": new_alerts,
            "critical_alerts": critical_alerts,
        },
        "active": active,
        "inactive": inactive,
        "suspicious": suspicious,
        "normal": normal,
        "registered": registered,
        "unregistered": unregistered,
        "weak": weak,
        "lost": lost,
        "threats_by_type": threats_by_type,
        "threats_by_severity": threats_by_severity,
        "trend_per_minute": trend_per_minute,
    }


def build_reports_summary(db: Session) -> dict[str, Any]:
    """Summary payload for the Reports page."""
    stats = build_stats(db)
    drones = db.scalars(select(DroneRecord).order_by(DroneRecord.id.asc())).all()
    alerts = db.scalars(select(AlertRecord)).all()

    alerts_by_drone: dict[str, list[AlertRecord]] = {}
    for a in alerts:
        alerts_by_drone.setdefault(a.drone_id, []).append(a)

    per_drone: list[dict[str, Any]] = []
    for d in drones:
        related = alerts_by_drone.get(d.id, [])
        open_c = sum(1 for a in related if a.status != "Resolved")
        res_c = sum(1 for a in related if a.status == "Resolved")
        per_drone.append(
            {
                "id": d.id,
                "name": d.name,
                "registered": bool(d.registered),
                "connection": d.connection,
                "security": d.security,
                "battery_pct": round(float(d.battery_pct), 1),
                "packets": int(d.packet_count),
                "alerts": len(related),
                "open_alerts": open_c,
                "resolved_alerts": res_c,
                "lastSeen": d.last_seen,
            }
        )

    resolved_total = sum(1 for a in alerts if a.status == "Resolved")
    return {
        "totals": {
            "drones": stats["totals"]["drones"],
            "registered": stats["registered"],
            "unregistered": stats["unregistered"],
            "alerts": len(alerts),
            "open_alerts": stats["totals"]["open_alerts"],
            "resolved_alerts": resolved_total,
            "resolution_rate_pct": round((resolved_total / len(alerts)) * 100, 1)
            if alerts
            else 0.0,
        },
        "normal_count": stats["normal"],
        "suspicious_count": stats["suspicious"],
        "alerts_by_type": stats["threats_by_type"],
        "alerts_by_severity": stats["threats_by_severity"],
        "trend_per_minute": stats["trend_per_minute"],
        "per_drone": per_drone,
    }
