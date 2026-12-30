"""HMAC-SHA256 command authentication helpers (demo-only local verification)."""

import hashlib
import hmac


def canonical_command_payload(
    drone_id: str,
    controller_id: str,
    sequence: int,
    command_type: str,
    timestamp: str,
) -> str:
    """Build the canonical string signed by HMAC-SHA256."""
    return f"{drone_id}|{controller_id}|{sequence}|{command_type}|{timestamp}"


def sign_command(
    secret: str,
    drone_id: str,
    controller_id: str,
    sequence: int,
    command_type: str,
    timestamp: str,
) -> str:
    """Compute hex-encoded HMAC-SHA256 signature for a simulated command."""
    payload = canonical_command_payload(
        drone_id=drone_id,
        controller_id=controller_id,
        sequence=sequence,
        command_type=command_type,
        timestamp=timestamp,
    )
    return hmac.new(
        secret.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def verify_command_signature(
    secret: str,
    drone_id: str,
    controller_id: str,
    sequence: int,
    command_type: str,
    timestamp: str,
    signature: str,
) -> bool:
    """Constant-time verification of a simulated command HMAC-SHA256 signature."""
    if not secret or not signature:
        return False
    expected = sign_command(
        secret=secret,
        drone_id=drone_id,
        controller_id=controller_id,
        sequence=sequence,
        command_type=command_type,
        timestamp=timestamp,
    )
    return hmac.compare_digest(expected, signature)
