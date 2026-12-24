# Copyright (c) 2026 Mani Haghdadi
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: Saze Pulse (نبض سازه) — https://github.com/manihaghdadi/saze-pulse

"""Central theme (QSS) of the application.

One palette and one stylesheet for the whole window: every page only sets
object names, so the look can be changed here without touching the pages.

Style: dark charcoal panels, a magenta-pink main action and colourful
cards/tags (teal, yellow, purple, green) on a dark canvas.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtGui import QColor, QFont, QFontDatabase, QPalette
from PySide6.QtWidgets import QApplication

PALETTE = {
    "canvas": "#1f2226",
    "surface": "#2b2f34",
    "surface_soft": "#33373d",
    "border": "#3d4249",
    "border_strong": "#4d545c",
    "text": "#e9ecef",
    "muted": "#9aa1a9",
    "navy": "#f1f3f5",
    "navy_soft": "#c9ced4",
    "accent": "#e04fb0",
    "accent_dark": "#c13a94",
    "accent_bright": "#f472c9",
    "accent_soft": "#3d2c38",
    "teal": "#2fb8a6",
    "success": "#3ecf8e",
    "warning": "#e0b341",
    "danger": "#ef5b5b",
    "chart_series": [
        "#e04fb0",
        "#2fb8a6",
        "#e0b341",
        "#8b7cf0",
        "#ef5b5b",
        "#4f9df7",
        "#3ecf8e",
    ],
}

FONT_FAMILY = '"Vazirmatn", "Segoe UI", "Tahoma", "Arial", sans-serif'

APP_QSS = f"""
* {{
    font-family: {FONT_FAMILY};
    outline: none;
}}
QWidget {{
    color: {PALETTE['text']};
    font-size: 10pt;
}}
QMainWindow, QWidget#Root {{
    background: {PALETTE['canvas']};
}}
QToolTip {{
    background: #14161a;
    color: #ffffff;
    border: 1px solid {PALETTE['border']};
    padding: 6px 10px;
    border-radius: 8px;
}}

/* ---------------- header ---------------- */
QFrame#Header {{
    background: {PALETTE['canvas']};
    border: none;
    border-bottom: 1px solid {PALETTE['border']};
}}
QLabel#PageTitle {{
    font-size: 18pt;
    font-weight: 700;
    color: {PALETTE['navy']};
}}
QLabel#PageSub {{
    font-size: 9.5pt;
    color: {PALETTE['muted']};
}}
QLabel#Chip {{
    background: {PALETTE['accent']};
    color: #ffffff;
    border: none;
    border-radius: 14px;
    padding: 6px 15px;
    font-size: 9pt;
    font-weight: 600;
}}
QLabel#ChipWarn {{
    background: #3a3020;
    color: #f0c56b;
    border: 1px solid #5e4a22;
    border-radius: 14px;
    padding: 6px 15px;
    font-size: 9pt;
    font-weight: 600;
}}

/* ---------------- cards ---------------- */
QFrame#Card {{
    background: {PALETTE['surface']};
    border: 1px solid {PALETTE['border']};
    border-radius: 18px;
}}
QFrame#CardTight {{
    background: {PALETTE['surface_soft']};
    border: 1px solid {PALETTE['border']};
    border-radius: 13px;
}}
QLabel#SectionTitle {{
    font-size: 12pt;
    font-weight: 700;
    color: {PALETTE['navy']};
}}
QLabel#CardTitle {{
    font-size: 8.8pt;
    color: {PALETTE['muted']};
}}
QLabel#CardValue {{
    font-size: 19pt;
    font-weight: 700;
    color: {PALETTE['navy']};
}}
QLabel#CardUnit {{
    font-size: 9pt;
    color: {PALETTE['muted']};
}}
QLabel#Hint {{
    color: {PALETTE['muted']};
    font-size: 9pt;
}}
QLabel#FieldLabel {{
    color: #b9c0c8;
    font-size: 9.5pt;
}}
QLabel#Mono {{
    font-family: "Consolas", "Courier New", monospace;
    color: #b9c0c8;
    font-size: 9pt;
}}

