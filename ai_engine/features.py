"""Feature extraction for Isolation Forest (Phase C will train/predict on these).

No model training or scikit-learn imports here.
Never reads gps.hdop, gps.satellites, or packet.truth.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from drone_simulator.geo import delta_ne_m

FEATURE_NAMES: tuple[str, ...] = (
    "speed_mps",
    "altitude_change_mps",
    "accel_magnitude",
    "gps_imu_vel_diff_mps",
    "signal_dbm",
    "battery_drain_rate_pct_per_s",
)


def _parse_iso(ts: str) -> float:
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()


@dataclass
class _PrevSample:
    lat: float
    lon: float
    alt_m: float
    battery_pct: float
    timestamp_s: float
    vel_north: float
    vel_east: float


class FeatureExtractor:
    """Extracts 6 behavioural features per telemetry packet using per-drone history."""

    def __init__(self) -> None:
        self._prev: dict[str, _PrevSample] = {}

    def reset(self) -> None:
        self._prev.clear()

    def extract(self, packet: dict[str, Any]) -> dict[str, float]:
        """Return a dict of named numeric features (reads no hdop, satellites, or truth)."""
        drone_id = str(packet.get("drone_id", ""))
        gps = packet.get("gps") or {}
        imu = packet.get("imu") or {}

        lat = float(gps.get("lat", 0.0))
        lon = float(gps.get("lon", 0.0))
        alt_m = float(gps.get("alt_m", 0.0))
        speed_mps = float(packet.get("speed_mps", 0.0))
        signal_dbm = float(packet.get("signal_dbm", -60.0))
        battery_pct = float(packet.get("battery_pct", 100.0))
        ts_s = _parse_iso(str(packet["timestamp"]))

        ax = float(imu.get("accel_x", 0.0))
        ay = float(imu.get("accel_y", 0.0))
        az = float(imu.get("accel_z", 0.0))
        accel_mag = math.sqrt(ax * ax + ay * ay + az * az)

        vn = float(imu.get("vel_north", 0.0))
        ve = float(imu.get("vel_east", 0.0))

        prev = self._prev.get(drone_id)
        if prev is None or ts_s <= prev.timestamp_s:
            alt_change_mps = 0.0
            gps_imu_vel_diff = 0.0
            battery_drain_rate = 0.0
        else:
            dt = max(1e-3, ts_s - prev.timestamp_s)
            alt_change_mps = (alt_m - prev.alt_m) / dt

            gn, ge = delta_ne_m(prev.lat, prev.lon, lat, lon)
            gps_vn = gn / dt
            gps_ve = ge / dt
            imu_vn = 0.5 * (prev.vel_north + vn)
            imu_ve = 0.5 * (prev.vel_east + ve)
            gps_imu_vel_diff = math.hypot(gps_vn - imu_vn, gps_ve - imu_ve)

            # Positive when battery is draining; clamp demo battery refill wrap-around to 0
            raw_drain = (prev.battery_pct - battery_pct) / dt
            battery_drain_rate = raw_drain if raw_drain >= -0.5 else 0.0

        self._prev[drone_id] = _PrevSample(
            lat=lat,
            lon=lon,
            alt_m=alt_m,
            battery_pct=battery_pct,
            timestamp_s=ts_s,
            vel_north=vn,
            vel_east=ve,
        )

        return {
            "speed_mps": round(speed_mps, 4),
            "altitude_change_mps": round(alt_change_mps, 4),
            "accel_magnitude": round(accel_mag, 4),
            "gps_imu_vel_diff_mps": round(gps_imu_vel_diff, 4),
            "signal_dbm": round(signal_dbm, 4),
            "battery_drain_rate_pct_per_s": round(battery_drain_rate, 6),
        }

    def extract_vector(self, packet: dict[str, Any]) -> list[float]:
        feat = self.extract(packet)
        return [feat[name] for name in FEATURE_NAMES]
