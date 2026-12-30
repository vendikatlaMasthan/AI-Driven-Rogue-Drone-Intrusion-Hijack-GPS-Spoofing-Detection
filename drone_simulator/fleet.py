"""Fleet manager loading the Bengaluru registry + optional rogue drone DRN-666."""

from __future__ import annotations

import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .config import (
    DEFAULT_DT_SECONDS,
    DEFAULT_REGISTRY_PATH,
    DEFAULT_SCENARIO_TARGETS,
    ROGUE_DRONE_ID,
    VALID_SCENARIOS,
)
from .drone import SimulatedDrone

ROGUE_DRONE_SPEC: dict[str, Any] = {
    "drone_id": ROGUE_DRONE_ID,
    "name": "Unknown Intruder",
    "zone": "Ulsoor Restricted Zone",
    "home_station": "UNVERIFIED-RF",
    "authorized_controllers": [],
    "controller_secrets": {},
    "max_speed_mps": 20.0,
    "cruise_speed_mps": 17.5,
    "cruise_altitude_m": 152.0,
    "max_turn_rate_dps": 40.0,
    "waypoints": [
        [12.9612, 77.6064],
        [12.9695, 77.6015],
        [12.9718, 77.5951],
        [12.9642, 77.5978],
    ],
}


def load_registry(path: str | Path = DEFAULT_REGISTRY_PATH) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def strip_truth(packet: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of a telemetry packet with hidden ground truth removed."""
    return {k: v for k, v in packet.items() if k != "truth"}


class DroneFleet:
    """Manages 6 authorized drones (DRN-001..006) plus rogue DRN-666."""

    def __init__(
        self,
        registry_path: str | Path = DEFAULT_REGISTRY_PATH,
        seed: int = 42,
        include_rogue_active: bool = False,
        dt_seconds: float = DEFAULT_DT_SECONDS,
    ) -> None:
        self.registry_path = Path(registry_path)
        self.seed = seed
        self.dt_seconds = dt_seconds
        self.include_rogue_active = include_rogue_active
        self.registry: dict[str, Any] = load_registry(self.registry_path)
        self.drones: dict[str, SimulatedDrone] = {}
        self.tick_count: int = 0
        self._sim_clock: datetime = datetime.now(timezone.utc)
        self._rng = random.Random(seed)
        self.reset(include_rogue_active=include_rogue_active)

    def reset(self, include_rogue_active: bool = False) -> None:
        """Restore all drones to initial baseline waypoints and clear attacks."""
        self._rng = random.Random(self.seed)
        self.tick_count = 0
        self._sim_clock = datetime.now(timezone.utc)
        self.drones = {}
        stations = self.registry.get("ground_stations", {})
        for spec in self.registry["drones"]:
            home_id = spec["home_station"]
            st = stations.get(home_id, {"lat": 12.9716, "lon": 77.5946})
            drone = SimulatedDrone(
                spec=spec,
                home_station_pos=(float(st["lat"]), float(st["lon"])),
                rng=self._rng,
                registered=True,
            )
            self.drones[drone.drone_id] = drone

        # DRN-666 is unregistered; disabled until 'unknown_drone' scenario activates it
        rogue = SimulatedDrone(
            spec=ROGUE_DRONE_SPEC,
            home_station_pos=(12.9665, 77.6040),
            rng=self._rng,
            registered=False,
        )
        rogue.enabled = include_rogue_active
        self.drones[ROGUE_DRONE_ID] = rogue

    def get_drone_metadata(self) -> list[dict[str, Any]]:
        """Static registry metadata used to seed UI/DB drone records."""
        items: list[dict[str, Any]] = []
        for drone in self.drones.values():
            items.append(
                {
                    "id": drone.drone_id,
                    "name": drone.name,
                    "registered": drone.registered,
                    "zone": drone.zone,
                    "controller": drone.home_controller,
                    "lat": round(drone.lat, 5),
                    "lon": round(drone.lon, 5),
                    "altitude_m": round(drone.alt_m, 1),
                    "speed_mps": round(drone.speed_mps, 1) if drone.enabled else 0.0,
                    "battery_pct": round(drone.battery_pct, 1),
                    "status": "active" if drone.enabled else "inactive",
                }
            )
        return items

    def inject_scenario(
        self,
        scenario_name: str,
        drone_id: str | None = None,
        duration_ticks: int | None = None,
        **options,
    ) -> str:
        """Inject a scenario immediately; returns the target drone ID (or 'ALL')."""
        if scenario_name not in VALID_SCENARIOS:
            raise ValueError(
                f"Unknown scenario '{scenario_name}'. Valid: {', '.join(VALID_SCENARIOS)}"
            )

        target = drone_id or DEFAULT_SCENARIO_TARGETS[scenario_name]

        if scenario_name == "normal":
            if drone_id and drone_id in self.drones:
                self.drones[drone_id].set_scenario("normal")
                if drone_id == ROGUE_DRONE_ID:
                    self.drones[drone_id].enabled = False
                return drone_id
            for d in self.drones.values():
                d.set_scenario("normal")
                if not d.registered:
                    d.enabled = False
            return "ALL"

        if scenario_name == "unknown_drone":
            rogue = self.drones[ROGUE_DRONE_ID]
            rogue.enabled = True
            rogue.set_scenario("unknown_drone", duration_ticks=duration_ticks)
            return ROGUE_DRONE_ID

        if target not in self.drones or not self.drones[target].registered:
            target = DEFAULT_SCENARIO_TARGETS[scenario_name]
        self.drones[target].enabled = True
        self.drones[target].set_scenario(
            scenario_name, duration_ticks=duration_ticks, **options
        )
        return target

    def step(self, advance_real_clock: bool = True) -> list[dict[str, Any]]:
        """Advance every active drone by one dt tick and return generated packets."""
        self.tick_count += 1
        if advance_real_clock:
            ts_iso = datetime.now(timezone.utc).isoformat()
        else:
            self._sim_clock += timedelta(seconds=self.dt_seconds)
            ts_iso = self._sim_clock.isoformat()

        packets: list[dict[str, Any]] = []
        for drone in self.drones.values():
            pkt = drone.step(self.dt_seconds, timestamp_iso=ts_iso)
            if pkt is not None:
                packets.append(pkt)
        return packets
