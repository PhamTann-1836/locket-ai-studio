@echo off
cd /d "%~dp0"
python --version
if errorlevel 1 (
  echo Khong tim thay Python. Hay cai Python 3.14 va bat tuy chon Add Python to PATH.
  pause
  exit /b 1
)
python run_backend.py --tunnel
pause
