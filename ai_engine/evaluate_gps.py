"""Held-out evaluation. Score packets, and separately count runs with any detection."""

from pathlib import Path
import json
import statistics
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import (
    confusion_matrix,
    ConfusionMatrixDisplay,
    PrecisionRecallDisplay,
)
from .train_gps_model import TEST, ONSET, DT, TYPES, flight
from .gps_classifier import load, vector, layers, PersistentScore, combined

OUT = Path(__file__).resolve().parents[1] / "reports"
MODES = ["rules", "kalman", "cusum", "consistency", "classifier", "combined"]


def run(rows, b):
    smooth = PersistentScore()
    for r, p in zip(rows, b["model"].predict_proba([vector(x) for x in rows])[:, 1]):
        r["score"] = smooth.step(p)
        fired = layers(r, r.get("baseline", False), r["score"], b)
        r["decisions"] = dict(
            zip(MODES, [m in fired for m in MODES[:-1]] + [combined(fired, r, b)])
        )
    return rows


def metrics(runs, mode, normals):
    positive = [r for group in runs for r in group if r["label"]]
    tp = sum(r["decisions"][mode] for r in positive)
    fp = sum(r["decisions"][mode] for r in normals)
    fn = len(positive) - tp
    delays = []
    for group in runs:
        latency = next(
            (r["tick"] - ONSET for r in group if r["label"] and r["decisions"][mode]),
            None,
        )
        if latency is not None:
            delays.append(latency)
    t = statistics.mean(delays) if delays else None
    return dict(
        precision=tp / (tp + fp) if tp + fp else None,
        recall=tp / len(positive),
        f1=2 * tp / (2 * tp + fp + fn),
        false_alarms_per_1000=1000 * fp / len(normals),
        detected_runs=len(delays),
        runs=len(runs),
        detection_rate=len(delays) / len(runs),
        mean_ticks=t,
        mean_seconds=None if t is None else t * DT,
        matrix=[[len(normals) - fp, fp], [fn, tp]],
    )


def evaluate():
    OUT.mkdir(exist_ok=True)
    b = load()
    normal = [run(list(flight(s, "normal", b["k"], length=300)), b) for s in TEST]
    negatives = [x for g in normal for x in g]
    report = dict(
        seeds=list(TEST),
        normal_runs=len(normal),
        normal_intervals=len(negatives),
        thresholds={k: b[k] for k in ("alpha", "limit", "k", "h", "threshold")},
        types={},
        sweep={},
    )
    all_runs = []
    lines = [
        "# DroneSOC GPS integrity | Synthetic evaluation",
        "",
        "20 runs per condition. First alert latency is averaged over detected runs only. A hit on the first affected fix is tick zero. Each row uses the same 5,980 normal reference intervals.",
        "",
        "| Scenario | Layer | Hits / 20 | Precision | Recall | F1 | FP / 1k | Ticks | Seconds |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for kind, rate in [(t, None) for t in TYPES] + [
        ("stealth", x) for x in (0.1, 0.25, 0.5, 1, 2, 4, 8)
    ]:
        runs = [run(list(flight(s, kind, b["k"], rate)), b) for s in TEST]
        if rate is None:
            all_runs.extend(runs)
        key = kind if rate is None else str(rate)
        table = report["types" if rate is None else "sweep"][key] = {}
        for mode in MODES:
            m = table[mode] = metrics(runs, mode, negatives)
            label = kind if rate is None else f"{rate} m/s"
            values = [
                m[k]
                for k in (
                    "precision",
                    "recall",
                    "f1",
                    "false_alarms_per_1000",
                    "mean_ticks",
                    "mean_seconds",
                )
            ]
            line = (
                f"| {label} | {mode} | {m['detected_runs']} | "
                + " | ".join("—" if x is None else f"{x:.3f}" for x in values)
                + " |"
            )
            lines.append(line)
            if mode == "combined":
                print(line)
    report["ablation"] = {mode: metrics(all_runs, mode, negatives) for mode in MODES}
    lines.extend(
        [
            "",
            "## Combined five-scenario benchmark",
            "",
            "| Method | Hits / 100 | Precision | Recall | F1 | FP / 1k |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for name, m in report["ablation"].items():
        lines.append(
            "| {} | {} | {:.4f} | {:.4f} | {:.4f} | {:.4f} |".format(
                name,
                m["detected_runs"],
                m["precision"],
                m["recall"],
                m["f1"],
                m["false_alarms_per_1000"],
            )
        )
    samples = negatives + [r for group in all_runs for r in group if r["label"]]
    y = [r["label"] for r in samples]
    matrix = confusion_matrix(y, [r["decisions"]["combined"] for r in samples])
    assert matrix.tolist() == report["ablation"]["combined"]["matrix"]
    ConfusionMatrixDisplay(matrix, display_labels=["Normal", "Spoof"]).plot(
        cmap="Blues", values_format="d"
    )
    plt.title("Combined GPS detector · synthetic test flights")
    plt.savefig(OUT / "gps_confusion.png", bbox_inches="tight", dpi=145)
    plt.close()
    PrecisionRecallDisplay.from_predictions(
        y, [r["score"] for r in samples], name="GPS classifier"
    )
    plt.title("Precision–recall · synthetic test flights")
    plt.savefig(OUT / "gps_pr.png", bbox_inches="tight", dpi=145)
    plt.close()
    (OUT / "gps_evaluation.json").write_text(json.dumps(report, indent=2) + "\n")
    (OUT / "gps_evaluation.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    evaluate()
