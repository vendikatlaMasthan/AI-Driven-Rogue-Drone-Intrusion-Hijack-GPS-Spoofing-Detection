# DroneSOC — AI-Driven Rogue Drone Intrusion, Hijack & GPS Spoofing Detection System

**PX4 integration branch** · [Run the single-drone lab, replay a flight and inspect evidence](docs/px4/README.md). The original simulator below remains available.

Defensive, local-only drone security operations centre (SOC) combining a kinematic UAV telemetry simulator, HMAC-SHA256 command authentication, GPS-vs-IMU dead-reckoning spoofing detection, a scikit-learn Isolation Forest behavioural anomaly scorer, FastAPI + SQLite + WebSocket backend, and a React + Vite + Tailwind tactical dashboard.

> **Safety Notice:** All telemetry, GPS offsets, RF signal drops, and attacks are 100% synthetic numbers inside local simulation packets. No real drones, radio hardware, or GPS signals are used.

---

## Architecture

- **`drone_simulator/`**: 6 registered Bengaluru patrol drones (`DRN-001`..`DRN-006`) + unregistered rogue `DRN-666` (`dataset/drone_registry.json`), waypoint kinematics, turn-rate limits, HMAC-SHA256 signed commands, and 11 scenarios (`normal`, `unknown_drone`, `gps_spoof_jump`, `gps_spoof_drift`, `gps_spoof_stealth`, `gps_spoof_freeze`, `gps_spoof_altitude`, `unauthorized_control`, `control_replay`, `abnormal_speed`, `comm_loss`).
- **`ai_engine/`**: Ordered rule pipeline (`registry_check.py` → `control_auth.py` → `gps_check.py` → `link_check.py`) + supplemental Isolation Forest (`train_model.py`, `predict.py`) trained exclusively on normal flights.
- **`backend/app/`**: FastAPI REST + WebSocket (`/ws`) server with SQLite persistence (`backend/dronesoc.db`), 30-second alert deduplication, and background simulator control.
- **`src/`**: React + Vite + Tailwind + Leaflet + Recharts dashboard with automatic **Live backend** (green) / **Demo mode** (orange) fallback.

---

## Ports

| Service | Port | URL |
|---|---|---|
| Frontend (Vite) | `5173` | http://localhost:5173 |
| Backend API (FastAPI) | `8000` | http://localhost:8000 |
| Interactive API Docs (Swagger UI) | `8000` | http://localhost:8000/docs |
| WebSocket Stream | `8000` | `ws://localhost:8000/ws` |

---

## Quick Start

### Prerequisites
- **Python 3.11+** (recommended 3.11)
- **Node.js 18+** (tested on Node `v22.23.2`) and `npm`

### macOS / Linux

```bash
# 1. Backend setup & start (Terminal 1)
cd "/path/to/drone soc"
./run_backend.sh
# Or manually:
python3.11 -m venv .venv
".venv/bin/pip" install -r requirements.txt
".venv/bin/uvicorn" backend.app.main:app --host 127.0.0.1 --port 8000

# 2. Frontend setup & start (Terminal 2)
cd "/path/to/drone soc"
npm install
npm run dev -- --port 5173 --host
```

### Windows (Command Prompt / PowerShell)

```bat
:: 1. Backend setup & start (Terminal 1)
cd "C:\path\to\drone soc"
run_backend.bat
:: Or manually:
python -m venv .venv
.venv\Scripts\pip.exe install -r requirements.txt
.venv\Scripts\uvicorn.exe backend.app.main:app --host 127.0.0.1 --port 8000

:: 2. Frontend setup & start (Terminal 2)
cd "C:\path\to\drone soc"
npm install
npm run dev -- --port 5173 --host
```

Open **http://localhost:5173** for the dashboard and **http://localhost:8000/docs** to explore/test the REST endpoints interactively.

---

## 3-Minute Demo Script (3 Core Attacks)

1. **Confirm Live Connection (0:00 – 0:30)**
   - Open http://localhost:5173.
   - Verify the Topbar and Sidebar show **Live backend** (green pulsing dot) and **6 registered + 1 unregistered** tracks.
   - Open **Live Monitoring** to watch `DRN-001`..`DRN-006` patrolling Bengaluru with green/cyan markers.

2. **Core Attack 1 — Rogue / Unknown Drone (0:30 – 1:15)**
   - Go to **Simulation Deck** (`/simulation`) and click **Trigger Rogue Drone**.
   - `DRN-666` activates inside the Ulsoor Restricted NFZ, turns **red/suspicious**, and raises a **Critical** `Rogue/Unknown Drone` alert.
   - Click **View on Map** or **Open DRN-666** to inspect its dossier.

3. **Core Attack 2 — GPS Spoofing (1:15 – 2:00)**
   - On **Simulation Deck**, click **Trigger GPS Spoofing**.
   - `DRN-002` turns **red/suspicious** and raises a **High** `GPS Spoofing` alert.
   - Open **Alerts & Incidents** (`/alerts`) and click **Evidence** on the new alert to show `distance_error_m`, `implied_speed_mps`, and `mode: jump`.

4. **Core Attack 3 — Unauthorized Controller + Triage (2:00 – 3:00)**
   - Click **Trigger Unauthorized Access** on **Simulation Deck** (`High` `Unauthorized Controller` alert on `DRN-005`).
   - On **Alerts & Incidents**, filter by `High` severity, click **Acknowledge**, then **Resolve**, and refresh the page to show SQLite persistence.
   - Click **Reset demo** on **Simulation Deck** to clear alerts and restore the baseline fleet.

---

## Testing & Evaluation

```bash
# Run full pytest suite (detectors, ML model, REST API & WebSocket)
".venv/bin/pytest" -v tests

# Run headless evaluation (writes reports/evaluation.json)
".venv/bin/python" evaluate.py
```

