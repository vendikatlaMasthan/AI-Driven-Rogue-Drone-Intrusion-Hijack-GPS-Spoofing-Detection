"""Isolation Forest runtime predictor for behavioural anomaly scoring.

Score convention:
- Matches scikit-learn's `decision_function` directly (NOT negated!):
  - positive (> 0): normal flight behaviour
  - below low_threshold:    Low 'Behavioural anomaly'
  - below medium_threshold: Medium 'Behavioural anomaly'

Skips scoring for each drone's first `warmup_packets` (3) packets so initial
delta features never trigger false anomalies. Never reads hdop, satellites, or truth.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import numpy as np

from .features import FEATURE_NAMES, FeatureExtractor
from .train_model import DEFAULT_MODEL_PATH, WARMUP_PACKETS, sanitize_packet, train_and_save


class AnomalyDetector:
    """Scores each telemetry packet with Isolation Forest using the same feature path as training."""

    def __init__(
        self,
        model_path: str | Path = DEFAULT_MODEL_PATH,
        registry_path: str | Path | None = None,
        auto_train: bool = True,
    ) -> None:
        self.model_path = Path(model_path)
        self.registry_path = Path(registry_path) if registry_path else None
        self.extractor = FeatureExtractor()
        self._packet_counts: dict[str, int] = {}
        self.model = None
        self.scaler = None
        self.low_threshold: float = 0.0
        self.medium_threshold: float = 0.0
        self.warmup_packets: int = WARMUP_PACKETS
        self.loaded: bool = False
        self.metadata: dict[str, Any] = {}
        self._load_or_train(auto_train=auto_train)

    def _load_or_train(self, auto_train: bool) -> None:
        if not self.model_path.exists():
            if not auto_train:
                return
            kwargs = {"model_path": self.model_path}
            if self.registry_path is not None:
                kwargs["registry_path"] = self.registry_path
            train_and_save(**kwargs)

        bundle = joblib.load(self.model_path)
        self.model = bundle["model"]
        self.scaler = bundle["scaler"]
        self.low_threshold = float(bundle["low_threshold"])
        self.medium_threshold = float(bundle["medium_threshold"])
        self.warmup_packets = int(bundle.get("warmup_packets", WARMUP_PACKETS))
        self.metadata = {k: v for k, v in bundle.items() if k not in ("model", "scaler")}
        self.loaded = True

    def reset(self) -> None:
        self.extractor.reset()
        self._packet_counts.clear()

    def score(self, packet: dict[str, Any]) -> tuple[float, dict[str, Any] | None]:
        """Return (decision_score, optional_behavioural_finding).

        During warm-up (first `warmup_packets` packets per drone), history is updated
        but no anomaly score/finding is raised (returns (0.0, None)).
        """
        clean = sanitize_packet(packet)
        drone_id = str(clean.get("drone_id", ""))
        self._packet_counts[drone_id] = self._packet_counts.get(drone_id, 0) + 1
        features = self.extractor.extract(clean)

        if not self.loaded or self.model is None or self.scaler is None:
            return 0.0, None

        if self._packet_counts[drone_id] <= self.warmup_packets:
            return 0.0, None

        vec = np.asarray([[features[name] for name in FEATURE_NAMES]], dtype=np.float64)
        vec_scaled = self.scaler.transform(vec)
        decision = float(self.model.decision_function(vec_scaled)[0])
        score_rounded = round(decision, 4)

        finding: dict[str, Any] | None = None
        if decision < self.low_threshold:
            severity = "Medium" if decision < self.medium_threshold else "Low"
            finding = {
                "type": "Behavioural anomaly",
                "droneId": drone_id,
                "severity": severity,
                "description": (
                    f"Isolation Forest flagged unusual telemetry behaviour on {drone_id} "
                    f"(score={decision:.4f} < threshold={self.low_threshold:.4f})."
                ),
                "evidence": {
                    "model": "IsolationForest",
                    "decision_score": score_rounded,
                    "low_threshold": round(self.low_threshold, 5),
                    "medium_threshold": round(self.medium_threshold, 5),
                    "features": features,
                },
            }

        return score_rounded, finding
