"""Phase F: Headless quantitative evaluation of DroneSOC detection engine.

Runs each scenario + normal-only baseline across fixed random seeds, compares
emitted alerts against hidden packet ground truth, and writes:
  - reports/evaluation.json
  - readable summary table to stdout

Core attacks (GPS Spoofing, Rogue/Unknown Drone, Unauthorized Controller)
are reported first, followed by secondary scenarios and overall metrics.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ai_engine.pipeline import DetectionPipeline
from ai_engine.predict import AnomalyDetector
from ai_engine.train_model import DEFAULT_MODEL_PATH, TEST_SEEDS
from drone_simulator.config import DEFAULT_DT_SECONDS, DEFAULT_REGISTRY_PATH
from drone_simulator.fleet import DroneFleet

# Ordered with the 3 core attacks first, then secondary scenarios, then normal-only baseline
EVAL_SCENARIOS: tuple[tuple[str, str | None, str], ...] = (
    ("gps_spoof_jump", "GPS Spoofing", "CORE"),
    ("gps_spoof_drift", "GPS Spoofing", "CORE"),
    ("unknown_drone", "Rogue/Unknown Drone", "CORE"),
    ("unauthorized_control", "Unauthorized Controller", "CORE"),
    ("control_replay", "Replay Attack", "SECONDARY"),
    ("abnormal_speed", "Abnormal Speed", "SECONDARY"),
    ("comm_loss", "Communication Loss", "SECONDARY"),
    ("normal", None, "BASELINE"),
)

# Use unseen test seeds (31..40 = 10 runs per scenario)
EVAL_SEEDS: tuple[int, ...] = TEST_SEEDS[:10]
TICKS_PER_RUN = 60
ATTACK_START_TICK = 20


def _evaluate_scenario(
    scenario_name: str,
    expected_alert_type: str | None,
    tier: str,
    seeds: tuple[int, ...],
    ml_det: AnomalyDetector,
) -> dict[str, Any]:
    tp = 0
    fp = 0
    fn = 0
    tn = 0
    latencies_sec: list[float] = []
    normal_packets = 0
    attack_packets = 0
    ml_supplemental_alerts = 0

    for seed in seeds:
        fleet = DroneFleet(DEFAULT_REGISTRY_PATH, seed=seed, dt_seconds=DEFAULT_DT_SECONDS)
        pipe = DetectionPipeline(DEFAULT_REGISTRY_PATH)
        ml_det.reset()
        target_id: str | None = None
        first_attack_tick: int | None = None
        first_correct_alert_tick: int | None = None

        for tick in range(1, TICKS_PER_RUN + 1):
            if scenario_name != "normal" and tick == ATTACK_START_TICK + 1:
                target_id = fleet.inject_scenario(scenario_name)

            packets = fleet.step(advance_real_clock=False)
            for pkt in packets:
                truth = pkt["truth"]
                is_attack_pkt = bool(truth["is_attack"])
                findings = pipe.process(pkt)
                _score, ml_finding = ml_det.score(pkt)

                if ml_finding is not None and not findings:
                    ml_supplemental_alerts += 1

                if is_attack_pkt:
                    attack_packets += 1
                    if first_attack_tick is None:
                        first_attack_tick = tick
                    matched = any(
                        f["type"] == expected_alert_type
                        for f in findings
                    )
                    if matched:
                        tp += 1
                        if first_correct_alert_tick is None:
                            first_correct_alert_tick = tick
                    else:
                        # Dropped packets in comm_loss aren't seen until next tick;
                        # count missed detection on emitted attack packets
                        fn += 1
                else:
                    normal_packets += 1
                    if findings:
                        fp += 1  # Count affected packets once, even with multiple findings.
                    else:
                        tn += 1

        if first_attack_tick is not None and first_correct_alert_tick is not None:
            latency_ticks = first_correct_alert_tick - first_attack_tick
            latencies_sec.append(latency_ticks * DEFAULT_DT_SECONDS)

    precision = tp / (tp + fp) if (tp + fp) > 0 else (1.0 if expected_alert_type is None and fp == 0 else 0.0)
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
    avg_latency_s = sum(latencies_sec) / len(latencies_sec) if latencies_sec else None

    return {
        "scenario": scenario_name,
        "tier": tier,
        "expected_alert": expected_alert_type or "None (Normal)",
        "runs": len(seeds),
        "normal_packets": normal_packets,
        "attack_packets": attack_packets,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "false_positive_rate": round(fpr, 6),
        "avg_detection_latency_s": round(avg_latency_s, 2) if avg_latency_s is not None else None,
        "runs_detected": len(latencies_sec),
        "ml_supplemental_alerts": ml_supplemental_alerts,
    }


def main() -> None:
    ml_det = AnomalyDetector(model_path=DEFAULT_MODEL_PATH, auto_train=False)
    results: list[dict[str, Any]] = []
    for sc, exp_type, tier in EVAL_SCENARIOS:
        results.append(_evaluate_scenario(sc, exp_type, tier, EVAL_SEEDS, ml_det))

    total_tp = sum(r["tp"] for r in results)
    total_fp = sum(r["fp"] for r in results)
    total_fn = sum(r["fn"] for r in results)
    total_tn = sum(r["tn"] for r in results)
    overall_p = total_tp / (total_tp + total_fp) if (total_tp + total_fp) > 0 else 0.0
    overall_r = total_tp / (total_tp + total_fn) if (total_tp + total_fn) > 0 else 0.0
    overall_f1 = (2 * overall_p * overall_r / (overall_p + overall_r)) if (overall_p + overall_r) > 0 else 0.0
    overall_fpr = total_fp / (total_fp + total_tn) if (total_fp + total_tn) > 0 else 0.0
    lat_vals = [r["avg_detection_latency_s"] for r in results if r["avg_detection_latency_s"] is not None]
    overall_lat = sum(lat_vals) / len(lat_vals) if lat_vals else 0.0

    report = {
        "config": {
            "seeds": list(EVAL_SEEDS),
            "runs_per_scenario": len(EVAL_SEEDS),
            "ticks_per_run": TICKS_PER_RUN,
            "attack_start_tick": ATTACK_START_TICK,
            "dt_seconds": DEFAULT_DT_SECONDS,
        },
        "scenarios": results,
        "overall": {
            "tp": total_tp,
            "fp": total_fp,
            "fn": total_fn,
            "tn": total_tn,
            "precision": round(overall_p, 4),
            "recall": round(overall_r, 4),
            "f1": round(overall_f1, 4),
            "false_positive_rate": round(overall_fpr, 6),
            "mean_detection_latency_s": round(overall_lat, 2),
        },
    }

    out_path = PROJECT_ROOT / "reports" / "evaluation.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(
        f"DroneSOC Headless Evaluation "
        f"(seeds={list(EVAL_SEEDS)}, {len(EVAL_SEEDS)} runs/scenario, "
        f"{TICKS_PER_RUN} ticks/run, dt={DEFAULT_DT_SECONDS}s)\n"
    )
    print(
        f"{'Scenario':22s} {'Tier':10s} {'Prec':>7s} {'Recall':>7s} "
        f"{'F1':>7s} {'FPR':>9s} {'Lat(s)':>8s} {'Det':>7s}"
    )
    print("-" * 84)
    for r in results:
        lat_str = f"{r['avg_detection_latency_s']:.2f}" if r["avg_detection_latency_s"] is not None else "—"
        det_str = f"{r['runs_detected']}/{r['runs']}" if r["attack_packets"] > 0 else "N/A"
        print(
            f"{r['scenario']:22s} {r['tier']:10s} {r['precision']:7.4f} {r['recall']:7.4f} "
            f"{r['f1']:7.4f} {r['false_positive_rate']:9.6f} {lat_str:>8s} {det_str:>7s}"
        )
    print("-" * 84)
    ov = report["overall"]
    print(
        f"{'OVERALL':22s} {'ALL':10s} {ov['precision']:7.4f} {ov['recall']:7.4f} "
        f"{ov['f1']:7.4f} {ov['false_positive_rate']:9.6f} {ov['mean_detection_latency_s']:>8.2f}"
    )
    print(f"\nSaved JSON report to: {out_path}")


if __name__ == "__main__":
    main()
