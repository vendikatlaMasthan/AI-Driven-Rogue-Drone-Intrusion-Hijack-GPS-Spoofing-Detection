#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ ! -d ".venv" ]; then
  echo "Creating Python 3.11 virtual environment..."
  python3.11 -m venv .venv
  ".venv/bin/pip" install --upgrade pip
  ".venv/bin/pip" install -r requirements.txt
fi

exec ".venv/bin/uvicorn" backend.app.main:app --host 127.0.0.1 --port 8000
