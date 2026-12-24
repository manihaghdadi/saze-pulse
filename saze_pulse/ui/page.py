# Copyright (c) 2026 Mani Haghdadi
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: Saze Pulse (نبض سازه) — https://github.com/manihaghdadi/saze-pulse

"""Building Pulse: fundamental period from a phone recording and 2800 check."""

from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QTextBrowser,
    QWidget,
)

from ..core import (
    CODE_CAP_FACTOR,
    CODE_SYSTEMS,
    CodePeriod,
    PulseAnalysis,
    PulseComparison,
    PulseRecording,
    analyze_recording,
    code_period,
    compare_code,
    read_pulse_csv,
)
from .card import card_png_bytes, write_card_pdf, write_card_png
from .theme import PALETTE
from .cards import StatCard
from .chart import ChartPanel
from .common import card, card_body, field, fill_table, hint, num_edit, read_float, table
from .server import RecordingServer

PHONE_HELP = (
    "گوشی را صاف روی کف بالاترین طبقه بگذار، دکمهٔ «ضبط با گوشی» را بزن و "
    "آدرس بالا را در مرورگر گوشی باز کن. اگر مرورگر هشدار گواهی داد، "
    "«پیشرفته» و سپس «ادامه» را بزن. بعد از پایان ضبط، داده خودکار به همین "
    "برنامه می‌رسد و نتیجه محاسبه می‌شود."
)

