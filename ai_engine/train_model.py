"""Train an Isolation Forest anomaly detector on NORMAL simulated telemetry only.

Strict seed discipline:
- Train seeds:      1..20  (20 seeds, normal flight only)
- Validation seeds: 21..30 (10 seeds, threshold calibration only)
- Test seeds:       31..50 (20 seeds, untouched during training/tuning)

Uses the exact same FeatureExtractor code path as live prediction, skips each
drone's first 3 packets (warm-up), and never reads hdop, satellites, or truth.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Iterable

import joblib
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ai_engine.features import FEATURE_NAMES, FeatureExtractor
from drone_simulator.config import DEFAULT_REGISTRY_PATH
from drone_simulator.fleet import DroneFleet

DEFAULT_MODEL_PATH = PROJECT_ROOT / "ai_engine" / "models" / "isolation_forest.joblib"

TRAIN_SEEDS: tuple[int, ...] = tuple(range(1, 21))
VAL_SEEDS: tuple[int, ...] = tuple(range(21, 31))
TEST_SEEDS: tuple[int, ...] = tuple(range(31, 51))
WARMUP_PACKETS: int = 3
TICKS_PER_SEED: int = 120


def sanitize_packet(packet: dict) -> dict:
    """Strip forbidden fields (truth, gps.hdop, gps.satellites) before feature extraction."""
    gps_raw = packet.get("gps")
    clean = {k: v for k, v in packet.items() if k != "truth"}
    if isinstance(gps_raw, dict):
        clean["gps"] = {k: v for k, v in gps_raw.items() if k not in ("hdop", "satellites")}
    return clean


def collect_normal_features(
    seeds: Iterable[int],
    registry_path: Path = DEFAULT_REGISTRY_PATH,
    ticks_per_seed: int = TICKS_PER_SEED,
    warmup_packets: int = WARMUP_PACKETS,
) -> np.ndarray:
    """Collect feature matrix from normal-only simulated flights using FeatureExtractor."""
    rows: list[list[float]] = []
    for seed in seeds:
        fleet = DroneFleet(registry_path=registry_path, seed=seed)
        extractor = FeatureExtractor()
        seen_counts: dict[str, int] = {}
        for _tick in range(ticks_per_seed):
            for pkt in fleet.step(advance_real_clock=False):
                clean = sanitize_packet(pkt)
                did = str(clean["drone_id"])
                seen_counts[did] = seen_counts.get(did, 0) + 1
                vec = extractor.extract_vector(clean)
                # Always update FeatureExtractor history, but skip warm-up packets from matrix
                if seen_counts[did] > warmup_packets:
                    rows.append(vec)
    return np.asarray(rows, dtype=np.float64)


def train_and_save(
    model_path: Path = DEFAULT_MODEL_PATH,
    registry_path: Path = DEFAULT_REGISTRY_PATH,
    contamination: float = 0.005,
    random_state: int = 42,
) -> dict:
    """Train Isolation Forest on TRAIN_SEEDS, calibrate thresholds on VAL_SEEDS, save joblib."""
    # Safety check: strict non-overlap across train / val / test seeds
    assert set(TRAIN_SEEDS).isdisjoint(VAL_SEEDS), "Train and val seeds must not overlap"
    assert set(TRAIN_SEEDS).isdisjoint(TEST_SEEDS), "Train and test seeds must not overlap"
    assert set(VAL_SEEDS).isdisjoint(TEST_SEEDS), "Val and test seeds must not overlap"

    X_train = collect_normal_features(TRAIN_SEEDS, registry_path=registry_path)
    X_val = collect_normal_features(VAL_SEEDS, registry_path=registry_path)

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_val_scaled = scaler.transform(X_val)

    model = IsolationForest(
        n_estimators=200,
        contamination=contamination,
        random_state=random_state,
    )
    model.fit(X_train_scaled)

    # Raw decision_function scores: positive = normal, negative = anomalous
    val_scores = model.decision_function(X_val_scaled)
    val_min = float(np.min(val_scores))
    val_p005 = float(np.percentile(val_scores, 0.05))
    val_p01 = float(np.percentile(val_scores, 0.1))
    val_p05 = float(np.percentile(val_scores, 0.5))
    val_p1 = float(np.percentile(val_scores, 1.0))
    val_p5 = float(np.percentile(val_scores, 5.0))
    val_mean = float(np.mean(val_scores))
    val_std = float(np.std(val_scores))

    # Derive thresholds directly from validation percentiles (zero round-number guesses):
    # - Low threshold:    validation 0.1th percentile minus 0.5 * validation std
    # - Medium threshold: validation 0.1th percentile minus 1.5 * validation std
    low_threshold = float(val_p01 - 0.5 * val_std)
    medium_threshold = float(val_p01 - 1.5 * val_std)

    model_path.parent.mkdir(parents=True, exist_ok=True)
    bundle = {
        "model": model,
        "scaler": scaler,
        "feature_names": list(FEATURE_NAMES),
        "warmup_packets": WARMUP_PACKETS,
        "score_convention": "sklearn_decision_function (positive=normal, negative=anomalous)",
        "low_threshold": round(low_threshold, 5),
        "medium_threshold": round(medium_threshold, 5),
        "low_threshold_formula": "val_p0.1 - 0.5 * val_std",
        "medium_threshold_formula": "val_p0.1 - 1.5 * val_std",
        "train_seeds": list(TRAIN_SEEDS),
        "val_seeds": list(VAL_SEEDS),
        "test_seeds": list(TEST_SEEDS),
        "ticks_per_seed": TICKS_PER_SEED,
        "train_samples": int(X_train.shape[0]),
        "val_samples": int(X_val.shape[0]),
        "val_score_min": round(val_min, 5),
        "val_score_p005": round(val_p005, 5),
        "val_score_p01": round(val_p01, 5),
        "val_score_p05": round(val_p05, 5),
        "val_score_p1": round(val_p1, 5),
        "val_score_p5": round(val_p5, 5),
        "val_score_mean": round(val_mean, 5),
        "val_score_std": round(val_std, 5),
        "random_state": random_state,
        "contamination": contamination,
    }
    joblib.dump(bundle, model_path)

    summary = {k: v for k, v in bundle.items() if k not in ("model", "scaler")}
    summary["model_path"] = str(model_path)
    return summary


if __name__ == "__main__":
    print(json.dumps(train_and_save(), indent=2))
