"""Train and calibrate on independent deterministic flight seeds."""

import csv
from datetime import datetime, timedelta, timezone
from pathlib import Path
import joblib
import numpy as np
from sklearn.ensemble import GradientBoostingClassifier
from drone_simulator.fleet import DroneFleet
from .gps_classifier import PATH, vector, PersistentScore
from .gps_features import Features, NAMES
from .kalman_gps import chi2_limit
from .cusum import Cusum
from .gps_baseline import RuleChecker

TRAIN = range(1, 21)
VAL = range(21, 31)
TEST = range(31, 51)
TYPES = ["jump", "drift", "stealth", "freeze", "altitude"]
ONSET = 30
DURATION = 60
DT = 2


def flight(seed, kind, k, rate=None, length=None):
    fleet = DroneFleet(seed=seed)
    drone = fleet.drones[f"DRN-{(seed - 1) % 6 + 1:03}"]
    f = Features(k)
    base = RuleChecker()
    for i in range(length or ONSET + DURATION):
        if i == ONSET and kind != "normal":
            drone.set_scenario(
                "gps_spoof_" + kind, 0, **({} if rate is None else {"rate_mps": rate})
            )
        timestamp = datetime(2025, 1, 1, tzinfo=timezone.utc) + timedelta(
            seconds=i * DT
        )
        p = drone.step(DT, timestamp.isoformat())
        clean = {
            "drone_id": drone.drone_id,
            "timestamp": p["timestamp"],
            "imu": p["imu"],
            "gps": {n: p["gps"][n] for n in ("lat", "lon", "alt_m")},
            "baro_alt_m": p["baro_alt_m"],
            "compass_deg": p["compass_deg"],
        }
        rule = base.check(clean, {"max_speed_mps": drone.max_speed_mps})
        row = f.step(clean)
        if row is not None:
            yield dict(
                row,
                seed=seed,
                kind=kind,
                tick=i,
                label=int(i >= ONSET and kind != "normal"),
                baseline=bool(rule),
            )


def records(seeds, k):
    return [
        r
        for seed in seeds
        for kind in ["normal"] + TYPES
        for r in flight(seed, kind, k)
    ]


def clean_fleet(k, seeds):
    for seed in seeds:
        fleet = DroneFleet(seed=seed)
        runs = [[] for _ in range(6)]
        extractors = [Features(k) for _ in runs]
        for _ in range(300):
            for run, ext, p in zip(runs, extractors, fleet.step(False)):
                row = ext.step(p)
                if row:
                    run.append(row)
        yield from runs


def calibrate():
    normals = list(clean_fleet(0, VAL))
    slow = [list(flight(s, "stealth", 0)) for s in VAL]
    # Target zero empirical false alarms on validation, with a safety margin.
    alpha = next(
        a
        for a in [1e-6, 1e-7, 1e-8, 1e-10, 1e-12]
        if chi2_limit(a) > max(r["nis"] for run in normals for r in run) * 1.15
    )
    options = []
    for k in [0.15, 0.25, 0.4, 0.6]:

        def trace(run):
            c = Cusum(k)
            return [c.step(r["z"]) for r in run]

        h = max(max(trace(run)) for run in normals) * 1.6
        delay = np.mean(
            [
                next(
                    (i for i, x in enumerate(trace(run)[ONSET - 1 :]) if x > h),
                    DURATION,
                )
                for run in slow
            ]
        )
        options.append((delay, k, h))
    _, k, h = min(options)
    return k, h, alpha


def train():
    k, h, alpha = calibrate()
    rows = records(TRAIN, k)
    val = list(clean_fleet(k, VAL))
    model = GradientBoostingClassifier(n_estimators=45, max_depth=3, random_state=17)
    clean = [r for run in clean_fleet(k, TRAIN) for r in run]
    model.fit(
        [vector(r) for r in rows + clean], [r["label"] for r in rows] + [0] * len(clean)
    )
    peak = 0.0
    for run in val:
        smooth = PersistentScore()
        probs = model.predict_proba([vector(r) for r in run])[:, 1]
        peak = max(peak, max(smooth.step(p) for p in probs))
    print("Validation peak median score", peak)
    cutoff = max(0.90, peak + 0.01)
    if cutoff >= 1:
        raise ValueError("Validation calibration failed")
    bundle = dict(
        features=NAMES,
        model=model,
        threshold=cutoff,
        k=k,
        h=h,
        alpha=alpha,
        limit=chi2_limit(alpha),
    )
    PATH.parent.mkdir(exist_ok=True)
    joblib.dump(bundle, PATH, compress=3)
    with (Path(__file__).resolve().parents[1] / "dataset" / "gps_training.csv").open(
        "w", newline=""
    ) as out:
        w = csv.writer(out)
        w.writerow(["seed", "scenario", "tick", "label", *NAMES])
        for r in rows:
            w.writerow(
                [
                    r["seed"],
                    r["kind"],
                    r["tick"],
                    r["label"],
                    *[round(x, 5) for x in vector(r)],
                ]
            )
    print(len(rows) + len(clean), "training rows", bundle)


if __name__ == "__main__":
    train()
