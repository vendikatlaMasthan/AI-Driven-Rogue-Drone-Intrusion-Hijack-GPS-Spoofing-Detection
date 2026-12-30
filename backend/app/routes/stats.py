"""Dashboard stats endpoint (GET /api/stats)."""

from __future__ import annotations

from fastapi import APIRouter, Request

from ..services.drone_state import build_stats, recompute_security_states

router = APIRouter(prefix="/api", tags=["stats"])


@router.get("/stats")
def get_stats(request: Request):
    db_manager = request.app.state.db_manager
    with db_manager.SessionLocal() as db:
        recompute_security_states(db)
        db.commit()
        return build_stats(db)
