from functools import lru_cache
from pathlib import Path
import joblib
from .gps_features import NAMES

PATH = Path(__file__).parent / "models" / "gps.joblib"


@lru_cache(maxsize=1)
def load():
    bundle = joblib.load(PATH)
    if bundle["features"] != NAMES:
        raise ValueError("Retrain GPS classifier with current features")
    return bundle


def vector(row):
    return [row[n] for n in NAMES]


def score(row):
    return float(load()["model"].predict_proba([vector(row)])[0, 1])


def layers(row, baseline, prob, bundle):
    flags = []
    if baseline:
        flags.append("rules")
    if row["nis"] > bundle["limit"]:
        flags.append("kalman")
    if row["cusum"] > bundle["h"]:
        flags.append("cusum")
    if row["flags"]:
        flags.append("consistency")
    if prob >= bundle["threshold"]:
        flags.append("classifier")
    return flags


class PersistentScore:
    """Median of five successive scores. Missing warmup scores count as zero."""

    def __init__(self):
        self.values = [0.0] * 5

    def step(self, x):
        self.values = self.values[1:] + [float(x)]
        return sorted(self.values)[2]


def combined(fired, row, bundle):
    # A classifier vote needs independent temporal support before paging the operator.
    return any(n != "classifier" for n in fired) or (
        "classifier" in fired and row["cusum"] >= 0.8 * bundle["h"]
    )
