@echo off
setlocal
cd /d "%~dp0"
echo Starting H-100 Digital Twin with REV6 CAD body...
start "H-100 local server" cmd /k python scripts_serve_h100_3d.py --port 8765
timeout /t 2 /nobreak >nul
start "" http://127.0.0.1:8765/gas_turbine_3d_reference.html
endlocal
