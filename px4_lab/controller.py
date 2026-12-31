"""Single-source observation session. Faults affect a local analysis copy only."""

import csv
import logging
import threading
from datetime import datetime, timezone
from math import hypot
from pathlib import Path

from .reader import Observation, Stream, ulog_rows

CASES = {"normal", "unknown_drone", "gps_spoof_jump", "unauthorized_control"}


def packet(obs, seq, scenario, timestamp):
    return {
        "drone_id": "PX4-UNKNOWN" if scenario == "unknown_drone" else "DRN-001",
        "timestamp": timestamp,
        "telemetry_seq": seq,
        "gps": {"lat": obs.lat, "lon": obs.lon, "alt_m": obs.msl_m},
        "imu": {"vel_north": obs.north_mps, "vel_east": obs.east_mps},
        "speed_mps": hypot(obs.north_mps, obs.east_mps),
        "heading_deg": obs.heading_deg,
        "battery_pct": obs.battery_pct,
        "signal_dbm": None,
        "command": {"controller_id": "TEST-UNLISTED"}
        if scenario == "unauthorized_control"
        else {},
        "source_seconds": obs.seconds,
        "relative_m": obs.relative_m,
        "scenario": scenario,
    }


def inspect(pipeline, p):
    """Use the detector's measurement clock, while storage uses receipt time."""
    entry, unknown = pipeline.registry_checker.check(p)
    if unknown:
        return [unknown]
    findings = []
    if p["command"]:
        auth = pipeline.control_checker.check(p, entry)
        if auth:
            findings.append(auth)
    analysis = dict(
        p,
        timestamp=datetime.fromtimestamp(p["source_seconds"], timezone.utc).isoformat(),
        display_time=p["timestamp"],
    )
    if p["scenario"] == "gps_spoof_jump":
        analysis["gps"] = dict(
            p["gps"], lat=p["gps"]["lat"] + (0.001 if p["gps"]["lat"] < 89 else -0.001)
        )
    gps = pipeline.gps_checker.check_observation(analysis, entry)
    if gps:
        findings.append(gps)
    return findings


class Observer:
    def __init__(self, processor, folder, replay=None, port=14550):
        self.processor = processor
        self.folder = Path(folder)
        self.replay = replay
        self.source = "ULog replay" if replay else "MAVLink loopback"
        self.pending = "normal"
        self.count = 0
        self.error = None
        self.running = True
        self.done = False
        self.lock = threading.RLock()
        self.exit = threading.Event()
        self.rows = iter(ulog_rows(replay)) if replay else None
        self.stream = None if replay else Stream(port)
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def status(self):
        return {
            "is_running": self.running,
            "tick_count": self.count,
            "packets_emitted": self.count,
            "tick_interval_ms": 2000,
            "active_scenario": {"name": self.pending},
            "source": self.source,
            "finished": self.done,
            "error": self.error,
        }

    def start(self):
        if not self.done:
            self.running = True
        return self.status()

    def stop(self):
        self.running = False
        return self.status()

    def close(self):
        self.exit.set()
        self.thread.join()
        if self.stream:
            self.stream.close()

    def reset(self):
        with self.lock:
            self.pending = "normal"
            self.processor.reset_detectors()
            return {"status": self.status(), "retained_history": True}

    def inject_scenario(self, name, **kwargs):
        with self.lock:
            if name not in CASES:
                raise ValueError(
                    "Choose rogue, unauthorized, GPS jump or normal in PX4 mode"
                )
            if not self.running or not self.count:
                raise ValueError("Wait for active PX4 telemetry")
            if name != "normal" and self.pending != "normal":
                raise ValueError("Previous check still queued")
            self.pending = name
            return {
                "scenario": name,
                "target_drone_id": "PX4-UNKNOWN"
                if name == "unknown_drone"
                else "DRN-001",
                "queued": True,
                "status": self.status(),
            }

    def run(self):
        try:
            with (self.folder / "observations.csv").open("x", newline="") as f:
                writer = csv.DictWriter(
                    f,
                    fieldnames=[
                        "source",
                        "received_utc",
                        *Observation.__annotations__,
                        "scenario",
                        "findings",
                    ],
                )
                writer.writeheader()
                while not self.exit.is_set():
                    if not self.running and self.rows is not None:
                        self.exit.wait(0.2)
                        continue
                    if self.rows is not None:
                        obs = next(self.rows, None)
                        if obs is None:
                            break
                    else:
                        obs = self.stream.read()
                    if obs is None or not self.running:
                        continue
                    if obs.battery_pct is None:
                        raise ValueError("Dashboard replay requires battery_status")
                    with self.lock:
                        case = self.pending
                        stamp = datetime.now(timezone.utc).isoformat()
                        p = packet(obs, self.count + 1, case, stamp)
                        p["source"] = self.source
                        result = self.processor.process_packet(p, observed=True)
                        writer.writerow(
                            dict(
                                source=self.source,
                                received_utc=stamp,
                                **vars(obs),
                                scenario=case,
                                findings="|".join(result["observed_types"]),
                            )
                        )
                        f.flush()
                        self.count += 1
                        self.pending = "normal"
                    if self.rows is not None:
                        self.exit.wait(2)
        except Exception as exc:
            self.error = str(exc)
            logging.getLogger(__name__).exception("PX4 observation stopped")
        finally:
            self.done = True
            self.running = False
            self.processor.broadcaster.publish("status", self.status())
