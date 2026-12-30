"""Evaluate the retrained Isolation Forest (alone) and rule detectors on TEST_SEEDS (31..50)."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ai_engine.pipeline import DetectionPipeline
from ai_engine.predict import AnomalyDetector
from ai_engine.train_model import DEFAULT_MODEL_PATH, TEST_SEEDS, TRAIN_SEEDS, VAL_SEEDS
from drone_simulator.config import DEFAULT_REGISTRY_PATH, VALID_SCENARIOS
from drone_simulator.fleet import DroneFleet


def evaluate_if_normal() -> None:
    det = AnomalyDetector(model_path=DEFAULT_MODEL_PATH, auto_train=False)
    assert det.loaded, "Trained model file missing!"
    total_scored = 0
    false_alerts = 0
    min_score = 999.0
    scores_sum = 0.0

    for seed in TEST_SEEDS:
        fleet = DroneFleet(DEFAULT_REGISTRY_PATH, seed=seed)
        det.reset()
        for _tick in range(120):
            for pkt in fleet.step(advance_real_clock=False):
                did = pkt["drone_id"]
                score, finding = det.score(pkt)
                if det._packet_counts[did] > det.warmup_packets:
                    total_scored += 1
                    min_score = min(min_score, score)
                    scores_sum += score
                    if finding is not None:
                        false_alerts += 1

    rate_per_1k = (false_alerts / max(1, total_scored)) * 1000.0
    print("=== 1) Isolation Forest on NORMAL Test Seeds (31..50, 120 ticks each) ===")
    print(f"  Train seeds: {TRAIN_SEEDS[0]}..{TRAIN_SEEDS[-1]} | Val seeds: {VAL_SEEDS[0]}..{VAL_SEEDS[-1]} | Test seeds: {TEST_SEEDS[0]}..{TEST_SEEDS[-1]}")
    print(f"  Thresholds (from val percentiles): low={det.low_threshold:.5f}  medium={det.medium_threshold:.5f}")
    print(f"  Scored packets (post-warmup): {total_scored}")
    print(f"  Score mean: {scores_sum / max(1, total_scored):.5f} | min: {min_score:.5f}")
    print(f"  False behavioural alerts: {false_alerts} ({rate_per_1k:.2f} per 1000 packets)\n")


def evaluate_if_scenarios() -> None:
    det = AnomalyDetector(model_path=DEFAULT_MODEL_PATH, auto_train=False)
    total_ticks = 60
    attack_after = 20

    print("=== 2) Isolation Forest ALONE per Scenario (Test Seeds 31..50, 60 ticks, attack after tick 20, dt=2s) ===")
    print(f"{'Scenario':22s} {'Flagged':>10s} {'AvgLat(t)':>10s} {'AvgLat(s)':>10s} {'MinScore':>10s} {'PreFalse':>10s}")
    print("-" * 78)

    for sc in VALID_SCENARIOS:
        if sc == "normal":
            continue
        flagged_runs = 0
        latencies: list[int] = []
        pre_false = 0
        overall_min = 999.0

        for seed in TEST_SEEDS:
            fleet = DroneFleet(DEFAULT_REGISTRY_PATH, seed=seed)
            det.reset()
            target: str | None = None
            first_tick: int | None = None

            for tick in range(1, total_ticks + 1):
                if tick == attack_after + 1:
                    target = fleet.inject_scenario(sc)
                for pkt in fleet.step(advance_real_clock=False):
                    score, finding = det.score(pkt)
                    if tick <= attack_after:
                        if finding is not None:
                            pre_false += 1
                    elif target and pkt["drone_id"] == target:
                        if det._packet_counts[target] > det.warmup_packets:
                            overall_min = min(overall_min, score)
                        if finding is not None and first_tick is None:
                            first_tick = tick - attack_after

            if first_tick is not None:
                flagged_runs += 1
                latencies.append(first_tick)

        avg_t = f"{sum(latencies)/len(latencies):.2f}" if latencies else "—"
        avg_s = f"{(sum(latencies)/len(latencies))*2.0:.2f}" if latencies else "—"
        flag_str = f"{flagged_runs}/{len(TEST_SEEDS)}"
        print(f"{sc:22s} {flag_str:>10s} {avg_t:>10s} {avg_s:>10s} {overall_min:>10.4f} {pre_false:>10d}")
    print()


def evaluate_rules_normal_300() -> None:
    total_packets = 0
    total_false = 0
    for seed in TEST_SEEDS:
        fleet = DroneFleet(DEFAULT_REGISTRY_PATH, seed=seed)
        pipe = DetectionPipeline(DEFAULT_REGISTRY_PATH)
        for _tick in range(300):
            for pkt in fleet.step(advance_real_clock=False):
                total_packets += 1
                findings = pipe.process(pkt)
                total_false += len(findings)

    print("=== 3) Rule Detectors on NORMAL Test Seeds (31..50, 300 ticks each) ===")
    print(f"  Seeds: {len(TEST_SEEDS)} | Packets checked: {total_packets} | Total false alerts: {total_false}")


if __name__ == "__main__":
    evaluate_if_normal()
    evaluate_if_scenarios()
    evaluate_rules_normal_300()
