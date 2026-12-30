"""Backend configuration settings."""

from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
BACKEND_DIR = PROJECT_ROOT / "backend"

DEFAULT_DB_PATH = Path(
    os.environ.get("DRONESOC_DB_PATH", str(BACKEND_DIR / "dronesoc.db"))
)
REGISTRY_PATH = Path(
    os.environ.get(
        "DRONESOC_REGISTRY_PATH", str(PROJECT_ROOT / "dataset" / "drone_registry.json")
    )
)
MODEL_PATH = Path(
    os.environ.get(
        "DRONESOC_MODEL_PATH",
        str(PROJECT_ROOT / "ai_engine" / "models" / "isolation_forest.joblib"),
    )
)

CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

SIM_TICK_SECONDS = float(os.environ.get("DRONESOC_SIM_DT", "2.0"))
ALERT_DEDUP_WINDOW_SECONDS = 30.0
MAX_TELEMETRY_PER_DRONE = 120
INACTIVE_AFTER_SECONDS = 25.0
LOST_AFTER_SECONDS = 30.0
WEAK_SIGNAL_DBM = -85.0
LOST_SIGNAL_DBM = -95.0

SCENARIO_ALIASES: dict[str, str] = {
    "normal": "normal",
    "unknown_drone": "unknown_drone",
    "rogue": "unknown_drone",
    "gps_spoof_jump": "gps_spoof_jump",
    "spoofing": "gps_spoof_jump",
    "gps_spoof_drift": "gps_spoof_drift",
    "gps_spoof_altitude": "gps_spoof_altitude",
    "gps_spoof_freeze": "gps_spoof_freeze",
    "gps_spoof_stealth": "gps_spoof_stealth",
    "unauthorized_control": "unauthorized_control",
    "unauthorized": "unauthorized_control",
    "control_replay": "control_replay",
    "abnormal_speed": "abnormal_speed",
    "comm_loss": "comm_loss",
    "comm_failure": "comm_loss",
}

ALL_ALERT_TYPES: tuple[str, ...] = (
    "Rogue/Unknown Drone",
    "GPS Spoofing",
    "Unauthorized Controller",
    "Replay Attack",
    "Abnormal Speed",
    "Communication Loss",
)
ALL_SEVERITIES: tuple[str, ...] = ("Critical", "High", "Medium", "Low")
ALL_ALERT_STATUSES: tuple[str, ...] = ("New", "Acknowledged", "Resolved")
