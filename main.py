# Copyright (c) 2026 Mani Haghdadi
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: Saze Pulse (نبض سازه) — https://github.com/manihaghdadi/saze-pulse

"""نبض سازه — entry point.

Run with:  python main.py [recording.csv]
"""

from __future__ import annotations

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402
from PySide6.QtWidgets import QApplication, QMessageBox  # noqa: E402

from saze_pulse import APP_NAME, APP_SUBTITLE  # noqa: E402
from saze_pulse.ui.theme import apply_theme  # noqa: E402
from saze_pulse.ui.window import MainWindow  # noqa: E402


def main() -> int:
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(f"{APP_NAME} — {APP_SUBTITLE}")
    app.setOrganizationName("Civil Engineering Project")
    apply_theme(app)

    window = MainWindow()
    window.show()

    if len(sys.argv) > 1:
        window.open_recording(sys.argv[1])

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
