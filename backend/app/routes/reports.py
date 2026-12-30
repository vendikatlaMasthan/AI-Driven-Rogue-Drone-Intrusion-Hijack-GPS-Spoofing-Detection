"""Reports summary endpoint (GET /api/reports/summary)."""

from __future__ import annotations

from fastapi import APIRouter, Request

from ..services.drone_state import build_reports_summary, recompute_security_states

router = APIRouter(prefix="/api", tags=["reports"])


@router.get("/reports/summary")
def get_reports_summary(request: Request):
    db_manager = request.app.state.db_manager
    with db_manager.SessionLocal() as db:
        recompute_security_states(db)
        db.commit()
        return build_reports_summary(db)
