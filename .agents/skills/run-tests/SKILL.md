---
name: run-tests
description: Run the Saze Pulse test suite correctly (offscreen Qt, UTF-8 encoding).
---

# Run tests

## When to use
Use this skill whenever you need to verify a change to `core.py`, `ui/`, or the recording server.

## Steps

1. Set the Qt platform to offscreen so no display is required:
   ```
   set QT_QPA_PLATFORM=offscreen
   ```
2. Set UTF-8 output encoding:
   ```
   set PYTHONIOENCODING=utf-8
   ```
3. Run the full suite from the project root:
   ```
   python -m unittest tests.test_pulse
   ```
4. Expect `Ran 21 tests` and `OK`. A `ResourceWarning` about uncollectable objects at shutdown is normal and not a failure.

## Single test
To run one test class or method:
```
python -m unittest tests.test_pulse.PulseCoreTest.test_peak_period_of_known_signal
```

## Notes
- Always run from the `saze_pulse/` directory (where `main.py` lives).
- Do not skip or weaken tests. If a test fails, fix the cause.