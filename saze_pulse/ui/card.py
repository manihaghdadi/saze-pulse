# Copyright (c) 2026 Mani Haghdadi
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: Saze Pulse (نبض سازه) — https://github.com/manihaghdadi/saze-pulse

"""Shareable PNG card and one-page PDF report of a Building Pulse analysis.

Both are drawn with matplotlib (the same engine as the analysis PDF), so the
Persian text is shaped by the same path as the rest of the program.  The PNG
card is sized for a LinkedIn post (1200 x 630 px at 150 dpi).
"""

from __future__ import annotations

import datetime as _dt
import io
import textwrap
from pathlib import Path

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch, Rectangle

from ..core import CodePeriod, PulseAnalysis, PulseComparison
from ..i18n import L, lang
from .fa import setup_matplotlib

setup_matplotlib()

NAVY = "#f1f3f5"
ACCENT = "#e04fb0"
TEAL = "#2fb8a6"
MUTED = "#9aa1a9"
GRID = "#3a3f45"
CARD_BG = "#2b2f34"
CARD_EDGE = "#3d4249"
PAGE_BG = "#1f2226"

OK = ("#1e3a31", "#2f6b52", "#7fe0b0")
WARN = ("#3a3020", "#5e4a22", "#f0c56b")


def _colors(comparison: PulseComparison):
    return OK if comparison.severity == "ok" else WARN


def _verdict(comparison: PulseComparison) -> str:
    return comparison.verdict_en if lang() == "en" else comparison.verdict


def _note(comparison: PulseComparison) -> str:
    return comparison.note_en if lang() == "en" else comparison.note


_CODE_LABELS_EN = {
    "steel_mrf": "Steel/composite frame",
    "rc_mrf": "Reinforced concrete frame",
    "braced": "Eccentrically braced / dual",
    "other": "Other systems / infill",
    "asce7_steel": "ASCE 7 — steel frame",
    "asce7_rc": "ASCE 7 — RC frame",
    "eurocode8": "Eurocode 8 — RC frame",
}


def _round_box(ax, x: float, y: float, w: float, h: float, face: str, edge: str) -> None:
    ax.add_patch(
        FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.004,rounding_size=0.012",
            facecolor=face,
            edgecolor=edge,
            linewidth=0.9,
            zorder=1,
        )
    )


def _draw_psd(ax, analysis: PulseAnalysis, code: CodePeriod, small: bool = False) -> None:
    upper = min(analysis.f_max_hz * 1.3, analysis.fs_hz / 2.0)
    mask = analysis.freqs_hz <= upper
    freqs = analysis.freqs_hz[mask]
    psd = analysis.psd[mask]
    ax.set_facecolor(PAGE_BG)
    ax.plot(freqs, psd, color=ACCENT, linewidth=1.5, zorder=3)
    ax.fill_between(freqs, psd, color=ACCENT, alpha=0.18, zorder=2)
    peak_y = float(psd.max()) if psd.size else 1.0
    ax.axvline(analysis.peak_hz, color="#ef5b5b", linestyle="--", linewidth=1.0, zorder=4)
    code_hz = 1.0 / code.period_s
    ax.axvline(code_hz, color="#e0b341", linestyle=":", linewidth=1.3, zorder=4)
    ax.set_ylim(0.0, peak_y * 1.34 if peak_y > 0 else 1.0)
    ax.set_xlim(0.0, upper)
    ax.grid(True, color=GRID, linewidth=0.5)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#4d545c")
    ax.tick_params(labelsize=7.5 if small else 8.0, colors=MUTED)
    label = 8.0 if small else 8.5
    ax.set_xlabel(L("فرکانس (Hz)", "Frequency (Hz)"), fontsize=label, color=MUTED)
    ax.set_ylabel("PSD", fontsize=label, color=MUTED)
    peak_right = analysis.peak_hz <= upper * 0.72
    ax.text(
        analysis.peak_hz + (0.015 * upper if peak_right else -0.015 * upper),
        peak_y * 1.27,
        f"f = {analysis.peak_hz:.2f} Hz",
        fontsize=7.5 if small else 8.0,
        color="#ff8a8a",
        ha="left" if peak_right else "right",
        va="center",
    )
    ax.text(
        code_hz + (-0.014 * upper if code_hz <= analysis.peak_hz else 0.014 * upper),
        peak_y * 0.05,
        L("فرکانس تجربی", "1/T code"),
        fontsize=7.5 if small else 8.0,
        color="#f0c56b",
        ha="center",
        va="bottom",
        rotation=90,
    )


