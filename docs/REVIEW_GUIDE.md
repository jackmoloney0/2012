# CHRONOS — review guide

This guide tells you **where every feature lives in `CHRONOS.circ`**, how it works, and how it was
verified. Every subcircuit also has a title and short notes written on its canvas, with the
feature numbers (#1, #2 …) from the planning list, so you can cross-reference while you click
around in Logisim.

![Front panel](images/front_panel.png)

---

## 1. How to open and run it

1. Open `CHRONOS.circ` in **Logisim-Evolution 5.0.0** (the version your Lab 4 file was saved with).
2. Check **Simulate ▸ Auto-Tick Frequency** shows **64 Hz**, then **Simulate ▸ Auto-Tick Enabled**
   (Ctrl+K). Logisim's Clock spends one tick high and one tick low, so 64 Hz ticks give a 32 Hz
   clock. The design divides that by 32 to get exact seconds. Logisim-Evolution 5.0.0 stores the
   main circuit's tick rate in the file and selects it again on opening (checked: a copy of your Lab
   4 file opens at 512 Hz; after choosing 64 Hz and saving, the file holds 64 Hz). `CHRONOS.circ` is
   saved at 64 Hz. *(An earlier version of this guide wrongly said the rate is not restored.)*
3. Use the hand (poke) tool to click buttons and toggle the three switches.

---

## 2. What changed from your Lab 4 clock

| Lab 4 | CHRONOS | Why |
|---|---|---|
| `MOD10_Counter`, `MOD6_Counter`, `MOD3_Counter` (T flip-flops, `CLK EN RST → Q CO`) | **Same cells, same next-state equations**, same pin order. Added `LOAD` + `D` (synchronous load) *below* the old pins. | Load is needed for midnight rollover, alarm COPY, preset reload, clears. Old pin positions are unchanged. |
| Digits chained by `CO → EN` on one clock | **Kept** — the clock, stopwatch, alarm timeout and presets all use your enable chain. | It is exactly the right structure for a concurrent design. |
| Hours wrap by an **asynchronous** clear when the counter reaches 24 | **Synchronous** `LOAD 0` at 23:59:59 (signal `WRAP` in `CLOCK_ENGINE`) | The counter never enters an illegal "24" state. |
| `SU.EN` tied to 1 (speed = clock speed) | `EN` = one-cycle `TICK` from the clock's own ÷32 prescaler | Real seconds from a 32 Hz clock; fast enough to catch every button press. |
| Only a global reset | SET switch + one "+1" key per digit; hour digits can never show 24–29 | Time setting was required. |
| BCD → 7-segment decoders | Hex displays + controlled buffers for blanking; 7-segment displays only for letters | Logisim's BCD decoder outputs *unknown* for 10–15, so it cannot show letters or blanks. |

**Reuse count:** your three cells are instantiated **27 times** (16 × MOD10, 8 × MOD6, 3 × MOD3).

![Your MOD10 cell, with LOAD added](images/mod10_counter.png)

---

## 3. Architecture in one picture

```
 Clock (32 Hz) ─▶ every flip-flop.  Nothing ever gates a clock.

 Buttons ─▶ INPUT_CONDITIONER ─▶ one-clock pulses
              ├─ START/STOP, RESET, SPLIT, DISMISS ─▶ straight to their own engine (work in ANY mode)
              └─ the six "+1" keys ─▶ KEY_ROUTER ◀── MODE   ("edit only what you can see")

 ┌──────────────┐ TIME ┌──────────────┐ ┌──────────────────┐ ┌──────────────────┐
 │ CLOCK_ENGINE │─────▶│ ALARM_ENGINE │ │ STOPWATCH_ENGINE │ │ COUNTDOWN_ENGINE │
 └──────┬───────┘      └──────┬───────┘ └────────┬─────────┘ └────────┬─────────┘
        └────────── 24-bit BCD "frame" buses ────┴────────────────────┘
                                   ▼
            DISPLAY_CONTROLLER: one 4-input MUX picks a frame ◀── MODE
```

**The key rule:** `MODE` (which function you are looking at) goes **only** to `KEY_ROUTER` and
`DISPLAY_CONTROLLER`. It never reaches an engine's clock, enable or reset. That is why every
function keeps running while you look at another one. `tools/check_design.py` proves this on the
saved file (rule R4).

![Motherboard](images/motherboard.png)

### Subcircuit map (21 subcircuits)