HELP_HEAD = """
<h2 style="color:#f1f3f5;">راهنما و شرایط استفاده — نبض سازه</h2>
<p><b>این برنامه چه کاری می‌کند؟</b> با شتاب‌سنج گوشی، لرزش خیلی کم ساختمان را ضبط می‌کند،
از روی آن <b>فرکانس قله</b> و <b>پریود پایهٔ ساختمان</b> را حساب می‌کند و نتیجه را با
رابطهٔ تجربی استاندارد ۲۸۰۰ (ویرایش پنجم) مقایسه می‌کند.</p>
<p><b>مهم:</b> این برنامه ابزار غربالگری است، نه گزارش طراحی. اگر هشدار «کیفیت داده»
دیدید، نتیجه را جدی نگیرید و ضبط را تکرار کنید.</p>

<h3 style="color:#f472c9;">۱) شرایط استفاده — قبل از ضبط این‌ها را رعایت کن</h3>
<ol>
<li>گوشی را <b>صاف و روی صفحه</b> روی <b>کف سخت</b> (کاشی، سنگ، سرامیک یا کف بتنی) بگذار.
روی فرش، موکت، میز، صندلی، تخت یا دست نگذار.</li>
<li>گوشی را در <b>بالاترین طبقه</b> روی کف بگذار؛ وسط اتاق، دور از در، پنجره، میز و وسایل متحرک.</li>
<li>در تمام مدت ضبط به گوشی، میز یا کف <b>دست نزن</b>، راه نرو و چیزی روی کف نکِش. پنکه و کولر را خاموش کن.</li>
<li>زمان آرام را انتخاب کن؛ شب یا وقتی کسی در ساختمان رفت‌وآمد نمی‌کند.</li>
<li><b>مدت ضبط: حداقل ۱ تا ۳ دقیقه.</b> ضبط ۶۰ ثانیه‌ای زود تمام می‌شود و نتیجه ناپایدار است.</li>
<li>صفحهٔ گوشی را روشن نگه دار و برنامه‌های دیگر را ببند تا مرورگر ضبط را قطع نکند.</li>
</ol>

<h3 style="color:#f472c9;">۲) ورودی‌ها یکی‌یکی</h3>
<p><b>الف) سیستم سازه — باربر جانبی ساختمان چه چیزی است؟</b> یکی از چهار گزینه را که به ساختمان تو نزدیک‌تر است
انتخاب کن. هر گزینه یک رابطهٔ تجربی ۲۸۰۰ دارد (H ارتفاع به متر است):</p>
<table border="1" cellspacing="0" cellpadding="4" width="100%">
<tr><th>گزینه</th><th>رابطه (پریود تجربی)</th><th>برای H = ۱۵ متر</th></tr>
<tr><td>قاب خمشی فولادی یا مختلط</td><td dir="ltr">T = 0.072·H^0.8</td><td>۰٫۶۲۸ ثانیه</td></tr>
<tr><td>قاب خمشی بتن‌آرمه</td><td dir="ltr">T = 0.047·H^0.9</td><td>۰٫۵۳۸ ثانیه</td></tr>
<tr><td>مهاربندی واگرا یا کمانش‌تاب، قاب ساختمانی و دوگانه</td><td dir="ltr">T = 0.073·H^0.75</td><td>۰٫۵۵۶ ثانیه</td></tr>
<tr><td>سایر سیستم‌ها (یا با میان‌قاب مؤثر)</td><td dir="ltr">T = 0.049·H^0.75</td><td>۰٫۳۷۳ ثانیه</td></tr>
</table>
<p>نمی‌دانی کدام؟ از سازنده یا نقشهٔ سازه بپرس. اگر دیوارهای میان‌قاب زیاد است و قاب را محکم کرده،
گزینهٔ «سایر سیستم‌ها (یا با میان‌قاب مؤثر)» را بزن. معیار «درست بودن» این برنامه این است که
<b>نتیجه‌اش با ۲۸۰۰ مقایسه شود</b>، پس اگر سیستم را غلط بزنی فقط عدد مقایسه اشتباه می‌شود؛
عدد پریود اندازه‌گیری‌شده از خودِ ضبط می‌آید.</p>

<p><b>ب) ارتفاع H (متر) — منظور چیست؟</b> ارتفاع ساختمان از <b>تراز پایه</b> (جایی که سازه به زمین وصل است،
معمولاً کف همکف یا پای زیرزمین) تا <b>بالاترین تراز بام</b>، بر حسب <b>متر</b>. مثال: ساختمان ۵ طبقه که
ارتفاع هر طبقه ۳ متر است → حدود ۱۵ متر. عدد را به متر بنویس، نه سانتی‌متر و نه تعداد طبقه؛
اگر ۱۵۰۰ بنویسی (سانتی‌متر) جواب کاملاً غلط می‌شود. اگر ارتفاع هر طبقه را نمی‌دانی، ۳ متر برای هر طبقه
در نظر بگیر و تعداد طبقات را در ۳ ضرب کن.</p>

<p><b>پ) حد پایین و حد بالا (Hz) — بازهٔ جست‌وجوی قله.</b> برنامه فقط بین این دو عدد دنبال قلهٔ طیف می‌گردد.
مقدار پیش‌فرض <b>۰٫۵ تا ۱۰ هرتز</b> برای بیشتر ساختمان‌های معمولی درست است. قانون‌ها:</p>
<ul>
<li>حد پایین باید همیشه کوچک‌تر از حد بالا باشد.</li>
<li>گوشی زیر ۰٫۵ هرتز نویز زیادی دارد، پس حد پایین را کمتر از ۰٫۵ نگذار.</li>
<li>ساختمان معمولی (تا حدود ۱۰ طبقه): همان ۰٫۵ تا ۱۰ را بگذار.</li>
<li>ساختمان بلند و نرم (بیشتر از ۱۰ طبقه): پریود بزرگ‌تر و فرکانس کمتر می‌شود؛ می‌توانی بازه را ۰٫۳ تا ۵ بگذاری
(ولی دقت گوشی زیر ۰٫۵ هرتز کم است).</li>
<li>ساختمان خیلی کوتاه و سخت (۱ تا ۲ طبقه): می‌توانی حد بالا را ۱۵ بگذاری تا قلهٔ بالاتر هم دیده شود.</li>
<li>اگر قله چسبیده به لبهٔ بازه بود، برنامه هشدار می‌دهد؛ بازه را بازتر کن و دوباره تحلیل کن.</li>
</ul>

<p><b>ت) محور ضبط — کدام جهت را اندازه بگیریم؟</b> گوشی در سه جهت شتاب را ثبت می‌کند: <b>x</b> و <b>y</b> افقی، و
<b>z</b> عمودی. پریود ساختمان از نوسان <b>افقی</b> گرفته می‌شود.</p>
<ul>
<li><b>خودکار (افقی قوی‌تر)</b> — پیش‌فرض و بهترین انتخاب. خودش بین x و y آن را که نوسان بیشتری دارد برمی‌دارد.
در ۹۹٪ موارد همین را بگذار.</li>
<li><b>x</b> یا <b>y</b> — فقط وقتی خودت مطمئنی کدام جهت را می‌خواهی.</li>
<li><b>z</b> — جهت عمودی است و بیشتر وزنه و ضربه را نشان می‌دهد؛ برای پریود کنار نگذار.</li>
</ul>

<h3 style="color:#f472c9;">۳) ضبط با گوشی — قدم به قدم</h3>
<ol>
<li>گوشی را صاف روی کف سخت بگذار (بالاترین طبقه).</li>
<li>در برنامه «ضبط با گوشی — شروع» را بزن. یک آدرس اینترنتی بالای دکمه ظاهر می‌شود.</li>
<li>گوشی و کامپیوتر باید به یک شبکهٔ وای‌فای یا هات‌اسپات وصل باشند. همان آدرس (با https://) را در مرورگر گوشی باز کن.</li>
<li>اگر مرورگر هشدار «اتصال شما خصوصی نیست» داد: «پیشرفته» و سپس «ادامه» را بزن. این هشدار طبیعی است چون گواهی محلی است.</li>
<li>در صفحهٔ گوشی «شروع ضبط» را بزن، ۱ تا ۳ دقیقه صبر کن، دست نزن، سپس «پایان و ارسال» را بزن.</li>
<li>داده خودکار به برنامه می‌رسد و تحلیل اجرا می‌شود. برای بستن سرور، «ضبط با گوشی — توقف» را بزن.</li>
</ol>

<h3 style="color:#f472c9;">۴) هشدار کیفیت داده — معنی و راه‌حل</h3>
<ul>
<li><b>«بیشتر نمونه‌ها ثابت‌اند»</b>: سنسور گوشی خیلی درشت کار می‌کند و بیشتر نمونه‌ها یک عدد تکراری‌اند،
یعنی لرزش ساختمان از دقت گوشی کوچک‌تر است. نتیجه قابل اتکا نیست. گوشی را صاف روی کف سخت بگذار،
زمان آرام‌تر را انتخاب کن، ۲ تا ۵ دقیقه ضبط کن و تکرار کن. اگر باز هم همین هشدار آمد،
سنسور این گوشی برای این کار کافی نیست.</li>
<li><b>«ضربه یا تکان در سیگنال»</b>: ضربهٔ دست، راه رفتن، میز یا بسته‌شدن در. این ضربه‌ها قله‌های ساختگی می‌سازند.
گوشی را روی کف سخت و دور از میز بگذار، در ضبط به آن دست نزن و دوباره ضبط کن.</li>
<li><b>نسبت قله به زمینه (SNR)</b>: «خوب» یعنی قله از نویز واضح است؛ «متوسط» یا «ضعیف» یعنی چند بار دیگر ضبط کن.</li>
<li><b>ضبط کوتاه</b>: کمتر از ۲۰ ثانیه؛ حداقل ۶۰ ثانیه و بهتر ۱ تا ۳ دقیقه ضبط کن.</li>
</ul>

<h3 style="color:#f472c9;">۵) نتیجه را چه‌طور بخوانیم؟</h3>
<ul>
<li><b>فرکانس قله (Hz)</b>: تعداد نوسان در ثانیه. <b>پریود (s)</b> = ۱ ÷ فرکانس قله؛ یعنی زمان یک نوسان کامل.</li>
<li><b>پریود تجربی ۲۸۰۰ (s)</b>: از رابطهٔ جدول بالا با ارتفاعی که وارد کردی حساب می‌شود.</li>
<li><b>نسبت</b> = پریود اندازه‌گیری‌شده ÷ پریود تجربی. سقف آیین‌نامه ۱٫۴ برابر پریود تجربی است:
نسبت کمتر از ۱٫۴ یعنی «زیر سقف»؛ بیشتر یعنی «بیش از سقف» و باید بررسی شود.</li>
<li>اگر نسبت کمتر از ۰٫۷ باشد، برنامه هشدار می‌دهد: پریود اندازه‌گیری‌شده از رابطهٔ تجربی خیلی کمتر است؛
احتمالاً گوشی روی تکیه‌گاه سخت یا نزدیک پایه بوده یا قله مربوط به خود ساختمان نیست.</li>
<li><b>مثال کامل:</b> ساختمان ۵ طبقهٔ بتن‌آرمه، ارتفاع ۱۵ متر → سیستم «قاب خمشی بتن‌آرمه»، H = ۱۵،
بازهٔ ۰٫۵ تا ۱۰، محور «خودکار». پریود تجربی می‌شود ۰٫۵۳۸ ثانیه و سقف ۱٫۴ برابر آن ۰٫۷۵۳ ثانیه.</li>
</ul>

<h3 style="color:#f472c9;">۶) محدودیت‌ها</h3>
<ul>
<li>ارتعاش محیطی سختی تقریباً بدون ترک را می‌سنجد؛ پس پریود اندازه‌گیری‌شده معمولاً از پریود مدل طراحی کمتر است.</li>
<li>شتاب‌سنج گوشی زیر ۰٫۵ هرتز نویز زیادی دارد و دقت آن برای لرزش‌های خیلی کوچک کم است.</li>
<li>روش فرض می‌کند مود اول ساختمان بر پاسخ غالب است.</li>
<li>این ابزار غربالگری است، نه جایگزین گزارش طراحی.</li>
</ul>

<h3 style="color:#f472c9;">۷) روش و شاخص‌ها (SNR و آستانه‌ها)</h3>
<ul>
<li><b>SNR</b> = ۱۰·log₁₀(PSD قله ÷ میانهٔ PSD زمینه). «خوب»: SNR≥۱۰ dB؛ «متوسط»: ۶–۱۰ dB؛ «ضعیف»: <۶ dB.</li>
<li>پریود از معکوس فرکانس قلهٔ PSD در بازهٔ انتخابی به‌دست می‌آید.</li>
<li>کیفیت داده «ضعیف» می‌شود اگر بیش از ۵۰٪ نمونه‌ها مقدار ثابت داشته باشند یا ۶ ضربهٔ بزرگ‌تر از ۰.۱ m/s² با فاصلهٔ بیش از ۰.۵ s رخ دهد.</li>
<li>فرکانس نمونه‌برداری واقعی از اختلاف زمان‌های ضبط محاسبه می‌شود. تفکیک فرکانسی = ۱ ÷ طول ضبط (s).</li>
<li>برای کاهش عدم‌قطعیت، ضبط را ۳۰–۶۰ s انجام بده و چند ضبط مستقل بگیر.</li>
</ul>

<h3 style="color:#f472c9;">۸) منبع آیین‌نامه و سلب مسئولیت</h3>
<p>معادلات پریود تجربی از آیین‌نامهٔ ۲۸۰۰ ایران (ویرایش چهارم) و سایر کدهای انتخاب‌شده (ASCE 7، Eurocode 8) گرفته شده‌اند. شمارهٔ دقیق بند/صفحهٔ هر معادله باید با نسخهٔ رسمی استاندارد بازبینی شود. نتیجهٔ این برنامه برای تصمیم‌گیری ایمنی، طراحی یا ارزیابی سازه کافی نیست و باید با اندازه‌گیری‌های مستقل و نظر مهندس سازه تأیید شود. گواهی HTTPS خودامضا فقط برای اتصال محلی بین گوشی و همین رایانه است.</p>
"""


