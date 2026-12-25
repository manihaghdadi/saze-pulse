<p align="center">
  <img src="docs/images/banner.png" alt="نبض سازه — Saze Pulse" width="100%">
</p>

<h1 align="center">نبض سازه — Saze Pulse</h1>
<p align="center">تخمین <b>پریود پایهٔ ساختمان</b> از لرزش محیطی با شتاب‌سنج گوشی موبایل و مقایسه با<br>
<b>استاندارد ۲۸۰۰ (ویرایش پنجم)</b> — رابط دوزبانهٔ فارسی/انگلیسی</p>

<p align="center">
  <a href="LICENSE"><img alt="License" src="https://img.shields.io/badge/license-GPL--3.0--or--later-e04fb0.svg"></a>
  <a href="https://github.com/manihaghdadi/saze-pulse/releases"><img alt="Version" src="https://img.shields.io/badge/version-1.1.0-e04fb0.svg"></a>
  <a href="https://github.com/manihaghdadi/saze-pulse/actions"><img alt="Tests" src="https://img.shields.io/badge/tests-24%20passing-2fb8a6.svg"></a>
  <a href="#دانلودها"><img alt="Platforms" src="https://img.shields.io/badge/platform-Windows%20%7C%20Linux-2fb8a6.svg"></a>
  <img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-3776ab.svg">
</p>

> **این برنامه ابزار غربالگری است، نه گزارش طراحی.** نتیجه باید با اندازه‌گیری‌های مستقل و نظر مهندس سازه تأیید شود.

---

## دانلودها

