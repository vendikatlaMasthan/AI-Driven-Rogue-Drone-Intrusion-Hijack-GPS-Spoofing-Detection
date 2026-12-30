"""Configuration constants for the DroneSOC telemetry simulator."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_REGISTRY_PATH = PROJECT_ROOT / "dataset" / "drone_registry.json"

BENGALURU_CENTER = (12.9716, 77.5946)
ROGUE_DRONE_ID = "DRN-666"

# Simulation cadence (seconds between telemetry packets per drone)
DEFAULT_DT_SECONDS = 2.0

# Physics / RF noise parameters (defensive synthetic values only)
GPS_NOISE_STD_M = 1.4
ALT_NOISE_STD_M = 0.6
IMU_VEL_NOISE_STD_MPS = 0.25
IMU_ACCEL_NOISE_STD_MPS2 = 0.12
BASE_SIGNAL_DBM = -46.0
SIGNAL_NOISE_STD_DBM = 1.2
BATTERY_DRAIN_PCT_PER_SEC = 0.015

# Default duration (ticks) for auto-expiring injected scenarios (0 = persistent until cleared)
DEFAULT_SCENARIO_TICKS = {
    "normal": 0,
    "unknown_drone": 0,  # stays active until cleared by normal/reset
    "gps_spoof_jump": 15,
    "gps_spoof_drift": 30,
    "gps_spoof_altitude": 90,
    "gps_spoof_freeze": 90,
    "gps_spoof_stealth": 90,
    "unauthorized_control": 12,
    "control_replay": 10,
    "abnormal_speed": 12,
    "comm_loss": 12,
}

VALID_SCENARIOS = tuple(DEFAULT_SCENARIO_TICKS.keys())

# Sensible default target drone per scenario when API caller omits drone_id
DEFAULT_SCENARIO_TARGETS = {
    "normal": "ALL",
    "unknown_drone": ROGUE_DRONE_ID,
    "gps_spoof_jump": "DRN-002",
    "gps_spoof_drift": "DRN-003",
    "gps_spoof_altitude": "DRN-005",
    "gps_spoof_freeze": "DRN-004",
    "gps_spoof_stealth": "DRN-003",
    "unauthorized_control": "DRN-005",
    "control_replay": "DRN-004",
    "abnormal_speed": "DRN-001",
    "comm_loss": "DRN-006",
}
