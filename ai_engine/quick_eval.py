"""Step 3 quick measured sanity evaluation for the Phase B detection pipeline."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ai_engine.pipeline import DetectionPipeline
from drone_simulator.config import DEFAULT_REGISTRY_PATH, VALID_SCENARIOS
from drone_simulator.fleet import DroneFleet

SCENARIO_EXPECTED_TYPE = {
    "normal": None,
    "unknown_drone": "Rogue/Unknown Drone",
    "gps_spoof_jump": "GPS Spoofing",
    "gps_spoof_drift": "GPS Spoofing",
    "unauthorized_control": "Unauthorized Controller",
    "control_replay": "Replay Attack",
    "abnormal_speed": "Abnormal Speed",
    "comm_loss": "Communication Loss",
}


def run_quick_eval(seeds: tuple[int, ...] = (11, 22, 33)) -> None:
    total_ticks = 60
    attack_start_tick = 20

    print(
        f"DroneSOC Phase B Quick Sanity Eval "
        f"(seeds={list(seeds)}, runs_per_scenario={len(seeds)}, "
        f"ticks={total_ticks}, attack_starts_after_tick={attack_start_tick})\n"
    )
    print(
        f"{'Scenario':22s} {'Expected Alert':25s} {'Detected':>10s} "
        f"{'AvgLat(t)':>10s} {'PreFalse':>10s} {'OtherPost':>10s}"
    )
    print("-" * 92)

    for sc in VALID_SCENARIOS:
        expected = SCENARIO_EXPECTED_TYPE[sc]
        detected_runs = 0
        latencies: list[int] = []
        pre_false_total = 0
        other_post_total = 0

        for seed in seeds:
            fleet = DroneFleet(DEFAULT_REGISTRY_PATH, seed=seed)
            pipe = DetectionPipeline(DEFAULT_REGISTRY_PATH)
            target: str | None = None
            first_detect_tick: int | None = None

            for tick in range(1, total_ticks + 1):
                if tick == attack_start_tick + 1:
                    target = fleet.inject_scenario(sc)

                for pkt in fleet.step(advance_real_clock=False):
                    findings = pipe.process(pkt)
                    if tick <= attack_start_tick:
                        pre_false_total += len(findings)
                        continue

                    for f in findings:
                        if expected is None:
                            other_post_total += 1
                        elif f["type"] == expected and (target == "ALL" or f["droneId"] == target):
                            if first_detect_tick is None:
                                first_detect_tick = tick - attack_start_tick
                        else:
                            other_post_total += 1

            if expected is None:
                det_str_ok = other_post_total == 0
                if det_str_ok:
                    detected_runs += 1
            elif first_detect_tick is not None:
                detected_runs += 1
                latencies.append(first_detect_tick)

        if expected is None:
            detected_col = "N/A (0 FA)" if other_post_total == 0 else "FAIL"
            lat_col = "—"
        else:
            detected_col = f"YES {detected_runs}/{len(seeds)}" if detected_runs == len(seeds) else f"NO {detected_runs}/{len(seeds)}"
            lat_col = f"{sum(latencies)/len(latencies):.2f}" if latencies else "—"

        print(
            f"{sc:22s} {str(expected or 'None'):25s} {detected_col:>10s} "
            f"{lat_col:>10s} {pre_false_total:>10d} {other_post_total:>10d}"
        )


if __name__ == "__main__":
    run_quick_eval()
