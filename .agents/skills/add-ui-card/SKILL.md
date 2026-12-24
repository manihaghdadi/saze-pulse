---
name: add-ui-card
description: Add a new statistic card or result widget to the Saze Pulse UI.
---

# Add a UI card

## When to use
Use this skill when adding a new KPI card, banner, or result widget to the main page.

## Steps

1. Open `saze_pulse/ui/cards.py`. For a new KPI card, reuse `StatCard`:
   ```python
   self.cards["newkey"] = StatCard("عنوان", unit="s", color=PALETTE["teal"])
   ```
   Add it to the `cards` layout in `PulsePage._build_results`.
2. If the card needs a color, pick from `PALETTE` in `saze_pulse/ui/theme.py`
   (accent, teal, success, warning, danger). Do not hardcode hex values.
3. Update `PulsePage._update_view` to call `self.cards["newkey"].set_value(...)`.
4. If the value comes from `PulseAnalysis`, add the field to `PulseAnalysis` in `core.py`
   with a default value, and to the table in `_fill_table`.
5. Run the tests: `set QT_QPA_PLATFORM=offscreen && python -m unittest tests.test_pulse`.
6. Update `AGENTS.md` if the project structure changed.

## Notes
- UI strings are in Persian; code identifiers in English.
- Keep RTL layout (`Qt.LayoutDirection.RightToLeft`).
- Do not bypass the theme; use `PALETTE` and QSS object names.