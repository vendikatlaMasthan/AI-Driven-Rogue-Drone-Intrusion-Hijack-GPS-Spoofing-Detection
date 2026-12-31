"""Regenerate the optional web replay from the checked-in test recording."""

import csv
import json
from pathlib import Path

from ai_engine.pipeline import DetectionPipeline
from backend.app.config import REGISTRY_PATH
from .controller import inspect, packet
from .reader import Observation


def frames(path):
    pipeline = DetectionPipeline(REGISTRY_PATH)
    with path.open(newline="") as f:
        for n, row in enumerate(csv.DictReader(f), 1):
            obs = Observation(**{k: float(row[k]) for k in Observation.__annotations__})
            stamp = row["received_utc"]
            p = packet(obs, n, row["scenario"], stamp)
            findings = inspect(pipeline, p)
            for finding in findings:
                finding.update(timestamp=stamp, status="New", id=f"LOG-{n:03}")
                finding["evidence"].update(
                    source="Recorded PX4 X500", scenario=row["scenario"]
                )
            hist = pipeline.gps_checker.history.get("DRN-001")
            yield dict(
                stamp=stamp,
                seconds=obs.seconds,
                scenario=row["scenario"],
                alerts=findings,
                point=hist[-1] if hist and hist[-1]["timestamp"] == stamp else None,
                drone=dict(
                    id=p["drone_id"],
                    name="Recorded X500"
                    if p["drone_id"] == "DRN-001"
                    else "Test identity",
                    registered=p["drone_id"] == "DRN-001",
                    status="active",
                    connection="online",
                    lat=obs.lat,
                    lon=obs.lon,
                    altitude_m=obs.msl_m,
                    speed_mps=p["speed_mps"],
                    heading_deg=obs.heading_deg,
                    battery_pct=obs.battery_pct,
                    controller=p["command"].get("controller_id", "Unobserved"),
                    zone="PX4 lab",
                    lastSeen=stamp,
                ),
            )


if __name__ == "__main__":
    data = list(frames(Path("docs/px4/observations.csv")))
    Path("src/services/x500.json").write_text(
        json.dumps(data, indent=2, allow_nan=False) + "\n"
    )