| Level | Subcircuit | Role |
|---|---|---|
| Panel | `main` | Front panel: displays, LEDs, buttons, switches, labels — and one `CHRONOS_CORE` |
| Motherboard | `CHRONOS_CORE` | Wires the blocks together with named tunnels (three labelled columns) |
| Control | `TIMEBASE` | Free-running ÷32: 2 Hz / 4 Hz flash signals, 8 Hz key-repeat pulse |
| | `INPUT_CONDITIONER` | 20 × `KEY_SYNC` + hold-to-repeat |
| | `MODE_CONTROL` | Mode keys → encoder → 2-bit T-flip-flop register → decoder |
| | `KEY_ROUTER` | Sends "+1" keys only to the function on screen; flags refused presses |
| | `ERROR_LIGHT` | 1-second error lamp |
| Engines | `CLOCK_ENGINE` | 24-hour time (your Lab 4 chain) + set logic + hour rules |
| | `ALARM_ENGINE` | Alarm time, match, ring/timeout/missed |
| | `STOPWATCH_ENGINE` | HH:MM:SS.t, split |
| | `COUNTDOWN_ENGINE` | Preset + down-counter + RUN/PAUSED/DONE control |
| Display | `DISPLAY_CONTROLLER` | Frame MUX, 12-hour view, blanking, legend, A/P, picture-in-picture |
| | `HOUR12_CONVERTER` | 24 h → 12 h + PM (combinational) |
| | `ALERT_FLASHER` | Alarm 2 Hz, countdown 4 Hz |
| Cells | `MOD10_Counter` `MOD6_Counter` `MOD3_Counter` | Your cells + synchronous LOAD |
| | `MOD10_Down` `MOD6_Down` | Down-counters with borrow + LOAD (countdown) |
| | `MOD32_Prescaler` | 5-bit ÷32 with synchronous clear |
| | `KEY_SYNC` | 2 D flip-flops → clean level + one-cycle pulse per press |

---

## 4. Feature map — the 20 features built

