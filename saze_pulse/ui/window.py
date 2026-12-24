# Copyright (c) 2026 Mani Haghdadi
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: Saze Pulse (نبض سازه) — https://github.com/manihaghdadi/saze-pulse

"""Main window of نبض سازه: one page, one status bar."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .. import APP_NAME, APP_SUBTITLE, __version__
from .page import PulsePage


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} — {APP_SUBTITLE}")
        self.setMinimumSize(1180, 700)
        self.resize(1260, 800)

        root = QWidget()
        root.setObjectName("Root")
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(self._build_header())

        self.stack = QStackedWidget()
        self.pulse = PulsePage(self)
        self.stack.addWidget(self.pulse)
        outer.addWidget(self.stack, 1)

        status = self.statusBar()
        status.setSizeGripEnabled(True)
        self.status_label = QLabel("آماده")
        status.addWidget(self.status_label, 1)

        self.pulse.status_message.connect(self.status_label.setText)

    def _build_header(self) -> QWidget:
        header = QFrame()
        header.setObjectName("Header")
        header.setFixedHeight(80)
        lay = QHBoxLayout(header)
        lay.setContentsMargins(26, 12, 26, 12)
        lay.setSpacing(14)

        titles = QVBoxLayout()
        titles.setSpacing(1)
        title = QLabel(APP_NAME)
        title.setObjectName("PageTitle")
        subtitle = QLabel(
            "پریود پایهٔ ساختمان از ضبط شتاب‌سنج گوشی و مقایسه با ۲۸۰۰ ویرایش پنجم"
        )
        subtitle.setObjectName("PageSub")
        titles.addWidget(title)
        titles.addWidget(subtitle)
        lay.addLayout(titles)
        lay.addStretch(1)

        chip = QLabel(f"نسخهٔ {__version__}")
        chip.setObjectName("Chip")
        chip.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(chip)
        return header

    def open_recording(self, path: str) -> None:
        """Open a recording from the command line and run the analysis."""
        self.pulse.load_path(path)
        self.pulse.compute()

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override
        self.pulse.shutdown()
        super().closeEvent(event)
