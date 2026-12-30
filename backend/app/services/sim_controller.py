"""Runtime controller wrapping BackgroundSimulator and syncing with DB + WebSocket."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from sqlalchemy import delete

from drone_simulator.simulator import BackgroundSimulator

from ..config import SCENARIO_ALIASES, SIM_TICK_SECONDS
from ..database import DatabaseManager
from ..models import AlertRecord, TelemetryRecord
from .broadcaster import WebSocketBroadcaster
from .drone_state import build_stats, list_drones, seed_baseline_drones
from .telemetry_service import TelemetryProcessor


class SimulatorController:
    """Starts stopped by default; API endpoints control start/stop/reset/scenario."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        processor: TelemetryProcessor,
        broadcaster: WebSocketBroadcaster,
        registry_path: Path,
        registry_drones: dict[str, dict[str, Any]],
        dt_seconds: float = SIM_TICK_SECONDS,
    ) -> None:
        self.db_manager = db_manager
        self.processor = processor
        self.broadcaster = broadcaster
        self.registry_drones = registry_drones
        self.sim = BackgroundSimulator(
            on_packet=self._handle_packet,
            registry_path=registry_path,
            dt_seconds=dt_seconds,
            seed=42,
        )

    def _handle_packet(self, packet: dict[str, Any]) -> None:
        self.processor.process_packet(
            packet, broadcast=True, sim_dt=self.sim.dt_seconds
        )

    def status(self) -> dict[str, Any]:
        return self.sim.status()

    def start(self) -> dict[str, Any]:
        self.sim.start()
        st = self.status()
        self.broadcaster.publish("status", st)
        return st

    def stop(self) -> dict[str, Any]:
        self.sim.stop()
        st = self.status()
        self.broadcaster.publish("status", st)
        return st

    def reset(self) -> dict[str, Any]:
        was_running = self.sim.is_running
        self.sim.stop()
        self.sim.reset()
        self.processor.reset_detectors()
        with self.db_manager.SessionLocal() as db:
            db.execute(delete(AlertRecord))
            db.execute(delete(TelemetryRecord))
            db.commit()
            seed_baseline_drones(db, self.registry_drones, overwrite=True)
            drones_data = list_drones(db)
            stats_data = build_stats(db)
        if was_running:
            self.sim.start()
        st = self.status()
        self.broadcaster.publish("drones", drones_data)
        self.broadcaster.publish("stats", stats_data)
        self.broadcaster.publish("status", st)
        return {"status": st, "drones": len(drones_data), "alerts": 0}

    def inject_scenario(
        self, name: str, drone_id: str | None = None, **options
    ) -> dict[str, Any]:
        canonical = SCENARIO_ALIASES.get(name.strip().lower())
        if canonical is None:
            valid_list = ", ".join(sorted(SCENARIO_ALIASES.keys()))
            raise ValueError(
                f"Unknown scenario '{name}'. Valid names/aliases: {valid_list}"
            )

        target, packets = self.sim.inject_scenario(
            canonical, drone_id=drone_id, **options
        )
        st = self.status()
        self.broadcaster.publish("status", st)
        return {
            "requested": name,
            "scenario": canonical,
            "target_drone_id": target,
            "packets_processed": len(packets),
            "status": st,
        }