/* ---------------- buttons ---------------- */
QPushButton#Primary {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {PALETTE['accent']}, stop:1 {PALETTE['accent_dark']});
    color: #ffffff;
    border: none;
    border-radius: 12px;
    padding: 11px 22px;
    font-weight: 700;
}}
QPushButton#Primary:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {PALETTE['accent_bright']}, stop:1 {PALETTE['accent']});
}}
QPushButton#Primary:pressed {{
    background: #a8307c;
}}
QPushButton#Primary:disabled {{
    background: #4a3a44;
    color: #8d7a86;
}}
QPushButton#Secondary {{
    background: {PALETTE['surface_soft']};
    color: {PALETTE['navy']};
    border: 1px solid {PALETTE['border_strong']};
    border-radius: 12px;
    padding: 10px 18px;
    font-weight: 600;
}}
QPushButton#Secondary:hover {{
    background: {PALETTE['accent_soft']};
    border-color: {PALETTE['accent']};
    color: #f7c9e6;
}}
QPushButton#Secondary:pressed {{ background: #4a2f42; }}
QPushButton#Secondary:disabled {{ color: #6b7178; border-color: #363a40; background: #2a2d32; }}
QPushButton#Ghost {{
    background: transparent;
    color: {PALETTE['muted']};
    border: none;
    border-radius: 11px;
    padding: 7px 14px;
}}
QPushButton#Ghost:hover {{ background: {PALETTE['accent_soft']}; color: {PALETTE['navy']}; }}

