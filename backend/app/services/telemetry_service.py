"""Shared telemetry ingestion pipeline used by BOTH POST /api/telemetry and the simulator thread."""

from __future__ import annotations

import json
import threading
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ai_engine.pipeline import DetectionPipeline
from ai_engine.predict import AnomalyDetector
from drone_simulator.fleet import strip_truth

from ..config import MAX_TELEMETRY_PER_DRONE
from ..database import DatabaseManager
from ..models import TelemetryRecord
from .alert_engine import create_alert_if_not_duplicate, serialize_alert
from .broadcaster import WebSocketBroadcaster
from .drone_state import (
    build_stats,
    list_drones,
    recompute_security_states,
    serialize_drone,
    update_drone_from_packet,
)


class TelemetryProcessor:
    """Thread-safe processor running validation-free ingestion after Pydantic validation."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        pipeline: DetectionPipeline,
        anomaly_detector: AnomalyDetector,
        broadcaster: WebSocketBroadcaster,
    ) -> None:
        self.db_manager = db_manager
        self.pipeline = pipeline
        self.anomaly_detector = anomaly_detector
        self.broadcaster = broadcaster
        self._lock = threading.RLock()

    def gps_history(self, drone_id: str):
        with self._lock:
            return list(self.pipeline.gps_checker.history.get(drone_id, ()))

    def reset_detectors(self) -> None:
        with self._lock:
            self.pipeline.reset()
            self.anomaly_detector.reset()

    def _cap_telemetry_rows(self, db: Session, drone_id: str) -> None:
        """Retain only the latest MAX_TELEMETRY_PER_DRONE rows for this drone."""
        keep_ids = db.scalars(
            select(TelemetryRecord.id)
            .where(TelemetryRecord.drone_id == drone_id)
            .order_by(TelemetryRecord.id.desc())
            .limit(MAX_TELEMETRY_PER_DRONE)
        ).all()
        if len(keep_ids) < MAX_TELEMETRY_PER_DRONE:
            return
        min_keep_id = min(keep_ids)
        db.execute(
            delete(TelemetryRecord).where(
                TelemetryRecord.drone_id == drone_id,
                TelemetryRecord.id < min_keep_id,
            )
        )

    def process_packet(
        self,
        raw_packet: dict[str, Any],
        broadcast: bool = True,
        sim_dt=None,
        *,
        observed=False,
    ) -> dict[str, Any]:
        """Strip truth, run rules + Isolation Forest, persist state & alerts, and broadcast."""
        clean_packet = strip_truth(raw_packet)
        drone_id = str(clean_packet["drone_id"])

        with self._lock:
            # Rule-based pipeline runs first; never reads truth, hdop, or satellites.
            if observed:
                from px4_lab.controller import inspect

                rule_findings = inspect(self.pipeline, clean_packet)
                for item in rule_findings:
                    item["evidence"].update(
                        source=clean_packet["source"],
                        scenario=clean_packet["scenario"],
                        velocity_source="PX4 local estimate",
                        controller_auth="test only"
                        if clean_packet["command"]
                        else "unobserved",
                    )
            else:
                rule_findings = self.pipeline.process(clean_packet, sim_dt=sim_dt)
            registry_entry = self.pipeline.registry_checker.get_entry(drone_id)

            # Isolation Forest adds anomaly score; never overrides rule-based alerts.
            anomaly_score, ml_finding = (
                (None, None) if observed else self.anomaly_detector.score(clean_packet)
            )
            findings = list(rule_findings)
            if ml_finding is not None and not rule_findings:
                findings.append(ml_finding)

            created_alerts: list[dict[str, Any]] = []
            with self.db_manager.SessionLocal() as db:
                # 1) Create alerts (with 30 s dedup per drone+type)
                for finding in findings:
                    record = create_alert_if_not_duplicate(
                        db=db,
                        finding=finding,
                        packet_timestamp=str(clean_packet["timestamp"]),
                    )
                    if record is not None:
                        created_alerts.append(serialize_alert(record))

                # 2) Update drone live state & security posture
                drone_record = update_drone_from_packet(
                    db=db,
                    packet=clean_packet,
                    registry_entry=registry_entry,
                    anomaly_score=anomaly_score,
                )

                # 3) Store sanitized telemetry snapshot (redact HMAC signature from stored payload too)
                stored_payload = {
                    k: v for k, v in clean_packet.items() if k != "command"
                }
                cmd = clean_packet.get("command") or {}
                stored_payload["command"] = {
                    "controller_id": cmd.get("controller_id"),
                    "sequence": cmd.get("sequence"),
                    "command_type": cmd.get("command_type"),
                    "timestamp": cmd.get("timestamp"),
                }

                db.add(
                    TelemetryRecord(
                        drone_id=drone_id,
                        timestamp=str(clean_packet["timestamp"]),
                        telemetry_seq=int(clean_packet["telemetry_seq"]),
                        lat=float(clean_packet["gps"]["lat"]),
                        lon=float(clean_packet["gps"]["lon"]),
                        altitude_m=float(clean_packet["gps"]["alt_m"]),
                        speed_mps=float(clean_packet["speed_mps"]),
                        heading_deg=float(clean_packet.get("heading_deg", 0.0)),
                        battery_pct=float(clean_packet["battery_pct"]),
                        signal_dbm=clean_packet["signal_dbm"],
                        controller_id=str(cmd.get("controller_id", "UNKNOWN")),
                        anomaly_score=anomaly_score,
                        payload_json=json.dumps(stored_payload),
                    )
                )
                db.flush()
                self._cap_telemetry_rows(db, drone_id)
                recompute_security_states(db)
                db.commit()

                drone_out = serialize_drone(drone_record)
                if broadcast:
                    drones_snapshot = list_drones(db)
                    stats_snapshot = build_stats(db)

            if broadcast:
                for alert_item in created_alerts:
                    self.broadcaster.publish("alert", alert_item)
                self.broadcaster.publish("drones", drones_snapshot)
                self.broadcaster.publish("stats", stats_snapshot)

        return {
            "drone": drone_out,
            "anomaly_score": anomaly_score,
            "alerts_created": created_alerts,
            "observed_types": [f["type"] for f in findings],
            "findings_count": len(findings),
        }
