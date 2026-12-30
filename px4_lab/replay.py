"""Build a standalone preview of recorded SITL data and precomputed scenario checks."""

import json
from pathlib import Path

from ai_engine.pipeline import DetectionPipeline
from backend.app.config import REGISTRY_PATH

from .compare import fetch
from .controller import CASES, inspect, packet
from .reader import ulog_rows


def build():
    rows = list(ulog_rows(fetch("sitl")))
    data = {}
    for case in sorted(CASES):
        engine = DetectionPipeline(REGISTRY_PATH)
        samples = []
        for i, row in enumerate(rows):
            p = packet(row, i + 1, case if i == 5 else "normal", str(row.seconds))
            alerts = inspect(engine, p)
            hist = engine.gps_checker.history.get("DRN-001")
            point = (
                hist[-1] if hist and hist[-1]["timestamp"] == p["timestamp"] else None
            )
            samples.append(
                {
                    "t": round(row.seconds - rows[0].seconds, 3),
                    "z": round(row.relative_m, 3),
                    "landed": row.landed,
                    "battery": round(row.battery_pct, 2),
                    "speed": round(p["speed_mps"], 3),
                    "gps": point,
                    "alerts": alerts,
                }
            )
        data[case] = samples
    template = Path(__file__).with_name("preview.html").read_text()
    Path("flights/preview.html").write_text(
        template.replace("__DATA__", json.dumps(data, allow_nan=False))
    )


if __name__ == "__main__":
    build()
