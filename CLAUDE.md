@AGENTS.md

# Claude Code notes

- This project is a PySide6 desktop app with Persian RTL UI. Keep layout direction RTL.
- Theme colors are defined in `saze_pulse/ui/theme.py` (PALETTE). Do not hardcode colors elsewhere; use PALETTE.
- All user-facing strings are in Persian. Keep them consistent with the help tab in `page.py`.
- Run tests with `QT_QPA_PLATFORM=offscreen` on Windows.
- Prefer editing existing files over creating new ones.
- Do not bump the version or push to GitHub unless the user asks.