/* ---------------- inputs ---------------- */
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
    background: #23262b;
    border: 1px solid {PALETTE['border']};
    border-radius: 11px;
    padding: 8px 12px;
    color: {PALETTE['text']};
    selection-background-color: {PALETTE['accent']};
}}
QLineEdit:hover, QComboBox:hover, QSpinBox:hover, QDoubleSpinBox:hover {{
    border-color: {PALETTE['border_strong']};
}}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
    border: 1px solid {PALETTE['accent']};
    background: #1c1f23;
}}
QLineEdit:read-only {{ background: #23262b; color: {PALETTE['muted']}; }}
QComboBox::drop-down {{ border: none; width: 22px; }}
QComboBox QAbstractItemView {{
    background: {PALETTE['surface']};
    border: 1px solid {PALETTE['border']};
    border-radius: 10px;
    selection-background-color: {PALETTE['accent']};
    selection-color: #ffffff;
    padding: 4px;
}}
QPlainTextEdit, QTextBrowser {{
    background: {PALETTE['surface_soft']};
    border: 1px solid {PALETTE['border']};
    border-radius: 13px;
    padding: 8px;
    color: {PALETTE['text']};
    selection-background-color: {PALETTE['accent']};
    selection-color: #ffffff;
}}
QCheckBox {{ spacing: 8px; color: #b9c0c8; }}
QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border: 1px solid {PALETTE['border_strong']};
    border-radius: 5px;
    background: #23262b;
}}
QCheckBox::indicator:hover {{ border-color: {PALETTE['accent']}; }}
QCheckBox::indicator:checked {{
    background: {PALETTE['accent']};
    border-color: {PALETTE['accent']};
    image: none;
}}

/* ---------------- tables ---------------- */
QTableView {{
    background: {PALETTE['surface_soft']};
    border: 1px solid {PALETTE['border']};
    border-radius: 13px;
    color: {PALETTE['text']};
    gridline-color: #3a3f45;
    selection-background-color: {PALETTE['accent_soft']};
    selection-color: #ffffff;
    alternate-background-color: #2e3237;
}}
QTableView::item {{ padding: 4px 8px; }}
QTableView::item:hover {{ background: #3a3f45; }}
QHeaderView::section {{
    background: #2b2f34;
    color: {PALETTE['muted']};
    border: none;
    border-bottom: 1px solid {PALETTE['border']};
    border-left: 1px solid #3a3f45;
    padding: 8px 6px;
    font-weight: 700;
    font-size: 9pt;
}}
QTableCornerButton::section {{ background: #2b2f34; border: none; }}

/* ---------------- tabs ---------------- */
QTabWidget::pane {{ border: none; background: transparent; }}
QTabBar {{ qproperty-drawBase: 0; }}
QTabBar::tab {{
    background: {PALETTE['surface_soft']};
    color: {PALETTE['muted']};
    border: 1px solid transparent;
    border-radius: 12px;
    padding: 8px 18px;
    margin-left: 6px;
    margin-bottom: 6px;
    font-weight: 600;
}}
QTabBar::tab:hover {{ color: {PALETTE['navy']}; background: #3a3f45; }}
QTabBar::tab:selected {{
    background: {PALETTE['accent']};
    color: #ffffff;
    border-color: {PALETTE['accent']};
}}

/* ---------------- misc ---------------- */
QProgressBar {{
    background: #3a3f45;
    border: none;
    border-radius: 5px;
    max-height: 9px;
    min-height: 9px;
    text-align: center;
    color: transparent;
}}
QProgressBar::chunk {{
    background: {PALETTE['accent']};
    border-radius: 5px;
}}
QStatusBar {{
    background: {PALETTE['canvas']};
    border-top: 1px solid {PALETTE['border']};
    color: {PALETTE['muted']};
    font-size: 9pt;
}}
QStatusBar::item {{ border: none; }}
QMenuBar {{
    background: {PALETTE['canvas']};
    border-bottom: 1px solid {PALETTE['border']};
    padding: 2px 6px;
}}
QMenuBar::item {{ padding: 6px 12px; background: transparent; border-radius: 8px; }}
QMenuBar::item:selected {{ background: {PALETTE['surface_soft']}; }}
QMenu {{
    background: {PALETTE['surface']};
    border: 1px solid {PALETTE['border']};
    border-radius: 10px;
    padding: 6px;
}}
QMenu::item {{ padding: 7px 12px; border-radius: 8px; }}
QMenu::item:selected {{ background: {PALETTE['accent_soft']}; }}
QMenu::separator {{ height: 1px; background: {PALETTE['border']}; margin: 5px 8px; }}
QToolBar {{ background: transparent; border: none; spacing: 2px; }}
QScrollBar:vertical {{ background: transparent; width: 9px; margin: 2px; border-radius: 4px; }}
QScrollBar::handle:vertical {{ background: #4a5058; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: #5c636c; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
QScrollBar:horizontal {{ background: transparent; height: 9px; margin: 2px; border-radius: 4px; }}
QScrollBar::handle:horizontal {{ background: #4a5058; border-radius: 4px; min-width: 30px; }}
QScrollBar::handle:horizontal:hover {{ background: #5c636c; }}
QSplitter::handle {{ background: transparent; }}
"""


def dark_palette() -> QPalette:
    """A dark palette, independent of the OS theme setting."""
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(PALETTE["canvas"]))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(PALETTE["text"]))
    palette.setColor(QPalette.ColorRole.Base, QColor(PALETTE["surface"]))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#2e3237"))
    palette.setColor(QPalette.ColorRole.Text, QColor(PALETTE["text"]))
    palette.setColor(QPalette.ColorRole.Button, QColor(PALETTE["surface"]))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(PALETTE["text"]))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(PALETTE["accent"]))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#14161a"))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor(PALETTE["muted"]))
    return palette


# Kept for older imports.
light_palette = dark_palette


def _bundle_dir() -> Path:
    if hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parents[2]


def _load_bundled_font() -> str:
    """Load the bundled Vazirmatn font and return its family name."""
    path = _bundle_dir() / "fonts" / "Vazirmatn-Regular.ttf"
    if path.is_file():
        font_id = QFontDatabase.addApplicationFont(str(path))
        if font_id >= 0:
            families = QFontDatabase.applicationFontFamilies(font_id)
            if families:
                bold_path = _bundle_dir() / "fonts" / "Vazirmatn-Bold.ttf"
                if bold_path.is_file():
                    QFontDatabase.addApplicationFont(str(bold_path))
                return families[0]
    return "Segoe UI"


def apply_theme(app: QApplication, *, direction_rtl: bool = True) -> None:
    """Apply the whole visual identity of the app to ``app``."""
    from PySide6.QtCore import Qt

    family = _load_bundled_font()
    app.setStyle("Fusion")
    app.setPalette(dark_palette())
    app.setFont(QFont(family, 10))
    if direction_rtl:
        app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    app.setStyleSheet(APP_QSS)
