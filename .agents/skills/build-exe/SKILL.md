---
name: build-exe
description: Build the standalone Windows executable of Saze Pulse with PyInstaller.
---

# Build Windows EXE

## When to use
Use this skill to produce a runnable `SazePulse.exe` for distribution.

## Prerequisites
- Python 3.10+ with a virtual environment.
- Dependencies installed: `pip install -r requirements.txt pyinstaller`.

## Steps

1. From the project root (`saze_pulse/`), run:
   ```
   build_exe.bat
   ```
   or manually:
   ```
   pyinstaller --noconfirm --clean --windowed --name SazePulse --onedir --add-data "saze_pulse\web;saze_pulse\web" main.py
   ```
2. Output: `dist\SazePulse\SazePulse.exe`.
3. Zip the `dist\SazePulse` folder for release (name: `SazePulse-vX.Y.Z-win64.zip`).

## Notes
- `build/` and `dist/` are gitignored; do not commit them.
- The `web/index.html` must be included via `--add-data` or the phone recording page will not load.
- Test the EXE on a clean machine without Python before releasing.