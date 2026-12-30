"""Alert listing, filtering, and status transition endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request

from ..models import AlertRecord
from ..schemas import AlertPatchRequest
from ..services.alert_engine import list_alerts, serialize_alert
from ..services.drone_state import build_stats, list_drones, recompute_security_states

router = APIRouter(prefix="/api", tags=["alerts"])


@router.get("/alerts")
def get_alerts(
    request: Request,
    severity: str | None = Query(default=None),
    status: str | None = Query(default=None),
    type: str | None = Query(default=None),
):
    db_manager = request.app.state.db_manager
    with db_manager.SessionLocal() as db:
        return list_alerts(db, severity=severity, status=status, alert_type=type)


@router.patch("/alerts/{alert_id}")
def patch_alert_status(alert_id: str, body: AlertPatchRequest, request: Request):
    db_manager = request.app.state.db_manager
    broadcaster = request.app.state.broadcaster
    with db_manager.SessionLocal() as db:
        record = db.get(AlertRecord, alert_id)
        if record is None:
            raise HTTPException(status_code=404, detail=f"Alert '{alert_id}' not found")
        record.status = body.status
        db.flush()
        recompute_security_states(db)
        db.commit()
        updated = serialize_alert(record)
        drones_snapshot = list_drones(db)
        stats_snapshot = build_stats(db)

    broadcaster.publish("alert_update", updated)
    broadcaster.publish("drones", drones_snapshot)
    broadcaster.publish("stats", stats_snapshot)
    return updated
