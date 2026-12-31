"""Exercise a fresh headless X500 on a dedicated Linux test host with Docker."""

import csv
import io
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import httpx

from .ground_station import GroundStation

IMAGE = "px4io/px4-sitl-gazebo:v1.18.0"
BIN = "/opt/px4-gazebo/bin/px4-"


def wait_for(check, reason, timeout=90):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        try:
            if check():
                print(reason, flush=True)
                return
        except httpx.ConnectError:
            pass
        time.sleep(1)
    raise RuntimeError("Timed out waiting for " + reason)


def run():
    if sys.platform != "linux":
        raise SystemExit("Run on a dedicated Linux Docker host")
    subprocess.run(["docker", "pull", IMAGE], check=True)
    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "px4_lab.app:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8107",
            "--no-access-log",
        ],
        env=dict(os.environ, DRONESOC_ULOG=""),
    )
    station = GroundStation()
    dashboard = None
    cid = None
    api = httpx.Client(base_url="http://127.0.0.1:8107/api", trust_env=False)

    def rows():
        return list(
            csv.DictReader(
                io.StringIO(api.get("/px4/export.csv").raise_for_status().text)
            )
        )

    def command(action):
        subprocess.run(
            ["docker", "exec", cid, BIN + "commander", action], timeout=15, check=True
        )

    try:
        wait_for(
            lambda: (
                server.poll() is None
                and api.get("/simulator/status").json()["source"] == "MAVLink loopback"
            ),
            "observer ready",
            30,
        )
        cid = subprocess.check_output(
            [
                "docker",
                "run",
                "--detach",
                "--network",
                "host",
                "-e",
                "HEADLESS=1",
                "-e",
                "PX4_SIM_MODEL=gz_x500",
                "--entrypoint",
                "/usr/bin/px4-gazebo",
                IMAGE,
                "-d",
            ],
            text=True,
        ).strip()
        station.start()
        wait_for(station.connected, "PX4 status link", 45)
        wait_for(
            lambda: len(rows()) >= 6 and rows()[-1]["landed"] == "1",
            "ground telemetry",
            120,
        )
        if not station.connected():
            raise RuntimeError("No current PX4 status")
        command("takeoff")
        wait_for(
            lambda: any(
                r["landed"] == "2" and float(r["relative_m"]) > 1 for r in rows()
            ),
            "airborne above 1 m",
        )
        if os.getenv("DRONESOC_BROWSER_TEST") == "1":
            from .browser_check import Dashboard

            dashboard = Dashboard()
            dashboard.airborne()
        for case, expected in [
            ("unknown_drone", "Rogue/Unknown Drone"),
            ("unauthorized_control", "Unauthorized Controller"),
            ("gps_spoof_jump", "GPS Spoofing"),
        ]:
            api.post("/simulator/scenario/" + case).raise_for_status()
            wait_for(
                lambda case=case, expected=expected: any(
                    r["landed"] == "2"
                    and r["scenario"] == case
                    and expected in r["findings"]
                    for r in rows()
                ),
                expected,
                20,
            )
            if dashboard:
                dashboard.alert(expected)
        if dashboard:
            dashboard.verify()
        command("land")
        wait_for(
            lambda: (
                rows()[-1]["landed"] == "1" and abs(float(rows()[-1]["relative_m"])) < 1
            ),
            "landed",
        )
        recorded = rows()
        jump = next(
            i for i, r in enumerate(recorded) if r["scenario"] == "gps_spoof_jump"
        )
        recovery = recorded[jump + 1 :]
        if not recovery or any("GPS Spoofing" in r["findings"] for r in recovery):
            raise RuntimeError("GPS follow-up findings after the single jump")
        print("Clean recovery samples", len(recovery), flush=True)
        alerts = api.get("/alerts").raise_for_status().json()
        assert {"GPS Spoofing", "Rogue/Unknown Drone", "Unauthorized Controller"} <= {
            a["type"] for a in alerts
        }
        print(
            json.dumps(
                {
                    "samples": len(rows()),
                    "max_relative_m": max(float(r["relative_m"]) for r in rows()),
                    "alerts": [a["type"] for a in alerts],
                }
            )
        )
    finally:
        api.close()
        if cid:
            if station.thread.ident is not None:
                station.close()
            with Path("flights/gazebo.log").open("w") as out:
                subprocess.run(
                    ["docker", "logs", cid],
                    check=False,
                    stdout=out,
                    stderr=subprocess.STDOUT,
                )
            subprocess.run(["docker", "rm", "-f", cid], check=False)
        server.terminate()
        server.wait(timeout=15)
        if dashboard:
            dashboard.close()
        if Path("flights/gazebo.log").exists():
            print(Path("flights/gazebo.log").read_text(errors="replace")[-2200:])


if __name__ == "__main__":
    run()
