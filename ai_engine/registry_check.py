"""Registry check: flags unregistered / rogue drones (Critical)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_registry_map(registry_path: str | Path) -> dict[str, dict[str, Any]]:
    """Load drone_registry.json into a dict keyed by drone_id."""
    with open(registry_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return {entry["drone_id"]: entry for entry in data.get("drones", [])}


class RegistryChecker:
    """Checks whether incoming telemetry originates from a registered UAV."""

    def __init__(self, registry: dict[str, dict[str, Any]]) -> None:
        self.registry = registry

    def get_entry(self, drone_id: str) -> dict[str, Any] | None:
        return self.registry.get(drone_id)

    def check(self, packet: dict[str, Any]) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
        """Return (registry_entry, finding_or_None)."""
        drone_id = str(packet.get("drone_id", ""))
        entry = self.registry.get(drone_id)
        if entry is not None:
            return entry, None

        gps = packet.get("gps") or {}
        finding = {
            "type": "Rogue/Unknown Drone",
            "droneId": drone_id,
            "severity": "Critical",
            "description": (
                f"Unregistered aircraft {drone_id} detected inside monitored airspace "
                "without an approved registry entry."
            ),
            "evidence": {
                "drone_id": drone_id,
                "registered": False,
                "lat": gps.get("lat"),
                "lon": gps.get("lon"),
                "speed_mps": packet.get("speed_mps"),
                "signal_dbm": packet.get("signal_dbm"),
            },
        }
        return None, finding
