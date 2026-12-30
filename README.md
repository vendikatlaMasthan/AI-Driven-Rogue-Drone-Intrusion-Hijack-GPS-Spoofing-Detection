# DroneSOC — AI-Driven Rogue Drone Intrusion, Hijack & GPS Spoofing Detection System

Defensive, local-only drone security operations centre (SOC) combining a kinematic UAV telemetry simulator, HMAC-SHA256 command authentication, GPS-vs-IMU dead-reckoning spoofing detection, a scikit-learn Isolation Forest behavioural anomaly scorer, FastAPI + SQLite + WebSocket backend, and a React + Vite + Tailwind tactical dashboard.

> **Safety Notice:** All telemetry, GPS offsets, RF signal drops, and attacks are 100% synthetic numbers inside local simulation packets. No real drones, radio hardware, or GPS signals are used.

---

## Architecture

- **`drone_simulator/`**: 6 registered Bengaluru patrol drones (`DRN-001`..`DRN-006`) + unregistered rogue `DRN-666` (`dataset/drone_registry.json`), waypoint kinematics, turn-rate limits, HMAC-SHA256 signed commands, and 8 scenarios (`normal`, `unknown_drone`, `gps_spoof_jump`, `gps_spoof_drift`, `unauthorized_control`, `control_replay`, `abnormal_speed`, `comm_loss`).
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
