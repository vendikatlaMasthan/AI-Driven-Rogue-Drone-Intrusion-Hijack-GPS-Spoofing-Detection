# DroneSOC single-aircraft lab

The original seven-aircraft simulator remains the default. Run only one backend at a time. The observer uses the existing React pages, SQLite, WebSocket, alert lifecycle and GPS detector. Each start writes a new directory under `flights/`. No physical aircraft, API key or transmitted MAVLink commands are required.


## Verified X500 run

[GitHub Actions 52888076644](https://github.com/vendikatlaMasthan/AI-Driven-Rogue-Drone-Intrusion-Hijack-GPS-Spoofing-Detection/actions/runs/52888076644) passed on Ubuntu 24.04 with the PX4 v1.18.0 Gazebo image. The [flight CSV](observations.csv) has 22 samples over 42 seconds. The [simulator log](gazebo.log) records model x500_0, arming, takeoff and landing. The maximum sampled height was 2.478 m above home. The final reading was −0.020 m, with landed state 1.

| Elapsed seconds | Observation | Relative height |
|---:|---|---:|
| 20 | Airborne after takeoff | 2.102 m |
| 30 | Unknown ID detected | 2.456 m |
| 32 | Unlisted controller detected | 2.478 m |
| 34 | GPS jump detected | 2.466 m |
| 42 | On ground after landing | −0.020 m |

During hover Chrome verified the monitoring page and all three alert types on the existing Alerts page. The browser test intentionally uses the offline map grid. The [run archive](https://github.com/vendikatlaMasthan/AI-Driven-Rogue-Drone-Intrusion-Hijack-GPS-Spoofing-Detection/actions/runs/52888076644/artifacts/18297773160) includes the [monitor](monitor.png) and [alert](alerts.png) screenshots. Its SHA-256 is 9924d4de1512df1b841c991f51e3eeff76e2578bea8558d6ae360cceb050e31a.

Four subsequent samples (36–42 s) still showed GPS findings after the one-sample test. Deduplication kept a single GPS alert. Do not interpret the three unique alerts as three anomalous packets. The instrumented flight ended before recovery could be measured. Reprocessing the original measurements with all test inputs removed produced zero findings.

The automatic test runs a status-only ground station on the dedicated SITL host's second loopback link (14540/14580). It waits for a PX4 heartbeat before announcing its presence. The separate passive receiver remains on 14550. Normal arming checks remain enabled. For manual interactive flights a compatible simulation GCS is required on the other link, without taking port 14550 from DroneSOC.

The [private replay](https://dronesoc-px4-replay.blitheloon262144.chatgpt.site) shows this recording and the screenshots. It does not host the simulator or Python services. To rebuild the page locally, copy observations.csv, monitor.png and alerts.png from the run archive into flights/, generate the Iris demo below and copy flights/preview.html to flights/iris.html. Then run `python -m px4_lab.x500_report flights/observations.csv` and open flights/index.html.

## Run the recorded demonstration on macOS

From the repository root, use Python 3.12 and Node 22 or 24. In Terminal 1 run

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m px4_lab.compare --sample
DRONESOC_ULOG=flights/sitl.ulg python -m uvicorn px4_lab.app:app --host 127.0.0.1 --port 8000
```

In Terminal 2 at the same project folder run

```bash
npm ci
npm run dev -- --port 5173 --strictPort
```

Visit [Live Monitoring](http://127.0.0.1:5173/#/monitoring). Look for **ULog replay** and DRN-001. Replay starts with the server, lasts about 22 seconds and stops. Restart Terminal 1's last command to repeat with the browser already open. The standalone version is easier to present. In a terminal with the virtual environment activated run

```bash
python -m px4_lab.replay
open flights/preview.html
```

That file is self-contained and uses the same recorded flight with precomputed checks. Choose an event or drag the timeline. The height chart uses negative local NED z, which can go slightly below zero. The dashboard shows GPS altitude above mean sea level instead.

## Live Linux test

Use a dedicated Ubuntu 24.04 Docker host with an unused UDP 14550, no physical vehicle or ground station, and the same Python setup. From the repository root run

```bash
python -m px4_lab.flight
```

The test launches its own loopback observer on HTTP 8107 and the [PX4 prebuilt Gazebo image](https://docs.px4.io/main/en/simulation/px4_sitl_prebuilt_packages) with X500 in headless mode. It checks landed status, requests takeoff through the simulator container's local commander, waits for airborne status above one metre, runs three analysis checks during hover and requests landing. It requires landed status within one metre of home height. No waypoint navigation or physical flight is tested. It removes its own container and stops its observer. GitHub Actions archives the session CSV and Gazebo log.

For an interactive session instead, start the dashboard as above, run the observer on port 8000 without DRONESOC_ULOG and start a separate simulator in another terminal on that same Linux host.

```bash
python -m uvicorn px4_lab.app:app --host 127.0.0.1 --port 8000
```

```bash
docker run --rm -it --network host -e HEADLESS=1 -e PX4_SIM_MODEL=gz_x500 --entrypoint /usr/bin/px4-gazebo px4io/px4-sitl-gazebo:v1.18.0
```

Use the simulator's own PX4 shell for the virtual flight. In the dashboard select rogue, unauthorized control or GPS jump one at a time after the first observation. Other simulation cases belong to the original backend. Pause stops observation only. Reset clears detector memory and queued checks, preserving recorded history. [Export CSV](http://127.0.0.1:8000/api/px4/export.csv) while the interactive server is running. The local files remain after exit. Use a Linux runner for the automated flight. Apple Silicon and Docker Desktop networking have not been validated.

## Measurement contract

* The receiver reads MAVLink source 1, component 1 on 127.0.0.1 only. It requires a 3D GPS_RAW_INT fix, LOCAL_POSITION_NED velocity, GLOBAL_POSITION_INT time, heading and relative altitude, and SYS_STATUS battery. EXTENDED_SYS_STATE provides landed state when available. Samples are at least two seconds apart. Stale, duplicate and invalid measurements are skipped. Restart after a simulator clock reset.
* The GPS model uses PX4 local velocity through the existing velocity input. It may already incorporate GPS. It is not raw IMU data. No independent barometer or compass is inferred. RSSI and the incompatible Isolation Forest score remain null. The existing GPS classifier and its consistency, Kalman and CUSUM layers run on measurable features. Check [the API](http://127.0.0.1:8000/api/simulator/status) for source, count, completion and errors.
* Unknown identity substitutes an unregistered ID for one observation. The controller check supplies an unlisted test ID to the existing allowlist. Passive telemetry does not establish who sent a flight command. The GPS test changes latitude on the analysis copy only. The original observed coordinates stay in the CSV. No test modifies simulator state or transmits security test traffic. The filter can flag recovery samples after a jump. Finding counts precede alert deduplication.
* CSV fields include receipt UTC, source seconds, degrees, GPS MSL metres, north/east metres per second, heading degrees, battery percent, relative metres, landed state (1 ground, 2 airborne), test case and findings. ULog timestamps and live boot clocks have different origins. Blank fields are unavailable. The CSV can include sensitive locations. Raw ULogs and session folders stay out of Git.

## Reproduce the comparison

Run `python -m px4_lab.compare` for the X500 CSV and two checksum-verified logs and `python -m pytest -q` for tests. See the [machine-readable results](../../reports/px4_comparison.json) and [source code](../../px4_lab/compare.py). The comparison uses raw GPS and the latest preceding valid local velocity within 0.5 seconds. It does not need battery data.

| Original recording | Samples | Scored intervals | Median GPS residual | 95th percentile | Alerts |
|---|---:|---:|---:|---:|---:|
| [Gazebo X500 raw measurements](observations.csv) | 22 | 21 | 0.042 m | 0.070 m | 0 |
| [PX4 SITL Iris fixture](https://github.com/PX4/pyulog/tree/main/test) | 11 | 10 | 0.040 m | 0.065 m | 0 |
| [AMOVLAB Flycore flight](https://review.px4.io/plot_app?log=60f0a65f-fea3-46cc-b8db-23ac20adb24c) | 97 | 96 | 0.336 m | 0.986 m | 0 |

The last log is a public hardware flight report, without verified attack labels. It has greater measurement disagreement. All three recordings contained ground, airborne and ground observations. All three individual tests triggered the intended finding at the midpoint on separate copies of all three recordings. These nine constructed checks cannot estimate real attack recall, precision or reliability. The simulated fixture is an existing Iris recording, separate from the X500 test.

## Evidence

[Python tests](pytest.txt) · [Production build](build.txt) · [Browser walkthrough](browser.txt) · [Short dashboard replay capture](replay.csv) · [Local launch excerpt](local-start.txt)

The browser walkthrough used the ULog replay and the built frontend. One marker appeared before the test identity was introduced. All three scenario requests returned 200 and the GPS chart rendered without uncaught page errors. The integration test also verifies MAVLink wire fixtures over UDP, alert delivery over WebSocket, SQLite state and CSV values. A local Ubuntu image on a restricted Debian host could not start the PX4 daemon because AF_UNIX sockets were unavailable. The Linux GitHub runner completed the X500 test above.

## Recorded dashboard and isolated GPS jump recovery

The archived observations above retain the original detector output, including four follow-up GPS findings. The PX4 adapter now saves estimator state before a jump. When the very next fix agrees with the prior motion within 5 metres and the gap from the trusted fix is at most 6 seconds, it resumes from that state. It preserves the initial alert and chart history. These limits suit this short hover test. Validate them again for other speeds and sampling rates.

Run `python -m px4_lab.dashboard` from the repository root to regenerate the replay using the current detector and the original measurements. Build with `VITE_X500_REPLAY=1 npm run build -- --base ./ --outDir dist-replay` and serve with `python -m http.server 4173 --bind 127.0.0.1 --directory dist-replay`. Open http://127.0.0.1:4173/ and use Simulation Deck to jump to each event. The additional identity represents one test observation of the same aircraft. Triage edits are temporary. Playback uses precomputed detections and requires no live backend. Omit the flag for normal operation.
