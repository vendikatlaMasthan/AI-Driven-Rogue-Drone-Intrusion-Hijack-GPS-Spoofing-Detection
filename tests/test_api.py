"""API and WebSocket integration tests for the Phase D FastAPI backend."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.main import create_app
from drone_simulator.config import DEFAULT_REGISTRY_PATH, ROGUE_DRONE_ID
from drone_simulator.fleet import DroneFleet


def _assert_no_secrets_or_truth(obj, label: str = "") -> None:
    text = json.dumps(obj).lower()
    assert '"truth"' not in text, f"Leaked 'truth' key in {label}: {text[:300]}"
    assert "secret" not in text, f"Leaked 'secret' in {label}: {text[:300]}"
    assert "demo-only-key" not in text, f"Leaked HMAC key in {label}: {text[:300]}"


@pytest.fixture()
def client(tmp_path: Path):
    db_file = tmp_path / "test_dronesoc.db"
    model_file = tmp_path / "isolation_forest.joblib"
    app = create_app(
        db_path=db_file,
        registry_path=DEFAULT_REGISTRY_PATH,
        model_path=model_file,
        sim_dt_seconds=1.0,
    )
    with TestClient(app) as tc:
        yield tc


def test_health(client: TestClient) -> None:
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["model_loaded"] is True
    assert body["simulator_running"] is False
    _assert_no_secrets_or_truth(body, "health")


def test_telemetry_valid_and_malformed(client: TestClient) -> None:
    fleet = DroneFleet(DEFAULT_REGISTRY_PATH, seed=10)
    pkt = fleet.step(advance_real_clock=False)[0]
    r = client.post("/api/telemetry", json=pkt)
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert body["drone_id"] == pkt["drone_id"]
    assert body["alerts_created"] == []
    _assert_no_secrets_or_truth(body, "telemetry_valid")

    # Malformed packets -> HTTP 422, no crash
    bad_cases = [
        {},
        {"drone_id": "DRN-001"},
        {**pkt, "gps": {"lat": 999.0, "lon": 77.5, "alt_m": 100.0}},
        {**pkt, "battery_pct": -15.0},
    ]
    for bad in bad_cases:
        rb = client.post("/api/telemetry", json=bad)
        assert rb.status_code == 422


def test_rogue_and_gps_jump_and_dedup(client: TestClient) -> None:
    fleet = DroneFleet(DEFAULT_REGISTRY_PATH, seed=20)
    # Baseline normal ticks for DRN-002
    for _ in range(3):
        for p in fleet.step(advance_real_clock=False):
            assert client.post("/api/telemetry", json=p).status_code == 200

    # Rogue drone packet -> Critical alert (also send DRN-002 ticks so no artificial seq gaps)
    fleet.inject_scenario("unknown_drone")
    tick4 = fleet.step(advance_real_clock=False)
    for p in tick4:
        r = client.post("/api/telemetry", json=p)
        assert r.status_code == 200
        if p["drone_id"] == ROGUE_DRONE_ID:
            alerts_rogue = r.json()["alerts_created"]
            assert len(alerts_rogue) == 1
            assert alerts_rogue[0]["type"] == "Rogue/Unknown Drone"
            assert alerts_rogue[0]["severity"] == "Critical"
            assert isinstance(alerts_rogue[0]["evidence"], dict)
            _assert_no_secrets_or_truth(r.json(), "rogue_telemetry")

    # Same rogue drone again 2 seconds later (< 30 s) -> deduplicated (0 new alerts)
    tick5 = fleet.step(advance_real_clock=False)
    for p in tick5:
        r = client.post("/api/telemetry", json=p)
        assert r.status_code == 200
        if p["drone_id"] == ROGUE_DRONE_ID:
            assert r.json()["alerts_created"] == []

    # GPS jump packet -> High alert with structured evidence dict
    fleet.inject_scenario("gps_spoof_jump", drone_id="DRN-002")
    jump_pkt = next(p for p in fleet.step(advance_real_clock=False) if p["drone_id"] == "DRN-002")
    r_jump = client.post("/api/telemetry", json=jump_pkt)
    assert r_jump.status_code == 200
    alerts_jump = r_jump.json()["alerts_created"]
    assert len(alerts_jump) == 1
    assert alerts_jump[0]["type"] == "GPS Spoofing"
    assert alerts_jump[0]["severity"] == "High"
    ev = alerts_jump[0]["evidence"]
    assert isinstance(ev, dict)
    assert "distance_error_m" in ev and ev["distance_error_m"] > 100.0
    assert "implied_speed_mps" in ev

    # Drone security state becomes suspicious while High/Critical alert is open
    d2 = client.get("/api/drones/DRN-002")
    assert d2.status_code == 200
    assert d2.json()["security"] == "suspicious"
    assert client.get("/api/drones/NOPE-999").status_code == 404


def test_alert_patch_filters_and_persistence(tmp_path: Path) -> None:
    db_file = tmp_path / "persist.db"
    model_file = tmp_path / "persist_if.joblib"

    app1 = create_app(db_path=db_file, registry_path=DEFAULT_REGISTRY_PATH, model_path=model_file)
    with TestClient(app1) as tc1:
        r1 = tc1.post("/api/simulator/scenario/rogue")
        assert r1.status_code == 200
        assert r1.json()["scenario"] == "unknown_drone"

        r2 = tc1.post("/api/simulator/scenario/spoofing")
        assert r2.status_code == 200
        assert r2.json()["scenario"] == "gps_spoof_jump"

        all_alerts = tc1.get("/api/alerts").json()
        assert len(all_alerts) >= 2
        _assert_no_secrets_or_truth(all_alerts, "alerts_list")

        # Filters return correct subsets
        crit = tc1.get("/api/alerts?severity=Critical").json()
        assert all(a["severity"] == "Critical" for a in crit) and len(crit) >= 1

        gps_only = tc1.get("/api/alerts?type=GPS%20Spoofing").json()
        assert all(a["type"] == "GPS Spoofing" for a in gps_only)

        # Invalid status -> 422, unknown id -> 404
        aid = all_alerts[0]["id"]
        assert tc1.patch(f"/api/alerts/{aid}", json={"status": "Bogus"}).status_code == 422
        assert tc1.patch("/api/alerts/ALT-99999", json={"status": "Resolved"}).status_code == 404

        # Acknowledge then Resolve
        ra = tc1.patch(f"/api/alerts/{aid}", json={"status": "Acknowledged"})
        assert ra.status_code == 200
        assert ra.json()["status"] == "Acknowledged"

        ack_list = tc1.get("/api/alerts?status=Acknowledged").json()
        assert any(a["id"] == aid for a in ack_list)

        rr = tc1.patch(f"/api/alerts/{aid}", json={"status": "Resolved"})
        assert rr.status_code == 200
        assert rr.json()["status"] == "Resolved"

    # Restart app on the SAME SQLite file and confirm status persisted
    app2 = create_app(db_path=db_file, registry_path=DEFAULT_REGISTRY_PATH, model_path=model_file)
    with TestClient(app2) as tc2:
        persisted = tc2.get("/api/alerts").json()
        match = next(a for a in persisted if a["id"] == aid)
        assert match["status"] == "Resolved"


def test_scenario_aliases_unknown_reset_and_no_leaks(client: TestClient) -> None:
    for alias, canonical in (
        ("rogue", "unknown_drone"),
        ("spoofing", "gps_spoof_jump"),
        ("unauthorized", "unauthorized_control"),
        ("comm_failure", "comm_loss"),
    ):
        r = client.post(f"/api/simulator/scenario/{alias}")
        assert r.status_code == 200
        assert r.json()["scenario"] == canonical

    assert client.post("/api/simulator/scenario/does_not_exist").status_code == 400

    # Verify stats & reports contain no secrets/truth
    st = client.get("/api/stats").json()
    rp = client.get("/api/reports/summary").json()
    dr = client.get("/api/drones").json()
    _assert_no_secrets_or_truth(st, "stats")
    _assert_no_secrets_or_truth(rp, "reports")
    _assert_no_secrets_or_truth(dr, "drones")
    assert st["totals"]["alerts"] >= 1
    assert len(st["trend_per_minute"]) == 30
    assert len(rp["per_drone"]) == 7

    # Reset clears alerts and restores baseline
    r_reset = client.post("/api/simulator/reset")
    assert r_reset.status_code == 200
    assert client.get("/api/alerts").json() == []
    drones_after = client.get("/api/drones").json()
    assert all(d["security"] == "normal" for d in drones_after)


def test_websocket_snapshot_and_live_alert(client: TestClient) -> None:
    with client.websocket_connect("/ws") as ws:
        # Receive initial snapshot frames
        types_seen = set()
        for _ in range(5):
            msg = ws.receive_json()
            _assert_no_secrets_or_truth(msg, "ws_snapshot")
            types_seen.add(msg["type"])
        assert {"drones", "alerts_snapshot", "flight_paths", "stats", "status"}.issubset(types_seen)

        # Inject a rogue drone scenario and expect an 'alert' message on WS
        r = client.post("/api/simulator/scenario/rogue")
        assert r.status_code == 200

        received_alert = None
        # 6 normal drones each emit drones+stats before DRN-666 emits its alert
        for _ in range(30):
            msg = ws.receive_json()
            _assert_no_secrets_or_truth(msg, "ws_live")
            if msg["type"] == "alert":
                received_alert = msg["data"]
                break

        assert received_alert is not None
        assert received_alert["type"] == "Rogue/Unknown Drone"
        assert received_alert["severity"] == "Critical"
        assert received_alert["droneId"] == ROGUE_DRONE_ID
