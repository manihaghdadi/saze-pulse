@AGENTS.md

# Claude Code notes

- This project is a PySide6 desktop app with a bilingual Persian (RTL) / English (LTR) UI.
- Theme colors are defined in `saze_pulse/ui/theme.py` (PALETTE). Do not hardcode colors elsewhere; use PALETTE.
- All user-facing strings use `L(fa, en)`; keep both languages consistent with the help tab in `page.py`.
- Run tests with `QT_QPA_PLATFORM=offscreen` on Windows and Linux.
- Prefer editing existing files over creating new ones.
- Do not bump the version or push to GitHub unless the user asks.