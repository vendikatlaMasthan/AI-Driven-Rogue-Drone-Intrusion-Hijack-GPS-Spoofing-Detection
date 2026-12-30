"""Telemetry ingestion endpoint (POST /api/telemetry)."""

from __future__ import annotations

from fastapi import APIRouter, Request

from ..schemas import TelemetryPacket

router = APIRouter(prefix="/api", tags=["telemetry"])


@router.post("/telemetry")
def ingest_telemetry(payload: TelemetryPacket, request: Request):
    """Validate telemetry (HTTP 422 on malformed packets), detect threats, store, and broadcast."""
    processor = request.app.state.processor
    result = processor.process_packet(payload.model_dump(), broadcast=True)
    return {
        "ok": True,
        "drone_id": result["drone"]["id"],
        "anomaly_score": result["anomaly_score"],
        "alerts_created": result["alerts_created"],
        "findings_count": result["findings_count"],
        "drone": result["drone"],
    }
