# CHRONOS — multi-function digital clock (Logisim-Evolution 5.0.0)

An evolution of my Lab 4 clock: 24-hour master clock with 12/24-hour display, alarm, stopwatch
(with tenths and split) and countdown timer, **all running at the same time**. The display is only
a window onto whichever function you choose.

| File | What it is |
|---|---|
| `CHRONOS.circ` | **The circuit.** Open in Logisim-Evolution 5.0.0; check Auto-Tick Frequency = 64 Hz (saved in the file), then Auto-Tick Enabled |
| `CHRONOS_Documentation/` | **PDF set:** index, 11 build guides, architecture specification, design report, user manual |
| `docs/REVIEW_GUIDE.md` | Where every feature lives, how it works, what changed from Lab 4, test evidence, design rules, known limits |
| `docs/USER_MANUAL.md` | How to operate it, plus a step-by-step script for the required demonstration |
| `tests/RESULTS.md` | Latest test run: every Logisim test-vector row passed (see the file for the count) |
| `tests/vectors/` | The test vectors (load them in Logisim with Simulate ▸ Test Vector) |
| `original/Lab4.circ` | My original Lab 4 clock, for comparison |
| `tools/` | Generator, Logisim test runner, design-rule checker, PDF documentation builder (`tools/docs/`) |

## Re-running the checks

```bash
tools/get_logisim.sh
```

```bash
python3 tools/run_all_tests.py
```

`run_all_tests.py` rebuilds `CHRONOS.circ`, runs `tools/check_design.py`, runs every test suite in
the real Logisim (headless; needs Java and `xvfb-run`), and rewrites `tests/RESULTS.md`.
