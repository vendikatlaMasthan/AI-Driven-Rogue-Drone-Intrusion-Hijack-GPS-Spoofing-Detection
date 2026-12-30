"""Drone query endpoints (GET /api/drones, GET /api/drones/{drone_id})."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from ..models import DroneRecord
from ..services.drone_state import (
    get_drone_flight_path,
    get_drone_history,
    list_drones,
    recompute_security_states,
    serialize_drone,
)

router = APIRouter(prefix="/api", tags=["drones"])


@router.get("/drones")
def get_drones(request: Request):
    db_manager = request.app.state.db_manager
    with db_manager.SessionLocal() as db:
        return list_drones(db)


@router.get("/drones/{drone_id}")
def get_drone_detail(drone_id: str, request: Request):
    db_manager = request.app.state.db_manager
    with db_manager.SessionLocal() as db:
        recompute_security_states(db)
        db.commit()
        record = db.get(DroneRecord, drone_id)
        if record is None:
            raise HTTPException(status_code=404, detail=f"Drone '{drone_id}' not found")
        data = serialize_drone(record)
        data["flight_path"] = get_drone_flight_path(db, drone_id)
        data["telemetry_history"] = get_drone_history(db, drone_id)
        return data
