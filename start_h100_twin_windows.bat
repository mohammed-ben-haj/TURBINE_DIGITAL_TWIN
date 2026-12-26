@echo off
setlocal
cd /d "%~dp0"
echo Starting H-100 Digital Twin 3D viewer...
start "H-100 local server" cmd /k python serve_h100_3d.py --port 8765
timeout /t 2 /nobreak >nul
start "" http://127.0.0.1:8765/
endlocal
