"""Link-quality (Communication Loss) and overspeed (Abnormal Speed) checks."""

from __future__ import annotations

from typing import Any


class LinkAndSpeedChecker:
    """Checks weak RF signal / telemetry_seq gaps and speed above registered max."""

    def __init__(self, weak_signal_threshold_dbm: float = -85.0) -> None:
        self.weak_signal_threshold_dbm = weak_signal_threshold_dbm
        self._last_telemetry_seq: dict[str, int] = {}

    def reset(self) -> None:
        self._last_telemetry_seq.clear()

    def check(
        self,
        packet: dict[str, Any],
        registry_entry: dict[str, Any],
    ) -> list[dict[str, Any]]:
        findings: list[dict[str, Any]] = []
        drone_id = str(packet.get("drone_id", ""))

        # 1) Weak signal and/or telemetry sequence gap -> Communication Loss (Medium)
        signal_dbm = packet.get("signal_dbm")
        seq = packet.get("telemetry_seq")
        packet_gap = 0
        expected_seq = None
        if isinstance(seq, int) and not isinstance(seq, bool):
            prev_seq = self._last_telemetry_seq.get(drone_id)
            if prev_seq is not None and seq > prev_seq + 1:
                packet_gap = seq - prev_seq - 1
                expected_seq = prev_seq + 1
            if prev_seq is None or seq > prev_seq:
                self._last_telemetry_seq[drone_id] = seq

        weak_signal = signal_dbm is not None and float(signal_dbm) < self.weak_signal_threshold_dbm
        if weak_signal or packet_gap > 0:
            reasons = []
            if weak_signal:
                reasons.append(f"weak signal {float(signal_dbm):.1f} dBm")
            if packet_gap > 0:
                reasons.append(f"{packet_gap} dropped telemetry packet(s)")
            findings.append(
                {
                    "type": "Communication Loss",
                    "droneId": drone_id,
                    "severity": "Medium",
                    "description": f"RF link degradation on {drone_id}: {', '.join(reasons)}.",
                    "evidence": {
                        "signal_dbm": round(float(signal_dbm), 1) if signal_dbm is not None else None,
                        "threshold_dbm": self.weak_signal_threshold_dbm,
                        "packet_gap": packet_gap,
                        "expected_seq": expected_seq,
                        "received_seq": seq,
                    },
                }
            )

        # 2) Speed above registered max -> Abnormal Speed (Medium)
        speed_mps = packet.get("speed_mps")
        max_speed_mps = float(registry_entry.get("max_speed_mps", 20.0))
        if speed_mps is not None and float(speed_mps) > max_speed_mps:
            spd = float(speed_mps)
            findings.append(
                {
                    "type": "Abnormal Speed",
                    "droneId": drone_id,
                    "severity": "Medium",
                    "description": (
                        f"{drone_id} speed {spd:.1f} m/s exceeds registered limit "
                        f"({max_speed_mps:.1f} m/s)."
                    ),
                    "evidence": {
                        "speed_mps": round(spd, 2),
                        "max_speed_mps": max_speed_mps,
                        "excess_mps": round(spd - max_speed_mps, 2),
                    },
                }
            )

        return findings
