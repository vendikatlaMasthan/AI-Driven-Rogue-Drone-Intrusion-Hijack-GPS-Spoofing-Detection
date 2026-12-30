"""GPS Spoofing detection using GPS-vs-IMU dead-reckoning and rolling residuals.

IMPORTANT: Never reads gps.hdop, gps.satellites, or packet.truth.
"""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from drone_simulator.geo import delta_ne_m


def _parse_iso(ts: str) -> float:
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()


@dataclass
class _DroneGPSState:
    lat: float
    lon: float
    timestamp_s: float
    vel_north: float
    vel_east: float
    residuals_m: deque[float] = field(default_factory=lambda: deque(maxlen=5))


class GPSSpoofChecker:
    """Detects both sudden GPS position jumps and gradual synthetic drift."""

    def __init__(
        self,
        jump_error_threshold_m: float = 45.0,
        implied_speed_multiplier: float = 1.65,
        drift_window_size: int = 5,
        drift_min_samples: int = 3,
        drift_mean_threshold_m: float = 12.5,
        max_dt_for_jump_s: float = 15.0,
        stale_reset_dt_s: float = 30.0,
    ) -> None:
        self.jump_error_threshold_m = jump_error_threshold_m
        self.implied_speed_multiplier = implied_speed_multiplier
        self.drift_window_size = drift_window_size
        self.drift_min_samples = drift_min_samples
        self.drift_mean_threshold_m = drift_mean_threshold_m
        self.max_dt_for_jump_s = max_dt_for_jump_s
        self.stale_reset_dt_s = stale_reset_dt_s
        self._state: dict[str, _DroneGPSState] = {}

    def reset(self) -> None:
        self._state.clear()

    def check(
        self,
        packet: dict[str, Any],
        registry_entry: dict[str, Any],
    ) -> dict[str, Any] | None:
        """Compare reported GPS displacement against IMU dead-reckoning.

        Explicitly reads ONLY: drone_id, timestamp, gps.lat, gps.lon,
        imu.vel_north, imu.vel_east. Never reads hdop, satellites, or truth.
        """
        drone_id = str(packet.get("drone_id", ""))
        gps = packet.get("gps") or {}
        imu = packet.get("imu") or {}
        if "lat" not in gps or "lon" not in gps or "timestamp" not in packet:
            return None

        lat = float(gps["lat"])
        lon = float(gps["lon"])
        ts_s = _parse_iso(str(packet["timestamp"]))
        vel_n = float(imu.get("vel_north", 0.0))
        vel_e = float(imu.get("vel_east", 0.0))
        max_speed_mps = float(registry_entry.get("max_speed_mps", 20.0))

        prev = self._state.get(drone_id)
        if prev is None:
            self._state[drone_id] = _DroneGPSState(
                lat=lat,
                lon=lon,
                timestamp_s=ts_s,
                vel_north=vel_n,
                vel_east=vel_e,
                residuals_m=deque(maxlen=self.drift_window_size),
            )
            return None

        dt_s = ts_s - prev.timestamp_s
        if dt_s <= 0.0:
            # Duplicate or out-of-order timestamp; keep state intact
            return None

        if dt_s > self.stale_reset_dt_s:
            # Long outage: re-anchor cleanly without false jump alarm
            self._state[drone_id] = _DroneGPSState(
                lat=lat,
                lon=lon,
                timestamp_s=ts_s,
                vel_north=vel_n,
                vel_east=vel_e,
                residuals_m=deque(maxlen=self.drift_window_size),
            )
            return None

        # Trapezoidal dead-reckoning from consecutive IMU velocities
        gn, ge = delta_ne_m(prev.lat, prev.lon, lat, lon)
        gps_disp_m = math.hypot(gn, ge)
        implied_speed_mps = gps_disp_m / dt_s

        dn = 0.5 * (prev.vel_north + vel_n) * dt_s
        de = 0.5 * (prev.vel_east + vel_e) * dt_s
        error_m = math.hypot(gn - dn, ge - de)

        # Normalize error per 2 s tick when packets were dropped (e.g. comm_loss dt = 4 s)
        scale_factor = max(1.0, dt_s / 2.0)
        normalized_err_m = error_m / scale_factor

        # Update rolling residuals (clamp single spike contribution after computing jump)
        jump_limit_m = max(self.jump_error_threshold_m, max_speed_mps * dt_s * 1.1)
        speed_limit_mps = max_speed_mps * self.implied_speed_multiplier

        is_jump = dt_s <= self.max_dt_for_jump_s and (
            error_m > jump_limit_m
            or implied_speed_mps > max_speed_mps * 2.5
            or (implied_speed_mps > speed_limit_mps and error_m > 15.0)
        )

        prev.residuals_m.append(normalized_err_m)
        mean_residual_m = sum(prev.residuals_m) / len(prev.residuals_m)
        is_drift = (
            len(prev.residuals_m) >= self.drift_min_samples
            and mean_residual_m > self.drift_mean_threshold_m
        )

        # Advance state reference for next step
        prev.lat = lat
        prev.lon = lon
        prev.timestamp_s = ts_s
        prev.vel_north = vel_n
        prev.vel_east = vel_e

        if is_jump:
            return {
                "type": "GPS Spoofing",
                "droneId": drone_id,
                "severity": "High",
                "description": (
                    f"Impossible GPS jump on {drone_id}: {error_m:.1f} m deviation vs IMU "
                    f"(implied speed {implied_speed_mps:.1f} m/s)."
                ),
                "evidence": {
                    "mode": "jump",
                    "distance_error_m": round(error_m, 2),
                    "gps_displacement_m": round(gps_disp_m, 2),
                    "implied_speed_mps": round(implied_speed_mps, 2),
                    "max_speed_mps": max_speed_mps,
                    "dt_seconds": round(dt_s, 2),
                    "rolling_mean_error_m": round(mean_residual_m, 2),
                    "window_size": len(prev.residuals_m),
                },
            }

        if is_drift:
            return {
                "type": "GPS Spoofing",
                "droneId": drone_id,
                "severity": "High",
                "description": (
                    f"Sustained GPS drift on {drone_id}: rolling mean error "
                    f"{mean_residual_m:.1f} m over {len(prev.residuals_m)} packets."
                ),
                "evidence": {
                    "mode": "drift",
                    "distance_error_m": round(error_m, 2),
                    "rolling_mean_error_m": round(mean_residual_m, 2),
                    "implied_speed_mps": round(implied_speed_mps, 2),
                    "max_speed_mps": max_speed_mps,
                    "dt_seconds": round(dt_s, 2),
                    "threshold_m": self.drift_mean_threshold_m,
                    "window_size": len(prev.residuals_m),
                },
            }

        return None