| # | Feature | Where to look | How it works | Verified by |
|---|---|---|---|---|
| 1 | Per-digit time setting + seconds "hack" | `CLOCK_ENGINE` (ENABLE CHAIN, HOUR RULES), `KEY_ROUTER` | SET holds the clock's own prescaler at 0 (seconds stop). Each +1 key pulses one digit's EN, with carries blocked. On release, the next second is a full second. | `CLOCK_ENGINE` test (5,375 rows); demo test |
| 2 | One shared 12/24 converter | `HOUR12_CONVERTER` (inside `DISPLAY_CONTROLLER`) | Stores nothing. Decodes the hour into cases; a 4-input MUX selects HU / HU−2 / HU+8 / 2. The time is only ever kept in 24 h. | All 24 hours tested; display test; demo |
| 3 | 12 h leading-zero blanking | `DISPLAY_CONTROLLER` → BLANKING | `ON_H10` disables the tens digit's controlled buffer → the hex display goes blank | Display test; demo (" 2:23:00 P") |
| 7 | Alarm controller | `ALARM_ENGINE` | ONE 24-bit comparator, MATCH → rising-edge TRIG, RINGING flip-flop. Stops on DISMISS, ARM off, SET on, or **exactly 30 clock seconds** (MOD10 × MOD3 timeout counter). | `ALARM_ENGINE` test (549 rows); demo: rings at exactly 14:25:30 |
| 8 | Missed-alarm light | `ALARM_ENGINE` → MISSED | Set by timeout, cleared by DISMISS | `ALARM_ENGINE` test |
| 9 | Different flash rates | `ALERT_FLASHER` | RINGING × 2 Hz; countdown DONE × 4 Hz | Flasher test; every system row |
| 11 | Alarm COPY TIME | `ALARM_ENGINE` | COPY loads the clock time into the alarm counters (synchronous LOAD) | `ALARM_ENGINE` test; demo step 3 |
| 13 | Countdown preset memory | `COUNTDOWN_ENGINE` (PRESET row, `LOADC`) | While idle, COUNT copies PRESET every clock; RESET reloads it | Countdown test against a model on every row (5,241 rows) |
| 14 | Timers start on a full second | Own `MOD32_Prescaler` in clock, stopwatch, countdown | Prescaler cleared on start/reset; pause keeps its phase | Block tests (exact cycle timing); demo: 00:00:50 after exactly 15 s |
| 15 | Stopwatch SPLIT | `STOPWATCH_ENGINE` (HOLD, `SPLIT_REGISTER`, MUX) | SPLIT copies the live value into a 28-bit register and shows it; counting continues | Stopwatch test against a model (5,223 rows); concurrency C6 |
| 16 | Last-10-seconds warning | `COUNTDOWN_ENGINE` (WARN) + `DISPLAY_CONTROLLER` (WARNOFF) | Running with < 10 s left → digits flash at 2 Hz | Display test; countdown test; demo |
| 19 | Stopwatch tenths | `STOPWATCH_ENGINE` → TENTHS PATTERN | Prescaler states 2, 5, 8, 11, 15 decoded → exactly 10 pulses per 32 clocks | Stopwatch test; demo shows exactly 00:00:10.0 |
| 20 | Mode legend | `DISPLAY_CONTROLLER` → LEGEND | MUX of fixed segment patterns: CL / AL / St / Cd | Display test; every system row |
| 21 | Status lights | Front panel; `CHRONOS_CORE` outputs | Mode, 24H, SET, ARMED, RINGING, MISSED, RUN, SPLIT, PAUSED, DONE, ERROR | Every LED compared on every system row |
| 22 | Picture-in-picture | `DISPLAY_CONTROLLER` → PICTURE-IN-PICTURE | Shows the countdown if it is active, else the stopwatch if running. MM:SS, or HH:MM once over an hour. | Display test; demo (countdown visible from CLOCK mode) |
| 23 | Heartbeat colon | `CLOCK_ENGINE` (HEART) + `DISPLAY_CONTROLLER` → COLON | Colon on for the first half of each clock second; solid while SET | Display test; system tests |
| 24 | Error light | `KEY_ROUTER` (ERR_KEY), `COUNTDOWN_ENGINE` (ERR_CD), `ERROR_LIGHT` | Refused press → lamp on for exactly 1 s | `ERROR_LIGHT` test; concurrency C4 |
| 26 | Hold-to-repeat | `INPUT_CONDITIONER` → HOLD-TO-REPEAT | After 0.5 s held, the key repeats 8 times a second | Input test against a model (606 rows); concurrency C5 |
| 27 | 24-bit frame buses | `CHRONOS_CORE`, `DISPLAY_CONTROLLER`, `ALARM_ENGINE` | Each function exports HHMMSS as one 24-bit BCD bus: one display MUX, one alarm comparator | All system tests |
| 28 | Automatic wiring checks | `tools/check_design.py` | Rebuilds every net from the saved file; checks rules R1–R6 (below) | Mutation-tested: it catches a wrongly wired clock and a mode signal leaking into an engine |

### Design rules proven by `tools/check_design.py`

```
R1 single clock: every clock input is on CLK                  PASS
R2 no gated clocks: only the CLK pin / Clock drives CLK       PASS
R3 async resets only from the global RST                      PASS
R4 mode isolation: MODE / M_* never reach the four engines    PASS
R5 no floating inputs                                         PASS
R6 no short circuits (one driver per net)                     PASS
```

---

## 5. Features I pushed back on (not built)

You asked me to push back on unnecessary features. These nine add risk or clutter without earning
marks, and the brief doesn't ask for them:

| # | Feature | Why it was dropped |
|---|---|---|
| 4 | Day-of-week | Meaningless without a calendar; set by hand; no marks |
| 5 | Calendar + leap years | Large (month lengths, leap years, its own setting UI), 0 % of the marks, many new edge cases |
| 6 | Second time zone | Not asked for; adds a mode and its own setting rules |
| 10 | Snooze | The brief defines the alarm's life cycle exactly (ring → dismiss or 30 s). Snooze adds a third exit path the demo never uses |
| 12 | Second alarm | Doubles the alarm hardware and UI for no graded benefit |
| 17 | Quick presets | Redundant with +1 keys, hold-to-repeat and preset memory |
| 18 | Interval / Pomodoro | Not asked for; complex automatic reloading |
| 25 | Power-on lamp test | Cosmetic gimmick; adds logic to every display path |
| 29 | "Watch-chip" shared ALU | An alternative architecture, not a feature. It would replace your Lab 4 counters and make one bug break everything |

I had also said #19 (tenths) was impossible with power-of-two tick rates. That was wrong: decoding
5 states of the 16-state prescaler pattern gives exactly 10 pulses per second, so it is built.

