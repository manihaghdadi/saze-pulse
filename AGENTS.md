# AGENTS.md — Saze Pulse (نبض سازه)

This file gives AI coding agents the context needed to work on this repository.

## Project overview

Saze Pulse is a cross-platform (Windows/Linux) PySide6 desktop application that estimates the
**fundamental period of a building** from an ambient-vibration recording made with a phone
accelerometer, and compares it with the empirical period of **Standard 2800 (5th edition)**.
The UI, PNG card, PDF report and help are bilingual (Persian RTL / English LTR).
It is a screening tool, not a design report.

- Language: Python 3.10+
- UI: PySide6 (Qt) with a dark theme
- Analysis: NumPy + SciPy (Welch PSD) + Matplotlib
- Packaging: PyInstaller (one-dir) via `build_exe.bat`

## Repository layout

```
saze_pulse/
  main.py                  # entry point
  saze_pulse/
    __init__.py            # version, app name
    core.py                # CSV reading, PSD analysis, Standard 2800 comparison, data quality
    ui/
      window.py            # main window
      page.py              # main page (tabs, controls, results)
      card.py              # PNG card + PDF report rendering
      cards.py             # StatCard widget
      chart.py             # matplotlib canvas
      common.py            # shared UI helpers
      fa.py                # Persian text shaping for matplotlib
      theme.py             # palette + QSS
      server.py            # local HTTPS recording server
      web/index.html       # phone recording page
  tests/test_pulse.py      # 24 unit/UI tests (numeric, bilingual, exports)
  samples/pulse_demo.csv   # realistic synthetic demo (peak ≈2.15 Hz)
  build_exe.bat            # build Windows EXE
```

## Build and test commands

Install dependencies:
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Run the app:
```
python main.py
python main.py samples/pulse_demo.csv
```

Batch mode (analyze many files, write CSV):
```
python main.py --batch a.csv b.csv --out results.csv
```

Run tests (offscreen Qt):
```
set QT_QPA_PLATFORM=offscreen
python -m unittest tests.test_pulse
```

Build the Windows executable:
```
build_exe.bat
```
Output: `dist\SazePulse\SazePulse.exe`.

## Coding conventions

- Python 3.10+ with `from __future__ import annotations`.
- Type hints everywhere; dataclasses for data containers.
- All user-facing strings use `L(fa, en)` from `saze_pulse/i18n.py`; code comments and identifiers in English.
- Demo recordings are marked only by the CSV header (`# demo=...`), never by file name.
- Keep `spectrum_app` untouched; this is an independent project.
- Do not weaken or skip tests. Run the full suite after any change.

## Important constraints

- The HTTPS recording server binds to `0.0.0.0` on a LAN port for phone access; this is intended.
- User data is stored under `%LOCALAPPDATA%\SazePulse` (certs, pulse-phone.csv).
- Do not commit `build/`, `dist/`, `.venv/`, `*.pem`, `cert-ip.txt`, or `pulse-phone.csv`.

## License

GPL-3.0-or-later. See `LICENSE`. Keep copyright headers in all files.