class PulsePage(QWidget):
    status_message = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.recording: PulseRecording | None = None
        self.analysis: PulseAnalysis | None = None
        self.code: CodePeriod | None = None
        self.comparison: PulseComparison | None = None
        self._card_bytes: bytes | None = None
        self._preview_pixmap: QPixmap | None = None
        self.server: RecordingServer | None = None

        root = QHBoxLayout(self)
        root.setContentsMargins(24, 18, 24, 18)
        root.setSpacing(14)
        root.addWidget(self._build_controls(), 0)
        root.addWidget(self._build_results(), 1)

    # ------------------------------------------------------------------
    def _build_controls(self) -> QWidget:
        frame = card(self)
        frame.setFixedWidth(350)
        lay = card_body(frame, "نبض سازه — ضبط و پردازش", scroll=True)

        self.phone_btn = QPushButton("ضبط با گوشی — شروع", frame)
        self.phone_btn.setObjectName("Primary")
        self.phone_btn.clicked.connect(self.toggle_server)
        lay.addWidget(self.phone_btn)
        self.url_label = QLabel("", frame)
        self.url_label.setWordWrap(True)
        self.url_label.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.url_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        self.url_label.setStyleSheet(
            "background:#23262b;border:1px solid #3d4249;border-radius:12px;"
            "padding:10px;font-family:Consolas,'Courier New',monospace;"
            "font-size:11pt;color:#f472c9;"
        )
        self.url_label.setVisible(False)
        lay.addWidget(self.url_label)
        lay.addWidget(hint(PHONE_HELP, frame))
        help_btn = QPushButton("راهنما و شرایط استفاده", frame)
        help_btn.setObjectName("Secondary")
        help_btn.clicked.connect(self._show_help)
        lay.addWidget(help_btn)

        self.source_label = QLabel(
            "هنوز ضبطی دریافت نشده است. گوشی را روی کف بگذار و «ضبط با گوشی» را بزن، "
            "یا فایل CSV ضبط‌شده را انتخاب کن.",
            frame,
        )
        self.source_label.setObjectName("Hint")
        self.source_label.setWordWrap(True)
        lay.addWidget(self.source_label)

        open_btn = QPushButton("انتخاب فایل ضبط (CSV)", frame)
        open_btn.setObjectName("Secondary")
        open_btn.clicked.connect(self.load_dialog)
        lay.addWidget(open_btn)

        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(8)
        self.system_combo = QComboBox(frame)
        self.system_combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self.system_combo.setMinimumContentsLength(10)
        self.system_combo.setFixedWidth(175)
        for key, (label, _coef, _expo, formula) in CODE_SYSTEMS.items():
            self.system_combo.addItem(label, key)
            self.system_combo.setItemData(
                self.system_combo.count() - 1, formula, Qt.ItemDataRole.ToolTipRole
            )
        self.system_combo.setCurrentIndex(1)  # reinforced-concrete moment frame
        self.height_edit = num_edit("15", frame, 100)
        self.fmin_edit = num_edit("0.5", frame, 100)
        self.fmax_edit = num_edit("10", frame, 100)
        self.axis_combo = QComboBox(frame)
        self.axis_combo.setFixedWidth(175)
        self.axis_combo.addItems(["خودکار (افقی قوی‌تر)", "x", "y", "z"])
        field(grid, 0, "سیستم سازه", self.system_combo, "۲۸۰۰ ویرایش پنجم، روابط ۳-۶ تا ۳-۹")
        field(grid, 1, "ارتفاع H (m)", self.height_edit, "از تراز پایه تا بالاترین تراز بام، بر حسب متر. مثال: ۵ طبقهٔ ۳ متری ≈ ۱۵ متر")
        field(grid, 2, "حد پایین (Hz)", self.fmin_edit, "حد پایین بازهٔ جست‌وجوی قله. پیش‌فرض ۰٫۵ (گوشی زیر آن پرنویز است)")
        field(grid, 3, "حد بالا (Hz)", self.fmax_edit, "حد بالا بازهٔ جست‌وجوی قله. پیش‌فرض ۱۰")
        field(grid, 4, "محور ضبط", self.axis_combo, "خودکار: افقی قوی‌تر (بین x و y). z عمودی است و برای پریود کنار گذاشته می‌شود")
        lay.addLayout(grid)

        run_btn = QPushButton("تحلیل پریود", frame)
        run_btn.setObjectName("Primary")
        run_btn.clicked.connect(self.compute)
        lay.addWidget(run_btn)

        exports = QHBoxLayout()
        self.png_btn = QPushButton("کارت PNG", frame)
        self.pdf_btn = QPushButton("گزارش PDF", frame)
        self.png_btn.setObjectName("Secondary")
        self.pdf_btn.setObjectName("Secondary")
        self.png_btn.setEnabled(False)
        self.pdf_btn.setEnabled(False)
        self.png_btn.clicked.connect(self.save_png)
        self.pdf_btn.clicked.connect(self.save_pdf)
        exports.addWidget(self.png_btn)
        exports.addWidget(self.pdf_btn)
        lay.addLayout(exports)

        project = QHBoxLayout()
        self.save_proj_btn = QPushButton("ذخیرهٔ پروژه", frame)
        self.open_proj_btn = QPushButton("باز کردن پروژه", frame)
        self.save_proj_btn.setObjectName("Secondary")
        self.open_proj_btn.setObjectName("Secondary")
        self.save_proj_btn.clicked.connect(self.save_project)
        self.open_proj_btn.clicked.connect(self.open_project)
        project.addWidget(self.save_proj_btn)
        project.addWidget(self.open_proj_btn)
        lay.addLayout(project)

        repeat_btn = QPushButton("تکرارپذیری (چند ضبط)", frame)
        repeat_btn.setObjectName("Secondary")
        repeat_btn.clicked.connect(self.repeat_analysis)
        lay.addWidget(repeat_btn)

        lay.addStretch(1)
        lay.addWidget(
            hint(
                "روش: بازنمونه‌برداری روی شبکهٔ یکنواخت، حذف روند خطی، طیف چگالی قدرت "
                "با پنجرهٔ هَن (Welch) و پالایش قله با درون‌یابی سهمی. مقایسه با پریود "
                "تجربی ۲۸۰۰ ویرایش پنجم (روابط ۳-۶ تا ۳-۹) و سقف ۱٫۴ برابر آن. "
                "گوشی روی کف بالاترین طبقه و ثابت؛ این ابزار غربالگری است، نه گزارش طراحی.",
                frame,
            )
        )
        return frame

    def _build_results(self) -> QWidget:
        frame = card(self)
        lay = card_body(frame, "پریود پایه و مقایسه با آیین‌نامه")

        cards = QHBoxLayout()
        self.cards = {
            "period": StatCard("پریود اندازه‌گیری‌شده", unit="s", color=PALETTE["accent"]),
            "code": StatCard("پریود تجربی ۲۸۰۰", unit="s", color=PALETTE["teal"]),
            "ratio": StatCard("نسبت به تجربی", color=PALETTE["warning"]),
            "freq": StatCard("فرکانس قله", unit="Hz", color=PALETTE["danger"]),
        }
        for widget in self.cards.values():
            cards.addWidget(widget)
        lay.addLayout(cards)

        self.verdict = QLabel("نتیجه پس از تحلیل اینجا نمایش داده می‌شود.", frame)
        self.verdict.setWordWrap(True)
        self.verdict.setObjectName("Hint")
        lay.addWidget(self.verdict)

        self.quality_banner = QLabel("", frame)
        self.quality_banner.setWordWrap(True)
        self.quality_banner.setVisible(False)
        self.quality_banner.setStyleSheet(
            "background:#3d2326;border:1px solid #7a3539;color:#ffb3b3;"
            "border-radius:12px;padding:10px 14px;font-weight:600;"
        )
        lay.addWidget(self.quality_banner)

        self.tabs = QTabWidget(frame)
        self.psd_panel = ChartPanel(frame, min_height=215)
        self.psd_panel.set_title_fa("طیف چگالی قدرت و قلهٔ پریود")
        self.signal_panel = ChartPanel(frame, min_height=215)
        self.signal_panel.set_title_fa("سیگنال ضبط‌شده (شتاب افقی)")

        self.preview_label = QLabel(frame)
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setStyleSheet("background:transparent;border:none;")
        self.preview_scroll = QScrollArea(frame)
        self.preview_scroll.setWidgetResizable(True)
        self.preview_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.preview_scroll.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_scroll.setStyleSheet(
            "QScrollArea{background:transparent;border:none;}"
            "QScrollArea > QWidget > QWidget{background:transparent;}"
        )
        self.preview_scroll.viewport().setAutoFillBackground(False)
        self.preview_scroll.setWidget(self.preview_label)
        self.preview_scroll.setMinimumHeight(215)

        self.help_browser = QTextBrowser(frame)
        self.help_browser.setOpenExternalLinks(False)
        self.help_browser.setHtml(HELP_HEAD)
        self.help_browser.setStyleSheet(
            "QTextBrowser{background:#23262b;border:1px solid #3d4249;border-radius:13px;"
            "padding:10px;color:#e9ecef;font-size:10pt;}"
        )
        self.help_browser.setMinimumHeight(215)

        self.tabs.addTab(self.psd_panel, "طیف قدرت PSD")
        self.tabs.addTab(self.signal_panel, "سیگنال")
        self.tabs.addTab(self.preview_scroll, "کارت خروجی")
        self.tabs.addTab(self.help_browser, "راهنما و شرایط استفاده")
        lay.addWidget(self.tabs, 1)

        self.table = table(["کمیت", "مقدار"], frame)
        self.table.setMaximumHeight(104)
        lay.addWidget(self.table)
        return frame

    # ------------------------------------------------------------------
    def toggle_server(self) -> None:
        if self.server is not None:
            self.stop_server()
            return
        server = RecordingServer(self)
        server.uploaded.connect(self._on_upload)
        server.failed.connect(self._on_server_failed)
        try:
            url = server.start()
        except Exception as exc:
            server.deleteLater()
            QMessageBox.warning(self, "ضبط با گوشی", f"سرور ضبط شروع نشد: {exc}")
            return
        self.server = server
        self.url_label.setText(url)
        self.url_label.setVisible(True)
        self.phone_btn.setText("ضبط با گوشی — توقف")
        self.phone_btn.setObjectName("Secondary")
        self.phone_btn.style().unpolish(self.phone_btn)
        self.phone_btn.style().polish(self.phone_btn)
        self.verdict.setText(
            "منتظر ضبط گوشی: آدرس بالا را در مرورگر گوشی باز کن و «شروع ضبط» را بزن."
        )
        self.status_message.emit(f"سرور ضبط فعال شد: {url} — منتظر گوشی…")

    def stop_server(self) -> None:
        if self.server is not None:
            self.server.stop()
            self.server.deleteLater()
            self.server = None
        self.url_label.setVisible(False)
        self.phone_btn.setText("ضبط با گوشی — شروع")
        self.phone_btn.setObjectName("Primary")
        self.phone_btn.style().unpolish(self.phone_btn)
        self.phone_btn.style().polish(self.phone_btn)

    def _on_server_failed(self, message: str) -> None:
        self.verdict.setText(message)
        self.status_message.emit(message)

    def _show_help(self) -> None:
        self.tabs.setCurrentWidget(self.help_browser)

    def _on_upload(self, path: str) -> None:
        try:
            self.load_path(path)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(
                self, "ضبط گوشی", f"دادهٔ دریافتی از گوشی خوانده نشد: {exc}"
            )
            return
        self.compute()
        self.tabs.setCurrentIndex(0)

    def shutdown(self) -> None:
        if self.server is not None:
            self.server.stop()
            self.server = None

    def load_dialog(self) -> None:
        path, _filter = QFileDialog.getOpenFileName(
            self,
            "انتخاب فایل ضبط گوشی",
            "",
            "فایل CSV یا TXT (*.csv *.txt);;همهٔ فایل‌ها (*)",
        )
        if not path:
            return
        try:
            self.load_path(path)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, "فایل ضبط", str(exc))
            return
        self.compute()

    def load_path(self, path: str | Path) -> None:
        recording = read_pulse_csv(path)
        self.set_recording(recording)

    def set_recording(self, recording: PulseRecording) -> None:
        self.recording = recording
        axes = "، ".join(recording.axes)
        self.source_label.setText(
            f"فایل: {recording.source}\nمدت: {recording.duration_s:.1f} ثانیه | "
            f"نرخ نمونه: {recording.fs_median:.1f} هرتز | محورها: {axes}"
        )
        self.status_message.emit(
            f"نبض سازه: فایل {recording.source} بارگذاری شد "
            f"({recording.n_samples} نمونه، {recording.duration_s:.1f} ثانیه)"
        )

    # ------------------------------------------------------------------
    def compute(self) -> None:
        if self.recording is None:
            QMessageBox.information(
                self,
                "نبض سازه",
                "ابتدا با «ضبط با گوشی» یک ضبط بگیر، یا فایل CSV ضبط‌شده را انتخاب کن.",
            )
            return
        try:
            system = str(self.system_combo.currentData() or "rc_mrf")
            height = read_float(self.height_edit, "ارتفاع ساختمان")
            f_min = read_float(self.fmin_edit, "حد پایین بازه")
            f_max = read_float(self.fmax_edit, "حد بالا بازه")
            axis = ("auto", "x", "y", "z")[self.axis_combo.currentIndex()]
            code = code_period(system, height)
            analysis = analyze_recording(
                self.recording, axis=axis, f_min=f_min, f_max=f_max
            )
        except ValueError as exc:
            QMessageBox.warning(self, "ورودی نامعتبر", str(exc))
            return
        comparison = compare_code(analysis.peak_period_s, code)
        self.analysis = analysis
        self.code = code
        self.comparison = comparison
        self._update_view()
        self.status_message.emit(
            f"نبض سازه: پریود {analysis.peak_period_s:.3f} ثانیه (قلهٔ "
            f"{analysis.peak_hz:.3f} هرتز، کیفیت {analysis.quality}) | تجربی ۲۸۰۰: "
            f"{code.period_s:.3f} ثانیه | {comparison.verdict}"
        )

    def _update_view(self) -> None:
        analysis, code, comparison = self.analysis, self.code, self.comparison
        if analysis is None or code is None or comparison is None:
            return
        self.cards["period"].set_value(f"{analysis.peak_period_s:.3f}")
        self.cards["code"].set_value(f"{code.period_s:.3f}")
        self.cards["ratio"].set_value(f"{comparison.ratio:.2f}")
        self.cards["freq"].set_value(f"{analysis.peak_hz:.3f}")

        if not analysis.data_ok:
            self.verdict.setText(
                f"هشدار کیفیت داده: نتیجه قابل اتکا نیست — {comparison.verdict}."
            )
            self.verdict.setStyleSheet(
                "background:#3d2326;border:1px solid #7a3539;color:#ffb3b3;"
                "border-radius:12px;padding:10px 14px;"
            )
        elif comparison.severity == "ok":
            self.verdict.setText(f"{comparison.verdict} — {comparison.note}")
            self.verdict.setStyleSheet(
                "background:#1e3a31;border:1px solid #2f6b52;color:#7fe0b0;"
                "border-radius:12px;padding:10px 14px;"
            )
        else:
            self.verdict.setText(f"{comparison.verdict} — {comparison.note}")
            self.verdict.setStyleSheet(
                "background:#3a3020;border:1px solid #5e4a22;color:#f0c56b;"
                "border-radius:12px;padding:10px 14px;"
            )
        if analysis.warnings:
            self.quality_banner.setText("\n".join(analysis.warnings))
            self.quality_banner.setVisible(True)
        else:
            self.quality_banner.setVisible(False)
            self.quality_banner.setText("")
        self._plot_psd()
        self._plot_signal()
        self._fill_table()
        self._card_bytes = card_png_bytes(
            analysis, code, comparison, source=analysis.source
        )
        pixmap = QPixmap()
        pixmap.loadFromData(self._card_bytes)
        self._preview_pixmap = pixmap
        self._fit_preview()
        self.png_btn.setEnabled(True)
        self.pdf_btn.setEnabled(True)

    def _fit_preview(self) -> None:
        if self._preview_pixmap is None:
            return
        width = self.preview_scroll.viewport().width() - 8
        if width < 200:
            width = 520
        self.preview_label.setPixmap(
            self._preview_pixmap.scaledToWidth(
                min(width, 1000), Qt.TransformationMode.SmoothTransformation
            )
        )

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().resizeEvent(event)
        self._fit_preview()

    def _plot_psd(self) -> None:
        analysis, code = self.analysis, self.code
        if analysis is None or code is None:
            return
        canvas = self.psd_panel.canvas
        canvas.clear_axes()
        canvas.set_labels("", "فرکانس (Hz)", "چگالی قدرت PSD")
        upper = min(analysis.f_max_hz * 1.3, analysis.fs_hz / 2.0)
        mask = analysis.freqs_hz <= upper
        canvas.add_series(
            analysis.freqs_hz[mask],
            analysis.psd[mask],
            label="PSD",
            color=PALETTE["accent"],
            linewidth=1.5,
        )
        ax = canvas.ax
        ax.axvspan(analysis.f_min_hz, analysis.f_max_hz, color="#36303a", zorder=0)
        ax.axvline(analysis.peak_hz, color=PALETTE["danger"], linestyle="--", linewidth=1.1)
        ax.axvline(
            1.0 / code.period_s, color=PALETTE["warning"], linestyle=":", linewidth=1.3
        )
        canvas.finalize(legend=False)
        canvas.draw_idle()

    def _plot_signal(self) -> None:
        analysis = self.analysis
        if analysis is None or analysis.time_s is None or analysis.signal_ms2 is None:
            return
        canvas = self.signal_panel.canvas
        canvas.clear_axes()
        step = max(1, analysis.time_s.size // 12000)
        canvas.add_series(
            analysis.time_s[::step],
            analysis.signal_ms2[::step] / 9.80665,
            label="a/g",
            color=PALETTE["teal"],
            linewidth=0.8,
        )
        canvas.set_labels("", "زمان (s)", "شتاب (g)")
        canvas.finalize(legend=False)
        canvas.draw_idle()

    def _fill_table(self) -> None:
        analysis, code, comparison = self.analysis, self.code, self.comparison
        if analysis is None or code is None or comparison is None:
            return
        fill_table(
            self.table,
            [
                ("فایل ضبط", analysis.source),
                ("کد ردیابی", analysis.trace_id or "—"),
                ("محور تحلیل", analysis.axis),
                ("نرخ نمونه‌برداری (Hz)", round(analysis.fs_hz, 2)),
                ("مدت ضبط (s)", round(analysis.duration_s, 1)),
                ("بازهٔ جست‌وجو (Hz)", f"{analysis.f_min_hz:g} تا {analysis.f_max_hz:g}"),
                ("فرکانس قله (Hz)", round(analysis.peak_hz, 3)),
                ("پریود اندازه‌گیری‌شده (s)", round(analysis.peak_period_s, 3)),
                ("تفکیک فرکانسی (Hz)", round(analysis.resolution_hz, 3)),
                ("نسبت قله به زمینه (SNR)", round(analysis.snr, 1)),
                ("کیفیت قله", analysis.quality),
                (
                    "کیفیت داده",
                    "قابل اتکا" if analysis.data_ok else "غیرقابل اتکا — هشدار",
                ),
                ("سهم نمونه‌های ثابت", f"{analysis.flat_fraction * 100:.0f}٪"),
                ("تعداد ضربه یا تکان", analysis.spike_events),
                ("سیستم سازه", code.label),
                ("رابطهٔ تجربی ۲۸۰۰", code.formula),
                ("پریود تجربی (s)", round(code.period_s, 3)),
                (f"سقف {CODE_CAP_FACTOR:g} برابر (s)", round(code.cap_s, 3)),
                ("نسبت اندازه‌گیری به تجربی", round(comparison.ratio, 2)),
                ("نتیجه", comparison.verdict),
            ],
        )

    # ------------------------------------------------------------------
    def save_png(self) -> None:
        if self.analysis is None or self.code is None or self.comparison is None:
            QMessageBox.information(self, "کارت PNG", "ابتدا تحلیل پریود را اجرا کنید.")
            return
        path, _filter = QFileDialog.getSaveFileName(
            self, "ذخیرهٔ کارت PNG", "pulse-card.png", "تصویر PNG (*.png)"
        )
        if not path:
            return
        try:
            target = write_card_png(
                path, self.analysis, self.code, self.comparison, source=self.analysis.source
            )
        except OSError as exc:
            QMessageBox.warning(self, "ذخیرهٔ کارت PNG", str(exc))
            return
        self.status_message.emit(f"کارت نبض سازه ذخیره شد: {target}")

    def save_pdf(self) -> None:
        if self.analysis is None or self.code is None or self.comparison is None:
            QMessageBox.information(self, "گزارش PDF", "ابتدا تحلیل پریود را اجرا کنید.")
            return
        path, _filter = QFileDialog.getSaveFileName(
            self, "ذخیرهٔ گزارش PDF", "pulse-report.pdf", "گزارش PDF (*.pdf)"
        )
        if not path:
            return
        try:
            target = write_card_pdf(
                path, self.analysis, self.code, self.comparison, source=self.analysis.source
            )
        except OSError as exc:
            QMessageBox.warning(self, "ذخیرهٔ گزارش PDF", str(exc))
            return
        self.status_message.emit(f"گزارش نبض سازه ذخیره شد: {target}")

    def save_project(self) -> None:
        if self.recording is None:
            QMessageBox.information(self, "پروژه", "ابتدا یک ضبط بارگذاری کنید.")
            return
        path, _filter = QFileDialog.getSaveFileName(
            self, "ذخیرهٔ پروژه", "pulse-project.spulse", "پروژهٔ نبض سازه (*.spulse *.json)"
        )
        if not path:
            return
        data = {
            "version": "1.0.2",
            "inputs": {
                "system": str(self.system_combo.currentData() or "rc_mrf"),
                "height": self.height_edit.text(),
                "fmin": self.fmin_edit.text(),
                "fmax": self.fmax_edit.text(),
                "axis": self.axis_combo.currentIndex(),
            },
            "source": self.recording.source,
        }
        if self.analysis is not None:
            data["results"] = {
                "peak_hz": self.analysis.peak_hz,
                "peak_period_s": self.analysis.peak_period_s,
                "trace_id": self.analysis.trace_id,
            }
        try:
            Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError as exc:
            QMessageBox.warning(self, "ذخیرهٔ پروژه", str(exc))
            return
        self.status_message.emit(f"پروژه ذخیره شد: {path}")

    def open_project(self) -> None:
        path, _filter = QFileDialog.getOpenFileName(
            self, "باز کردن پروژه", "", "پروژهٔ نبض سازه (*.spulse *.json)"
        )
        if not path:
            return
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, "باز کردن پروژه", str(exc))
            return
        inputs = data.get("inputs", {})
        self.system_combo.setCurrentIndex(
            self.system_combo.findData(inputs.get("system", "rc_mrf"))
        )
        if inputs.get("system") is not None:
            idx = self.system_combo.findData(inputs["system"])
            if idx >= 0:
                self.system_combo.setCurrentIndex(idx)
        self.height_edit.setText(str(inputs.get("height", "15")))
        self.fmin_edit.setText(str(inputs.get("fmin", "0.5")))
        self.fmax_edit.setText(str(inputs.get("fmax", "10")))
        self.axis_combo.setCurrentIndex(int(inputs.get("axis", 0)))
        # try to load the recording if the user provides it
        csv_path, _ = QFileDialog.getOpenFileName(
            self, "انتخاب ضبط برای این پروژه", "", "فایل CSV یا TXT (*.csv *.txt)"
        )
        if csv_path:
            try:
                self.load_path(csv_path)
            except (OSError, ValueError) as exc:
                QMessageBox.warning(self, "فایل ضبط", str(exc))
                return
            self.compute()
        self.status_message.emit(f"پروژه بارگذاری شد: {path}")

    def repeat_analysis(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self, "انتخاب چند ضبط برای تکرارپذیری", "", "فایل CSV یا TXT (*.csv *.txt)"
        )
        if not paths:
            return
        try:
            system = str(self.system_combo.currentData() or "rc_mrf")
            height = read_float(self.height_edit, "ارتفاع ساختمان")
            f_min = read_float(self.fmin_edit, "حد پایین بازه")
            f_max = read_float(self.fmax_edit, "حد بالا بازه")
            code = code_period(system, height)
        except ValueError as exc:
            QMessageBox.warning(self, "ورودی نامعتبر", str(exc))
            return
        periods = []
        lines = []
        for p in paths:
            try:
                rec = read_pulse_csv(p)
                axis = ("auto", "x", "y", "z")[self.axis_combo.currentIndex()]
                an = analyze_recording(rec, axis=axis, f_min=f_min, f_max=f_max)
                periods.append(an.peak_period_s)
                lines.append(f"{Path(p).name}: {an.peak_period_s:.3f} s ({an.peak_hz:.3f} Hz, {an.quality})")
            except (OSError, ValueError) as exc:
                lines.append(f"{Path(p).name}: خطا — {exc}")
        if not periods:
            QMessageBox.warning(self, "تکرارپذیری", "هیچ ضبط معتبری تحلیل نشد.")
            return
        import statistics
        med = statistics.median(periods)
        rng = max(periods) - min(periods)
        cv = (statistics.pstdev(periods) / med * 100) if med else 0.0
        summary = (
            "\n".join(lines)
            + f"\n\nمیانهٔ پریود: {med:.3f} s\n"
            + f"دامنه (max-min): {rng:.3f} s\n"
            + f"ضریب پراکندگی: {cv:.1f}٪\n"
            + ("هشدار: پراکندگی زیاد است؛ شرایط ضبط را یکنواخت کن." if cv > 5.0 else "تکرارپذیری خوب است.")
        )
        QMessageBox.information(self, "تکرارپذیری", summary)
        self.status_message.emit(f"تکرارپذیری: {len(periods)} ضبط، میانه {med:.3f} s، پراکندگی {cv:.1f}٪")
