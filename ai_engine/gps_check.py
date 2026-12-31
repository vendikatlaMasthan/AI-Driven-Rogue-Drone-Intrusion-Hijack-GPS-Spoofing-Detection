"""Layered GPS integrity checker. The rule checker remains independently testable."""

from collections import defaultdict, deque
from copy import deepcopy
from datetime import datetime
from math import hypot, sqrt

from drone_simulator.geo import delta_ne_m
from .gps_baseline import RuleChecker
from .gps_classifier import load, score, layers, PersistentScore, combined
from .gps_features import Features


class GPSSpoofChecker:
    def __init__(self, *args, **kwargs):
        self.rules = RuleChecker(*args, **kwargs)
        self.bundle = load()
        self.reset()

    def reset(self):
        self.pending_jumps = {}
        self.rules.reset()
        self.features = defaultdict(lambda: Features(self.bundle["k"]))
        self.scores = defaultdict(PersistentScore)
        self.history = defaultdict(lambda: deque(maxlen=100))

    def check_observation(self, packet, registry_entry):
        """PX4 only. Keep a one-fix alternative trajectory after a jump.

        Restore it only if the next fix agrees with pre-jump motion. Leave
        alerts and the plotted residual history intact for investigation.
        """
        drone = packet["drone_id"]
        t = datetime.fromisoformat(packet["timestamp"]).timestamp()
        old = self.pending_jumps.pop(drone, None)
        if old:
            rule, features, scores = old
            stamp, origin, velocity = features.last
            dt = t - stamp
            if 0 < dt <= 6:
                gps, imu = packet["gps"], packet["imu"]
                displacement = delta_ne_m(*origin, gps["lat"], gps["lon"])
                current = imu["vel_north"], imu["vel_east"]
                error = hypot(
                    *(
                        d - dt * (a + b) / 2
                        for d, a, b in zip(displacement, velocity, current)
                    )
                )
                if error <= 5:
                    self.rules._state[drone] = rule
                    self.features[drone] = features
                    self.scores[drone] = scores

        previous = None
        if drone in self.rules._state and self.features[drone].last:
            previous = deepcopy(
                (self.rules._state[drone], self.features[drone], self.scores[drone])
            )
        result = self.check(packet, registry_entry)
        if previous and result and result["evidence"].get("mode") == "jump":
            self.pending_jumps[drone] = previous
        return result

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
