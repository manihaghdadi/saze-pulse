@rem Copyright (c) 2026 Mani Haghdadi
@rem SPDX-License-Identifier: GPL-3.0-or-later
@rem Project: Saze Pulse — https://github.com/manihaghdadi/saze-pulse

@echo off
REM Build the standalone Windows executable of Saze-Pulse.
REM Result: dist\SazePulse\SazePulse.exe (no Python needed on the target PC).
setlocal
cd /d "%~dp0"

echo [1/4] Creating the build environment...
if not exist ".venv_build" python -m venv .venv_build
call ".venv_build\Scripts\activate.bat"

echo [2/4] Installing dependencies...
python -m pip install --upgrade pip >nul
python -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto :error

echo [3/4] Building the executable (may take a few minutes)...
pyinstaller --noconfirm --clean --windowed --name SazePulse --onedir --add-data "saze_pulse\web;saze_pulse\web" --add-data "fonts;fonts" main.py
if errorlevel 1 goto :error

echo.
echo [4/4] Done.
echo Executable: %CD%\dist\SazePulse\SazePulse.exe
pause
exit /b 0

:error
echo.
echo Build failed. Read the messages above.
pause
exit /b 1
