"""Build an offline, scrubbable report from one completed simulation CSV."""

import csv
import json
import sys
from pathlib import Path


def build(path):
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    start = float(rows[0]["seconds"])
    samples = []
    for row in rows:
        if row["source"] != "MAVLink loopback":
            raise ValueError("Expected the SITL observer CSV")
        samples.append(
            {
                "t": round(float(row["seconds"]) - start, 3),
                "z": float(row["relative_m"]),
                "landed": int(row["landed"]) if row["landed"] else None,
                "speed": round(
                    (float(row["north_mps"]) ** 2 + float(row["east_mps"]) ** 2) ** 0.5,
                    3,
                ),
                "battery": float(row["battery_pct"]),
                "case": row["scenario"],
                "finding": row["findings"],
            }
        )
    if samples[-1]["landed"] != 1 or not any(
        s["landed"] == 2 and s["z"] > 1 for s in samples
    ):
        raise ValueError("Missing flight or landing")
    template = Path(__file__).with_name("x500.html").read_text()
    path.with_name("index.html").write_text(
        template.replace(
            "__SAMPLES__", json.dumps(samples, allow_nan=False).replace("<", r"\u003c")
        )
    )


if __name__ == "__main__":
    build(Path(sys.argv[1]))
