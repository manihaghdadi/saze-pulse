# Copyright (c) 2026 Mani Haghdadi
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: Saze Pulse (نبض سازه) — https://github.com/manihaghdadi/saze-pulse

"""Main window of نبض سازه: one page, one status bar."""

from __future__ import annotations

from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .. import APP_NAME, APP_SUBTITLE, __version__
from ..i18n import L, set_lang, lang
from .page import PulsePage


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(
            L(
                f"{APP_NAME} — {APP_SUBTITLE}",
                "Saze Pulse — Building period from ambient vibration",
            )
        )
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
        self.status_label = QLabel(L("آماده", "Ready"))
        status.addWidget(self.status_label, 1)

        self.pulse.status_message.connect(self.status_label.setText)

    def _build_header(self) -> QWidget:
        header = QFrame()
        header.setObjectName("Header")
        header.setFixedHeight(80)
        lay = QHBoxLayout(header)
        lay.setContentsMargins(26, 12, 26, 12)
        lay.setSpacing(14)

        # Language flags (top-left, small). Keep IR on the left and US on the right
        # in both layout directions.
        flag_box = QWidget(header)
        flag_box.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        flags = QHBoxLayout(flag_box)
        flags.setContentsMargins(0, 0, 0, 0)
        flags.setSpacing(4)
        self.flag_ir = QPushButton("🇮🇷", flag_box)
        self.flag_us = QPushButton("🇺🇸", flag_box)
        for b in (self.flag_ir, self.flag_us):
            b.setFixedSize(26, 22)
            b.setStyleSheet("font-size:12pt;padding:0;border:1px solid #3d4249;border-radius:6px;background:#23262b;")
        self.flag_ir.clicked.connect(lambda: self._choose_language("fa"))
        self.flag_us.clicked.connect(lambda: self._choose_language("en"))
        flags.addWidget(self.flag_ir)
        flags.addWidget(self.flag_us)
        lay.addWidget(flag_box)

        titles = QVBoxLayout()
        titles.setSpacing(1)
        self.title_label = QLabel(L(APP_NAME, "Saze Pulse"))
        self.title_label.setObjectName("PageTitle")
        self.subtitle_label = QLabel(
            L("پریود پایهٔ ساختمان از ضبط شتاب‌سنج گوشی و مقایسه با ۲۸۰۰ ویرایش پنجم",
              "Building fundamental period from phone accelerometer and comparison with seismic code")
        )
        self.subtitle_label.setObjectName("PageSub")
        titles.addWidget(self.title_label)
        titles.addWidget(self.subtitle_label)
        lay.addLayout(titles)
        lay.addStretch(1)

        self.chip = QLabel(L(f"نسخهٔ {__version__}", f"Version {__version__}"))
        self.chip.setObjectName("Chip")
        self.chip.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.chip)
        return header

    def _choose_language(self, new_lang: str) -> None:
        """Switch language and remember the choice for the next start."""
        QSettings("SazePulse", "SazePulse").setValue("lang", new_lang)
        self._set_language(new_lang)

    def _set_language(self, new_lang: str) -> None:
        set_lang(new_lang)
        app = QApplication.instance()
        if app is not None:
            app.setLayoutDirection(
                Qt.LayoutDirection.RightToLeft
                if lang() == "fa"
                else Qt.LayoutDirection.LeftToRight
            )
        self.title_label.setText(L(APP_NAME, "Saze Pulse"))
        self.subtitle_label.setText(
            L("پریود پایهٔ ساختمان از ضبط شتاب‌سنج گوشی و مقایسه با ۲۸۰۰ ویرایش پنجم",
              "Building fundamental period from phone accelerometer and comparison with seismic code")
        )
        self.chip.setText(L(f"نسخهٔ {__version__}", f"Version {__version__}"))
        self.status_label.setText(L("آماده", "Ready"))
        self.setWindowTitle(
            L(
                f"{APP_NAME} — {APP_SUBTITLE}",
                "Saze Pulse — Building period from ambient vibration",
            )
        )
        self.pulse.apply_language()

    def apply_language(self) -> None:
        self._set_language(lang())

    def open_recording(self, path: str) -> None:
        """Open a recording from the command line and run the analysis."""
        self.pulse.load_path(path)
        self.pulse.compute()

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override
        self.pulse.shutdown()
        super().closeEvent(event)
