"""Simulator runtime control endpoints (start, stop, reset, status, scenario injection)."""

from __future__ import annotations

from fastapi import APIRouter, Body, HTTPException, Request

from ..schemas import ScenarioRequest

router = APIRouter(prefix="/api/simulator", tags=["simulator"])


@router.get("/status")
def simulator_status(request: Request):
    return request.app.state.sim_controller.status()


@router.post("/start")
def simulator_start(request: Request):
    return request.app.state.sim_controller.start()


@router.post("/stop")
def simulator_stop(request: Request):
    return request.app.state.sim_controller.stop()


@router.post("/reset")
def simulator_reset(request: Request):
    return request.app.state.sim_controller.reset()


@router.post("/scenario/{name}")
def simulator_inject_scenario(
    name: str,
    request: Request,
    body: ScenarioRequest | None = Body(default=None),
):
    drone_id = body.drone_id if body else None
    try:
        return request.app.state.sim_controller.inject_scenario(
            name,
            drone_id=drone_id,
            **(
                body.model_dump(exclude_none=True, exclude={"drone_id"}) if body else {}
            ),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
