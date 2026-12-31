"""Wire fixtures only, never claimed as flight measurements."""

import csv
import io
import socket
import time

from fastapi.testclient import TestClient

from backend.app.main import create_app
from px4_lab.reader import Stream, mav


def frame(t, system=1, fix=3):
    sender = mav.MAVLink(None, srcSystem=system, srcComponent=1)
    msgs = [
        sender.sys_status_encode(0, 0, 0, 0, 12000, 0, 85, 0, 0, 0, 0, 0, 0),
        sender.gps_raw_int_encode(
            t * 1000, fix, 473000000, 85400000, 480000, 1, 1, 0, 0, 9
        ),
        sender.local_position_ned_encode(t, 0, 0, -3, 0, 0, 0),
        sender.extended_sys_state_encode(0, 2),
        sender.global_position_int_encode(
            t, 473000000, 85400000, 480000, 3000, 0, 0, 0, 12000
        ),
    ]
    return b"".join(m.pack(sender) for m in msgs)


def test_filter():
    s = Stream(0)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        for payload in [b"bad packet", frame(100, system=2), frame(100, fix=1)]:
            sock.sendto(payload, s.sock.getsockname())
            assert s.read() is None
        sock.sendto(frame(100), s.sock.getsockname())
        obs = s.read()
        assert (
            obs.lat,
            obs.lon,
            obs.heading_deg,
            obs.relative_m,
            obs.battery_pct,
            obs.landed,
        ) == (47.3, 8.54, 120, 3, 85, 2)
        sock.sendto(frame(100), s.sock.getsockname())
        assert s.read() is None
    s.close()


def test_mavlink_ws(tmp_path):
    app = create_app(px4_dir=tmp_path, port=0)
    with (
        TestClient(app) as client,
        socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock,
    ):
        controller = app.state.sim_controller
        assert client.post("/api/telemetry", json={}).status_code == 404
        assert client.get("/api/drones").json() == []
        cases = [
            ("normal", None),
            ("normal", None),
            ("unknown_drone", "Rogue/Unknown Drone"),
            ("unauthorized_control", "Unauthorized Controller"),
            ("gps_spoof_jump", "GPS Spoofing"),
        ]
        with client.websocket_connect("/ws") as ws:
            for _ in range(5):
                ws.receive_json()
            for n, (case, expected) in enumerate(cases, 1):
                if expected:
                    assert client.post("/api/simulator/scenario/" + case).json()[
                        "queued"
                    ]
                sock.sendto(frame(n * 2000), controller.stream.sock.getsockname())
                for _ in range(150):
                    if controller.count == n:
                        break
                    time.sleep(0.02)
                assert controller.count == n, controller.error
                if expected:
                    event = ws.receive_json()
                    assert (
                        event["type"] == "alert" and event["data"]["type"] == expected
                    )
                assert ws.receive_json()["type"] == "drones"
                assert ws.receive_json()["type"] == "stats"
        assert len(client.get("/api/alerts").json()) == 3
        d = client.get("/api/drones/DRN-001").json()
        assert d["signal_dbm"] is None and d["anomaly_score"] is None
        assert d["lat"] == 47.3 and d["security"] == "suspicious"
        assert client.get("/api/gps/DRN-001/residuals").json()[-1]["residual"] > 90
        rows = list(csv.DictReader(io.StringIO(client.get("/api/px4/export.csv").text)))
        assert (
            len(rows) == 5
            and rows[-1]["findings"] == "GPS Spoofing"
            and float(rows[-1]["lat"]) == 47.3
        )
        assert client.post("/api/simulator/scenario/comm_loss").status_code == 400
        assert client.post("/api/simulator/stop").json()["is_running"] is False
        assert client.post("/api/simulator/start").json()["is_running"]
    assert not controller.thread.is_alive()


def test_station_connection():
    """Only the isolated simulator port receives a ground station heartbeat."""
    from px4_lab.ground_station import GroundStation

    station = GroundStation()
    link = mav.MAVLink(None, srcSystem=1, srcComponent=1)
    message = link.heartbeat_encode(
        mav.MAV_TYPE_QUADROTOR, mav.MAV_AUTOPILOT_PX4, 0, 0, mav.MAV_STATE_STANDBY
    )
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sitl:
        sitl.bind(("127.0.0.1", 14580))
        sitl.settimeout(0.25)
        station.start()
        try:
            for _ in range(10):
                sitl.sendto(message.pack(link), ("127.0.0.1", 14540))
                try:
                    frame, addr = sitl.recvfrom(512)
                except TimeoutError:
                    continue
                assert addr == ("127.0.0.1", 14540)
                heartbeat = link.parse_char(frame)
                assert heartbeat.get_type() == "HEARTBEAT"
                assert heartbeat.type == mav.MAV_TYPE_GCS
                assert station.connected()
                break
            else:
                raise AssertionError("station did not respond")
        finally:
            station.close()
    assert not station.thread.is_alive()


def test_saved_x500_flight():
    from px4_lab.compare import benchmark

    summary = benchmark("x500")
    assert summary["landed_states"] == [1, 3, 2, 4, 1]
    assert summary["scored"] == 21
    assert summary["original_findings"] == 0
    assert summary["single_test_on_copy"] == {
        "unknown_drone": ["Rogue/Unknown Drone"],
        "unauthorized_control": ["Unauthorized Controller"],
        "gps_spoof_jump": ["GPS Spoofing"],
    }


def test_isolated_jump_recovers_without_hiding_the_finding():
    from pathlib import Path
    from ai_engine.pipeline import DetectionPipeline
    from backend.app.config import REGISTRY_PATH
    from px4_lab.reader import Observation
    from px4_lab.controller import inspect, packet

    pipeline = DetectionPipeline(REGISTRY_PATH)
    samples = Path(__file__).resolve().parents[1] / "docs/px4/observations.csv"
    with samples.open() as f:
        rows = list(csv.DictReader(f))

    def process(n, case):
        row = rows[n]
        obs = Observation(**{k: float(row[k]) for k in Observation.__annotations__})
        return inspect(pipeline, packet(obs, n, case, row["received_utc"]))

    findings = [
        (n, a["type"]) for n, r in enumerate(rows) for a in process(n, r["scenario"])
    ]
    assert findings == [
        (15, "Rogue/Unknown Drone"),
        (16, "Unauthorized Controller"),
        (17, "GPS Spoofing"),
    ]
    points = pipeline.gps_checker.history["DRN-001"]
    assert (
        len(points) == 20 and points[-5]["residual"] > 90 and points[-4]["residual"] < 1
    )
    pipeline.reset()
    for n in range(6):
        process(n, "normal")
    assert process(6, "gps_spoof_jump")
    assert process(7, "gps_spoof_jump")
    pipeline.reset()
    assert not pipeline.gps_checker.pending_jumps
