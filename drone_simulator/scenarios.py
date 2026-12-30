"""Attack scenario definitions modifying ONLY simulated telemetry numbers."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .geo import offset_latlon
from .security import sign_command


@dataclass
class ScenarioState:
    """Tracks an active simulated scenario attached to a single drone."""

    name: str = "normal"
    ticks_elapsed: int = 0
    ticks_remaining: int = 0  # 0 means persistent until explicitly cleared
    drift_north_m: float = 0.0
    drift_east_m: float = 0.0
    cached_command: dict[str, Any] | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def is_attack(self) -> bool:
        return self.name != "normal"


def apply_scenario_to_packet(
    packet: dict[str, Any],
    scenario: ScenarioState,
    rng,
    dt_seconds: float,
    max_speed_mps: float,
    valid_command_snapshot: dict[str, Any] | None,
) -> tuple[dict[str, Any] | None, bool]:
    """Mutate a simulated telemetry packet according to `scenario`.

    Returns (packet_or_None_if_dropped, keep_scenario_active).
    """
    name = scenario.name
    if name == "normal":
        packet["truth"] = {"scenario": "normal", "is_attack": False}
        return packet, True

    scenario.ticks_elapsed += 1

    if name == "unknown_drone":
        # Unregistered aircraft (e.g., DRN-666): telemetry is already unsigned/unregistered.
        packet["truth"] = {"scenario": "unknown_drone", "is_attack": True}

    elif name == "gps_spoof_jump":
        # Physically impossible instant GNSS jump (320m - 520m) while IMU stays nominal.
        jump_north = rng.choice([-1.0, 1.0]) * rng.uniform(260.0, 420.0)
        jump_east = rng.choice([-1.0, 1.0]) * rng.uniform(220.0, 380.0)
        if "size_m" in scenario.extra:
            jump_north, jump_east = (
                0.8 * scenario.extra["size_m"],
                0.6 * scenario.extra["size_m"],
            )
        spoof_lat, spoof_lon = offset_latlon(
            packet["gps"]["lat"], packet["gps"]["lon"], jump_north, jump_east
        )
        packet["gps"]["lat"] = round(spoof_lat, 6)
        packet["gps"]["lon"] = round(spoof_lon, 6)
        packet["gps"]["alt_m"] = round(
            packet["gps"]["alt_m"] + rng.uniform(35.0, 65.0), 2
        )
        packet["gps"]["hdop"] = round(rng.uniform(0.2, 0.45), 2)
        packet["gps"]["satellites"] = int(rng.randint(14, 18))
        packet["truth"] = {"scenario": "gps_spoof_jump", "is_attack": True}

    elif name == "gps_spoof_freeze":
        gps = packet["gps"]
        gps["lat"], gps["lon"] = scenario.extra.setdefault(
            "fixed", (gps["lat"], gps["lon"])
        )
        packet["truth"] = {"scenario": name, "is_attack": True}

    elif name == "gps_spoof_altitude":
        packet["gps"]["alt_m"] += scenario.extra.get("size_m", 40)
        packet["truth"] = {"scenario": name, "is_attack": True}

    elif name in ("gps_spoof_drift", "gps_spoof_stealth"):
        rate = scenario.extra.get("rate_mps", 0.5 if name.endswith("stealth") else 14.2)
        step_n = 0.8 * rate * dt_seconds
        step_e = 0.6 * rate * dt_seconds
        scenario.drift_north_m += step_n
        scenario.drift_east_m += step_e
        if "size_m" in scenario.extra:
            jump_north, jump_east = (
                0.8 * scenario.extra["size_m"],
                0.6 * scenario.extra["size_m"],
            )
        spoof_lat, spoof_lon = offset_latlon(
            packet["gps"]["lat"],
            packet["gps"]["lon"],
            scenario.drift_north_m,
            scenario.drift_east_m,
        )
        packet["gps"]["lat"] = round(spoof_lat, 6)
        packet["gps"]["lon"] = round(spoof_lon, 6)
        packet["gps"]["hdop"] = round(rng.uniform(0.45, 0.7), 2)
        packet["truth"] = {"scenario": name, "is_attack": True}

    elif name == "unauthorized_control":
        # Alternate between unknown controller ID and tampered HMAC signature.
        use_bad_sig = scenario.ticks_elapsed % 2 == 0
        cmd = packet["command"]
        if use_bad_sig:
            # Valid controller ID, forged signature
            fake_sig = sign_command(
                secret="wrong-attacker-secret-demo",
                drone_id=packet["drone_id"],
                controller_id=cmd["controller_id"],
                sequence=cmd["sequence"],
                command_type="OVERRIDE_WAYPOINT",
                timestamp=cmd["timestamp"],
            )
            cmd["command_type"] = "OVERRIDE_WAYPOINT"
            cmd["signature"] = fake_sig
        else:
            rogue_ctrl = "CTRL-UNK-92"
            cmd["controller_id"] = rogue_ctrl
            cmd["command_type"] = "HIJACK_ATTEMPT"
            cmd["signature"] = sign_command(
                secret="unauthorized-station-secret-demo",
                drone_id=packet["drone_id"],
                controller_id=rogue_ctrl,
                sequence=cmd["sequence"],
                command_type=cmd["command_type"],
                timestamp=cmd["timestamp"],
            )
        packet["truth"] = {"scenario": "unauthorized_control", "is_attack": True}

    elif name == "control_replay":
        # Reuse a previously captured, cryptographically valid command (old sequence + valid HMAC).
        replayed = scenario.cached_command or valid_command_snapshot
        if replayed is not None:
            packet["command"] = dict(replayed)
        packet["truth"] = {"scenario": "control_replay", "is_attack": True}

    elif name == "abnormal_speed":
        # Speed boost is applied directly in SimulatedDrone._step_physics so true position,
        # GPS, and IMU remain physically consistent (no false GPS spoofing mismatch).
        packet["imu"]["accel_x"] = round(
            packet["imu"]["accel_x"] + rng.uniform(0.6, 1.4), 3
        )
        packet["truth"] = {"scenario": "abnormal_speed", "is_attack": True}

    elif name == "comm_loss":
        # Severe RF degradation + intermittent packet drops (skip telemetry_seq numbers).
        packet["signal_dbm"] = round(rng.uniform(-98.0, -90.0), 1)
        # Drop every other packet to create realistic telemetry_seq gaps
        if scenario.ticks_elapsed % 2 == 0:
            packet["truth"] = {"scenario": "comm_loss", "is_attack": True}
            keep = _decrement_and_check(scenario)
            return None, keep
        packet["truth"] = {"scenario": "comm_loss", "is_attack": True}

    else:
        packet["truth"] = {"scenario": name, "is_attack": False}

    return packet, _decrement_and_check(scenario)


def _decrement_and_check(scenario: ScenarioState) -> bool:
    if scenario.ticks_remaining > 0:
        scenario.ticks_remaining -= 1
        return scenario.ticks_remaining > 0
    return True
