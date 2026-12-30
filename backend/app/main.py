"""FastAPI application entrypoint for DroneSOC (Phase D)."""

from __future__ import annotations

import asyncio
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from ai_engine.pipeline import DetectionPipeline
from ai_engine.predict import AnomalyDetector
from ai_engine.registry_check import load_registry_map

from .config import (
    CORS_ORIGINS,
    DEFAULT_DB_PATH,
    MODEL_PATH,
    REGISTRY_PATH,
    SIM_TICK_SECONDS,
)
from .database import DatabaseManager
from .routes import alerts, drones, reports, simulator, stats, telemetry, ws
from .services.broadcaster import WebSocketBroadcaster
from .services.drone_state import seed_baseline_drones
from .services.sim_controller import SimulatorController
from .services.telemetry_service import TelemetryProcessor


def create_app(
    db_path: Path | None = None,
    registry_path: Path | None = None,
    model_path: Path | None = None,
    sim_dt_seconds: float | None = None,
    *,
    px4_dir: Path | None = None,
    replay: Path | None = None,
    port: int = 14550,
) -> FastAPI:
    resolved_db = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
    resolved_reg = Path(registry_path) if registry_path is not None else REGISTRY_PATH
    resolved_model = Path(model_path) if model_path is not None else MODEL_PATH
    resolved_dt = (
        float(sim_dt_seconds) if sim_dt_seconds is not None else SIM_TICK_SECONDS
    )

    if px4_dir is not None:
        px4_dir.mkdir(exist_ok=True, parents=True)
        session = Path(tempfile.mkdtemp(prefix="flight-", dir=px4_dir))
        resolved_db = session / "flight.db"

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # 1) Initialize SQLite DB & tables
        db_manager = DatabaseManager(resolved_db)
        db_manager.init_tables()

        # 2) Load registry and seed baseline drones (preserving any existing state/alerts)
        registry_map = load_registry_map(resolved_reg)
        if px4_dir is None:
            with db_manager.SessionLocal() as db:
                seed_baseline_drones(db, registry_map, overwrite=False)

        # 3) Load or auto-train Isolation Forest model if missing
        anomaly_detector = AnomalyDetector(
            model_path=resolved_model,
            registry_path=resolved_reg,
            auto_train=True,
        )

        # 4) Single DetectionPipeline instance
        pipeline = DetectionPipeline(resolved_reg)

        # 5) WebSocket broadcaster bound to FastAPI event loop
        broadcaster = WebSocketBroadcaster()
        broadcaster.bind_loop(asyncio.get_running_loop())

        # 6) Shared telemetry processor + background simulator (stopped by default)
        processor = TelemetryProcessor(
            db_manager=db_manager,
            pipeline=pipeline,
            anomaly_detector=anomaly_detector,
            broadcaster=broadcaster,
        )
        sim_controller = SimulatorController(
            db_manager=db_manager,
            processor=processor,
            broadcaster=broadcaster,
            registry_path=resolved_reg,
            registry_drones=registry_map,
            dt_seconds=resolved_dt,
        )

        if px4_dir is not None:
            from px4_lab.controller import Observer

            sim_controller = Observer(processor, session, replay, port)
            app.state.observation_file = session / "observations.csv"

        app.state.db_manager = db_manager
        app.state.registry_map = registry_map
        app.state.pipeline = pipeline
        app.state.anomaly_detector = anomaly_detector
        app.state.broadcaster = broadcaster
        app.state.processor = processor
        app.state.sim_controller = sim_controller

        try:
            yield
        finally:
            if px4_dir is not None:
                sim_controller.close()
            else:
                sim_controller.stop()
            await broadcaster.shutdown()
            db_manager.dispose()

    app = FastAPI(
        title="DroneSOC API",
        version="1.0.0",
        description=(
            "Defensive simulated drone intrusion, GPS spoofing, and control hijack "
            "detection backend (FastAPI + SQLite + WebSocket + Isolation Forest)."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health", tags=["health"])
    def health(request: Request):
        sim_st = request.app.state.sim_controller.status()
        model_loaded = bool(request.app.state.anomaly_detector.loaded)
        return {
            "status": "ok",
            "service": "dronesoc-backend",
            "model_loaded": model_loaded,
            "simulator_running": sim_st["is_running"],
        }

    @app.get("/api/gps/{drone_id}/residuals")
    def gps_history(drone_id: str, request: Request):
        return request.app.state.processor.gps_history(drone_id)

    if px4_dir is None:
        app.include_router(telemetry.router)
    else:
        from fastapi.responses import FileResponse

        @app.get("/api/px4/export.csv")
        def flight_csv(request: Request):
            return FileResponse(
                request.app.state.observation_file,
                media_type="text/csv",
                filename="observations.csv",
            )

    app.include_router(drones.router)
    app.include_router(alerts.router)
    app.include_router(stats.router)
    app.include_router(reports.router)
    app.include_router(simulator.router)
    app.include_router(ws.router)

    return app


app = create_app()
