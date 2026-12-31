"""Compare two public logs without publishing real-world positions or assuming labels."""

import csv
import hashlib
import json
import sys
from pathlib import Path
from urllib.request import urlopen

import numpy as np
from pyulog import ULog

from ai_engine.pipeline import DetectionPipeline
from backend.app.config import REGISTRY_PATH

from .controller import inspect, packet
from .reader import Observation, ulog_rows

SOURCES = {
    "sitl": (
        "https://raw.githubusercontent.com/PX4/pyulog/main/test/sample_px4_events.ulg",
        "4b43a23a7b7f649004facba5c7835d800bbc8cc13e71cbc96678d971451e3d7e",
    ),
    "hardware": (
        "https://review.px4.io/download?log=60f0a65f-fea3-46cc-b8db-23ac20adb24c",
        "91687f6888721f46a9507788a2d47f0ee8f2027c00e4556120003edece869f2b",
    ),
}


def fetch(key):
    url, expected = SOURCES[key]
    path = Path("flights") / (key + ".ulg")
    path.parent.mkdir(exist_ok=True)
    if not path.exists():
        with urlopen(url, timeout=60) as source:
            data = source.read(16000000)
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError("Unexpected download")
        path.write_bytes(data)
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError("Unexpected ULog")
    return path


def benchmark(key):
    if key == "x500":
        path = Path(__file__).resolve().parents[1] / "docs/px4/observations.csv"
        with path.open(newline="") as f:
            samples = [
                Observation(
                    **{
                        k: float(row[k]) if k != "landed" else int(row[k])
                        for k in Observation.__annotations__
                    }
                )
                for row in csv.DictReader(f)
            ]
        url = "https://github.com/vendikatlaMasthan/AI-Driven-Rogue-Drone-Intrusion-Hijack-GPS-Spoofing-Detection/actions/runs/52888076644"
        board, autostart = "PX4_SITL", 4001
    else:
        path = fetch(key)
        log = ULog(str(path), ["vehicle_land_detected"])
        samples = list(ulog_rows(path))
        board, autostart = (
            log.msg_info_dict["ver_hw"],
            log.initial_parameters.get("SYS_AUTOSTART"),
        )
        url = SOURCES[key][0]
    if len(samples) < 6:
        raise ValueError("Too few samples")
    pipeline = DetectionPipeline(REGISTRY_PATH)
    counts = {}
    for case in ["normal", "unknown_drone", "unauthorized_control", "gps_spoof_jump"]:
        pipeline.reset()
        hits = []
        for n, row in enumerate(samples):
            selected = n == len(samples) // 2
            p = packet(row, n, case if selected else "normal", str(row.seconds))
            types = [finding["type"] for finding in inspect(pipeline, p)]
            if selected and case != "normal":
                counts[case] = types
            if types:
                hits.append(n)
        if case == "normal":
            hist = pipeline.gps_checker.history["DRN-001"]
            if len(samples) > 101:
                raise ValueError(
                    "Increase history capacity before comparing longer flights"
                )
            residuals = [v["residual"] for v in hist]
            summary = {
                "url": url,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "board": board,
                "autostart": autostart,
                "samples": len(samples),
                "duration_s": round(samples[-1].seconds - samples[0].seconds, 2),
                "scored": len(hist),
                "original_findings": len(hits),
                "median_m": float(np.median(residuals)),
                "p95_m": round(float(np.percentile(residuals, 95)), 5),
                "landed_states": [
                    r.landed
                    for n, r in enumerate(samples)
                    if n == 0 or r.landed != samples[n - 1].landed
                ],
            }
    return {**summary, "single_test_on_copy": counts}


if __name__ == "__main__":
    if sys.argv[1:] == ["--sample"]:
        print(fetch("sitl"))
    else:
        print(json.dumps({k: benchmark(k) for k in [*SOURCES, "x500"]}, indent=2))
