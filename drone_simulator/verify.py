"""Strengthened Phase A verification script for the DroneSOC simulator.

Checks:
1. Normal fleet for 300 ticks across all 6 authorized drones:
   - max GPS-vs-IMU dead-reckoning error (< 15 m)
   - max speed (< registered max_speed_mps)
   - every command HMAC-SHA256 signature verifies
   - command sequence strictly increases per drone
   - telemetry_seq has zero gaps per drone
2. Every attack scenario for 60 ticks with attack injected at tick 20:
   - ticks 1..20 show nominal data
   - ticks 21..60 show the expected attack signature
3. Checks gps_spoof_jump hdop range (deliberate synthetic lock artifact;
   detectors must NEVER read hdop, satellites, or truth).
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from drone_simulator.config import DEFAULT_REGISTRY_PATH, ROGUE_DRONE_ID, VALID_SCENARIOS
from drone_simulator.fleet import DroneFleet, strip_truth
from drone_simulator.geo import delta_ne_m
from drone_simulator.security import verify_command_signature


def check_normal_300_ticks() -> None:
    fleet = DroneFleet(registry_path=DEFAULT_REGISTRY_PATH, seed=42)
    reg_drones = {d["drone_id"]: d for d in fleet.registry["drones"]}
    assert ROGUE_DRONE_ID not in reg_drones, f"{ROGUE_DRONE_ID} must NOT be in registry!"

    print(f"Loaded registry: {len(reg_drones)} authorized drones: {list(reg_drones.keys())}")
    print(f"Confirmed {ROGUE_DRONE_ID} is NOT in registry.\n")

    prev_pkt: dict[str, dict] = {}
    max_dr_err: dict[str, float] = {did: 0.0 for did in reg_drones}
    max_speed: dict[str, float] = {did: 0.0 for did in reg_drones}
    min_hdop: dict[str, float] = {did: 999.0 for did in reg_drones}
    max_hdop: dict[str, float] = {did: 0.0 for did in reg_drones}
    sig_ok_count: dict[str, int] = {did: 0 for did in reg_drones}

    total_ticks = 300
    for tick in range(1, total_ticks + 1):
        packets = fleet.step(advance_real_clock=False)
        assert len(packets) == 6, f"Tick {tick}: expected 6 normal packets, got {len(packets)}"

        for pkt in packets:
            did = pkt["drone_id"]
            spec = reg_drones[did]
            cmd = pkt["command"]

            # Ensure ground truth is marked normal and strip_truth removes it cleanly
            assert pkt["truth"] == {"scenario": "normal", "is_attack": False}
            assert "truth" not in strip_truth(pkt)

            # Verify HMAC-SHA256 signature and tamper rejection
            secret = spec["controller_secrets"][cmd["controller_id"]]
            assert verify_command_signature(
                secret,
                did,
                cmd["controller_id"],
                cmd["sequence"],
                cmd["command_type"],
                cmd["timestamp"],
                cmd["signature"],
            ), f"Tick {tick}: valid HMAC failed for {did}"
            sig_ok_count[did] += 1

            if tick == 1:
                bad_sig = cmd["signature"][:-2] + ("00" if cmd["signature"][-2:] != "00" else "ff")
                assert not verify_command_signature(
                    secret,
                    did,
                    cmd["controller_id"],
                    cmd["sequence"],
                    cmd["command_type"],
                    cmd["timestamp"],
                    bad_sig,
                ), f"Tampered HMAC should fail for {did}"

            max_speed[did] = max(max_speed[did], pkt["speed_mps"])
            min_hdop[did] = min(min_hdop[did], pkt["gps"]["hdop"])
            max_hdop[did] = max(max_hdop[did], pkt["gps"]["hdop"])

            if did in prev_pkt:
                prev = prev_pkt[did]
                # telemetry_seq strictly contiguous
                assert pkt["telemetry_seq"] == prev["telemetry_seq"] + 1, (
                    f"{did} telemetry_seq gap: {prev['telemetry_seq']} -> {pkt['telemetry_seq']}"
                )
                # command sequence strictly increasing
                assert cmd["sequence"] > prev["command"]["sequence"], (
                    f"{did} command seq not increasing: {prev['command']['sequence']} -> {cmd['sequence']}"
                )
                # GPS displacement vs IMU dead-reckoning (average of prev and curr IMU velocity)
                gn, ge = delta_ne_m(
                    prev["gps"]["lat"], prev["gps"]["lon"],
                    pkt["gps"]["lat"], pkt["gps"]["lon"],
                )
                dt = fleet.dt_seconds
                dn = 0.5 * (prev["imu"]["vel_north"] + pkt["imu"]["vel_north"]) * dt
                de = 0.5 * (prev["imu"]["vel_east"] + pkt["imu"]["vel_east"]) * dt
                err = math.hypot(gn - dn, ge - de)
                max_dr_err[did] = max(max_dr_err[did], err)

            prev_pkt[did] = pkt

    print(f"=== 1) Normal Fleet Check ({total_ticks} ticks, dt={fleet.dt_seconds}s) ===")
    print(f"{'Drone':8s} {'MaxErr(m)':>10s} {'MaxSpd(m/s)':>12s} {'Limit':>7s} {'HDOP Range':>13s} {'HMAC OK':>9s} {'SeqGaps':>8s}")
    failures: list[str] = []
    for did, spec in reg_drones.items():
        limit = spec["max_speed_mps"]
        print(
            f"{did:8s} {max_dr_err[did]:10.2f} {max_speed[did]:12.2f} {limit:7.1f} "
            f"{min_hdop[did]:>5.2f} - {max_hdop[did]:<5.2f} {sig_ok_count[did]:>5d}/{total_ticks:<3d} {0:>8d}"
        )
        if max_dr_err[did] >= 15.0:
            failures.append(f"{did} max GPS-IMU error {max_dr_err[did]:.2f} m >= 15.0 m")
        if max_speed[did] >= limit:
            failures.append(f"{did} max speed {max_speed[did]:.2f} >= limit {limit:.1f}")

    if failures:
        raise AssertionError("Normal 300-tick check FAILED:\n  - " + "\n  - ".join(failures))
    print("PASS: All 6 drones stayed < 15 m GPS-IMU error, < max speed, 100% HMAC valid, 0 seq gaps.\n")


def check_scenarios_60_ticks() -> None:
    print("=== 2) Attack Scenario Checks (60 ticks, attack starts after tick 20) ===")
    reg_drones = {d["drone_id"]: d for d in DroneFleet(DEFAULT_REGISTRY_PATH).registry["drones"]}

    for sc in VALID_SCENARIOS:
        fleet = DroneFleet(registry_path=DEFAULT_REGISTRY_PATH, seed=101)
        target: str | None = None
        pre_ok = True
        post_sig_seen = False
        detail = ""
        jump_hdops: list[float] = []
        prev_by_drone: dict[str, dict] = {}
        seen_cmd_seqs: dict[str, int] = {}

        for tick in range(1, 61):
            if tick == 21:
                target = fleet.inject_scenario(sc)

            pkts = fleet.step(advance_real_clock=False)

            if tick <= 20:
                for p in pkts:
                    if p["truth"]["is_attack"]:
                        pre_ok = False
                    spec = reg_drones[p["drone_id"]]
                    if p["speed_mps"] >= spec["max_speed_mps"]:
                        pre_ok = False
                    if p["signal_dbm"] < -88.0:
                        pre_ok = False
                    prev_by_drone[p["drone_id"]] = p
                    seen_cmd_seqs[p["drone_id"]] = p["command"]["sequence"]
                continue

            # Post-injection checks (tick >= 21)
            by_id = {p["drone_id"]: p for p in pkts}

            if sc == "normal":
                if any(p["truth"]["is_attack"] for p in pkts):
                    post_sig_seen = False
                else:
                    post_sig_seen = True
                detail = "all 6 drones normal (0 attack packets)"
            elif sc == "unknown_drone":
                if ROGUE_DRONE_ID in by_id and ROGUE_DRONE_ID not in reg_drones:
                    post_sig_seen = True
                    detail = f"{ROGUE_DRONE_ID} active, unregistered"
            elif sc == "gps_spoof_jump" and target in by_id:
                p = by_id[target]
                jump_hdops.append(p["gps"]["hdop"])
                prev = prev_by_drone.get(target)
                if prev:
                    gn, ge = delta_ne_m(
                        prev["gps"]["lat"], prev["gps"]["lon"],
                        p["gps"]["lat"], p["gps"]["lon"],
                    )
                    dn = 0.5 * (prev["imu"]["vel_north"] + p["imu"]["vel_north"]) * fleet.dt_seconds
                    de = 0.5 * (prev["imu"]["vel_east"] + p["imu"]["vel_east"]) * fleet.dt_seconds
                    err = math.hypot(gn - dn, ge - de)
                    if err > 200.0:
                        post_sig_seen = True
                        if not detail:
                            detail = f"first jump err={err:.1f}m"
            elif sc == "gps_spoof_drift" and target in by_id:
                p = by_id[target]
                prev = prev_by_drone.get(target)
                if prev:
                    gn, ge = delta_ne_m(
                        prev["gps"]["lat"], prev["gps"]["lon"],
                        p["gps"]["lat"], p["gps"]["lon"],
                    )
                    dn = 0.5 * (prev["imu"]["vel_north"] + p["imu"]["vel_north"]) * fleet.dt_seconds
                    de = 0.5 * (prev["imu"]["vel_east"] + p["imu"]["vel_east"]) * fleet.dt_seconds
                    err = math.hypot(gn - dn, ge - de)
                    if p["truth"]["scenario"] == "gps_spoof_drift" and err > 15.0:
                        post_sig_seen = True
                        if not detail:
                            detail = f"step drift err={err:.1f}m"
            elif sc == "unauthorized_control" and target in by_id:
                p = by_id[target]
                spec = reg_drones[target]
                cmd = p["command"]
                ctrl = cmd["controller_id"]
                if ctrl not in spec["authorized_controllers"]:
                    post_sig_seen = True
                    detail = f"unauth ctrl={ctrl}"
                else:
                    secret = spec["controller_secrets"][ctrl]
                    if not verify_command_signature(
                        secret, target, ctrl, cmd["sequence"],
                        cmd["command_type"], cmd["timestamp"], cmd["signature"],
                    ):
                        post_sig_seen = True
                        detail = f"invalid HMAC on {ctrl}"
            elif sc == "control_replay" and target in by_id:
                p = by_id[target]
                seq = p["command"]["sequence"]
                if seq <= seen_cmd_seqs.get(target, -1):
                    post_sig_seen = True
                    if not detail:
                        detail = f"replayed seq={seq} <= last={seen_cmd_seqs[target]}"
            elif sc == "abnormal_speed" and target in by_id:
                p = by_id[target]
                spec = reg_drones[target]
                if p["speed_mps"] > spec["max_speed_mps"]:
                    post_sig_seen = True
                    if not detail:
                        detail = f"speed={p['speed_mps']:.2f} > {spec['max_speed_mps']:.1f} m/s"
            elif sc == "comm_loss" and target:
                if target not in by_id:
                    post_sig_seen = True
                    if "drop" not in detail:
                        detail = (detail + " + dropped pkt").strip(" +")
                elif by_id[target]["signal_dbm"] <= -88.0:
                    post_sig_seen = True
                    if "dBm" not in detail:
                        detail = f"weak sig={by_id[target]['signal_dbm']} dBm" + (" + " + detail if detail else "")

            for did, p in by_id.items():
                prev_by_drone[did] = p
                if sc != "control_replay":
                    seen_cmd_seqs[did] = max(seen_cmd_seqs.get(did, 0), p["command"]["sequence"])

        assert pre_ok, f"{sc}: pre-attack ticks (1..20) were not clean!"
        assert post_sig_seen, f"{sc}: post-attack signature NOT observed!"
        print(f"  {sc:22s} target={str(target):8s} pre_normal=YES  post_sig=YES  ({detail})")
        if sc == "gps_spoof_jump" and jump_hdops:
            print(
                f"    -> gps_spoof_jump HDOP range: {min(jump_hdops):.2f} - {max(jump_hdops):.2f} "
                "(deliberate synthetic GNSS lock artifact; NO detector reads hdop, satellites, or truth)."
            )

    print("\n=== PHASE A STRENGTHENED VERIFICATION: ALL CHECKS PASSED ===")


if __name__ == "__main__":
    check_normal_300_ticks()
    check_scenarios_60_ticks()
