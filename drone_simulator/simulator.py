"""Background-thread simulator controller for runtime API start/stop/reset/inject."""

from __future__ import annotations

import logging
import threading
from datetime import datetime, timezone
from typing import Callable

from .config import DEFAULT_DT_SECONDS, DEFAULT_REGISTRY_PATH
from .fleet import DroneFleet

logger = logging.getLogger(__name__)


class BackgroundSimulator:
    """Runs DroneFleet in a daemon thread and invokes `on_packet` for each packet."""

    def __init__(
        self,
        on_packet: Callable[[dict], None] | None = None,
        registry_path=DEFAULT_REGISTRY_PATH,
        dt_seconds: float = DEFAULT_DT_SECONDS,
        seed: int = 42,
    ) -> None:
        self.dt_seconds = dt_seconds
        self.on_packet = on_packet
        self.fleet = DroneFleet(
            registry_path=registry_path, seed=seed, dt_seconds=dt_seconds
        )
        self._lock = threading.RLock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self.is_running: bool = False
        self.last_tick_at: str | None = None
        self.packets_emitted: int = 0
        self.active_scenario: dict[str, str | None] = {
            "name": "normal",
            "drone_id": None,
            "timestamp": None,
        }

    def start(self) -> None:
        with self._lock:
            if self.is_running and self._thread and self._thread.is_alive():
                return
            self._stop_event.clear()
            self.is_running = True
            self._thread = threading.Thread(
                target=self._run_loop, name="dronesoc-sim", daemon=True
            )
            self._thread.start()

    def stop(self) -> None:
        with self._lock:
            self.is_running = False
            self._stop_event.set()
            thread = self._thread
        if thread and thread.is_alive() and thread is not threading.current_thread():
            thread.join(timeout=2.5)

    def reset(self) -> None:
        with self._lock:
            self.fleet.reset(include_rogue_active=False)
            self.packets_emitted = 0
            self.last_tick_at = datetime.now(timezone.utc).isoformat()
            self.active_scenario = {
                "name": "normal",
                "drone_id": None,
                "timestamp": self.last_tick_at,
            }

    def inject_scenario(
        self, scenario_name: str, drone_id: str | None = None, **options
    ) -> tuple[str, list[dict]]:
        """Inject a scenario and immediately step one tick so the UI reacts instantly."""
        with self._lock:
            target = self.fleet.inject_scenario(
                scenario_name, drone_id=drone_id, **options
            )
            now_iso = datetime.now(timezone.utc).isoformat()
            self.active_scenario = {
                "name": scenario_name,
                "drone_id": target,
                "timestamp": now_iso,
            }
            packets = self.fleet.step(advance_real_clock=True)
            self.last_tick_at = now_iso
            self.packets_emitted += len(packets)

        if self.on_packet:
            for pkt in packets:
                try:
                    self.on_packet(pkt)
                except Exception:
                    logger.exception(
                        "Error processing injected packet for %s", pkt.get("drone_id")
                    )
        return target, packets

    def step_once(self) -> list[dict]:
        with self._lock:
            packets = self.fleet.step(advance_real_clock=True)
            self.last_tick_at = datetime.now(timezone.utc).isoformat()
            self.packets_emitted += len(packets)
        if self.on_packet:
            for pkt in packets:
                try:
                    self.on_packet(pkt)
                except Exception:
                    logger.exception(
                        "Error processing simulator packet for %s", pkt.get("drone_id")
                    )
        return packets

    def status(self) -> dict:
        with self._lock:
            return {
                "is_running": self.is_running,
                "tick_count": self.fleet.tick_count,
                "tick_interval_ms": int(self.dt_seconds * 1000),
                "packets_emitted": self.packets_emitted,
                "last_updated": self.last_tick_at
                or datetime.now(timezone.utc).isoformat(),
                "active_scenario": dict(self.active_scenario),
            }

    def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            self.step_once()
            self._stop_event.wait(self.dt_seconds)
