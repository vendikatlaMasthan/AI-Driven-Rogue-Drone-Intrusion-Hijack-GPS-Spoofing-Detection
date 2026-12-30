"""Layered GPS integrity checker. The rule checker remains independently testable."""

from collections import defaultdict, deque
from math import sqrt
from .gps_baseline import RuleChecker
from .gps_classifier import load, score, layers, PersistentScore, combined
from .gps_features import Features


class GPSSpoofChecker:
    def __init__(self, *args, **kwargs):
        self.rules = RuleChecker(*args, **kwargs)
        self.bundle = load()
        self.reset()

    def reset(self):
        self.rules.reset()
        self.features = defaultdict(lambda: Features(self.bundle["k"]))
        self.scores = defaultdict(PersistentScore)
        self.history = defaultdict(lambda: deque(maxlen=100))

    def check(self, packet, registry_entry):
        drone = packet["drone_id"]
        baseline = self.rules.check(packet, registry_entry)
        row = self.features[drone].step(packet)
        if row is None:
            if self.features[drone].reanchored:
                self.scores.pop(drone, None)
            return baseline
        prob = self.scores[drone].step(score(row))
        fired = layers(row, baseline, prob, self.bundle)
        point = {n: round(row[n], 5) for n in ("residual", "nis", "cusum")}
        point.update(
            timestamp=packet.get("display_time", packet["timestamp"]),
            threshold=round(row["sigma"] * sqrt(self.bundle["limit"]), 5),
        )
        self.history[drone].append(point)
        if not combined(fired, row, self.bundle):
            return None
        mode = next(iter(row["flags"]), "drift")
        alert = baseline or dict(
            type="GPS Spoofing",
            severity="High",
            droneId=drone,
            description=f"GPS inconsistency on {drone}. Check independent sensors.",
            evidence={"mode": mode},
        )
        alert["evidence"].update(
            point,
            layers=fired,
            classifier_score=round(prob, 5),
            classifier_threshold=self.bundle["threshold"],
            nis_threshold=self.bundle["limit"],
            cusum_threshold=self.bundle["h"],
            checks=row["flags"],
            **{
                n: round(row[n], 4)
                for n in (
                    "velocity_error",
                    "heading_error",
                    "altitude_error",
                    "acceleration",
                    "jerk",
                )
            },
        )
        return alert
