"""WebSocket endpoint (/ws) delivering initial snapshot and live push events."""

from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from ..services.alert_engine import list_alerts
from ..services.drone_state import build_flight_paths_map, build_stats, list_drones

router = APIRouter(tags=["websocket"])


@router.websocket("/ws")
async def websocket_stream(ws: WebSocket):
    broadcaster = ws.app.state.broadcaster
    db_manager = ws.app.state.db_manager
    sim_controller = ws.app.state.sim_controller

    await broadcaster.connect(ws)
    try:
        # Send full snapshot immediately on connect
        with db_manager.SessionLocal() as db:
            drones_data = list_drones(db)
            alerts_data = list_alerts(db)
            stats_data = build_stats(db)
            paths_data = build_flight_paths_map(db)
        status_data = sim_controller.status()

        await ws.send_json({"type": "drones", "data": drones_data})
        await ws.send_json({"type": "alerts_snapshot", "data": alerts_data})
        await ws.send_json({"type": "flight_paths", "data": paths_data})
        await ws.send_json({"type": "stats", "data": stats_data})
        await ws.send_json({"type": "status", "data": status_data})

        # Keep socket alive until client disconnects
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        broadcaster.disconnect(ws)
    except Exception:
        broadcaster.disconnect(ws)
