from copy import deepcopy
import pytest
import joblib
from ai_engine.gps_check import GPSSpoofChecker
from ai_engine.gps_classifier import load, PATH
from ai_engine.train_gps_model import TRAIN, VAL, TEST, flight
from ai_engine.kalman_gps import Kalman, chi2_limit
from ai_engine.cusum import Cusum
from drone_simulator.fleet import DroneFleet


def test_seeds_and_model():
    assert len(set(TRAIN) | set(VAL) | set(TEST)) == 50
    b = load()
    x = [[1] * len(b["features"])]
    assert (
        b["model"].predict_proba(x) == joblib.load(PATH)["model"].predict_proba(x)
    ).all()


def test_kalman_and_cusum():
    k = Kalman()
    limit = chi2_limit(load()["alpha"])
    d, nis, sigma, _ = k.step((0.1, 0.1), 2)
    assert d < 1 and nis < limit and nis == pytest.approx((d / sigma) ** 2)
    assert k.step((50, 0), 2)[1] > limit
    c = Cusum(load()["k"])
    assert max(c.step(((-1) ** i, 0)) for i in range(100)) < load()["h"]
    assert max(r["cusum"] for r in flight(20, "stealth", load()["k"])) > load()["h"]


@pytest.mark.parametrize("seed", TEST)
def test_clean_fleet(seed):
    f = DroneFleet(seed=seed)
    detector = GPSSpoofChecker()
    for _ in range(300):
        for p in f.step(False):
            assert detector.check(p, f.drones[p["drone_id"]].__dict__) is None
    assert len(detector.history["DRN-001"]) == 100
    detector.reset()
    assert not detector.history


@pytest.mark.parametrize("kind", ["freeze", "altitude", "stealth"])
def test_scenarios(kind):
    a, b = GPSSpoofChecker(), GPSSpoofChecker()
    f = DroneFleet(seed=25)
    alerts = []
    for i in range(80):
        if i == 20:
            f.inject_scenario("gps_spoof_" + kind, "DRN-001")
        p = f.step(False)[0]
        q = deepcopy(p)
        q["truth"] = None
        q["gps"].update(hdop=-10, satellites=0)
        result = a.check(p, {})
        assert result == b.check(q, {})
        if result:
            alerts.append(result)
    assert alerts and alerts[0]["evidence"]["layers"]


def test_live_residual_api(tmp_path):
    from fastapi.testclient import TestClient
    from backend.app.main import create_app

    with TestClient(create_app(db_path=tmp_path / "gps.db")) as client:
        endpoint = "/api/gps/DRN-005/residuals"
        assert client.get(endpoint).json() == []
        client.post("/api/simulator/scenario/normal").raise_for_status()
        url = "/api/simulator/scenario/gps_spoof_altitude"
        assert client.post(url, json={"size_m": -2}).status_code == 422
        client.post(url, json={"size_m": 35}).raise_for_status()
        point = client.get(endpoint).json()[-1]
        assert {"residual", "nis", "cusum", "threshold"} <= point.keys()
        evidence = next(
            a["evidence"]
            for a in client.get("/api/alerts").json()
            if a["type"] == "GPS Spoofing"
        )
        assert evidence["altitude_error"] > 30
        assert "consistency" in evidence["layers"]
        client.post("/api/simulator/reset").raise_for_status()
        assert client.get(endpoint).json() == []
