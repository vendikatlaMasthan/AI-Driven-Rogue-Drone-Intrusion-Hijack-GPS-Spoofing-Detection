"""DroneSOC safe, purely simulated telemetry fleet package."""

from .config import (
    BENGALURU_CENTER,
    DEFAULT_DT_SECONDS,
    DEFAULT_REGISTRY_PATH,
    ROGUE_DRONE_ID,
    VALID_SCENARIOS,
)
from .fleet import DroneFleet, load_registry, strip_truth
from .simulator import BackgroundSimulator

__all__ = [
    "BENGALURU_CENTER",
    "DEFAULT_DT_SECONDS",
    "DEFAULT_REGISTRY_PATH",
    "ROGUE_DRONE_ID",
    "VALID_SCENARIOS",
    "DroneFleet",
    "BackgroundSimulator",
    "load_registry",
    "strip_truth",
]
