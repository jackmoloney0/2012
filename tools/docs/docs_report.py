"""Design_Report.pdf."""
import os
from htmlkit import table, figure, svg_figure, inline, md, callout, esc
from pdfbuild import Doc
import guidekit as G
import diagrams as DG
import netdata, stats

ROOT = netdata.ROOT
SCR = 'file://' + os.path.join(ROOT, 'docs', 'pdf_assets', 'screens')
EXP = 'file://' + os.path.join(ROOT, 'docs', 'pdf_assets', 'export_svg')


def report():
    flat = stats.flattened()
    res = G.results()
    tp = sum(v[1] for v in res.values())
    tf = sum(v[2] for v in res.values())
    ffs = flat['D Flip-Flop'] + flat['T Flip-Flop']
    gates = sum(v for k, v in flat.items() if k.endswith('Gate'))
    d = Doc('Design_Report', 'CHRONOS · Design report', 'CHRONOS — Design Report',
            'A concurrent multi-function digital clock in Logisim-Evolution, evolved from the Lab 4 clock',
            'CHRONOS · Design report',
            [('Deliverable', '`CHRONOS.circ` (Logisim-Evolution 5.0.0), this report, the user manual, build guides'),
             ('Size', '21 subcircuits; %d flip-flops + one 28-bit register; %s gates (flattened)' % (ffs, format(gates, ','))),
             ('Verification', '%s Logisim test-vector rows passed, %d failed; design rules R1–R6 pass; front panel '
                              'run interactively in the Logisim GUI' % (format(tp, ','), tf))])
    d.h2('Executive summary', num='1')
    d.md("""
CHRONOS turns the Lab 4 six-digit counter clock into a complete multi-function digital clock: a 24-hour
master clock with time setting and 12/24-hour display, an alarm with automatic 30-second shut-off, a
stopwatch with tenths and split, and a countdown timer with preset memory. The defining property is
**concurrency**: all four functions run all the time from one 32 Hz clock, and the display is only a
window that chooses which one to show. This is guaranteed by the structure of the circuit — the display
selection is physically connected only to the display controller and the key router — and it is proved
on the saved file by an automatic design-rule check.

The Lab 4 counter cells were kept with their exact next-state equations and gained a synchronous LOAD;
they are used 27 times. Everything is built from lecture-permitted components, in the same tunnel style
as the Lab 4 file.

Verification was done at four levels: %s rows of Logisim test vectors covering every cell, every block and
the whole system (0 failures), a design-rule check of the saved file, a pin-by-pin cross-check of the build
guides against the file, and an interactive run of the front panel in the Logisim GUI through the required
demonstration sequence. Limitations are listed honestly in section 15.
""" % format(tp, ','))
    d.h2('Objectives', num='2')
    d.add(table(['Area (weight)', 'Requirement from the brief', 'Met by'], [
        ['Clock (20)', 'HH:MM:SS 24-hour, time setting, correct rollover; 12/24-hour with A/P', 'CLOCK_ENGINE, '
         'HOUR12_CONVERTER, DISPLAY_CONTROLLER'],
        ['Alarm (20)', 'set HH:MM:SS with buttons, compare, flashing indicator, manual disable, 30 s auto-off, no '
         're-trigger, visual feedback', 'ALARM_ENGINE, ALERT_FLASHER'],
        ['Timers (20)', 'stopwatch start/stop/resume/reset keeping its value; countdown set/start/pause/resume/reset, '
         'stops at zero, completion indication; both in the background', 'STOPWATCH_ENGINE, COUNTDOWN_ENGINE'],
        ['Concurrency (25)', 'display selection must never gate a subsystem', 'architecture; rule R4'],
        ['UI (10)', 'clear operation and feedback', 'front panel, legend, status lights, error light, PiP'],
        ['Manual (5)', 'user documentation', 'User_Manual.pdf'],
    ], cls='compact', widths=['15%', '55%', '30%']))
    d.h2('Architecture', num='3')
    d.add(svg_figure(DG.system_block(), 'Block diagram of the motherboard `CHRONOS_CORE`.', 'concept'))
    d.md("""
**Alternatives considered.** Three architectures were compared during planning:

1. *One set of counters re-used per mode* (the display mode decides what the counters count). Smallest, but
   a function stops whenever it is not shown — it fails the concurrency requirement outright.
2. *A shared “watch chip”* (one arithmetic unit time-sharing all functions under a sequencer). Elegant on
   silicon, but it replaces the Lab 4 counters, makes every function depend on one complex controller, and
   is hard to test in Logisim.
3. *Independent engines with a display window* (chosen). Each function owns its counters and its own
   prescaler; the display only multiplexes 24-bit time frames. It costs more gates, but concurrency follows
   from the wiring itself, every engine can be tested alone, and the Lab 4 counters are re-used directly.

**One clock, enables only.** All %d flip-flops are clocked by the same `CLK`. Each engine is told *when* to
act by one-cycle enable pulses from its own `MOD32_Prescaler`. There are no gated or divided clocks, so
there is no clock skew and the simulation is deterministic.

**21 subcircuits in four levels:** the front panel (`main`), the motherboard (`CHRONOS_CORE`), 12 blocks
(control, engines, display) and 7 reusable cells.
""" % ffs)
    d.add(svg_figure(DG.hierarchy(), 'Subcircuit hierarchy.', 'concept'))
    d.h2('Reuse of the Lab 4 clock', num='4')
    d.add(figure(SCR + '/lab4_main.png', 'The original Lab 4 clock (`original/Lab4.circ`) running in '
                 'Logisim-Evolution 5.0.0: six counter cells chained CO → EN, with an asynchronous reset at 24.',
                 'shot', width='170mm'))
    d.add(table(['Lab 4', 'CHRONOS', 'Why'], [
        ['MOD10 / MOD6 / MOD3 cells (T flip-flops; `CLK EN RST → Q CO`)', 'Same cells, same next-state equations, '
         'same pin order; `LOAD` and `D` added below: `Ti = LOAD\'·TCi + LOAD·(Qi ⊕ Di)`', 'Loading is needed for '
         'midnight rollover, alarm COPY, preset reload and clears'],
        ['Digits chained `CO → EN`', 'Kept in the clock, stopwatch, alarm timeout and presets', 'It is exactly the '
         'right structure for a design with one clock'],
        ['Asynchronous clear when the hours reach 24', 'Synchronous load of 00 at 23:59:59 (`WRAP`)', 'The counter '
         'never enters an illegal “24” state'],
        ['Seconds enabled every clock (`EN_SU = 1`)', '`EN_SU = TICK` from a ÷32 prescaler at 32 Hz', 'Real seconds '
         'while the fast clock still catches every button press'],
        ['Only a global reset', 'SET switch, one +1 key per digit, hour rules', 'Time setting is required'],
        ['BCD → 7-segment decoders', 'Hex digit displays + controlled buffers; 7-segment displays for letters',
         'Logisim’s BCD decoder gives unknown outputs for 10–15, so it cannot blank or show letters'],
    ], cls='compact', widths=['30%', '40%', '30%']))
    d.md('The three Lab 4 cells are instantiated **27 times** (16 × MOD10, 8 × MOD6, 3 × MOD3). The two new '
         'down-counters follow exactly the same template.')
    d.add(svg_figure(DG.counter_cell(), 'Datapath of a counter cell: Lab 4 count logic, new load selector, T '
                     'flip-flops.', 'concept'))
    d.h2('Timekeeping', num='5')
    d.add(svg_figure(DG.enable_chain(), 'The clock digits: the Lab 4 enable chain with setting keys.', 'simpl'))
    d.md("""
The clock is the Lab 4 chain HT HU : MT MU : ST SU with three additions. A private prescaler makes `TICK`;
**SET** holds that prescaler cleared, which freezes the seconds and makes the first second after SET a full
second (so the clock can be started exactly on a reference second). While SET is on, each +1 key enables
one digit and the carries are blocked, so setting never ripples into other digits. Three synchronous load
conditions keep the hours legal: `WRAP` at 23:59:59, and `FIX1`/`FIX10` while setting (23 → 20, and tens
1 → 2 with units ≥ 4 → 20). The result is that 24–29 can never be displayed, during counting or setting.

*Why synchronous?* Lab 4's asynchronous clear at 24 works, but it makes the counter briefly hold an illegal
value and depends on gate delays; a load on the clock edge is clean and fits the one-clock rule.
""")
    d.add(svg_figure(DG.timing_second(), 'SET release: the first TICK comes exactly 32 cycles later.', 'simpl'))
    d.h2('12/24-hour display', num='6')
    d.md("""
The clock always counts in 24-hour time. `HOUR12_CONVERTER` is purely combinational: it decodes the hour
into cases and a 4-input multiplexer chooses the units digit (unchanged, −2 via the Arithmetic subtractor,
+8 via an OR, or the constant 2 at midnight); `PM` drives the A/P letter. Because nothing is stored, flipping
the 24-HOUR switch can never disturb timekeeping — it only changes what the display shows. In 12-hour view
a leading zero is blanked (` 2:23:00 P`). The converter was tested for all 24 hours.
""")
    d.h2('Alarm', num='7')
    d.add(svg_figure(DG.fsm_alarm(), 'Alarm states.', 'simpl'))
    d.md("""
The alarm time lives in six counters whose only enables are the routed +1 keys; COPY TIME loads the
current time into all six at once. **One** 24-bit comparator compares the alarm frame with the clock frame
— the benefit of exporting every time as one bus. The alarm starts only on the **rising edge** of the match
(a D flip-flop remembers the previous match), so it cannot re-trigger during the matching second or after a
DISMISS. Ringing stops on DISMISS, ALARM ON off, SET on, or after **exactly 30 clock seconds** counted by a
MOD10 × MOD3 timeout counter; a timeout lights MISSED until DISMISS. The RINGING lamp flashes at 2 Hz.
""")
    d.h2('Stopwatch', num='8')
    d.add(svg_figure(DG.timing_tenths(), 'Tenths from a 32 Hz clock.', 'simpl'))
    d.md("""
A tenth of a second is 3.2 clock cycles, which no plain divider produces. Decoding five states (2, 5, 8,
11, 15) of the stopwatch prescaler's low four bits gives exactly 10 pulses every 32 cycles: every second has
exactly ten tenths, each 94 or 125 ms long. The prescaler only counts while running and is cleared by RESET,
so timing starts from zero and STOP/START keeps the fraction of a second. SPLIT copies the live 28-bit value
into a register and shows it while the counters keep running. The range is 00:00:00.0 to 99:59:59.9.
""")
    d.h2('Countdown timer', num='9')
    d.add(svg_figure(DG.fsm_countdown(), 'Countdown states.', 'simpl'))
    d.md("""
The countdown separates **preset** (six up-counters set with the +1 keys while idle) from **count** (six
down-counters with a borrow chain). While idle the count copies the preset on every clock, so what you set
is what you see; RESET reloads it and START after DONE runs the same time again (preset memory). The
seconds-units enable is blocked at 00:00:00, so the count can never wrap below zero, and the state machine
moves to DONE, which flashes at 4 Hz — deliberately a different rate from the alarm. Pausing keeps the
prescaler's phase. In the last 10 seconds the digits flash. START with nothing to count is refused with the
error light.
""")
    d.h2('Mode control and display', num='10')
    d.add(svg_figure(DG.display_path(), 'Display path.', 'concept'))
    d.md("""
`MODE_CONTROL` is a 2-bit register of T flip-flops (encoder → register → decoder). It selects the frame and
the legend letters (CL, AL, St, Cd). The display controller formats the selected frame: 12/24-hour view,
blanking with controlled buffers (a Hex Digit Display shows nothing when its input floats), the tenths digit
and decimal point in STOPWATCH mode, the colon heartbeat in CLOCK mode, and a **picture-in-picture**
display that keeps a running countdown or stopwatch visible from any mode. `KEY_ROUTER` sends the +1 keys
only to the function on screen; refused presses light the ERROR lamp for one second.
""")
    d.h2('Concurrency', num='11')
    d.md("""
Concurrency is the most heavily weighted requirement and is achieved by construction:

- every engine has its own counters and prescaler and runs from the common clock all the time;
- the mode signals reach only the display controller and the key router — `tools/check_design.py` traces
  every net of the saved file and proves that no mode signal reaches an engine (rule R4);
- START/STOP, RESET, SPLIT and DISMISS go straight to their engine, so they work from any screen.

The evidence is both static (rule R4) and dynamic: the concurrency vector runs stopwatch, countdown and
alarm together while switching modes every 3 s, and in the GUI run the countdown finished and the alarm
rang while CLOCK was shown, with DISMISS leaving the countdown's DONE untouched.
""")
    d.h2('Efficiency and design decisions', num='12')
    d.add(table(['Decision', 'Alternative', 'Reason'], [
        ['Keep the Lab 4 T-flip-flop cells and add a synchronous load', 'Built-in Counter component', 'Reuse and '
         'originality; the brief rewards evolving Lab 4; the Counter is not on the lecture list'],
        ['Enables, never gated clocks', 'Divided clocks per function', 'No skew, deterministic simulation, simpler '
         'testing'],
        ['Export every time as one 24-bit BCD frame', 'Route 24 separate digits', 'One display MUX and one alarm '
         'comparator instead of six of each'],
        ['Hex displays + controlled buffers', 'BCD → 7-segment decoder', 'The decoder cannot blank or show letters'],
        ['Rising-edge alarm trigger', 'Level-sensitive match', 'Prevents re-triggering in the matching second'],
        ['Decoded prescaler pattern for tenths', 'Non-power-of-two divider or a faster clock', 'Exactly 10 tenths per '
         'second at the 32 Hz clock'],
        ['KEY_SYNC on every input', 'Raw buttons into counters', 'One clean pulse per press; no half-seen presses'],
        ['Nine of the 29 planned features not built (calendar, second time zone, snooze, second alarm, quick '
         'presets, interval timer, lamp test, day-of-week, shared ALU)', 'Build all 29', 'They add risk and clutter '
         'without earning marks; the brief asked for unnecessary features to be pushed back '
         '(`docs/REVIEW_GUIDE.md`, section 5)'],
    ], cls='compact', widths=['33%', '25%', '42%']))
    d.h2('Testing methodology', num='13')
    d.md("""
Every test ran in the official Logisim-Evolution 5.0.0 on the delivered `CHRONOS.circ`, never on a model of
it. The test levels mirror the build order:

| Level | Method |
|---|---|
| Cells | exhaustive sequential vectors: every state twice, carry/borrow, hold, every load value, reset |
| Blocks | vectors per block; stopwatch, countdown and input conditioner compared row by row with an independent Python reference model |
| Display | all 24 hours through the converter; every display mode, blanking and PiP case |
| System | demonstration sequence and concurrency matrix on `CHRONOS_CORE`, all 34 outputs compared with a system model on every row, plus hand-written checks |
| Procedures | the manual's operating procedures (SET + RESET ALL, seconds keys) with hand-written expectations |
| Guide checks | every manual-check table of the build guides, run as its own vector |
| Static | design rules R1–R6 on the saved file; guide-vs-file cross-check |
| Interactive | the front panel operated with real clicks in the Logisim GUI, with screenshots |

Rules that keep the vectors honest: inputs change only while CLK = 0, every rising edge has its own row,
and unspecified outputs are “don't care”. Both static checkers were mutation-tested on deliberately broken
copies of the file.
""")
    d.add(figure(SCR + '/gui_testvector.png', 'A vector run in the Logisim GUI (Simulate ▸ Test Vector…): '
                 '`MOD10_Counter`, Passed 128, Failed 0.', 'shot', width='110mm'))
    d.h2('Results', num='14')
    rows = [[c, '`%s`' % v, format(p, ','), str(f)] for v, (c, p, f) in res.items()]
    d.add(table(['Circuit', 'Vector', 'Passed', 'Failed'], rows, cls='compact', widths=['30%', '46%', '12%', '12%']))
    d.md('**Total: %s rows passed, %d failed.** Design rules R1–R6: all pass. Guide cross-check: 0 differences.'
         % (format(tp, ','), tf))
    d.md("""
**Interactive GUI run** (performed, not simulated by a model): the demonstration sequence was driven with
scripted mouse clicks in the Logisim window at 64 Hz. Observed: power-on `CL 12:00:00 A`; set to
` 2:23:01 P` (the seconds were already 01 when SET was switched on); 24-hour `14:23:04`; alarm
`AL  2:25:30 P` armed; stopwatch stopped at `00:00:10.2` by a click about 10 s after starting; the countdown
of 1:05 finished in the background while CLOCK was shown (first seen about 65.8 s after START); the alarm
rang (first seen 150.5 s after SET off, 149 s due); DISMISS stopped the ringing while DONE kept flashing;
TIMER mode showed `Cd 00:00:00`; a +1 press without SET lit ERROR.
""")
    d.add('<div class="grid2"><div>%s</div><div>%s</div></div>' % (
        figure(SCR + '/panel_clock_pip.png', 'CLOCK shown while the countdown runs in the background display.',
               'shot'),
        figure(SCR + '/panel_both_lit.png', 'Alarm RINGING and countdown DONE active together (staged run, '
               'paused on a frame where both lamps are lit).', 'shot')))
    d.md("""
| Status | Items |
|---|---|
| Performed | all vectors listed above (including the guides' manual-check tables); design-rule check; guide cross-check; interactive GUI run of the demonstration; RESET-with-SET procedure in the GUI; frequency save/restore behaviour of Logisim 5.0.0 |
| Expected but not separately measured | long-term real-time accuracy over hours (depends on Logisim keeping up with 64 Hz on the user's computer) |
| Outstanding | the recorded demonstration video (a separate deliverable); a hand rebuild of the circuit from the build guides |
""")
    d.h2('Limitations', num='15')
    d.md("""
- **Real time depends on Logisim.** In the GUI test on a virtual display the alarm and the countdown were
  about 1 % late (149 s due, first seen at 150.5 s; 65 s countdown seen finished at about 65.8 s, both
  including up to 0.5 s of screenshot-polling delay).
- **SET freezes the seconds where they are**, so after the clock has run they are not 00; the manual's
  procedure (RESET ALL while SET is on, or the seconds +1 key) handles this and is tested.
- Setting keys do not carry (deliberate); the stopwatch wraps after 99:59:59.9; the countdown maximum is
  99:59:59; tenths last 3 or 4 clock cycles (each second is exact).
- Setting the clock exactly onto the alarm time and releasing SET rings at once (a genuine match).
- The front panel itself cannot be tested by vectors (buttons are not pins); it was checked by the
  design-rule checker and the GUI run.
""")
    d.h2('Conclusion', num='16')
    d.md("""
CHRONOS meets every functional requirement of the brief with an architecture in which concurrency is a
property of the wiring rather than of careful operation: each function owns its counters and timing, and
the display only chooses what to show. The Lab 4 cells survive unchanged in behaviour and form the backbone
of every engine. The design is verified by simulation in the real Logisim at cell, block and system level,
by static checks on the saved file and by an interactive run of the panel; the remaining limitations are
small, known and documented.
""")
    return d
