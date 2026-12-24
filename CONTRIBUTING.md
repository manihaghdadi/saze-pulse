# Contributing to Saze Pulse

Thank you for your interest in contributing.

## How to contribute

1. Fork the repository and create a branch from `main`.
2. Install dependencies and run the tests:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   set QT_QPA_PLATFORM=offscreen
   python -m unittest tests.test_pulse
   ```
3. Make your change. Keep the existing style: type hints, `from __future__ import annotations`, Persian UI strings.
4. Add or update tests when you change behavior in `core.py`.
5. Run the full test suite and make sure all tests pass.
6. Open a pull request against `main` with a clear description.

## Rules

- Do not weaken or skip tests.
- Keep copyright headers (`SPDX-License-Identifier: GPL-3.0-or-later`) in all files.
- Do not commit `build/`, `dist/`, `.venv/`, `*.pem`, or `pulse-phone.csv`.
- UI strings stay in Persian; code comments and identifiers stay in English.

## License

By contributing, you agree that your contributions are licensed under GPL-3.0-or-later.