# ---------------------------------------------------------------------------
# PNG card
# ---------------------------------------------------------------------------
def _card_figure(
    analysis: PulseAnalysis,
    code: CodePeriod,
    comparison: PulseComparison,
    source: str = "",
) -> Figure:
    fig = Figure(figsize=(8.0, 4.2), dpi=150, facecolor=PAGE_BG)
    FigureCanvasAgg(fig)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_axis_off()
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)

    ax.add_patch(Rectangle((0, 0.952), 1, 0.048, facecolor=ACCENT, edgecolor="none"))
    ax.text(0.955, 0.862, L("نبض سازه", "Saze Pulse"), ha="right", va="center",
            fontsize=24, fontweight="bold", color=NAVY)
    ax.text(0.955, 0.803, L("پریود پایهٔ ساختمان از ارتعاش محیطی — ضبط با گوشی موبایل",
                              "Building fundamental period from ambient vibration — phone recording"),
            ha="right", va="center", fontsize=9.5, color=MUTED)
    now = _dt.datetime.now().strftime("%Y-%m-%d")
    ax.text(0.045, 0.862, now, ha="left", va="center", fontsize=8.5, color=MUTED)
    if source:
        name = source if len(source) <= 34 else source[:31] + "…"
        ax.text(0.045, 0.803, name, ha="left", va="center", fontsize=8, color=MUTED)

    box_w, box_h, gap, margin, y0 = 0.283, 0.235, 0.024, 0.045, 0.505
    cards = (
        (L("پریود اندازه‌گیری‌شده", "Measured period"), f"{analysis.peak_period_s:.3f} s", ACCENT,
         L(f"قلهٔ {analysis.peak_hz:.3f} Hz · محور {analysis.axis}",
           f"peak {analysis.peak_hz:.3f} Hz · axis {analysis.axis}")),
        (L("پریود تجربی", "Empirical code period"), f"{code.period_s:.3f} s", TEAL,
         f"{code.formula} · H = {code.height_m:g} m"),
        (L("نسبت به پریود تجربی", "Ratio to empirical"), f"{comparison.ratio:.2f}×", _colors(comparison)[2],
         L(f"سقف تحلیل: {comparison.cap_s:.3f} s", f"analysis cap: {comparison.cap_s:.3f} s")),
    )
    for index, (label, value, color, sub) in enumerate(cards):
        x = 0.955 - (index + 1) * box_w - index * gap
        _round_box(ax, x, y0, box_w, box_h, CARD_BG, CARD_EDGE)
        center = x + box_w / 2.0
        ax.text(center, y0 + box_h - 0.045, label, ha="center", va="center",
                fontsize=9, color=MUTED)
        ax.text(center, y0 + 0.112, value, ha="center", va="center",
                fontsize=25, fontweight="bold", color=color)
        ax.text(center, y0 + 0.042, sub, ha="center", va="center",
                fontsize=7.6, color=MUTED)

    face, edge, text = _colors(comparison)
    pill_w, pill_h, pill_y = 0.70, 0.072, 0.392
    _round_box(ax, 0.5 - pill_w / 2.0, pill_y, pill_w, pill_h, face, edge)
    ax.text(0.5, pill_y + pill_h / 2.0 + 0.001, _verdict(comparison), ha="center", va="center",
            fontsize=11.5, fontweight="bold", color=text)
    note = (
        _note(comparison)
        if analysis.data_ok
        else L("هشدار کیفیت داده: نتیجه قابل اتکا نیست — گوشی را روی کف سخت بگذار و دوباره ضبط کن",
               "Data quality warning: result not reliable — place the phone on a hard floor and record again")
    )
    ax.text(0.5, pill_y - 0.032, note, ha="center", va="center",
            fontsize=8.2, color=MUTED if analysis.data_ok else "#ffb3b3")

    chart = fig.add_axes([0.07, 0.125, 0.86, 0.175])
    _draw_psd(chart, analysis, code, small=True)

    ax.plot([0.045, 0.955], [0.062, 0.062], color=GRID, linewidth=0.7)
    ax.text(0.955, 0.032,
            L("نبض سازه — ابزار غربالگری، جایگزین گزارش طراحی نیست",
              "Saze Pulse — screening tool, not a replacement for a design report"),
            ha="right", va="center", fontsize=7.6, color=MUTED)
    ax.text(0.045, 0.032, "saze-pulse", ha="left", va="center",
            fontsize=7.6, color=MUTED)
    return fig


