"""Realistic kinematic UAV simulator for one drone (defensive simulation only)."""

from __future__ import annotations

import math
import random
from datetime import datetime, timezone
from typing import Any

from .config import (
    ALT_NOISE_STD_M,
    BASE_SIGNAL_DBM,
    BATTERY_DRAIN_PCT_PER_SEC,
    DEFAULT_SCENARIO_TICKS,
    GPS_NOISE_STD_M,
    IMU_ACCEL_NOISE_STD_MPS2,
    IMU_VEL_NOISE_STD_MPS,
    SIGNAL_NOISE_STD_DBM,
)
from .geo import bearing_deg, clamp, haversine_m, offset_latlon, wrap_angle_diff_deg
from .scenarios import ScenarioState, apply_scenario_to_packet
from .security import sign_command


class SimulatedDrone:
    """Maintains physical flight state and generates signed telemetry packets."""

    def __init__(
        self,
        spec: dict[str, Any],
        home_station_pos: tuple[float, float],
        rng: random.Random,
        registered: bool = True,
    ) -> None:
        self.drone_id: str = spec["drone_id"]
        self.name: str = spec["name"]
        self.zone: str = spec.get("zone", "Bengaluru Sector")
        self.registered: bool = registered
        self.home_controller: str = spec["home_station"]
        self.home_station_pos = home_station_pos
        self.authorized_controllers: list[str] = list(
            spec.get("authorized_controllers", [])
        )
        self.controller_secrets: dict[str, str] = dict(
            spec.get("controller_secrets", {})
        )

        self.max_speed_mps: float = float(spec.get("max_speed_mps", 20.0))
        self.cruise_speed_mps: float = float(spec.get("cruise_speed_mps", 11.0))
        self.cruise_altitude_m: float = float(spec.get("cruise_altitude_m", 105.0))
        self.max_turn_rate_dps: float = float(spec.get("max_turn_rate_dps", 30.0))
        self.waypoints: list[tuple[float, float]] = [
            (float(w[0]), float(w[1])) for w in spec["waypoints"]
        ]
        self._rng = rng
        self._sensor_rng = random.Random(str(rng.getstate()) + self.drone_id)
        self._baro_bias = 0.0

        # Mutable flight state
        self.lat: float = self.waypoints[0][0]
        self.lon: float = self.waypoints[0][1]
        self.alt_m: float = self.cruise_altitude_m
        self.waypoint_idx: int = 1 % len(self.waypoints)
        target_lat, target_lon = self.waypoints[self.waypoint_idx]
        self.heading_deg: float = bearing_deg(
            self.lat, self.lon, target_lat, target_lon
        )
        self.speed_mps: float = self.cruise_speed_mps
        heading_rad = math.radians(self.heading_deg)
        self.prev_vel_n: float = self.speed_mps * math.cos(heading_rad)
        self.prev_vel_e: float = self.speed_mps * math.sin(heading_rad)
        self.prev_vel_d: float = 0.0
        self.battery_pct: float = round(self._rng.uniform(68.0, 96.0), 2)

        self.telemetry_seq: int = 0
        self.command_seq: int = 100
        self.last_valid_command: dict[str, Any] | None = None
        self.scenario = ScenarioState(name="normal" if registered else "unknown_drone")
        self.enabled: bool = registered

    def set_scenario(
        self, scenario_name: str, duration_ticks: int | None = None, **options
    ) -> None:
        if scenario_name == "normal":
            self.scenario = ScenarioState(name="normal", ticks_remaining=0)
            return

        ticks = (
            DEFAULT_SCENARIO_TICKS.get(scenario_name, 12)
            if duration_ticks is None
            else duration_ticks
        )
        cached = dict(self.last_valid_command) if self.last_valid_command else None
        self.scenario = ScenarioState(
            name=scenario_name,
            ticks_remaining=ticks,
            cached_command=cached,
            extra=options,
        )

    def _step_physics(
        self, dt_seconds: float
    ) -> tuple[float, float, float, float, float, float, float]:
        """Advance drone position along patrol waypoints with turn-rate limits."""
        target_lat, target_lon = self.waypoints[self.waypoint_idx]
        dist_to_wp = haversine_m(self.lat, self.lon, target_lat, target_lon)
        if dist_to_wp < 45.0:
            self.waypoint_idx = (self.waypoint_idx + 1) % len(self.waypoints)
            target_lat, target_lon = self.waypoints[self.waypoint_idx]

        desired_heading = bearing_deg(self.lat, self.lon, target_lat, target_lon)
        heading_err = wrap_angle_diff_deg(desired_heading, self.heading_deg)
        max_turn = self.max_turn_rate_dps * dt_seconds
        turn_step = clamp(heading_err, -max_turn, max_turn)
        self.heading_deg = (self.heading_deg + turn_step) % 360.0
        gyro_z = math.radians(turn_step / max(dt_seconds, 1e-3))

        # Slight natural cruise speed variation strictly below max_speed_mps,
        # except during the abnormal_speed scenario where the drone genuinely flies too fast.
        if self.scenario.name == "abnormal_speed":
            target_speed = self.max_speed_mps + self._rng.uniform(7.5, 13.0)
            self.speed_mps = target_speed
        else:
            target_speed = clamp(
                self.cruise_speed_mps + self._rng.uniform(-0.8, 0.8),
                5.0,
                self.max_speed_mps - 3.0,
            )
            self.speed_mps = self.speed_mps + 0.35 * (target_speed - self.speed_mps)

        heading_rad = math.radians(self.heading_deg)
        vel_n = self.speed_mps * math.cos(heading_rad)
        vel_e = self.speed_mps * math.sin(heading_rad)

        # Gentle altitude wave around cruise altitude
        target_alt = self.cruise_altitude_m + 4.5 * math.sin(self.telemetry_seq * 0.25)
        vel_d = clamp(-(target_alt - self.alt_m) / max(dt_seconds, 1.0), -1.8, 1.8)
        self.alt_m = clamp(self.alt_m - vel_d * dt_seconds, 40.0, 185.0)

        # Trapezoidal position integration matches dead-reckoning from consecutive IMU velocities
        avg_vel_n = 0.5 * (self.prev_vel_n + vel_n)
        avg_vel_e = 0.5 * (self.prev_vel_e + vel_e)
        self.lat, self.lon = offset_latlon(
            self.lat, self.lon, avg_vel_n * dt_seconds, avg_vel_e * dt_seconds
        )

        accel_x = (vel_n - self.prev_vel_n) / max(dt_seconds, 1e-3)
        accel_y = (vel_e - self.prev_vel_e) / max(dt_seconds, 1e-3)
        accel_z = (vel_d - self.prev_vel_d) / max(dt_seconds, 1e-3)
        self.prev_vel_n, self.prev_vel_e, self.prev_vel_d = vel_n, vel_e, vel_d

        # Battery drain (cycles gently back up to 96% only in long demo runs)
        self.battery_pct = max(
            0.0, self.battery_pct - BATTERY_DRAIN_PCT_PER_SEC * dt_seconds
        )
        if self.battery_pct < 12.0:
            self.battery_pct = 96.0

        return vel_n, vel_e, vel_d, accel_x, accel_y, accel_z, gyro_z

    def _compute_signal_dbm(self) -> float:
        dist_m = haversine_m(
            self.lat, self.lon, self.home_station_pos[0], self.home_station_pos[1]
        )
        # Path loss increases smoothly with distance (~-14 dB per km beyond 200 m, capped nicely)
        dist_km = max(0.15, dist_m / 1000.0)
        path_loss = 10.5 * math.log10(dist_km / 0.15)
        dbm = BASE_SIGNAL_DBM - path_loss + self._rng.gauss(0.0, SIGNAL_NOISE_STD_DBM)
        return round(clamp(dbm, -84.0, -40.0), 1)

    def _build_command(self, timestamp: str) -> dict[str, Any]:
        self.command_seq += 1
        command_type = (
            "PATROL_HOLD" if self.telemetry_seq % 5 == 0 else "WAYPOINT_UPDATE"
        )
        if self.registered and self.home_controller in self.controller_secrets:
            secret = self.controller_secrets[self.home_controller]
            sig = sign_command(
                secret=secret,
                drone_id=self.drone_id,
                controller_id=self.home_controller,
                sequence=self.command_seq,
                command_type=command_type,
                timestamp=timestamp,
            )
            cmd = {
                "controller_id": self.home_controller,
                "sequence": self.command_seq,
                "command_type": command_type,
                "timestamp": timestamp,
                "signature": sig,
            }
            self.last_valid_command = dict(cmd)
            return cmd

        # Unregistered rogue drone sends unauthenticated RF command
        return {
            "controller_id": "UNVERIFIED-RF",
            "sequence": self.command_seq,
            "command_type": "FREE_FLIGHT",
            "timestamp": timestamp,
            "signature": "00" * 32,
        }

    def step(
        self, dt_seconds: float, timestamp_iso: str | None = None
    ) -> dict[str, Any] | None:
        """Produce one telemetry packet (or None if dropped by comm_loss)."""
        if not self.enabled:
            return None

        self.telemetry_seq += 1
        ts = timestamp_iso or datetime.now(timezone.utc).isoformat()
        vel_n, vel_e, vel_d, ax, ay, az, gyro_z = self._step_physics(dt_seconds)

        # Add realistic Gaussian GPS receiver noise
        gps_lat, gps_lon = offset_latlon(
            self.lat,
            self.lon,
            self._rng.gauss(0.0, GPS_NOISE_STD_M),
            self._rng.gauss(0.0, GPS_NOISE_STD_M),
        )
        self._baro_bias += self._sensor_rng.gauss(0, 0.015)
        gps_alt = max(10.0, self.alt_m + self._rng.gauss(0.0, ALT_NOISE_STD_M))
        signal_dbm = self._compute_signal_dbm()
        command = self._build_command(ts)

        packet: dict[str, Any] = {
            "drone_id": self.drone_id,
            "timestamp": ts,
            "telemetry_seq": self.telemetry_seq,
            "baro_alt_m": round(
                self.alt_m + self._baro_bias + self._sensor_rng.gauss(0, 0.35), 2
            ),
            "compass_deg": round(self.heading_deg + self._sensor_rng.gauss(0, 1.5), 2)
            % 360,
            "gps": {
                "lat": round(gps_lat, 6),
                "lon": round(gps_lon, 6),
                "alt_m": round(gps_alt, 2),
                "satellites": int(self._rng.randint(9, 13)),
                "hdop": round(clamp(0.95 + self._rng.gauss(0.0, 0.12), 0.7, 1.8), 2),
            },
            "speed_mps": round(self.speed_mps, 2),
            "heading_deg": round(self.heading_deg, 1) % 360,
            "battery_pct": round(self.battery_pct, 2),
            "signal_dbm": signal_dbm,
            "imu": {
                "vel_north": round(
                    vel_n + self._rng.gauss(0.0, IMU_VEL_NOISE_STD_MPS), 3
                ),
                "vel_east": round(
                    vel_e + self._rng.gauss(0.0, IMU_VEL_NOISE_STD_MPS), 3
                ),
                "vel_down": round(vel_d + self._rng.gauss(0.0, 0.08), 3),
                "accel_x": round(
                    ax + self._rng.gauss(0.0, IMU_ACCEL_NOISE_STD_MPS2), 3
                ),
                "accel_y": round(
                    ay + self._rng.gauss(0.0, IMU_ACCEL_NOISE_STD_MPS2), 3
                ),
                "accel_z": round(
                    az + self._rng.gauss(0.0, IMU_ACCEL_NOISE_STD_MPS2), 3
                ),
                "gyro_z": round(gyro_z, 4),
            },
            "command": command,
            "truth": {"scenario": "normal", "is_attack": False},
        }

        out_packet, keep_active = apply_scenario_to_packet(
            packet=packet,
            scenario=self.scenario,
            rng=self._rng,
            dt_seconds=dt_seconds,
            max_speed_mps=self.max_speed_mps,
            valid_command_snapshot=self.last_valid_command,
        )
        if not keep_active:
            self.scenario = ScenarioState(
                name="normal" if self.registered else "unknown_drone"
            )
        return out_packet
