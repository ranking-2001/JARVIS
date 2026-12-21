@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python desktop_web\server.py
) else (
  py -3 desktop_web\server.py
)
if errorlevel 1 pause
