# Copyright (c) 2026 Mani Haghdadi
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: Saze Pulse (نبض سازه) — https://github.com/manihaghdadi/saze-pulse

"""Tests of Building Pulse: period estimation, Standard 2800 comparison, exports."""

from __future__ import annotations

import math
import os
import struct
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from saze_pulse.core import (  # noqa: E402
    CODE_SYSTEMS,
    G,
    PulseRecording,
    analyze_recording,
    code_period,
    compare_code,
    read_pulse_csv,
)


def synthetic_recording(
    freq_hz: float = 3.0,
    duration: float = 60.0,
    fs: float = 50.0,
    noise: float = 0.0015,
    seed: int = 7,
    jitter: bool = True,
) -> PulseRecording:
    rng = np.random.default_rng(seed)
    n = int(duration * fs)
    if jitter:
        dt = 1.0 / fs + rng.uniform(-0.002, 0.002, n)
        t = np.cumsum(dt)
        t = t - t[0]
    else:
        t = np.arange(n) / fs
    signal = (
        0.012 * np.sin(2 * np.pi * freq_hz * t)
        + 0.004 * np.sin(2 * np.pi * 1.2 * t + 0.3)
        + noise * rng.standard_normal(n)
    )
    weak = 0.001 * rng.standard_normal(n)
    z = G + 0.02 * rng.standard_normal(n)
    return PulseRecording(
        t=t,
        axes={"x": signal, "y": weak, "z": z},
        source="synthetic.csv",
        meta={"unit": "ms2"},
    )


class PulseCoreTest(unittest.TestCase):
    def test_peak_period_of_known_signal(self) -> None:
        recording = synthetic_recording(freq_hz=2.5, duration=60.0, fs=50.0)
        analysis = analyze_recording(recording)
        self.assertAlmostEqual(analysis.peak_hz, 2.5, delta=0.02)
        self.assertAlmostEqual(analysis.peak_period_s, 0.4, delta=0.005)
        self.assertEqual(analysis.axis, "x")
        self.assertEqual(analysis.quality, "خوب")

    def test_uniform_and_irregular_sampling_agree(self) -> None:
        irregular = analyze_recording(synthetic_recording(jitter=True))
        uniform = analyze_recording(synthetic_recording(jitter=False))
        self.assertAlmostEqual(irregular.peak_hz, uniform.peak_hz, delta=0.02)
        self.assertAlmostEqual(irregular.peak_hz, 3.0, delta=0.02)

    def test_auto_axis_picks_the_stronger_horizontal_axis(self) -> None:
        recording = synthetic_recording()
        recording.axes["y"] = 0.05 * recording.axes["x"]
        recording.axes["x"] = recording.axes["x"] * 0.01 + 0.0
        # make y the dominant horizontal axis
        recording.axes["y"] = 0.012 * np.sin(
            2 * np.pi * 3.0 * recording.t
        ) + recording.axes["x"]
        analysis = analyze_recording(recording, axis="auto")
        self.assertEqual(analysis.axis, "y")

    def test_explicit_axis_and_band_limits(self) -> None:
        recording = synthetic_recording(freq_hz=2.0)
        analysis = analyze_recording(recording, axis="x", f_min=1.0, f_max=4.0)
        self.assertEqual(analysis.axis, "x")
        self.assertGreaterEqual(analysis.peak_hz, 1.0)
        self.assertLessEqual(analysis.peak_hz, 4.0)
        with self.assertRaises(ValueError):
            analyze_recording(recording, axis="q")
        with self.assertRaises(ValueError):
            analyze_recording(recording, f_min=5.0, f_max=1.0)

    def test_clean_recording_passes_data_quality(self) -> None:
        analysis = analyze_recording(synthetic_recording())
        self.assertTrue(analysis.data_ok)
        self.assertLess(analysis.flat_fraction, 0.5)
        self.assertEqual(analysis.warnings, [])

    def test_quantized_flat_sensor_raises_quality_warning(self) -> None:
        recording = synthetic_recording(freq_hz=3.0, duration=60.0, fs=50.0)
        # Coarse 0.1 m/s^2 sensor resolution: almost every sample repeats.
        recording.axes["x"] = 0.2 + np.round(recording.axes["x"] / 0.1) * 0.1
        analysis = analyze_recording(recording, axis="x")
        self.assertFalse(analysis.data_ok)
        self.assertGreaterEqual(analysis.flat_fraction, 0.5)
        joined = " ".join(analysis.warnings)
        self.assertIn("کیفیت داده", joined)
        self.assertIn("کف سخت", joined)

    def test_many_impacts_raise_quality_warning(self) -> None:
        recording = synthetic_recording(freq_hz=3.0, duration=60.0, fs=50.0)
        t = recording.t
        x = recording.axes["x"].copy()
        for k in range(20):
            x[np.argmin(np.abs(t - (2.0 + 3.0 * k)))] += 0.8
        recording.axes["x"] = x
        analysis = analyze_recording(recording)
        self.assertFalse(analysis.data_ok)
        self.assertGreaterEqual(analysis.spike_events, 6)
        joined = " ".join(analysis.warnings)
        self.assertIn("ضربه", joined)
        self.assertIn("کف سخت", joined)

    def test_short_recording_is_rejected(self) -> None:
        t = np.arange(10) / 50.0
        recording = PulseRecording(t=t, axes={"x": np.zeros(10)}, source="short.csv")
        with self.assertRaises(ValueError):
            analyze_recording(recording)


class PulseCsvTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_own_format_round_trip(self) -> None:
        t = np.arange(100) / 50.0
        x = np.sin(t)
        lines = [
            "# saze-pulse v1",
            "# unit=ms2",
            "# duration_s=1.98",
            "t_s,ax,ay,az",
        ]
        rows = [
            f"{ti:.4f},{xi:.4f},0.5000,9.8000" for ti, xi in zip(t, x)
        ]
        path = self.dir / "pulse.csv"
        path.write_text("\n".join(lines + rows) + "\n", encoding="utf-8")
        recording = read_pulse_csv(path)
        self.assertEqual(set(recording.axes), {"x", "y", "z"})
        self.assertEqual(recording.meta["unit"], "ms2")
        np.testing.assert_allclose(recording.t, t, atol=1e-3)
        np.testing.assert_allclose(recording.axes["x"], x, atol=1e-4)
        self.assertEqual(recording.source, "pulse.csv")

    def test_units_in_g_are_converted(self) -> None:
        t = np.arange(100) / 50.0
        rows = [f"{ti:.4f},{0.01 * math.sin(ti):.6f}" for ti in t]
        path = self.dir / "g_units.csv"
        path.write_text(
            "Time (s),Acceleration x (g)\n" + "\n".join(rows) + "\n", encoding="utf-8"
        )
        recording = read_pulse_csv(path)
        self.assertIn("x", recording.axes)
        self.assertAlmostEqual(float(np.max(np.abs(recording.axes["x"]))), 0.01 * G, places=3)

    def test_headerless_two_columns(self) -> None:
        t = np.arange(100) / 50.0
        rows = [f"{ti:.4f},{0.2 * math.sin(2 * math.pi * 3 * ti):.6f}" for ti in t]
        path = self.dir / "two.csv"
        path.write_text("\n".join(rows) + "\n", encoding="utf-8")
        recording = read_pulse_csv(path)
        self.assertEqual(list(recording.axes), ["h"])
        analysis = analyze_recording(recording)
        self.assertAlmostEqual(analysis.peak_hz, 3.0, delta=0.15)

    def test_bad_file_messages(self) -> None:
        path = self.dir / "bad.csv"
        path.write_text("t_s,ax\n0.0,1.0\n0.1,abc\n", encoding="utf-8")
        with self.assertRaises(ValueError) as ctx:
            read_pulse_csv(path)
        self.assertIn("3", str(ctx.exception))
        path.write_text("t_s,ax\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            read_pulse_csv(path)


    def test_demo_flag_comes_only_from_csv_header(self) -> None:
        t = np.arange(100) / 50.0
        rows = "\n".join(
            f"{ti:.4f},{0.01 * math.sin(2 * math.pi * 2.0 * ti):.5f}" for ti in t
        )
        plain = self.dir / "demo-building.csv"
        plain.write_text("t_s,ax\n" + rows + "\n", encoding="utf-8")
        self.assertFalse(read_pulse_csv(plain).is_demo)
        marked = self.dir / "recording.csv"
        marked.write_text("# demo=synthetic\nt_s,ax\n" + rows + "\n", encoding="utf-8")
        self.assertTrue(read_pulse_csv(marked).is_demo)


class PulseCodeTest(unittest.TestCase):
    def test_empirical_periods_match_the_equations(self) -> None:
        expected = {
            "steel_mrf": 0.072,
            "rc_mrf": 0.047,
            "braced": 0.073,
            "other": 0.049,
            "asce7_steel": 0.0724,
            "asce7_rc": 0.0466,
            "eurocode8": 0.075,
        }
        exponents = {
            "steel_mrf": 0.8,
            "rc_mrf": 0.9,
            "braced": 0.75,
            "other": 0.75,
            "asce7_steel": 0.8,
            "asce7_rc": 0.9,
            "eurocode8": 0.75,
        }
        for key, coef in expected.items():
            code = code_period(key, 15.0)
            self.assertAlmostEqual(code.period_s, coef * 15.0 ** exponents[key], places=9)
            self.assertAlmostEqual(code.cap_s, 1.4 * code.period_s, places=9)
            self.assertEqual(set(CODE_SYSTEMS), set(expected))

    def test_invalid_period_inputs(self) -> None:
        with self.assertRaises(ValueError):
            code_period("unknown", 10.0)
        with self.assertRaises(ValueError):
            code_period("rc_mrf", 0.0)
        with self.assertRaises(ValueError):
            code_period("rc_mrf", -5.0)

    def test_comparison_bands(self) -> None:
        code = code_period("rc_mrf", 12.0)
        low = compare_code(0.333, code)
        self.assertTrue(low.within_cap)
        self.assertEqual(low.severity, "ok")
        self.assertIn("زیر سقف", low.verdict)
        high = compare_code(code.cap_s * 1.2, code)
        self.assertFalse(high.within_cap)
        self.assertEqual(high.severity, "warn")
        self.assertIn("بیش از سقف", high.verdict)
        self.assertGreater(high.ratio, 1.4)
        stiff = compare_code(code.period_s * 0.5, code)
        self.assertIn("خیلی کمتر", stiff.note)


class PulseExportTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.recording = synthetic_recording(freq_hz=3.0, duration=60.0)
        self.analysis = analyze_recording(self.recording)
        self.code = code_period("rc_mrf", 12.0)
        self.comparison = compare_code(self.analysis.peak_period_s, self.code)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_png_card_size_and_signature(self) -> None:
        from saze_pulse.ui.card import card_png_bytes, write_card_png

        blob = card_png_bytes(
            self.analysis, self.code, self.comparison, source="pulse-demo.csv"
        )
        self.assertTrue(blob.startswith(b"\x89PNG\r\n\x1a\n"))
        width, height = struct.unpack(">II", blob[16:24])
        self.assertEqual((width, height), (1200, 630))
        target = write_card_png(
            self.dir / "card",
            self.analysis,
            self.code,
            self.comparison,
            source="pulse-demo.csv",
        )
        self.assertEqual(target.suffix, ".png")
        self.assertTrue(target.is_file())
        self.assertEqual(target.read_bytes(), blob)

    def test_pdf_report_is_one_page(self) -> None:
        from saze_pulse.ui.card import write_card_pdf

        target = write_card_pdf(
            self.dir / "report",
            self.analysis,
            self.code,
            self.comparison,
            source="pulse-demo.csv",
        )
        blob = target.read_bytes()
        self.assertTrue(blob.startswith(b"%PDF"))
        self.assertGreater(len(blob), 5000)
        import re

        page_count = len(re.findall(rb"/Type\s*/Page\b", blob))
        self.assertEqual(page_count, 1)
        self.assertIn(b"/Count 1", blob)

class PhoneUploadTest(unittest.TestCase):
    """The local HTTPS server serves the page and stores the phone upload."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self._old_local = os.environ.get("LOCALAPPDATA")
        os.environ["LOCALAPPDATA"] = str(self.dir)

    def tearDown(self) -> None:
        if self._old_local is None:
            os.environ.pop("LOCALAPPDATA", None)
        else:
            os.environ["LOCALAPPDATA"] = self._old_local
        self.tmp.cleanup()

    def test_serve_page_and_receive_recording(self) -> None:
        import ssl
        import urllib.request

        from saze_pulse.ui import server as server_mod

        server = server_mod.RecordingServer()
        url = server.start()
        try:
            self.assertTrue(url.startswith("https://"))
            self.assertIn("token=", url)
            context = ssl._create_unverified_context()
            with urllib.request.urlopen(url, context=context, timeout=10) as resp:
                html = resp.read().decode("utf-8")
            self.assertIn("شروع ضبط", html)
            self.assertIn("/upload", html)

            payload = "# saze-pulse v1\n# unit=ms2\nt_s,ax,ay,az\n0,0,0,9.8\n"
            upload_url = url.split("?", 1)[0].rstrip("/") + "/upload?token=" + server.token
            request = urllib.request.Request(
                upload_url,
                data=payload.encode("utf-8"),
                headers={"Content-Type": "text/csv"},
                method="POST",
            )
            with urllib.request.urlopen(request, context=context, timeout=10) as resp:
                self.assertEqual(resp.status, 200)
            stored = server_mod.data_dir() / "pulse-phone.csv"
            self.assertTrue(stored.is_file())
            self.assertEqual(stored.read_text(encoding="utf-8"), payload)
        finally:
            server.stop()


class PulsePageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtWidgets import QApplication

        from saze_pulse.ui.theme import apply_theme

        cls.app = QApplication.instance() or QApplication([])
        apply_theme(cls.app)

    def test_page_analyzes_and_enables_exports(self) -> None:
        from saze_pulse.ui.page import PulsePage

        page = PulsePage()
        page.height_edit.setText("12")
        recording = synthetic_recording(freq_hz=3.0, duration=60.0)
        page.set_recording(recording)
        page.compute()
        self.assertIsNotNone(page.analysis)
        self.assertIsNotNone(page.comparison)
        measured = float(page.cards["period"].value_label.text())
        self.assertAlmostEqual(measured, 1.0 / 3.0, delta=0.01)
        self.assertAlmostEqual(float(page.cards["freq"].value_label.text()), 3.0, delta=0.03)
        self.assertIn("زیر سقف", page.verdict.text())
        self.assertTrue(page.png_btn.isEnabled())
        self.assertTrue(page.pdf_btn.isEnabled())
        self.assertIsNotNone(page._card_bytes)
        self.assertIsNotNone(page.preview_label.pixmap())
        self.assertFalse(page.preview_label.pixmap().isNull())
        self.assertGreater(page.table.rowCount(), 10)
        self.assertTrue(page.quality_banner.isHidden())
        page.close()

    def test_page_shows_quality_warning_for_bad_data(self) -> None:
        from saze_pulse.ui.page import PulsePage

        page = PulsePage()
        page.set_recording(synthetic_recording())
        page.compute()
        self.assertTrue(page.quality_banner.isHidden())
        bad = synthetic_recording()
        bad.axes["x"] = 0.2 + np.round(bad.axes["x"] / 0.1) * 0.1
        bad.axes["y"] = np.round(bad.axes["y"] / 0.1) * 0.1
        page.set_recording(bad)
        page.compute()
        self.assertFalse(page.quality_banner.isHidden())
        self.assertIn("هشدار کیفیت داده", page.quality_banner.text())
        self.assertIn("قابل اتکا نیست", page.verdict.text())
        self.assertIn("کف سخت", page.quality_banner.text())
        page.close()

    def test_help_tab_covers_inputs_and_conditions(self) -> None:
        from saze_pulse.ui.page import PulsePage

        page = PulsePage()
        labels = [page.tabs.tabText(i) for i in range(page.tabs.count())]
        self.assertIn("راهنما و شرایط استفاده", labels)
        text = page.help_browser.toPlainText()
        for needle in ("شرایط استفاده", "ارتفاع H", "حد پایین", "حد بالا", "محور ضبط", "کف سخت", "کیفیت داده"):
            self.assertIn(needle, text)
        page.close()


class BilingualTest(unittest.TestCase):
    """Persian and English modes show the same numbers, each in its own language."""

    @classmethod
    def setUpClass(cls) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtWidgets import QApplication

        from saze_pulse.ui.theme import apply_theme

        cls.app = QApplication.instance() or QApplication([])
        apply_theme(cls.app)

    def tearDown(self) -> None:
        from saze_pulse.i18n import set_lang

        set_lang("fa")

    def _page(self, lang: str):
        from saze_pulse.i18n import set_lang
        from saze_pulse.ui.page import PulsePage

        set_lang(lang)
        page = PulsePage()
        page.height_edit.setText("15")
        page.set_recording(synthetic_recording(freq_hz=3.0, duration=60.0))
        page.compute()
        return page

    @staticmethod
    def _figure_text(fig) -> str:
        import matplotlib.text as mtext

        return " ".join(item.get_text() for item in fig.findobj(mtext.Text))

    def test_english_ui_and_card_have_no_persian_leftovers(self) -> None:
        from saze_pulse.ui.card import _card_figure, _write_pdf_figure

        page = self._page("en")
        try:
            texts = [page.tabs.tabText(i) for i in range(page.tabs.count())]
            texts += [page.verdict.text(), page.source_label.text(), page.run_btn.text()]
            texts += [page.system_combo.itemText(i) for i in range(page.system_combo.count())]
            texts += [page.axis_combo.itemText(i) for i in range(page.axis_combo.count())]
            texts += [card.title_label.text() for card in page.cards.values()]
            for row in range(page.table.rowCount()):
                for col in range(2):
                    item = page.table.item(row, col)
                    if item is not None:
                        texts.append(item.text())
            joined = "\n".join(texts)
            self.assertIn("Below the 1.4x analysis cap", page.verdict.text())
            self.assertNotRegex(joined, r"[\u0600-\u06FF]")
            self.assertNotRegex(page.help_browser.toPlainText(), r"[\u0600-\u06FF]")
            for fig in (
                _card_figure(page.analysis, page.code, page.comparison),
                _write_pdf_figure(page.analysis, page.code, page.comparison),
            ):
                self.assertNotRegex(self._figure_text(fig), r"[\u0600-\u06FF]")
        finally:
            page.close()

    def test_persian_ui_and_card_match_english_numbers(self) -> None:
        from saze_pulse.ui.card import _card_figure, _write_pdf_figure

        fa = self._page("fa")
        try:
            fa_values = {key: card.value_label.text() for key, card in fa.cards.items()}
            fa_verdict = fa.verdict.text()
            fa_tabs = [fa.tabs.tabText(i) for i in range(fa.tabs.count())]
            fa_help = fa.help_browser.toPlainText()
            fa_pdf_text = self._figure_text(
                _write_pdf_figure(fa.analysis, fa.code, fa.comparison, source="pulse_demo.csv")
            )
            fa_card_text = self._figure_text(
                _card_figure(fa.analysis, fa.code, fa.comparison, source="pulse_demo.csv")
            )
        finally:
            fa.close()
        en = self._page("en")
        try:
            en_values = {key: card.value_label.text() for key, card in en.cards.items()}
        finally:
            en.close()
        self.assertEqual(fa_values, en_values)
        self.assertIn("زیر سقف", fa_verdict)
        self.assertIn("راهنما و شرایط استفاده", fa_tabs[3])
        self.assertIn("شرایط استفاده", fa_help)
        self.assertIn("پریود اندازه‌گیری‌شده", fa_card_text)
        self.assertNotIn(" to ", fa_pdf_text)
        self.assertNotIn("1/T code", fa_card_text)
        self.assertNotIn("1/T code", fa_pdf_text)


if __name__ == "__main__":
    unittest.main()