def card_png_bytes(
    analysis: PulseAnalysis,
    code: CodePeriod,
    comparison: PulseComparison,
    source: str = "",
) -> bytes:
    """Render the shareable card and return the PNG bytes."""
    fig = _card_figure(analysis, code, comparison, source)
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=150, facecolor=fig.get_facecolor())
    return buffer.getvalue()


def write_card_png(
    path: str | Path,
    analysis: PulseAnalysis,
    code: CodePeriod,
    comparison: PulseComparison,
    source: str = "",
) -> Path:
    path = Path(path)
    if path.suffix.lower() != ".png":
        path = path.with_suffix(".png")
    fig = _card_figure(analysis, code, comparison, source)
    fig.savefig(path, format="png", dpi=150, facecolor=fig.get_facecolor())
    return path


# ---------------------------------------------------------------------------
# PDF report
# ---------------------------------------------------------------------------
LEFT, RIGHT = 0.07, 0.93
ROW_H = 0.0175


def _table(ax, top, headers, rows, widths, fontsize=7.1, row_h=ROW_H):
    span = RIGHT - LEFT
    total = float(sum(widths))
    edges = [RIGHT]
    for width in widths:
        edges.append(edges[-1] - width * span / total)
    ax.add_patch(
        Rectangle((LEFT, top - row_h), span, row_h, facecolor="#33373d", edgecolor="none")
    )
    for index, header in enumerate(headers):
        ax.text(
            (edges[index] + edges[index + 1]) / 2.0,
            top - row_h / 2.0,
            header,
            ha="center",
            va="center",
            fontsize=fontsize,
            color=NAVY,
        )
    y = top - row_h
    for row in rows:
        for index, value in enumerate(row):
            ax.text(
                (edges[index] + edges[index + 1]) / 2.0,
                y - row_h / 2.0,
                str(value),
                ha="center",
                va="center",
                fontsize=fontsize,
                color="#c9ced4",
            )
        ax.plot([LEFT, RIGHT], [y, y], color=GRID, linewidth=0.35)
        y -= row_h
    ax.plot([LEFT, RIGHT], [y, y], color="#4d545c", linewidth=0.8)
    return y


def _section(ax, y: float, title: str) -> float:
    ax.plot([RIGHT - 0.004, RIGHT], [y, y], color=ACCENT, linewidth=2.4)
    ax.text(RIGHT - 0.012, y, title, ha="right", va="center", fontsize=10.5, color=NAVY)
    return y - 0.022


