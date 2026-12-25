# Copyright (c) 2026 Mani Haghdadi
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: Saze Pulse (نبض سازه) — https://github.com/manihaghdadi/saze-pulse

"""Building Pulse: fundamental period of a building from a phone recording.

Method
------
1. ``docs/pulse/index.html`` records ``accelerationIncludingGravity`` with the
   device timestamps and writes a CSV (acceleration in m/s^2).
2. The record is interpolated onto a uniform grid at the median sample rate
   (capped at 100 Hz), the linear trend is removed per Welch segment, and the
   PSD is estimated with a Hann window and 50 % overlap.
3. The largest PSD peak inside ``[f_min, f_max]`` is refined by parabolic
   interpolation on log(PSD) and reported with its prominence over the median
   background of the band (``snr``).
4. The measured period is compared with the empirical period of Standard 2800
   (5th edition), equations (3-6) to (3-9), collected in ``CODE_SYSTEMS``.

Limits
------
Phone accelerometers are noisy below about 0.5 Hz, the method assumes the
first mode dominates the ambient response, and ambient vibration measures the
(nearly) uncracked stiffness, so the measured period is usually shorter than
a design-model period.  Treat the result as screening, not a design report.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

G = 9.80665
MAX_SAMPLING_HZ = 100.0
MIN_SAMPLES = 64

# Standard 2800, 5th edition, equations (3-6) .. (3-9): T = coef * H ** expo
# with H in metres.  "other" is also the relation to use when infill walls
# restrain the lateral movement of the frame.
CODE_SYSTEMS: dict[str, tuple[str, float, float, str]] = {
    "steel_mrf": ("قاب خمشی فولادی یا مختلط", 0.072, 0.80, "T = 0.072·H^0.8"),
    "rc_mrf": ("قاب خمشی بتن‌آرمه", 0.047, 0.90, "T = 0.047·H^0.9"),
    "braced": (
        "مهاربندی واگرا یا کمانش‌تاب، قاب ساختمانی و دوگانه",
        0.073,
        0.75,
        "T = 0.073·H^0.75",
    ),
    "other": ("سایر سیستم‌ها (یا با میان‌قاب مؤثر)", 0.049, 0.75, "T = 0.049·H^0.75"),
    "asce7_steel": ("ASCE 7 — قاب خمشی فولادی", 0.0724, 0.80, "T = 0.0724·H^0.8"),
    "asce7_rc": ("ASCE 7 — قاب خمشی بتن‌آرمه", 0.0466, 0.90, "T = 0.0466·H^0.9"),
    "eurocode8": ("Eurocode 8 — قاب بتن‌آرمه", 0.075, 0.75, "T = 0.075·H^0.75"),
}

# The analytical period shall not be taken larger than 1.4 times the
# empirical period (5th edition).
CODE_CAP_FACTOR = 1.4

_HEADER_SPLIT = re.compile(r"[,\t;]")
_PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٫٬", "0123456789..")


@dataclass(frozen=True)
class CodePeriod:
    """Empirical period of Standard 2800 for one structural system."""

    key: str
    label: str
    formula: str
    height_m: float
    period_s: float
    cap_s: float


@dataclass
class PulseRecording:
    """A raw phone recording: device timestamps and axes in m/s^2."""

    t: np.ndarray
    axes: dict[str, np.ndarray]
    source: str
    meta: dict[str, str] = field(default_factory=dict)

    @property
    def n_samples(self) -> int:
        return int(self.t.size)

    @property
    def duration_s(self) -> float:
        return float(self.t[-1] - self.t[0]) if self.t.size > 1 else 0.0

    @property
    def dt_median(self) -> float:
        if self.t.size < 2:
            return 0.0
        diffs = np.diff(self.t)
        diffs = diffs[diffs > 0]
        return float(np.median(diffs)) if diffs.size else 0.0

    @property
    def fs_median(self) -> float:
        dt = self.dt_median
        return 1.0 / dt if dt > 0 else 0.0

    @property
    def is_demo(self) -> bool:
        """True only when the CSV header marks a synthetic demo (``# demo=...``)."""
        value = str(self.meta.get("demo", "")).strip().lower()
        return value in ("1", "true", "yes", "synthetic")


@dataclass
class PulseAnalysis:
    """Result of the PSD peak search on one axis."""

    source: str
    axis: str
    fs_hz: float
    dt: float
    n_samples: int
    duration_s: float
    rms_ms2: float
    f_min_hz: float
    f_max_hz: float
    freqs_hz: np.ndarray
    psd: np.ndarray
    peak_hz: float
    peak_psd: float
    snr: float
    resolution_hz: float
    quality: str
    quality_en: str = ""
    flat_fraction: float = 0.0
    spike_events: int = 0
    data_ok: bool = True
    trace_id: str = ""
    warnings: list[str] = field(default_factory=list)
    warnings_en: list[str] = field(default_factory=list)
    time_s: np.ndarray | None = None
    signal_ms2: np.ndarray | None = None

    @property
    def peak_period_s(self) -> float:
        return 1.0 / self.peak_hz if self.peak_hz > 0 else float("inf")


@dataclass(frozen=True)
class PulseComparison:
    """Measured period against the empirical period of Standard 2800."""

    measured_s: float
    code_s: float
    ratio: float
    cap_s: float
    within_cap: bool
    verdict: str
    severity: str  # "ok" or "warn"
    note: str
    verdict_en: str
    note_en: str


# ---------------------------------------------------------------------------
# Standard 2800 empirical period
# ---------------------------------------------------------------------------
def code_period(system: str, height_m: float) -> CodePeriod:
    """Empirical period T = coef * H^expo of the 5th edition."""
    if system not in CODE_SYSTEMS:
        raise ValueError(f"سیستم سازهٔ «{system}» شناخته نشد.")
    if not (height_m > 0):
        raise ValueError("ارتفاع ساختمان باید بزرگ‌تر از صفر باشد.")
    label, coef, expo, formula = CODE_SYSTEMS[system]
    period = coef * float(height_m) ** expo
    return CodePeriod(
        key=system,
        label=label,
        formula=formula,
        height_m=float(height_m),
        period_s=float(period),
        cap_s=float(CODE_CAP_FACTOR * period),
    )


# ---------------------------------------------------------------------------
# CSV input
# ---------------------------------------------------------------------------
def _to_float(text: str) -> float:
    cleaned = text.strip().translate(_PERSIAN_DIGITS).replace(" ", "")
    if not cleaned:
        raise ValueError("empty")
    return float(cleaned)


def _axis_name(header_text: str, index: int, count: int) -> str:
    low = header_text.strip().lower()
    for name in ("x", "y", "z"):
        if (
            low.endswith(name)
            or f" {name} " in low
            or f"_{name}" in low
            or f"({name})" in low
            or low == name
        ):
            return name
    if count == 3:
        return "xyz"[index]
    if count == 1:
        return "h"
    return f"a{index + 1}"


def _unit_scale(header: list[str], meta: dict[str, str]) -> float:
    unit = (meta.get("unit") or meta.get("axis_unit") or "").strip().lower()
    text = " ".join(header).lower()
    if unit in ("g", "g0") or "(g)" in text or "acceleration (g)" in text:
        return G
    return 1.0


def read_pulse_csv(path: str | Path) -> PulseRecording:
    """Read a phone recording.

    Accepted shapes:

    * the page format: ``# key=value`` comment lines (``unit=ms2`` or ``g``)
      and a ``t_s,ax,ay,az`` header;
    * any CSV/TXT with a header row whose first column is time and whose
      remaining columns are accelerations (unit ``g`` or ``m/s^2``);
    * a header-less file with 2, 3 or 4 numeric columns (time first).

    Accelerations are converted to m/s^2.
    """
    path = Path(path)
    file_hash = hashlib.sha256(path.read_bytes()).hexdigest()
    lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    meta: dict[str, str] = {}
    header: list[str] | None = None
    rows: list[list[float]] = []

    for line_no, raw in enumerate(lines, start=1):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            body = line.lstrip("#").strip()
            if "=" in body:
                key, value = body.split("=", 1)
                meta[key.strip().lower()] = value.strip()
            continue
        parts = [part.strip() for part in _HEADER_SPLIT.split(line)]
        try:
            values = [_to_float(part) for part in parts]
        except ValueError:
            if header is None and not rows:
                header = parts
                continue
            raise ValueError(f"سطر {line_no} فایل ضبط عدد معتبر ندارد.") from None
        rows.append(values)

    if not rows:
        raise ValueError("فایل ضبط هیچ داده‌ای ندارد.")
    if header is None:
        header = ["t_s"] + (
            ["ax", "ay", "az"][: len(rows[0]) - 1]
            if len(rows[0]) == 4
            else (["h"] if len(rows[0]) == 2 else [f"a{i + 1}" for i in range(len(rows[0]) - 1)])
        )
    if len(header) < 2:
        raise ValueError("فایل ضبط باید ستون زمان و دست‌کم یک ستون شتاب داشته باشد.")

    width = len(header)
    data = np.asarray([row[:width] + [np.nan] * (width - len(row)) for row in rows], dtype=float)
    t = data[:, 0]
    if not np.all(np.isfinite(t)):
        raise ValueError("ستون زمان فایل ضبط مقدار نامعتبر دارد.")
    if np.any(np.diff(t) < 0):
        order = np.argsort(t, kind="stable")
        t = t[order]
        data = data[order]

    scale = _unit_scale(header, meta)
    axes: dict[str, np.ndarray] = {}
    count = width - 1
    for index in range(count):
        values = data[:, index + 1]
        if np.any(~np.isfinite(values)):
            raise ValueError(f"ستون «{header[index + 1]}» مقدار نامعتبر دارد.")
        name = _axis_name(header[index + 1], index, count)
        axes[name] = values * scale

    if t.size < MIN_SAMPLES:
        raise ValueError(
            f"ضبط فقط {t.size} نمونه دارد؛ حداقل {MIN_SAMPLES} نمونه لازم است."
        )
    meta.setdefault("sha256", file_hash)
    return PulseRecording(t=t, axes=axes, source=path.name, meta=meta)


# ---------------------------------------------------------------------------
# PSD and peak
# ---------------------------------------------------------------------------
try:  # SciPy is in requirements; the fallback keeps the module usable without it
    from scipy.signal import welch as _scipy_welch
except Exception:  # pragma: no cover - exercised only without SciPy
    _scipy_welch = None


def _segment_psd(x: np.ndarray, fs: float, nperseg: int) -> tuple[np.ndarray, np.ndarray]:
    """Welch estimate of ``x`` with ``nperseg`` samples per segment."""
    if _scipy_welch is not None:
        freqs, psd = _scipy_welch(
            x,
            fs=fs,
            window="hann",
            nperseg=nperseg,
            noverlap=nperseg // 2,
            detrend="linear",
            scaling="density",
        )
        return freqs, psd

    win = np.hanning(nperseg)  # pragma: no cover - fallback path
    step = max(nperseg // 2, 1)
    total = np.zeros(nperseg // 2 + 1)
    segments = 0
    for start in range(0, x.size - nperseg + 1, step):
        seg = x[start : start + nperseg]
        seg = seg - np.polyval(np.polyfit(np.arange(seg.size), seg, 1), np.arange(seg.size))
        spec = np.fft.rfft(seg * win)
        total += (np.abs(spec) ** 2) / (fs * float(np.sum(win**2)))
        segments += 1
    if segments == 0:
        segments = 1
    freqs = np.fft.rfftfreq(nperseg, 1.0 / fs)
    return freqs, total / segments


def _psd(
    signal: np.ndarray, fs: float, nperseg_seconds: float = 16.0
) -> tuple[np.ndarray, np.ndarray, float]:
    x = np.asarray(signal, dtype=float).ravel()
    nper = int(min(x.size, max(64, round(fs * nperseg_seconds))))
    nper = min(nper, x.size)
    freqs, psd = _segment_psd(x, fs, nper)
    resolution = fs / nper
    return freqs, psd, resolution


def _uniform(
    t: np.ndarray, values: np.ndarray, target_fs: float | None = None
) -> tuple[np.ndarray, np.ndarray, float]:
    """Interpolate an irregularly sampled record onto a uniform time grid."""
    t = np.asarray(t, dtype=float)
    values = np.asarray(values, dtype=float)
    if t.size < MIN_SAMPLES:
        raise ValueError(f"ضبط فقط {t.size} نمونه دارد؛ حداقل {MIN_SAMPLES} نمونه لازم است.")
    dt_median = float(np.median(np.diff(t)))
    if not (dt_median > 0):
        raise ValueError("زمان‌های ضبط معتبر نیستند.")
    dt = max(dt_median, 1.0 / MAX_SAMPLING_HZ)
    if target_fs is not None:
        dt = max(dt, 1.0 / float(target_fs))
    grid = np.arange(t[0], t[-1] + 1e-9, dt)
    if grid.size < MIN_SAMPLES:
        raise ValueError("مدت ضبط برای تحلیل کوتاه است؛ چند ثانیهٔ بیشتر ضبط کنید.")
    return grid, np.interp(grid, t, values), 1.0 / dt


def analyze_recording(
    recording: PulseRecording,
    axis: str = "auto",
    f_min: float = 0.5,
    f_max: float = 10.0,
    nperseg_seconds: float = 16.0,
) -> PulseAnalysis:
    """Estimate the dominant frequency of a recording in ``[f_min, f_max]``."""
    if not recording.axes:
        raise ValueError("فایل ضبط هیچ ستون شتابی ندارد.")
    if not (0.0 < f_min < f_max):
        raise ValueError("بازهٔ جست‌وجو نامعتبر است: باید ۰ < حد پایین < حد بالا باشد.")
    if axis == "auto":
        horizontal = [name for name in recording.axes if name in ("x", "y")]
        candidates = horizontal or list(recording.axes)
        axis = max(candidates, key=lambda name: float(np.std(recording.axes[name])))
    if axis not in recording.axes:
        raise ValueError(
            f"محور «{axis}» در فایل نیست؛ محورهای موجود: {'، '.join(recording.axes)}"
        )

    time_s, signal_ms2, fs = _uniform(recording.t, recording.axes[axis])
    signal_ms2 = signal_ms2 - float(np.mean(signal_ms2))
    rms = float(np.sqrt(np.mean(signal_ms2**2)))

    freqs, psd, resolution = _psd(signal_ms2, fs, nperseg_seconds)
    band = (freqs >= f_min) & (freqs <= f_max)
    if int(np.count_nonzero(band)) < 3:
        raise ValueError(
            "بازهٔ جست‌وجو در طیف نقطهٔ کافی ندارد؛ مدت ضبط را بیشتر یا بازه را پهن‌تر کنید."
        )
    band_f = freqs[band]
    band_p = psd[band]
    index = int(np.argmax(band_p))
    peak_hz = float(band_f[index])
    peak_psd = float(band_p[index])

    # Parabolic refinement on log(PSD) for the sub-bin peak frequency.
    if 0 < index < band_p.size - 1:
        y0 = float(np.log(max(band_p[index - 1], 1e-300)))
        y1 = float(np.log(max(band_p[index], 1e-300)))
        y2 = float(np.log(max(band_p[index + 1], 1e-300)))
        denom = y0 - 2.0 * y1 + y2
        if denom < 0:
            delta = max(-0.5, min(0.5, 0.5 * (y0 - y2) / denom))
            peak_hz += delta * resolution
    # Refinement must not move the reported peak outside the chosen band.
    peak_hz = float(min(max(peak_hz, band_f[0]), band_f[-1]))

    # Prominence over the median PSD of the band, excluding the peak itself.
    exclude = np.abs(band_f - peak_hz) <= max(0.15 * peak_hz, 2.0 * resolution)
    background_values = band_p[~exclude] if np.any(~exclude) else band_p
    background = float(np.median(background_values)) if background_values.size else 0.0
    if background > 0:
        snr = float(peak_psd / background)
    else:
        snr = float("inf") if peak_psd <= 0 else 1e12

    quality = "خوب" if snr >= 5.0 else ("متوسط" if snr >= 2.5 else "ضعیف")
    quality_en = "Good" if snr >= 5.0 else ("Fair" if snr >= 2.5 else "Poor")
    duration = float(time_s[-1] - time_s[0])
    warnings: list[str] = []
    warnings_en: list[str] = []
    if f_min < 0.5:
        warnings.append(
            "حد پایین بازه کمتر از ۰٫۵ هرتز است؛ شتاب‌سنج گوشی زیر ۰٫۵ هرتز نویز زیادی دارد و "
            "قلهٔ انتخاب‌شده ممکن است نویز باشد."
        )
        warnings_en.append(
            "The lower bound is below 0.5 Hz; phone accelerometers are noisy there, so the "
            "selected peak may come from noise."
        )
    if snr < 2.5:
        warnings.append(
            "در بازهٔ جست‌وجو قلهٔ واضحی نیست: قله نسبت به زمینهٔ نویز ضعیف است؛ "
            "بازه را بازتر کنید یا ضبط را تکرار کنید."
        )
        warnings_en.append(
            "No clear spectral peak in the search band: the peak is weak compared with "
            "the noise background; widen the band or repeat the recording."
        )
    edge = max(2.0 * resolution, 0.02 * peak_hz)
    if peak_hz - f_min <= edge or f_max - peak_hz <= edge:
        warnings.append(
            "قله نزدیک لبهٔ بازهٔ جست‌وجو است؛ بازه را تغییر دهید تا قله کامل دیده شود."
        )
        warnings_en.append(
            "The peak is close to the edge of the search band; change the band "
            "so the full peak is visible."
        )
    if duration < 20.0:
        warnings.append(
            "مدت ضبط کوتاه است؛ برای تفکیک فرکانسی بهتر حداقل ۶۰ ثانیه ضبط کنید."
        )
        warnings_en.append(
            "The recording is short; record at least 60 seconds for better "
            "frequency resolution."
        )
    if fs < 20.0:
        warnings.append("نرخ نمونه‌برداری کم است؛ مرورگر گوشی را بسته و دوباره ضبط کنید.")
        warnings_en.append(
            "The sampling rate is low; close the phone browser and record again."
        )

    # Data-quality checks on the raw axis (before resampling): a phone sensor
    # with coarse resolution repeats the same value, and impacts (hand, desk,
    # footsteps) appear as short spikes well above the sensor resolution.
    raw = np.asarray(recording.axes[axis], dtype=float)
    raw_t = np.asarray(recording.t, dtype=float)
    _values, _counts = np.unique(raw, return_counts=True)
    flat_fraction = float(_counts.max() / raw.size)
    spike_mask = np.abs(raw - float(np.median(raw))) > 0.1
    spike_events = 0
    last_spike = None
    for idx in np.flatnonzero(spike_mask):
        when = float(raw_t[idx])
        if last_spike is None or when - last_spike > 0.5:
            spike_events += 1
        last_spike = when
    duration_min = max(duration / 60.0, 1e-9)
    spike_rate = spike_events / duration_min
    data_ok = True
    if flat_fraction >= 0.5:
        data_ok = False
        warnings.append(
            "هشدار کیفیت داده: بیشتر نمونه‌ها ثابت‌اند ("
            f"{flat_fraction * 100:.0f}٪). لرزش ساختمان زیر دقت سنسور گوشی است و "
            "نتیجه قابل اتکا نیست. گوشی را صاف روی کف سخت بگذار، به آن دست نزن و "
            "دوباره ضبط کن."
        )
        warnings_en.append(
            f"Data quality warning: most samples are constant "
            f"({flat_fraction * 100:.0f}%). The building vibration is below the phone "
            "sensor resolution, so the result is not reliable. Place the phone flat on a "
            "hard floor, do not touch it, and record again."
        )
    if spike_events >= 6 and spike_rate >= 6.0:
        data_ok = False
        warnings.append(
            f"هشدار کیفیت داده: {spike_events} ضربه یا تکان در سیگنال هست. "
            "این ضربه‌ها قلهٔ ساختگی می‌سازند و نتیجه قابل اتکا نیست. گوشی را صاف "
            "روی کف سخت و دور از میز بگذار، در طول ضبط به آن دست نزن و دوباره "
            "ضبط کن."
        )
        warnings_en.append(
            f"Data quality warning: {spike_events} impacts or shocks are in the signal. "
            "These create false peaks and the result is not reliable. Place the phone "
            "flat on a hard floor away from desks, do not touch it during recording, "
            "and record again."
        )

    # Multi-peak check: warn if a second peak away from the main one is strong.
    if band_p.size >= 3:
        far = np.where(np.abs(band_f - peak_hz) > max(0.2, 4.0 * resolution))[0]
        if far.size:
            second_idx = int(far[int(np.argmax(band_p[far]))])
            if band_p[second_idx] >= 0.5 * peak_psd:
                warnings.append(
                    "هشدار: چند قلهٔ قوی در بازه وجود دارد (مود دوم احتمالی در "
                    f"{band_f[second_idx]:.2f} Hz). تفسیر پریود را با احتیاط انجام بده."
                )
                warnings_en.append(
                    "Warning: several strong peaks exist in the band (possible second "
                    f"mode at {band_f[second_idx]:.2f} Hz). Interpret the period with care."
                )
    # Harmonic / false-peak check: if a strong sub-peak exists at f/2 or f/3,
    # the reported peak may be a harmonic rather than the fundamental mode.
    for divisor in (2, 3):
        sub = peak_hz / divisor
        if f_min <= sub <= f_max:
            sub_idx = int(np.argmin(np.abs(band_f - sub)))
            if 0 <= sub_idx < band_p.size and band_p[sub_idx] >= 0.3 * peak_psd:
                warnings.append(
                    "هشدار: قلهٔ گزارش‌شده ممکن است هارمونیک باشد (فرکانس پایین‌تر "
                    f"{sub:.2f} Hz قلهٔ قوی دارد). مود اول ساختمان احتمالاً فرکانس پایین‌تر است."
                )
                warnings_en.append(
                    "Warning: the reported peak may be a harmonic (the lower frequency "
                    f"{sub:.2f} Hz has a strong peak). The first building mode is probably "
                    "the lower frequency."
                )
                break
    # Phone-movement check on the vertical axis (gravity should be ~constant).
    if "z" in recording.axes:
        z_std = float(np.std(recording.axes["z"]))
        if z_std > 0.3:
            warnings.append(
                "هشدار کیفیت داده: گوشی احتمالاً در طول ضبط جابه‌جا یا تکان خورده است "
                f"(پراکندگی شتاب عمودی {z_std:.2f} m/s²). گوشی را ثابت روی کف بگذار و دوباره ضبط کن."
            )
            warnings_en.append(
                "Data quality warning: the phone was probably moved or shaken during "
                f"recording (vertical acceleration spread {z_std:.2f} m/s²). Place the "
                "phone still on the floor and record again."
            )
            data_ok = False
    trace_id = (recording.meta.get("sha256") or "")[:8] or recording.source

    return PulseAnalysis(
        source=recording.source,
        axis=axis,
        fs_hz=float(fs),
        dt=float(1.0 / fs),
        n_samples=int(signal_ms2.size),
        duration_s=duration,
        rms_ms2=rms,
        f_min_hz=float(f_min),
        f_max_hz=float(f_max),
        freqs_hz=freqs,
        psd=psd,
        peak_hz=float(peak_hz),
        peak_psd=peak_psd,
        snr=float(snr),
        resolution_hz=float(resolution),
        quality=quality,
        quality_en=quality_en,
        flat_fraction=flat_fraction,
        spike_events=int(spike_events),
        data_ok=data_ok,
        trace_id=trace_id,
        warnings=warnings,
        warnings_en=warnings_en,
        time_s=time_s,
        signal_ms2=signal_ms2,
    )


# ---------------------------------------------------------------------------
# Comparison with Standard 2800
# ---------------------------------------------------------------------------
def compare_code(period_s: float, code: CodePeriod) -> PulseComparison:
    """Compare a measured period with the empirical period of 2800."""
    if not (period_s > 0):
        raise ValueError("پریود اندازه‌گیری‌شده باید بزرگ‌تر از صفر باشد.")
    ratio = float(period_s / code.period_s)
    within_cap = period_s <= code.cap_s
    if within_cap:
        # Much shorter than the empirical relation is also a warning.
        severity = "ok" if ratio >= 0.7 else "warn"
        verdict = "زیر سقف ۱٫۴ برابر پریود تجربی"
        verdict_en = "Below the 1.4x analysis cap"
    else:
        severity = "warn"
        verdict = "بیش از سقف ۱٫۴ برابر پریود تجربی"
        verdict_en = "Above the 1.4x analysis cap"
    if ratio < 0.7:
        note = (
            "پریود اندازه‌گیری‌شده خیلی کمتر از رابطهٔ تجربی است؛ "
            "اندازه‌گیری روی کف/تکیه‌گاه سخت یا ارتعاش نزدیک به پایه را بررسی کنید."
        )
        note_en = (
            "Measured period is much lower than the empirical relation; check a recording on a "
            "floor or stiff base, or vibration close to the foundation."
        )
    elif ratio > CODE_CAP_FACTOR:
        note = (
            "پریود اندازه‌گیری‌شده از سقف تحلیل آیین‌نامه بیشتر است؛ "
            "سختی سازه کمتر از انتظار است و باید بررسی شود."
        )
        note_en = (
            "Measured period is above the code analysis cap; the structure is less stiff "
            "than expected and should be reviewed."
        )
    else:
        note = "پریود اندازه‌گیری‌شده در محدودهٔ انتظار رابطهٔ تجربی است."
        note_en = "Measured period is within the range expected from the empirical relation."
    return PulseComparison(
        measured_s=float(period_s),
        code_s=float(code.period_s),
        ratio=ratio,
        cap_s=float(code.cap_s),
        within_cap=within_cap,
        verdict=verdict,
        severity=severity,
        note=note,
        verdict_en=verdict_en,
        note_en=note_en,
    )
