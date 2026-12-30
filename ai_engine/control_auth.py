"""Command authentication and replay-attack detection (HMAC-SHA256)."""

from __future__ import annotations

from typing import Any

from drone_simulator.security import verify_command_signature


class ControlAuthChecker:
    """Validates controller authorization, HMAC-SHA256 signature, and command sequence."""

    def __init__(self) -> None:
        self._last_sequence: dict[str, int] = {}

    def reset(self) -> None:
        self._last_sequence.clear()

    def check(
        self,
        packet: dict[str, Any],
        registry_entry: dict[str, Any],
    ) -> dict[str, Any] | None:
        """Inspect packet['command'] for Unauthorized Controller or Replay Attack."""
        drone_id = str(packet.get("drone_id", ""))
        cmd = packet.get("command") or {}

        controller_id = str(cmd.get("controller_id", ""))
        sequence = cmd.get("sequence")
        command_type = str(cmd.get("command_type", ""))
        timestamp = str(cmd.get("timestamp", ""))
        signature = str(cmd.get("signature", ""))

        authorized = registry_entry.get("authorized_controllers", [])
        secrets = registry_entry.get("controller_secrets", {})

        # 1) Missing or unauthorized controller ID
        if not controller_id or controller_id not in authorized:
            return {
                "type": "Unauthorized Controller",
                "droneId": drone_id,
                "severity": "High",
                "description": (
                    f"Command received for {drone_id} from unauthorized controller "
                    f"'{controller_id or 'MISSING'}'."
                ),
                "evidence": {
                    "reason": "unauthorized_controller",
                    "controller_id": controller_id,
                    "authorized_controllers": list(authorized),
                    "command_type": command_type,
                    "sequence": sequence,
                },
            }

        # 2) Cryptographic HMAC-SHA256 signature verification (constant-time)
        secret = secrets.get(controller_id, "")
        if not isinstance(sequence, int) or isinstance(sequence, bool):
            return {
                "type": "Unauthorized Controller",
                "droneId": drone_id,
                "severity": "High",
                "description": f"Malformed command sequence on {drone_id} from {controller_id}.",
                "evidence": {
                    "reason": "invalid_sequence_type",
                    "controller_id": controller_id,
                    "sequence": sequence,
                },
            }

        sig_ok = verify_command_signature(
            secret=secret,
            drone_id=drone_id,
            controller_id=controller_id,
            sequence=sequence,
            command_type=command_type,
            timestamp=timestamp,
            signature=signature,
        )
        if not sig_ok:
            return {
                "type": "Unauthorized Controller",
                "droneId": drone_id,
                "severity": "High",
                "description": (
                    f"Invalid HMAC-SHA256 command signature on {drone_id} claimed by {controller_id}."
                ),
                "evidence": {
                    "reason": "invalid_hmac_signature",
                    "controller_id": controller_id,
                    "command_type": command_type,
                    "sequence": sequence,
                    "signature_prefix": signature[:12] if signature else "",
                },
            }

        # 3) Strictly increasing command sequence (valid signature + old/repeated seq -> Replay)
        last_seq = self._last_sequence.get(drone_id)
        if last_seq is not None and sequence <= last_seq:
            return {
                "type": "Replay Attack",
                "droneId": drone_id,
                "severity": "High",
                "description": (
                    f"Replayed command detected on {drone_id}: sequence {sequence} "
                    f"is not greater than last accepted sequence {last_seq}."
                ),
                "evidence": {
                    "reason": "replayed_sequence",
                    "controller_id": controller_id,
                    "received_sequence": sequence,
                    "last_accepted_sequence": last_seq,
                    "sequence_delta": sequence - last_seq,
                    "command_type": command_type,
                },
            }

        self._last_sequence[drone_id] = sequence
        return None
