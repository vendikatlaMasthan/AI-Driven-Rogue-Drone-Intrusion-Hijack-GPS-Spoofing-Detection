"""Pytest suite for Phase B detection engine (registry, auth, replay, GPS, link, speed, truth invariance)."""

from __future__ import annotations

import copy
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from ai_engine.pipeline import DetectionPipeline
from drone_simulator.config import DEFAULT_REGISTRY_PATH, ROGUE_DRONE_ID
from drone_simulator.fleet import DroneFleet, strip_truth
from drone_simulator.security import sign_command


def _make_pipeline() -> DetectionPipeline:
    return DetectionPipeline(DEFAULT_REGISTRY_PATH)


def test_registry_known_and_unknown() -> None:
    pipe = _make_pipeline()
    fleet = DroneFleet(DEFAULT_REGISTRY_PATH, seed=1)
    pkts = fleet.step(advance_real_clock=False)
    for pkt in pkts:
        assert pipe.process(pkt) == []

    # Now inject rogue drone DRN-666
    fleet.inject_scenario("unknown_drone")
    rogue_pkt = next(p for p in fleet.step(advance_real_clock=False) if p["drone_id"] == ROGUE_DRONE_ID)
    findings = pipe.process(rogue_pkt)
    assert len(findings) == 1
    assert findings[0]["type"] == "Rogue/Unknown Drone"
    assert findings[0]["severity"] == "Critical"
    assert findings[0]["droneId"] == ROGUE_DRONE_ID
    assert findings[0]["evidence"]["registered"] is False


def test_hmac_valid_and_tampered() -> None:
    pipe = _make_pipeline()
    fleet = DroneFleet(DEFAULT_REGISTRY_PATH, seed=2)
    pkt = fleet.step(advance_real_clock=False)[0]
    assert pipe.process(pkt) == []

    # Tamper HMAC signature on next packet
    pkt2 = fleet.step(advance_real_clock=False)[0]
    tampered = copy.deepcopy(pkt2)
    sig = tampered["command"]["signature"]
    tampered["command"]["signature"] = sig[:-2] + ("00" if sig[-2:] != "00" else "ff")
    findings = pipe.process(tampered)
    assert any(f["type"] == "Unauthorized Controller" and f["severity"] == "High" for f in findings)
    auth_f = next(f for f in findings if f["type"] == "Unauthorized Controller")
    assert auth_f["evidence"]["reason"] == "invalid_hmac_signature"


def test_unauthorized_source() -> None:
    pipe = _make_pipeline()
    fleet = DroneFleet(DEFAULT_REGISTRY_PATH, seed=3)
    pkt = fleet.step(advance_real_clock=False)[0]
    bad = copy.deepcopy(pkt)
    bad["command"]["controller_id"] = "CTRL-ROGUE-99"
    bad["command"]["signature"] = sign_command(
        "attacker-demo-secret",
        bad["drone_id"],
        "CTRL-ROGUE-99",
        bad["command"]["sequence"],
        bad["command"]["command_type"],
        bad["command"]["timestamp"],
    )
    findings = pipe.process(bad)
    assert any(f["type"] == "Unauthorized Controller" and f["severity"] == "High" for f in findings)
    auth_f = next(f for f in findings if f["type"] == "Unauthorized Controller")
    assert auth_f["evidence"]["reason"] == "unauthorized_controller"


def test_replay_attack_detected() -> None:
    pipe = _make_pipeline()
    fleet = DroneFleet(DEFAULT_REGISTRY_PATH, seed=4)
    # Warm up two ticks so valid command #101 is captured
    for _ in range(3):
        for p in fleet.step(advance_real_clock=False):
            assert pipe.process(p) == []

    target = fleet.inject_scenario("control_replay", drone_id="DRN-004")
    replay_pkt = next(p for p in fleet.step(advance_real_clock=False) if p["drone_id"] == target)
    findings = pipe.process(replay_pkt)
    assert any(f["type"] == "Replay Attack" and f["severity"] == "High" for f in findings)
    rep = next(f for f in findings if f["type"] == "Replay Attack")
    assert rep["evidence"]["reason"] == "replayed_sequence"
    assert rep["evidence"]["received_sequence"] <= rep["evidence"]["last_accepted_sequence"]


