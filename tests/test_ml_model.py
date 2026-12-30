"""Pytest suite for the Isolation Forest model (Prompt 1 requirements)."""

from __future__ import annotations

import copy
import sys
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ai_engine.predict import AnomalyDetector
from ai_engine.train_model import (
    DEFAULT_MODEL_PATH,
    TEST_SEEDS,
    TRAIN_SEEDS,
    VAL_SEEDS,
    WARMUP_PACKETS,
)
from drone_simulator.config import DEFAULT_REGISTRY_PATH
from drone_simulator.fleet import DroneFleet, strip_truth


def test_model_loads_and_metadata_present() -> None:
    det = AnomalyDetector(model_path=DEFAULT_MODEL_PATH, auto_train=False)
    assert det.loaded is True
    assert det.model is not None
    assert det.scaler is not None
    assert det.warmup_packets == WARMUP_PACKETS
    assert det.low_threshold < 0.0
    assert det.medium_threshold < det.low_threshold
    assert det.metadata["score_convention"].startswith("sklearn_decision_function")


def test_train_val_test_seeds_do_not_overlap() -> None:
    det = AnomalyDetector(model_path=DEFAULT_MODEL_PATH, auto_train=False)
    tr = set(det.metadata["train_seeds"])
    va = set(det.metadata["val_seeds"])
    te = set(det.metadata["test_seeds"])
    assert tr == set(TRAIN_SEEDS)
    assert va == set(VAL_SEEDS)
    assert te == set(TEST_SEEDS)
    assert tr.isdisjoint(va)
    assert tr.isdisjoint(te)
    assert va.isdisjoint(te)


def test_warmup_skips_first_three_packets() -> None:
    det = AnomalyDetector(model_path=DEFAULT_MODEL_PATH, auto_train=False)
    fleet = DroneFleet(DEFAULT_REGISTRY_PATH, seed=31)
    for tick in range(1, 5):
        pkts = fleet.step(advance_real_clock=False)
        for p in pkts:
            score, finding = det.score(p)
            if tick <= WARMUP_PACKETS:
                assert score == 0.0
                assert finding is None
            else:
                assert isinstance(score, float)
                assert score != 0.0


def test_deterministic_scores_with_fixed_seed() -> None:
    d1 = AnomalyDetector(model_path=DEFAULT_MODEL_PATH, auto_train=False)
    d2 = AnomalyDetector(model_path=DEFAULT_MODEL_PATH, auto_train=False)
    f1 = DroneFleet(DEFAULT_REGISTRY_PATH, seed=35)
    f2 = DroneFleet(DEFAULT_REGISTRY_PATH, seed=35)
    s1, s2 = [], []
    for _ in range(15):
        for p in f1.step(advance_real_clock=False):
            s1.append(d1.score(p)[0])
        for p in f2.step(advance_real_clock=False):
            s2.append(d2.score(p)[0])
    assert np.allclose(s1, s2)


def test_normal_test_seeds_stay_above_threshold() -> None:
    det = AnomalyDetector(model_path=DEFAULT_MODEL_PATH, auto_train=False)
    false_alerts = 0
    total_scored = 0
    for seed in TEST_SEEDS[:5]:
        fleet = DroneFleet(DEFAULT_REGISTRY_PATH, seed=seed)
        det.reset()
        for tick in range(1, 61):
            for pkt in fleet.step(advance_real_clock=False):
                score, finding = det.score(pkt)
                if tick > WARMUP_PACKETS:
                    total_scored += 1
                    if finding is not None:
                        false_alerts += 1
    assert total_scored > 0
    # Strict check: normal flights on unseen test seeds produce zero false behavioural alerts
    assert false_alerts == 0, f"Unexpected {false_alerts}/{total_scored} false behavioural alerts"


def test_model_ignores_truth_hdop_and_satellites() -> None:
    d_with = AnomalyDetector(model_path=DEFAULT_MODEL_PATH, auto_train=False)
    d_without = AnomalyDetector(model_path=DEFAULT_MODEL_PATH, auto_train=False)
    fleet = DroneFleet(DEFAULT_REGISTRY_PATH, seed=40)
    for _ in range(6):
        for pkt in fleet.step(advance_real_clock=False):
            alt = copy.deepcopy(pkt)
            alt["truth"] = {"scenario": "gps_spoof_jump", "is_attack": True}
            alt["gps"]["hdop"] = 0.05
            alt["gps"]["satellites"] = 30
            clean = strip_truth(pkt)
            clean["gps"].pop("hdop", None)
            clean["gps"].pop("satellites", None)
            assert d_with.score(alt) == d_without.score(clean)
