"""Pydantic schemas for strict input validation (HTTP 422 on bad packets) and clean responses."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class GPSData(BaseModel):
    lat: float = Field(..., ge=-90.0, le=90.0)
    lon: float = Field(..., ge=-180.0, le=180.0)
    alt_m: float = Field(..., ge=-50.0, le=10000.0)
    satellites: int = Field(default=10, ge=0, le=64)
    hdop: float = Field(default=1.0, ge=0.0, le=50.0)


class IMUData(BaseModel):
    vel_north: float
    vel_east: float
    vel_down: float = 0.0
    accel_x: float = 0.0
    accel_y: float = 0.0
    accel_z: float = 0.0
    gyro_z: float = 0.0


class CommandData(BaseModel):
    controller_id: str = Field(..., min_length=1, max_length=64)
    sequence: int = Field(..., ge=0)
    command_type: str = Field(..., min_length=1, max_length=64)
    timestamp: str = Field(..., min_length=1, max_length=64)
    signature: str = Field(..., min_length=1, max_length=256)


class TelemetryPacket(BaseModel):
    """Validates incoming telemetry packets; 'truth' is accepted only to be stripped immediately."""

    model_config = ConfigDict(extra="ignore")

    drone_id: str = Field(..., min_length=1, max_length=32)
    timestamp: str = Field(..., min_length=10, max_length=64)
    telemetry_seq: int = Field(..., ge=1)
    gps: GPSData
    speed_mps: float = Field(..., ge=0.0, le=200.0)
    heading_deg: float = Field(default=0.0, ge=0.0, lt=360.0)
    battery_pct: float = Field(..., ge=0.0, le=100.0)
    signal_dbm: float = Field(..., ge=-140.0, le=20.0)
    baro_alt_m: float | None = Field(None, allow_inf_nan=False)
    compass_deg: float | None = Field(None, ge=0, lt=360)
    imu: IMUData
    command: CommandData


class AlertPatchRequest(BaseModel):
    status: Literal["Acknowledged", "Resolved"]


class ScenarioRequest(BaseModel):
    rate_mps: float | None = Field(None, gt=0, le=100)
    size_m: float | None = Field(None, gt=0, le=1000)
    drone_id: str | None = Field(default=None, max_length=32)


class AlertOut(BaseModel):
    id: str
    type: str
    droneId: str
    severity: str
    status: str
    timestamp: str
    description: str
    evidence: dict[str, Any]


class DroneOut(BaseModel):
    id: str
    name: str
    registered: bool
    status: str
    connection: str
    security: str
    lat: float
    lon: float
    altitude_m: float
    speed_mps: float
    heading_deg: float
    battery_pct: float
    signal_dbm: float
    controller: str
    zone: str
    anomaly_score: float
    packet_count: int
    lastSeen: str
