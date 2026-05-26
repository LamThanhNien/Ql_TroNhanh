@echo off
cd /d "%~dp0"

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run-project.ps1"
set "EXIT_CODE=%ERRORLEVEL%"

echo.
if not "%EXIT_CODE%"=="0" (
    echo Launcher failed with exit code %EXIT_CODE%.
    echo Press any key to close this window.
    pause >nul
    exit /b %EXIT_CODE%
)

echo Services have been launched in separate windows.
echo Frontend: http://127.0.0.1:3000
echo Backend:  http://127.0.0.1:8001
echo IoT: starts automatically when services\mqtt-broker\.env exists.
echo IoT prerequisites: prepare services\mqtt-broker\.env, TimescaleDB, and migrations separately.
echo Press any key to close this window.
pause >nul
