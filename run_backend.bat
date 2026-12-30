@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo Creating Python virtual environment...
  python -m venv .venv
  ".venv\Scripts\pip.exe" install --upgrade pip
  ".venv\Scripts\pip.exe" install -r requirements.txt
)

".venv\Scripts\uvicorn.exe" backend.app.main:app --host 127.0.0.1 --port 8000