---

## 6. Components used (all from your lecture list)

Input/output pins, constants, splitters, tunnels, LEDs, hexadecimal displays, 7-segment displays,
AND / OR / NOT / NOR / XOR gates, controlled buffers, multiplexers, comparators, a subtractor,
D flip-flops, T flip-flops, a register, and the clock.

**Buttons** are not in the lecture list, but the brief explicitly asks for "button inputs".
No ROM/RAM, no built-in Counter component, and no Real-Time Clock component (5.0.0 has one, which
would trivialise the project).

**Size (flattened):** 197 flip-flops + a 28-bit register, 1,075 gates, 12 multiplexers,
5 comparators, 11 hex displays, 3 seven-segment displays, 23 LEDs, 18 buttons.

---

## 7. Naming conventions

| Prefix | Meaning | Example |
|---|---|---|
| `K_` | Raw button (front panel → core) | `K_DISMISS`, `K_H10` |
| `SW_` / `S_` | Raw switch / synchronised switch level | `SW_SET` → `S_SET` |
| `P_` | One-clock pulse from a button | `P_CD_SS` |
| `UP_`, `UPC_`, `UPA_`, `UPT_` | "+1" pulse: raw / routed to Clock / Alarm / Timer | `UPC_M1` |
| `M_` / `MODE` | Display mode lines (display + router only) | `M_ALARM` |
| `D_`, `P1..P4` | Digit buses to the main / picture-in-picture displays | `D_H10` |
| `LED_` | Status light outputs | `LED_CD_DONE` |
| Digit names (from Lab 4) | `HT HU MT MU ST SU` = hours/minutes/seconds tens/units | `A_HU` = alarm hours units |
| `CO_` / `BO_` | Carry out (up) / borrow out (down) | `CO_SU`, `BO_ST` |

---

## 8. How it was verified

Everything below ran in the **official Logisim-Evolution 5.0.0**, headless, using its test-vector
mode on the delivered `CHRONOS.circ` (`python3 tools/run_all_tests.py`).

| Suite | Rows | Failures |
|---|---|---|
| 7 cells (every state, hold, carry/borrow, load of every value, reset) | 750 | 0 |
| 9 blocks (stopwatch, countdown and input conditioner compared against a Python model on every row) | 17,595 | 0 |
| 12-hour converter (all 24 hours), flasher, display controller | 118 | 0 |
| Whole system: your demo sequence (163 s) + concurrency matrix (125 s), every output compared with a reference model on every row | 18,696 | 0 |
| Operating procedures from the user manual (SET + RESET ALL, seconds keys) | 1,003 | 0 |
| The manual-check tables of the PDF build guides | 1,244 | 0 |
| **Total** | **39,406** | **0** |

The concurrency matrix covers:
- stopwatch + countdown + alarm while switching modes every 3 s;
- reset isolation (each RESET or DISMISS touches only its own function);
- midnight rollover with the stopwatch running;
- every error-light case;
- hold-to-repeat;
- split while switching modes;
- the alarm while disarmed.

The `.txt` files in `tests/vectors/` can be loaded directly into Logisim (Simulate ▸ Test Vector) if
you want to watch them run yourself.

**What tests can't cover:** test vectors drive pins, not buttons, and they read pins, not displays.
The front panel (`main`) is therefore checked by the design-rule checker (it rebuilds the panel's
nets) and by screenshots taken in the real Logisim GUI.

---

## 9. Known limitations (honest list)

* **Real time depends on the 64 Hz setting**, and Logisim must keep up. Headless it simulated
  about 2,000 clock rows per second, so 64 per second has plenty of margin.
* **Setting digits don't carry** (e.g. minutes units 9 → 0 leaves the tens alone). This is
  deliberate, so a setting key only changes the digit above it.
* If you set the clock *exactly onto* the alarm time and switch SET off, the alarm rings at once,
  because that is a genuine match.
* The stopwatch wraps to 0 after 99:59:59.9. The countdown maximum is 99:59:59.
* The tenths digit advances every 3 or 4 clock cycles (94 ms or 125 ms); every second still
  contains exactly 10 tenths.
* `CHRONOS.circ` is produced by the Python scripts in `tools/chronos/`. If you edit the circuit by
  hand in Logisim, **don't run `build.py` again** (it would overwrite your edits). You can still
  run `tools/check_design.py` and the individual `test_*.py` scripts, which read the saved file.
