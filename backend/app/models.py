"""SQLAlchemy ORM models for drones, telemetry snapshots, and security alerts."""

from __future__ import annotations

from sqlalchemy import Boolean, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class DroneRecord(Base):
    __tablename__ = "drones"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    registered: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="inactive", nullable=False)
    connection: Mapped[str] = mapped_column(
        String(20), default="online", nullable=False
    )
    security: Mapped[str] = mapped_column(String(20), default="normal", nullable=False)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lon: Mapped[float] = mapped_column(Float, nullable=False)
    altitude_m: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    speed_mps: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    heading_deg: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    battery_pct: Mapped[float] = mapped_column(Float, default=100.0, nullable=False)
    signal_dbm: Mapped[float | None] = mapped_column(Float, nullable=True)
    controller: Mapped[str] = mapped_column(
        String(64), default="UNKNOWN", nullable=False
    )
    zone: Mapped[str] = mapped_column(
        String(120), default="Bengaluru Sector", nullable=False
    )
    anomaly_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    last_telemetry_seq: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    packet_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_seen: Mapped[str] = mapped_column(String(64), nullable=False)


class TelemetryRecord(Base):
    __tablename__ = "telemetry"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    drone_id: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    timestamp: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    telemetry_seq: Mapped[int] = mapped_column(Integer, nullable=False)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lon: Mapped[float] = mapped_column(Float, nullable=False)
    altitude_m: Mapped[float] = mapped_column(Float, nullable=False)
    speed_mps: Mapped[float] = mapped_column(Float, nullable=False)
    heading_deg: Mapped[float] = mapped_column(Float, nullable=False)
    battery_pct: Mapped[float] = mapped_column(Float, nullable=False)
    signal_dbm: Mapped[float | None] = mapped_column(Float, nullable=True)
    controller_id: Mapped[str] = mapped_column(String(64), nullable=False)
    anomaly_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)


class AlertRecord(Base):
    __tablename__ = "alerts"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    seq_num: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    type: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    drone_id: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    severity: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), index=True, nullable=False, default="New"
    )
    timestamp: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_json: Mapped[str] = mapped_column(Text, nullable=False)
