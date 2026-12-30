"""DroneSOC rule-based detection engine and feature extraction (Phase B)."""

from .control_auth import ControlAuthChecker
from .features import FEATURE_NAMES, FeatureExtractor
from .gps_check import GPSSpoofChecker
from .link_check import LinkAndSpeedChecker
from .pipeline import DetectionPipeline
from .registry_check import RegistryChecker, load_registry_map

__all__ = [
    "RegistryChecker",
    "load_registry_map",
    "ControlAuthChecker",
    "GPSSpoofChecker",
    "LinkAndSpeedChecker",
    "FeatureExtractor",
    "FEATURE_NAMES",
    "DetectionPipeline",
]