def test_gps_jump_detected() -> None:
    pipe = _make_pipeline()
    fleet = DroneFleet(DEFAULT_REGISTRY_PATH, seed=5)
    for _ in range(5):
        for p in fleet.step(advance_real_clock=False):
            assert pipe.process(p) == []

    target = fleet.inject_scenario("gps_spoof_jump", drone_id="DRN-002")
    jump_pkt = next(p for p in fleet.step(advance_real_clock=False) if p["drone_id"] == target)
    findings = pipe.process(jump_pkt)
    gps_f = [f for f in findings if f["type"] == "GPS Spoofing"]
    assert len(gps_f) == 1
    assert gps_f[0]["severity"] == "High"
    assert gps_f[0]["evidence"]["mode"] == "jump"
    assert gps_f[0]["evidence"]["distance_error_m"] > 100.0
    assert "implied_speed_mps" in gps_f[0]["evidence"]


def test_gps_drift_detected() -> None:
    pipe = _make_pipeline()
    fleet = DroneFleet(DEFAULT_REGISTRY_PATH, seed=6)
    for _ in range(6):
        for p in fleet.step(advance_real_clock=False):
            assert pipe.process(p) == []

    target = fleet.inject_scenario("gps_spoof_drift", drone_id="DRN-003")
    detected_modes: list[str] = []
    for _ in range(10):
        pkt = next(p for p in fleet.step(advance_real_clock=False) if p["drone_id"] == target)
        for f in pipe.process(pkt):
            if f["type"] == "GPS Spoofing":
                detected_modes.append(f["evidence"]["mode"])
    assert "drift" in detected_modes


def test_normal_300_ticks_zero_findings_all_6_drones() -> None:
    pipe = _make_pipeline()
    fleet = DroneFleet(DEFAULT_REGISTRY_PATH, seed=42)
    total_packets = 0
    for tick in range(1, 301):
        for pkt in fleet.step(advance_real_clock=False):
            total_packets += 1
            findings = pipe.process(pkt)
            assert findings == [], f"False alert at tick {tick} for {pkt['drone_id']}: {findings}"
    assert total_packets == 1800


def test_comm_loss_detected() -> None:
    pipe = _make_pipeline()
    fleet = DroneFleet(DEFAULT_REGISTRY_PATH, seed=7)
    for _ in range(4):
        for p in fleet.step(advance_real_clock=False):
            assert pipe.process(p) == []

    target = fleet.inject_scenario("comm_loss", drone_id="DRN-006")
    found_comm = False
    for _ in range(6):
        pkts = fleet.step(advance_real_clock=False)
        for p in pkts:
            if p["drone_id"] == target:
                for f in pipe.process(p):
                    if f["type"] == "Communication Loss" and f["severity"] == "Medium":
                        found_comm = True
    assert found_comm


def test_abnormal_speed_detected() -> None:
    pipe = _make_pipeline()
    fleet = DroneFleet(DEFAULT_REGISTRY_PATH, seed=8)
    for _ in range(3):
        for p in fleet.step(advance_real_clock=False):
            assert pipe.process(p) == []

    target = fleet.inject_scenario("abnormal_speed", drone_id="DRN-001")
    pkt = next(p for p in fleet.step(advance_real_clock=False) if p["drone_id"] == target)
    findings = pipe.process(pkt)
    spd_f = [f for f in findings if f["type"] == "Abnormal Speed"]
    assert len(spd_f) == 1
    assert spd_f[0]["severity"] == "Medium"
    assert spd_f[0]["evidence"]["speed_mps"] > spd_f[0]["evidence"]["max_speed_mps"]


def test_pipeline_ignores_truth_hdop_and_satellites() -> None:
    fleet = DroneFleet(DEFAULT_REGISTRY_PATH, seed=9)
    # Warm up two independent pipelines on identical telemetry
    p_with = _make_pipeline()
    p_without = _make_pipeline()

    for _ in range(5):
        for pkt in fleet.step(advance_real_clock=False):
            assert p_with.process(pkt) == p_without.process(strip_truth(pkt))

    target = fleet.inject_scenario("gps_spoof_jump", drone_id="DRN-002")
    raw_pkt = next(p for p in fleet.step(advance_real_clock=False) if p["drone_id"] == target)

    # Flip truth to look "normal" and alter hdop/satellites dramatically
    altered = copy.deepcopy(raw_pkt)
    altered["truth"] = {"scenario": "normal", "is_attack": False}
    altered["gps"]["hdop"] = 0.99
    altered["gps"]["satellites"] = 12

    stripped = strip_truth(raw_pkt)
    stripped["gps"].pop("hdop", None)
    stripped["gps"].pop("satellites", None)

    assert p_with.process(altered) == p_without.process(stripped)
