# Changelog — Saze Pulse (نبض سازه)

All notable changes of this project are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [1.1.0] — 2026-12-25

### Added
- Complete English interface (LTR) next to the Persian interface (RTL), with a
  flag switcher in the header and a saved language choice.
- Bilingual PNG card and one-page PDF report; new help text in both languages.
- Realistic synthetic demo recording (`samples/pulse_demo.csv`, peak ≈2.15 Hz,
  T ≈0.466 s) that is clearly marked in the UI and in exports.
- Automatic recalculation when height, structural system or search band changes.
- Warning when the lower search bound is below 0.5 Hz (phone sensor noise).
- Warning colour when the measured period is far below the empirical relation
  (ratio < 0.7).
- `is_demo` flag on recordings, read only from the `# demo=...` CSV header.
- Linux builds and release artifacts built in GitHub Actions.
- Tests for bilingual UI parity and demo detection (24 tests).
- New documentation images, banner and workflow diagram.

### Changed
- Welch PSD now uses 16 s segments (frequency resolution 0.0625 Hz at 50 Hz).
- Peak refinement is clamped to the selected search band.
- Second-peak detection ignores bins close to the main peak.
- The measured period and search band are described clearly in the UI; the
  measured period comes from the recording and does not change with height.
- Updated help: SNR thresholds, frequency resolution and the Standard 2800
  edition (5th edition) now match the code.
- Output-card preview is scaled to fit the full card inside its tab.
- Updated docs and screenshots.

### Fixed
- Windows title bar no longer shows both languages at the same time.
- Persian leftovers in the card/PDF (`1/T code`, `0.5 to 10`) are localized.
- Persian help list items that started with a Latin word now align correctly.
- Preview of the output card is no longer cropped at the top.

## [1.0.3] — 2026-12-24
- Bilingual (Persian/English) UI with flag switcher, bundled Vazirmatn font,
  regenerated screenshots.

## [1.0.2] — 2026-12-24
- Version 1.0.2 release with Windows build.

## [1.0.1] — 2026-12-24
- Bug fixes and packaging updates.

## [1.0.0] — 2026-12-24
- First release: phone recording page, Welch PSD peak analysis, Standard 2800
  comparison, data-quality warnings, PNG card and PDF report.