---

## Troubleshooting

- **Port `8000` or `5173` already in use:**
  - macOS/Linux: `lsof -ti :8000 -i :5173 | xargs kill`
  - Windows: `netstat -ano | findstr :8000` then `taskkill /PID <pid> /F`
- **CORS errors in browser console:**
  - Ensure the frontend is served on `http://localhost:5173` or `http://127.0.0.1:5173` (configured in `backend/app/config.py`).
  - If using a custom backend URL, set `VITE_API_URL=http://localhost:8000` in `.env`.
- **Virtual environment activation fails or wrong Python version:**
  - Use Python 3.11+ (`python3.11 -m venv .venv`) and quote paths if your workspace folder contains spaces (`".venv/bin/uvicorn"`).
- **Node version mismatch:**
  - Vite 5 requires Node.js `>=18`. Check `node --version` and upgrade via `nvm` or nodejs.org if needed.
- **Dashboard shows "Demo mode" (orange):**
  - The FastAPI server on port `8000` is not running or unreachable; start it with `./run_backend.sh` and the WebSocket will auto-reconnect.

## GPS integrity upgrade

With the project virtual environment active and requirements installed, use these commands from the repository root.

```bash
python -m ai_engine.train_gps_model
python -m ai_engine.evaluate_gps
python -m pytest -q tests
npm ci
npm run build
```

The bundled GPS model is trained with scikit-learn 1.6.1. Retraining replaces it and the example CSV. Restart the backend after retraining. The existing Isolation Forest continues to report general behavioural anomalies separately.

### Live demo

Start the backend and dashboard as above. Wait for several normal fixes before using Simulation Deck. Choose GPS Stealth Drift, GPS Freeze or GPS Altitude Spoof. Open the target aircraft for the GPS integrity chart, then expand Evidence under Alerts. In live mode the chart polls GET /api/gps/{drone_id}/residuals every two seconds. It shows up to 100 innovations and the Kalman limit in metres. Other layers may trigger below that line. Reset between runs to clear detector memory and the 30-second alert deduplication window.

POST /api/simulator/scenario/gps_spoof_stealth accepts an optional JSON body such as `{"rate_mps":0.5,"drone_id":"DRN-003"}`. The drift scenario uses the same parameter. Jump and altitude scenarios accept size_m in metres. Freeze holds latitude and longitude at the first affected fix. All changes are local simulated numbers. No external GPS signals are generated.

### Detection and evaluation

A position Kalman filter uses integrated IMU velocity to predict the next GPS fix. The innovation covariance sets a two-dimensional chi-square limit for the normalized innovation squared (NIS). Two-sided CUSUMs track persistent errors along both axes. Checks compare GPS motion, compass, acceleration, jerk and barometric altitude. Gradient boosting scores those features using a trailing five-score median. The combined detector accepts rules, NIS, CUSUM or consistency alerts directly. A classifier-only vote needs CUSUM at 80% of its limit. Simulation advances by physical ticks while the interface uses wall-clock timestamps.

The [training CSV](dataset/gps_training.csv) contains 10,680 labelled synthetic intervals, including the pre-event portions. Training also regenerates 35,880 clean intervals using six drones per seed. No real GNSS recordings are included. Labels, satellite counts and HDOP are excluded from model inputs.

* Seeds 1–20 train the model. Seeds 21–30 calibrate CUSUM and thresholds, targeting no normal validation alerts. The nominal NIS tail probability is 0.000001.
* [Benchmark table](reports/gps_evaluation.md) and [raw results](reports/gps_evaluation.json) use seeds 31–50 only. Each scenario has 30 warmup ticks and 60 affected ticks at 2 seconds per tick. The first affected fix is tick zero. Precision uses a common normal reference of 20 flights with 299 scored intervals each. Recall measures affected packets. A detected run requires at least one alert. Metrics precede backend deduplication.
* Five scenarios give 100 attack runs. Seven sweep rates give 140 runs, reusing seeds and the default 0.5 m/s traces. The sweep is excluded from pooled results. The combined detector missed every 0.1 m/s run over 120 seconds. Zero observed false alarms cannot guarantee zero under different conditions.
* Development exposed classifier false positives on seeds 31–50 and motivated the corroboration rule. Treat those results as regression benchmarks. A separate check using seeds 51–70 gave 100/100 detected runs and 95.7% packet recall without observed false positives on 5,980 reference intervals.
* [Confusion matrix](reports/gps_confusion.png) shows the combined detector. [Precision–recall curve](reports/gps_pr.png) shows the continuous classifier score. Sensor faults or timing errors can also create inconsistent readings. Alerts indicate possible spoofing and require investigation.

## Capstone release

The [technical report](docs/DroneSOC-Capstone.pdf) covers the abstract, problem statement, literature review, research gap, architecture, UML, data flow, dataset, mathematical methods, results and limitations. See [test logs](docs/checks/) for the verification record. For installation use a clean virtual environment and install requirements.txt even if you have run a previous release.

* main holds the earlier baseline. feature/gps-integrity contains the multi-sensor upgrade. release/capstone is the submission snapshot with the report and corrected packet-level evaluation.
* Run python verify_holdout.py to repeat the extra synthetic check on seeds 51–70.
* Run python evaluate.py for the eight-condition system benchmark. Each normal packet with one or more findings counts as one false positive. This test includes recovery intervals, whereas the GPS benchmark uses separate clean flights. The two benchmarks have different denominators.
* The browser check used the built frontend and an isolated local database. External map tiles were unavailable. The grid, seven markers and interactive incident workflow were visible.
* The app is for local simulation. Keep demo credentials, simulated zones and model scores separate from real flight operations. Use only trusted model files.