def _write_pdf_figure(
    analysis: PulseAnalysis,
    code: CodePeriod,
    comparison: PulseComparison,
    source: str = "",
) -> Figure:
    fig = Figure(figsize=(8.27, 11.69), facecolor=PAGE_BG)
    FigureCanvasAgg(fig)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_axis_off()
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)

    ax.plot([LEFT, RIGHT], [0.952, 0.952], color=ACCENT, linewidth=1.2)
    ax.text(RIGHT, 0.968, L("گزارش نبض سازه — پریود پایهٔ ساختمان", "Saze Pulse report — building fundamental period"), ha="right", va="bottom",
            fontsize=15, color=ACCENT)
    now = _dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    ax.text(RIGHT, 0.938,
            L(f"ارتعاش محیطی با شتاب‌سنج گوشی | {now} | {source or analysis.source}",
              f"Ambient vibration with phone accelerometer | {now} | {source or analysis.source}"),
            ha="right", va="bottom", fontsize=8.2, color=MUTED)

    # summary boxes, right to left
    y = 0.900
    boxes = (
        (L("پریود اندازه‌گیری‌شده (s)", "Measured period (s)"), f"{analysis.peak_period_s:.3f}"),
        (L("پریود تجربی (s)", "Empirical code period (s)"), f"{code.period_s:.3f}"),
        (L("نسبت به تجربی", "Ratio to empirical"), f"{comparison.ratio:.2f}"),
        (L("سقف ۱٫۴ برابر (s)", "Analysis cap 1.4x (s)"), f"{comparison.cap_s:.3f}"),
    )
    box_h = 0.062
    box_w = (RIGHT - LEFT) / len(boxes)
    for index, (label, value) in enumerate(boxes):
        x = RIGHT - (index + 1) * box_w
        ax.add_patch(
            Rectangle(
                (x + 0.006, y - box_h),
                box_w - 0.012,
                box_h,
                facecolor="#2b2f34",
                edgecolor=CARD_EDGE,
                linewidth=0.7,
            )
        )
        ax.text(x + box_w / 2.0, y - 0.043, value, ha="center", va="center",
                fontsize=14, color=NAVY)
        ax.text(x + box_w / 2.0, y - 0.016, label, ha="center", va="center",
                fontsize=7.2, color=MUTED)
    y -= box_h + 0.022

    face, edge, text = _colors(comparison)
    pill_h = 0.050
    _round_box(ax, LEFT, y - pill_h, RIGHT - LEFT, pill_h, face, edge)
    ax.text(0.5, y - 0.018, _verdict(comparison), ha="center", va="center",
            fontsize=10.5, fontweight="bold", color=text)
    pdf_note = (
        _note(comparison)
        if analysis.data_ok
        else L("هشدار کیفیت داده: نتیجه قابل اتکا نیست — گوشی را روی کف سخت بگذار و دوباره ضبط کن",
               "Data quality warning: result not reliable — place the phone on a hard floor and record again")
    )
    ax.text(0.5, y - 0.039, pdf_note, ha="center", va="center",
            fontsize=7.8, color=text)
    y -= pill_h + 0.020

    y = _section(ax, y, L("مشخصات ضبط و تحلیل", "Recording and analysis details"))
    rows = [
        (L("فایل ضبط", "Recording file"), source or analysis.source),
        (L("کد ردیابی", "Trace id"), analysis.trace_id or "—"),
        (L("محور تحلیل", "Analysis axis"), analysis.axis),
        (L("نرخ نمونه‌برداری (Hz)", "Sampling rate (Hz)"), f"{analysis.fs_hz:.2f}"),
        (L("مدت ضبط (s)", "Recording length (s)"), f"{analysis.duration_s:.1f}"),
        (L("نمونه پس از بازنمونه‌برداری", "Samples after resampling"), str(analysis.n_samples)),
        (L("RMS شتاب (m/s²)", "RMS acceleration (m/s²)"), f"{analysis.rms_ms2:.5f}"),
        (
            L("بازهٔ جست‌وجو (Hz)", "Search band (Hz)"),
            L(f"{analysis.f_min_hz:g} تا {analysis.f_max_hz:g}", f"{analysis.f_min_hz:g} to {analysis.f_max_hz:g}"),
        ),
        (L("فرکانس قله (Hz)", "Peak frequency (Hz)"), f"{analysis.peak_hz:.3f}"),
        (L("پریود اندازه‌گیری‌شده (s)", "Measured period (s)"), f"{analysis.peak_period_s:.3f}"),
        (L("تفکیک فرکانسی (Hz)", "Frequency resolution (Hz)"), f"{analysis.resolution_hz:.3f}"),
        (L("نسبت قله به زمینه (SNR)", "Peak-to-background (SNR)"), f"{analysis.snr:.1f}"),
        (
            L("کیفیت قله", "Peak quality"),
            analysis.quality_en if lang() == "en" else analysis.quality,
        ),
    ]
    y = _table(ax, y, [L("مقدار", "Value"), L("کمیت", "Quantity")], [[value, key] for key, value in rows],
               [2.4, 2.2])
    y -= 0.018
    y = _section(ax, y, L("مقایسه با استاندارد", "Comparison with seismic code"))
    code_rows = [
        (
            L("سیستم سازه", "Structural system"),
            _CODE_LABELS_EN.get(code.key, code.label) if lang() == "en" else code.label,
        ),
        (L("ارتفاع ساختمان H (m)", "Building height H (m)"), f"{code.height_m:g}"),
        (L("رابطهٔ تجربی", "Empirical relation"), code.formula),
        (L("پریود تجربی (s)", "Empirical period (s)"), f"{code.period_s:.3f}"),
        (L("سقف تحلیل: ۱٫۴ برابر تجربی (s)", "Analysis cap: 1.4x empirical (s)"), f"{code.cap_s:.3f}"),
        (L("نسبت اندازه‌گیری به تجربی", "Measured / empirical"), f"{comparison.ratio:.2f}"),
    ]
    y = _table(ax, y, [L("مقدار", "Value"), L("کمیت", "Quantity")], [[value, key] for key, value in code_rows],
               [2.4, 2.2])
    y -= 0.018

    y = _section(ax, y, L("طیف چگالی قدرت (PSD)", "Power spectral density (PSD)"))
    chart_h = 0.150
    chart = fig.add_axes([LEFT, y - chart_h, RIGHT - LEFT, chart_h])
    _draw_psd(chart, analysis, code, small=True)
    y -= chart_h + 0.022

    y = _section(ax, y, L("روش و محدودیت‌ها", "Method and limits"))
    notes = [
        L(
            "روش: بازنمونه‌برداری یکنواخت، حذف روند خطی در هر قطعه، طیف چگالی قدرت با پنجرهٔ هَن "
            "(Welch، قطعه‌های ۱۶ ثانیه‌ای، هم‌پوشانی ۵۰٪) و پالایش قله با درون‌یابی سهمی روی لگاریتم PSD. "
            "خط قرمز خط‌چین فرکانس قله و خط نقطه‌طلایی معکوس پریود تجربی است.",
            "Method: uniform resampling, linear detrend per segment, Welch power spectral "
            "density with a Hann window (16 s segments, 50% overlap), and peak refinement by "
            "parabolic interpolation on log(PSD). The red dashed line is the peak frequency "
            "and the dotted gold line is the inverse of the empirical period.",
        ),
        L(
            "محدودیت: شتاب‌سنج گوشی زیر ۰٫۵ هرتز پرنویز است؛ روش فرض می‌کند مود اول بر پاسخ غالب "
            "است؛ ارتعاش محیطی سختی تقریباً بدون‌ترک را می‌سنجد، پس پریود اندازه‌گیری‌شده معمولاً "
            "از پریود مدل طراحی کمتر است. این گزارش ابزار غربالگری است، نه گزارش طراحی.",
            "Limits: the phone accelerometer is noisy below 0.5 Hz; the method assumes the "
            "first mode dominates the response; ambient vibration measures the nearly "
            "uncracked stiffness, so the measured period is usually shorter than the "
            "design-model period. This report is a screening tool, not a design report.",
        ),
    ]
    notes.extend(analysis.warnings_en if lang() == "en" else analysis.warnings)
    for item in notes:
        for line in textwrap.wrap(item, 132) or [""]:
            ax.text(RIGHT, y, line, ha="right", va="top", fontsize=7.1, color=MUTED)
            y -= 0.0152
        y -= 0.005

    ax.text(LEFT, 0.016, L("نبض سازه", "Saze Pulse"), ha="left", fontsize=6.8, color=MUTED)
    ax.text(RIGHT, 0.016, L("صفحهٔ ۱ از ۱ — گزارش غربالگری", "Page 1 of 1 — screening report"),
            ha="right", fontsize=6.8, color=MUTED)
    return fig


def write_card_pdf(
    path: str | Path,
    analysis: PulseAnalysis,
    code: CodePeriod,
    comparison: PulseComparison,
    source: str = "",
) -> Path:
    path = Path(path)
    if path.suffix.lower() != ".pdf":
        path = path.with_suffix(".pdf")
    fig = _write_pdf_figure(analysis, code, comparison, source)
    with PdfPages(str(path)) as pdf:
        pdf.savefig(fig)
    return path
