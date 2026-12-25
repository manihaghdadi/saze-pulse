# Copyright (c) 2026 Mani Haghdadi
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: Saze Pulse (نبض سازه) — https://github.com/manihaghdadi/saze-pulse

"""نبض سازه — entry point.

Run with:  python main.py [recording.csv]
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from PySide6.QtCore import QSettings, Qt  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402
from PySide6.QtWidgets import QApplication, QMessageBox  # noqa: E402

from saze_pulse.i18n import lang, set_lang  # noqa: E402
from saze_pulse.ui.theme import apply_theme  # noqa: E402
from saze_pulse.ui.window import MainWindow  # noqa: E402


def run_batch(files: list[str], out: str, system: str, height: float,
              f_min: float, f_max: float) -> int:
    """Analyze a list of recordings and write a CSV summary."""
    from saze_pulse.core import (
        analyze_recording,
        code_period,
        compare_code,
        read_pulse_csv,
    )

    rows = []
    for path in files:
        try:
            recording = read_pulse_csv(path)
            code = code_period(system, height)
            analysis = analyze_recording(recording, f_min=f_min, f_max=f_max)
            comparison = compare_code(analysis.peak_period_s, code)
            rows.append({
                "file": Path(path).name,
                "trace_id": analysis.trace_id,
                "axis": analysis.axis,
                "peak_hz": round(analysis.peak_hz, 4),
                "peak_period_s": round(analysis.peak_period_s, 4),
                "snr": round(analysis.snr, 2),
                "quality": analysis.quality,
                "data_ok": analysis.data_ok,
                "flat_pct": round(analysis.flat_fraction * 100, 1),
                "spikes": analysis.spike_events,
                "code_period_s": round(code.period_s, 4),
                "ratio": round(comparison.ratio, 3),
                "verdict": comparison.verdict,
            })
        except (OSError, ValueError) as exc:
            rows.append({"file": Path(path).name, "error": str(exc)})
    fieldnames = [
        "file", "trace_id", "axis", "peak_hz", "peak_period_s", "snr", "quality",
        "data_ok", "flat_pct", "spikes", "code_period_s", "ratio", "verdict", "error",
    ]
    with open(out, "w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})
    print(f"Wrote {len(rows)} rows to {out}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Saze Pulse — building period from phone vibration")
    parser.add_argument("files", nargs="*", help="recording CSV file(s)")
    parser.add_argument("--batch", nargs="+", metavar="CSV", help="batch mode: analyze files and write CSV")
    parser.add_argument("--out", default="pulse-results.csv", help="output CSV for --batch")
    parser.add_argument("--system", default="rc_mrf", help="structural system key")
    parser.add_argument("--height", type=float, default=15.0, help="building height (m)")
    parser.add_argument("--fmin", type=float, default=0.5, help="lower frequency bound (Hz)")
    parser.add_argument("--fmax", type=float, default=10.0, help="upper frequency bound (Hz)")
    args = parser.parse_args()

    if args.batch:
        return run_batch(args.batch, args.out, args.system, args.height, args.fmin, args.fmax)

    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName("Saze Pulse")
    app.setOrganizationName("Civil Engineering Project")
    settings = QSettings("SazePulse", "SazePulse")
    saved_lang = str(settings.value("lang", "fa"))
    set_lang(saved_lang if saved_lang in ("fa", "en") else "fa")
    # No applicationDisplayName: on Windows Qt appends it to the window title
    # with " - ", which would show both languages at the same time.
    apply_theme(app, direction_rtl=(lang() == "fa"))

    window = MainWindow()
    window.show()

    if args.files:
        window.open_recording(args.files[0])

    return app.exec()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # pragma: no cover - last-resort guard
        print(f"Fatal error: {exc}", file=sys.stderr)
        try:
            QMessageBox.critical(None, "خطای اجرا", str(exc))
        except Exception:
            pass
        raise