| سیستم‌عامل | فایل | راه‌اندازی |
|---|---|---|
| **Windows 10/11 (64-bit)** | [`SazePulse-v1.1.0-win64.zip`](https://github.com/manihaghdadi/saze-pulse/releases/latest/download/SazePulse-v1.1.0-win64.zip) | ZIP را باز کنید و `SazePulse.exe` را اجرا کنید. پایتون لازم نیست. |
| **Linux (64-bit)** | [`SazePulse-v1.1.0-linux-x64.tar.gz`](https://github.com/manihaghdadi/saze-pulse/releases/latest/download/SazePulse-v1.1.0-linux-x64.tar.gz) | استخراج کنید و `./SazePulse/SazePulse` را اجرا کنید. |
| **Android** | صفحهٔ ضبط گوشی (بدون نصب) | در برنامه «ضبط با گوشی — شروع» را بزنید و آدرس HTTPS را در **Chrome اندروید** باز کنید. برای اندروید برنامهٔ جداگانه لازم نیست؛ گوشی فقط ضبط می‌کند و داده را به همین برنامه روی کامپیوتر می‌فرستد. |
| **سورس** | [Source code (zip)](https://github.com/manihaghdadi/saze-pulse/archive/refs/tags/v1.1.0.zip) | با Python 3.10+ اجرا می‌شود. |

همهٔ نسخه‌ها و تغییرات: [Releases](https://github.com/manihaghdadi/saze-pulse/releases) · [CHANGELOG](CHANGELOG.md)

---

## امکانات

- **ضبط با گوشی** از طریق یک صفحهٔ وب محلی روی HTTPS با توکن یک‌بارمصرف؛ بدون نصب برنامه روی گوشی.
- **تحلیل PSD** با روش Welch (پنجرهٔ هَن، قطعه‌های ۱۶ ثانیه‌ای، هم‌پوشانی ۵۰٪)، حذف روند خطی و پالایش قله با درون‌یابی سهمی.
- **بازهٔ جست‌وجوی قابل تنظیم** (پیش‌فرض ۰٫۵ تا ۱۰ هرتز) و هشدار برای قلهٔ ضعیف، قلهٔ نزدیک لبه، مود دوم و هارمونیک احتمالی.
- **مقایسه با ۲۸۰۰ ویرایش پنجم** (روابط ۳-۶ تا ۳-۹) برای ۷ سیستم سازه‌ای، سقف ۱٫۴ برابر، و هشدار برای نسبت‌های مشکوک.
- **هشدار کیفیت داده**: نمونه‌های ثابت (دقت کم سنسور)، ضربه‌ها، جابه‌جایی گوشی و حد پایین زیر ۰٫۵ هرتز.
- **رابط دوزبانه**: فارسی (راست‌به‌چپ) و English (چپ‌به‌راست) با پرچم در هدر و ذخیرهٔ انتخاب زبان.
- **خروجی حرفه‌ای**: کارت PNG (۱۲۰۰×۶۳۰) و گزارش PDF یک‌صفحه‌ای، در هر دو زبان.
- **تب راهنما** با توضیح کامل ورودی‌ها، شرایط استفاده، روش و محدودیت‌ها برای کاربران غیرمتخصص.
- **حالت خط فرمان** برای تحلیل گروهی چند فایل و خروجی CSV.
- **پروژه و تکرارپذیری**: ذخیره/بازکردن پروژه و تحلیل چند ضبط برای بررسی پراکندگی.

## تصاویر

| فارسی (RTL) | English (LTR) |
|---|---|
| ![صفحهٔ اصلی فارسی](docs/images/main-window.png) | ![English main window](docs/images/main-window-en.png) |
| ![کارت خروجی فارسی](docs/images/card-sample.png) | ![English output card](docs/images/card-sample-en.png) |

<details>
<summary>تصاویر بیشتر: سیگنال، کارت خروجی، راهنما</summary>

| سیگنال | کارت خروجی | راهنما |
|---|---|---|
| ![سیگنال](docs/images/signal.png) | ![کارت خروجی](docs/images/output-card.png) | ![راهنما](docs/images/help.png) |

</details>

## مسیر کار برنامه

![Workflow](docs/images/workflow.svg)

## نصب و اجرا

### ویندوز (فایل آماده)
۱. `SazePulse-v1.1.0-win64.zip` را دانلود و باز کنید.
۲. `SazePulse.exe` را اجرا کنید. فایل نمونه در `samples/pulse_demo.csv` کنار برنامه است.

### لینوکس (فایل آماده)
```bash
tar -xzf SazePulse-v1.1.0-linux-x64.tar.gz
cd SazePulse
./SazePulse
```
اگر Qt روی سیستم‌عامل شما کتابخانه‌ای کم داشت، بسته‌های رایج را نصب کنید:
```bash
sudo apt install libegl1 libgl1 libxkbcommon-x11-0 libxcb-cursor0 libdbus-1-3
```

### اجرا از سورس
نیاز: Python 3.10 یا جدیدتر.
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux:
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```
باز کردن یک فایل ضبط در زمان اجرا:
```bash
python main.py samples/pulse_demo.csv
```
تحلیل گروهی چند فایل:
```bash
python main.py --batch a.csv b.csv --out results.csv --system rc_mrf --height 15 --fmin 0.5 --fmax 10
```

## ساخت خروجی اجرایی

- **ویندوز:** `build_exe.bat` را اجرا کنید. خروجی: `dist\SazePulse\SazePulse.exe`.
- **لینوکس:**
```bash
pyinstaller --noconfirm --clean --windowed --name SazePulse --onedir \
  --add-data "saze_pulse/web:saze_pulse/web" --add-data "fonts:fonts" main.py
```
- خروجی خودکار برای هر دو سیستم‌عامل در [GitHub Actions](.github/workflows/release.yml) هنگام انتشار تگ `v*` ساخته می‌شود.

## ضبط با گوشی (اندروید یا آیفون)

۱. گوشی را صاف روی **کف سخت** بالاترین طبقه بگذارید؛ روی میز یا سطح شل نه.
۲. در برنامه «ضبط با گوشی — شروع» را بزنید و آدرس نمایش‌داده‌شده را در مرورگر گوشی باز کنید.
   گوشی و کامپیوتر باید روی یک وای‌فای یا هات‌اسپات باشند.
۳. اگر مرورگر هشدار گواهی داد، «پیشرفته» و سپس «ادامه» را بزنید. این گواهی فقط برای اتصال محلی است.
۴. ۱ تا ۳ دقیقه ضبط کنید، به گوشی دست نزنید و «پایان ضبط» را بزنید. داده خودکار به برنامه می‌رسد.
۵. اگر ارسال خودکار انجام نشد، «دانلود CSV (پشتیبان)» را بزنید و فایل را در برنامه باز کنید.

> **اندروید:** صفحهٔ ضبط در Chrome اندروید کار می‌کند و نیازی به نصب APK نیست. برنامهٔ دسکتاپ روی کامپیوتر تحلیل و مقایسه را انجام می‌دهد.

جزئیات کامل ورودی‌ها (ارتفاع، بازهٔ فرکانس، سیستم سازه، محور ضبط) در تب «راهنما و شرایط استفاده» داخل برنامه آمده است.

## روش و محدودیت‌ها

1. بازنمونه‌برداری روی شبکهٔ یکنواخت با نرخ میانه (حداکثر ۱۰۰ هرتز) و حذف میانگین.
2. طیف چگالی قدرت Welch با پنجرهٔ هَن، قطعه‌های ۱۶ ثانیه‌ای و هم‌پوشانی ۵۰٪.
3. انتخاب بزرگ‌ترین قله در بازهٔ انتخابی و پالایش با درون‌یابی سهمی روی لگاریتم PSD.
4. مقایسهٔ `T = 1 / f_peak` با رابطهٔ تجربی ۲۸۰۰ و سقف ۱٫۴ برابر.

- شتاب‌سنج گوشی زیر حدود ۰٫۵ هرتز پرنویز است.
- روش فرض می‌کند مود اول ساختمان بر پاسخ غالب است.
- ارتعاش محیطی سختی تقریباً بدون ترک را می‌سنجد؛ پریود اندازه‌گیری‌شده معمولاً از پریود مدل طراحی کمتر است.
- ابزار غربالگری است، نه جایگزین گزارش طراحی.

## تست‌ها

```bash
python -m unittest tests.test_pulse
```
۲۴ تست: قله و پریود، نمونه‌برداری نامنظم، محور خودکار، محدودهٔ بازه، کیفیت داده، خواندن CSV، روابط ۲۸۰۰، کارت PNG، گزارش PDF، سرور ضبط گوشی، رابط صفحه، هشدارهای فارسی/انگلیسی، برابری عددی دو زبان، خروجی کارت/PDF دو زبانه و تشخیص نمونهٔ مصنوعی از هدر CSV.

## ساختار پروژه

| مسیر | توضیح |
|---|---|
| `main.py` | نقطهٔ ورود برنامه و حالت batch |
| `saze_pulse/core.py` | خواندن CSV، تحلیل PSD، پریود ۲۸۰۰، کیفیت داده و هشدارها |
| `saze_pulse/i18n.py` | کمک‌تابع‌های دوزبانه (`L`, `lang`, `is_rtl`) |
| `saze_pulse/ui/` | پنجره، صفحهٔ اصلی، نمودارها، کارت PNG/PDF، تم و سرور ضبط |
| `saze_pulse/web/index.html` | صفحهٔ ضبط گوشی (HTTPS محلی) |
| `samples/pulse_demo.csv` | نمونهٔ مصنوعی واقع‌گرایانه (قلهٔ ≈۲٫۱۵ هرتز، پریود ≈۰٫۴۶۶ ثانیه) |
| `tests/test_pulse.py` | ۲۴ تست عددی و رابط |
| `docs/images/` | تصاویر و بنر مستندات |
| `.github/workflows/` | CI و ساخت خودکار نسخهٔ Windows و Linux |

## مجوز و انتساب

این پروژه توسط **Mani Haghdadi** نوشته و نگهداری می‌شود.
آدرس: https://github.com/manihaghdadi/saze-pulse

اگر از این کد استفاده، تغییر یا بازنشر می‌کنید، باید اعلان کپی‌رایت و متن پروانه را
در همهٔ کپی‌ها یا بخش‌های اساسی نرم‌افزار نگه دارید. برای جزئیات به [NOTICE](NOTICE) نگاه کنید.

**پروانه:** GPL-3.0-or-later — [LICENSE](LICENSE)

این برنامه نرم‌افزار آزاد است: می‌توانید آن را بازنشر یا تغییر دهید، به شرطی که نسخه‌های
تغییریافته نیز تحت همین پروانه (GPL-3.0 یا جدیدتر) منتشر شوند و اعلان کپی‌رایت حفظ شود.
