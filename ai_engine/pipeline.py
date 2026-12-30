"""Ordered detection pipeline: Registry -> Control Auth -> GPS Check -> Link/Speed Check.

NEVER reads gps.hdop, gps.satellites, or packet["truth"].
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .control_auth import ControlAuthChecker
from .gps_check import GPSSpoofChecker
from .link_check import LinkAndSpeedChecker
from .registry_check import RegistryChecker, load_registry_map


class DetectionPipeline:
    """Runs all rule-based detectors in order on a single telemetry packet."""

    def __init__(self, registry_path: str | Path) -> None:
        self.registry_path = Path(registry_path)
        self.registry = load_registry_map(self.registry_path)
        self.registry_checker = RegistryChecker(self.registry)
        self.control_checker = ControlAuthChecker()
        self.gps_checker = GPSSpoofChecker()
        self.link_checker = LinkAndSpeedChecker()

    def reset(self) -> None:
        self.control_checker.reset()
        self.gps_checker.reset()
        self.link_checker.reset()

    def _sanitize_for_detectors(self, packet: dict[str, Any]) -> dict[str, Any]:
        """Strip forbidden fields (truth, gps.hdop, gps.satellites) before detection."""
        gps_raw = packet.get("gps")
        gps_clean = (
            {k: v for k, v in gps_raw.items() if k not in ("hdop", "satellites")}
            if isinstance(gps_raw, dict)
            else gps_raw
        )
        clean = {k: v for k, v in packet.items() if k != "truth"}
        if isinstance(gps_raw, dict):
            clean["gps"] = gps_clean
        return clean

    def process(self, packet: dict[str, Any], sim_dt=None) -> list[dict[str, Any]]:
        """Process one telemetry packet and return a list of structured findings."""
        clean = self._sanitize_for_detectors(packet)
        findings: list[dict[str, Any]] = []

        # 1) Registry check
        entry, reg_finding = self.registry_checker.check(clean)
        if reg_finding is not None or entry is None:
            if reg_finding is not None:
                findings.append(reg_finding)
            return findings

        # 2) Control auth / replay check
        auth_finding = self.control_checker.check(clean, entry)
        if auth_finding is not None:
            findings.append(auth_finding)

        # 3) GPS spoofing check (jump + rolling drift)
        gps_packet = clean
        if sim_dt is not None:
            # Injecting advances physics one tick even if wall time barely changes.
            from datetime import datetime, timezone

            tick = clean["telemetry_seq"] * sim_dt
            gps_packet = dict(
                clean,
                timestamp=datetime.fromtimestamp(tick, timezone.utc).isoformat(),
                display_time=clean["timestamp"],
            )
        gps_finding = self.gps_checker.check(gps_packet, entry)
        if gps_finding is not None:
            findings.append(gps_finding)

        # 4) Link quality (comm loss) & abnormal speed checks
        findings.extend(self.link_checker.check(clean, entry))

        return findings
