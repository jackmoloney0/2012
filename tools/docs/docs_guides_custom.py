"""Guides 01 (project preparation) and 11 (system verification)."""
import os
from htmlkit import table, figure, svg_figure, inline, md, callout, esc
from pdfbuild import Doc
import guidekit as G
import diagrams as DG
import netdata

ROOT = netdata.ROOT
SCR = 'file://' + os.path.join(ROOT, 'docs', 'pdf_assets', 'screens')
TOTAL = 11


def meta(num, title, builds, requires, nxt):
    return [('Document', 'Build guide %s of %02d — %s' % (num, TOTAL, title)), ('Builds', builds),
            ('Requires', requires), ('Next', nxt),
            ('Logisim', 'Logisim-Evolution 5.0.0 (the version your Lab 4 file was saved with)')]


def sequence_table(seq):
    rows = []
    for num, fname, title, circuits, req in seq:
        rows.append([num, '`%s.pdf`' % fname, title, ', '.join('`%s`' % c for c in circuits) or '—', req])
    return table(['#', 'File', 'Guide', 'Subcircuits built', 'Needs guides'], rows, cls='compact',
                 widths=['5%', '27%', '23%', '33%', '12%'])


def guide01(seq):
    d = Doc('01_Project_Preparation', 'CHRONOS · Build guide 01 / %02d' % TOTAL, 'Project Preparation',
            'Tools, the project file, the conventions every guide uses, and the testing method',
            'CHRONOS · Build guide 01',
            meta('01', 'Project Preparation', 'your working project file; no subcircuits yet',
                 'Logisim-Evolution 5.0.0 and Java; `original/Lab4.circ`', 'Guide 02 (BCD Counter Cells)'))
    d.h2('Introduction', num='1')
    d.md("""
CHRONOS is a multi-function digital clock built in Logisim-Evolution as an evolution of your Lab 4
clock: a 24-hour master clock with 12/24-hour display, an alarm, a stopwatch with tenths and split,
and a countdown timer — **all running at the same time**, with the display acting only as a window
onto the function you choose.

This set of eleven build guides rebuilds the finished reference design `CHRONOS.circ` from your Lab 4
file, one tested block at a time. This first guide prepares the project and explains the conventions
and the testing method used everywhere else. It builds no circuit itself.

**How the guides are organised.** Each later guide builds a small group of subcircuits in dependency
order, with the same nine sections: introduction, components, initial setup, how it works, numbered
build steps, connection summary, testing, troubleshooting and a completion checklist.
""")
    d.add(callout(
        'The component lists, attributes and connection tables in guides 02–10 are generated from the data '
        'that wrote the reference `CHRONOS.circ`, and a separate program (`tools/docs/crosscheck.py`) re-reads '
        'the saved file and confirms every listed pin connection (0 differences over all 903 components and '
        '2,558 component pins). Every subcircuit was simulated in Logisim-Evolution 5.0.0 with the test '
        'vectors named in its guide. What has **not** been done: nobody has rebuilt the circuit by hand by '
        'following the guides. Where a step and the reference file seem to disagree, the reference file wins.',
        'honest', 'Verification status.'))
    d.h2('What you need', num='2')
    d.add(table(['Item', 'Where', 'Notes'], [
        ['Logisim-Evolution **5.0.0**', '`tools/get_logisim.sh` downloads the official `logisim-evolution-5.0.0-all.jar` '
         'from the project’s GitHub releases', 'Your Lab 4 file was saved by 5.0.0. Use the same version: other '
         'versions can number gate inputs or place pins differently.'],
        ['Java', 'any Java runtime that runs the 5.0.0 jar', 'This documentation was produced with OpenJDK 21.'],
        ['Your Lab 4 file', '`original/Lab4.circ`', 'Starting point: its project settings and three counter cells.'],
        ['The reference design', '`CHRONOS.circ`', 'Open it in a second window to compare while you build.'],
        ['Test vectors', '`tests/vectors/*.txt`', 'Loaded with Simulate ▸ Test Vector… (section 6).'],
        ['Optional scripts', '`tools/` (Python 3)', 'Headless test runner, design-rule checker, guide cross-check.'],
    ], cls='compact', widths=['22%', '40%', '38%']))
    d.h2('Initial setup', num='3')
    d.md("""
1. Start Logisim-Evolution 5.0.0 (`java -jar logisim-evolution-5.0.0-all.jar`).
2. **File ▸ Open…** and choose `original/Lab4.circ`.
3. **File ▸ Save As…** and give your working copy a new name, for example `CHRONOS_build.circ`.
   Do not overwrite `original/Lab4.circ` or the reference `CHRONOS.circ`.
4. Your working copy now contains `main` (the Lab 4 clock panel) and the cells `MOD10_Counter`,
   `MOD6_Counter`, `MOD3_Counter`. Open `main` (double-click it in the Design tree), choose
   **Edit ▸ Select All** (Ctrl+A) and press Delete. The old panel stays safe in `original/Lab4.circ`;
   the new front panel is built in `main` in guide 10.
5. With `main` on screen choose **Simulate ▸ Auto-Tick Frequency ▸ 64.0 Hz**, then **File ▸ Save**.
6. Optionally open the reference `CHRONOS.circ` as well (File ▸ Open…); each project opens in its own
   window.
""")
    d.add(callout(
        'Logisim-Evolution 5.0.0 stores the auto-tick frequency of the main circuit in the file and selects '
        'it again when the file is opened. This was checked on a copy of your Lab 4 file: it opened with '
        '512.0 Hz ticked in the Auto-Tick Frequency menu; after choosing 64.0 Hz and saving, the file contained '
        '`simulationFrequency = 64.0` for `main`. The reference `CHRONOS.circ` is saved at 64 Hz. It is still '
        'worth glancing at the menu after opening a file.', 'check', 'Checked in Logisim.'))
    d.add(figure(SCR + '/gui_frequency_menu.png', 'Simulate ▸ Auto-Tick Frequency in Logisim-Evolution 5.0.0, '
                 'opened on a copy of your Lab 4 file (512.0 Hz is ticked because that is the rate saved in it).',
                 'shot', width='95mm'))
    d.md("""
**Why 64 Hz.** Logisim's Clock component spends one tick high and one tick low, so 64 ticks per second
give a **32 Hz** clock. Every timer in CHRONOS divides 32 Hz by 32 to get exact seconds, and 32 Hz is
fast enough to catch any button press reliably.
""")
    d.h2('Conventions used in every guide', num='4')
    d.h3('4.1  Wire stubs and named tunnels (your Lab 4 style)')
    d.md("""
Every component pin is joined by a short wire (a *stub*) to a **Wiring ▸ Tunnel** whose Label is the
signal name. Two tunnels with the same Label are the same wire. This is the style of your Lab 4 file,
used everywhere: it makes every connection readable by name, and it means a part can sit anywhere on
the canvas without changing the circuit.

- Give each tunnel the same **Data Bits** as the pin it touches.
- Point the tunnel at its wire: Facing East when the tunnel is left of the wire end, West when it is
  right of it, North when below, South when above.
- Exactly **one** output drives each signal name; any number of inputs may read it.
- Names are case-sensitive plain identifiers (letters, digits, underscore). Logisim silently renames
  labels containing other characters, which breaks the connection.
""")
    d.add(figure('file://' + os.path.join(ROOT, 'docs', 'pdf_assets', 'crops', 'MOD10_Counter_step04.svg'),
                 'Stubs and tunnels in the reference `MOD10_Counter` (count logic): every gate pin ends on a '
                 'named tunnel.', 'actual', width='42mm'))
    d.h3('4.2  Signal names')
    d.add(table(['Prefix / name', 'Meaning', 'Example'], [
        ['`K_`', 'raw front-panel button (main → core)', '`K_DISMISS`, `K_H10`'],
        ['`SW_` / `S_`', 'raw switch / switch sampled on the clock edge', '`SW_SET` → `S_SET`'],
        ['`P_`', 'one-clock-cycle pulse made from a button press', '`P_CD_SS`'],
        ['`UP_`, `UPC_`, `UPA_`, `UPT_`', '+1 key pulse: raw / routed to Clock / Alarm / Timer', '`UPC_M1`'],
        ['`M_`, `MODE`', 'display mode (only the display and the key router use them)', '`M_ALARM`'],
        ['`HT HU MT MU ST SU T`', 'digit names from Lab 4: hours/minutes/seconds tens/units, tenths', '`A_HU` = alarm hours units'],
        ['`CO_` / `BO_`', 'carry out (up-counter) / borrow out (down-counter)', '`CO_SU`, `BO_ST`'],
        ['`D_`, `P1`…`P4`', 'digit buses to the main / picture-in-picture displays', '`D_H10`'],
        ['`LED_`', 'status-light outputs', '`LED_CD_DONE`'],
        ['`n…`', 'inverted signal', '`nLOAD`, `nSET`'],
        ['`ZERO`, `ZERO4`, `ONE`', 'constant 0 (1 bit), 0000 (4 bits), 1', ''],
    ], cls='compact', widths=['24%', '50%', '26%']))
    d.h3('4.3  Reference names and pin names')
    d.md("""
The guides give every part a **reference name** so that tables can say exactly which part is meant:
a gate, multiplexer or flip-flop is named after the signal its output drives (`AND>TC1` is the AND
gate that drives `TC1`, `TFF>Q0` the T flip-flop whose Q is `Q0`); pins are `pin NAME`; subcircuit
instances are shown as `Label (TYPE)`, for example `HU (MOD10_Counter)`. Logisim does not need these
names — only tunnel names and instance labels are typed into Logisim.

Pin names used in the tables:

| Component | Pins |
|---|---|
| AND / OR / XOR / NOR gate | `in1` (top) … `in4`, `out` |
| NOT gate | `in`, `out` |
| Controlled Buffer | `in`, `control` (side input), `out` — output floats when control = 0 |
| Multiplexer | data `d0` (top) … `d3`, `sel` (bottom), `out` — `dk` is chosen when sel = k |
| D / T Flip-Flop | `D` or `T`, `CLK` (triangle), `Q`, `Q'` (inverted, small circle), `R` (reset, bottom), `S` (set, top) |
| Register | `D`, `Q`, `WE` (write enable), `CLK`, `R` (clear) |
| Comparator | `A`, `B`, `>`, `=`, `<` |
| Subtractor | `A`, `B`, `out` (A − B), `b-in` (borrow in), `b-out` |
| Splitter | `combined` (the bus) and `end k [bits]` |
| Subcircuit instance | the labels of its pins |
""")
    d.h3('4.4  Attributes')
    d.md("""
Attribute names are exactly those in Logisim's **Properties** panel: Data Bits, Number Of Inputs,
Gate Size, Facing, Label, Type (Input / Output for pins), Fan Out, Bit Width In, Bit n (splitters),
Appearance, Value (constants, written in hex such as `0x77`), Select Bits, Include Enable?, Numeric
Type (comparators), Has decimal point: (displays), On Color (LEDs), Color (buttons). Anything a guide
does not list stays at its default: Facing East, Data Bits 1, Number Of Inputs 2, Gate Size Medium,
Trigger Rising Edge. The guides still state Number Of Inputs for every gate.

Two attributes only change how a part is drawn, never what it does: the reference pins use
**Appearance = Classic Logisim** (like your Lab 4 pins) and the flip-flops and the register use
**Appearance = Logisim-Evolution**. The canvas captions use the Label tool's Font attribute (SansSerif,
bold for headings); they are optional.
""")
    d.h3('4.5  Positions and the subcircuit symbol')
    d.md("""
Every placement row gives the part's position `@(x,y)` in the reference file. Positions are a layout aid
only. The one exception that matters is the **vertical order of the pins**: Logisim builds each
subcircuit's symbol automatically, inputs on the left and outputs on the right, ordered from top to
bottom by the pins' heights. Keep the pin order given in each guide and your symbols will match the
reference exactly.
""")
    d.h3('4.6  Design rules followed by every circuit')
    d.add(table(['Rule', 'Statement', 'Why'], [
        ['R1', 'Every flip-flop clock input is on the one master clock `CLK`.', 'One clock domain: no skew, '
         'deterministic simulation.'],
        ['R2', 'No gated or divided clocks; timing is made with one-cycle enable pulses.', 'A gated clock can '
         'glitch and miss edges.'],
        ['R3', 'Asynchronous resets only from the global `RST` (RESET ALL).', 'Everything else is a synchronous '
         'LOAD or CLR, so no state is ever forced mid-cycle.'],
        ['R4', '`MODE` / `M_` signals never reach the four timing engines.', 'The concurrency guarantee: the '
         'display selection cannot start, stop or reset a function.'],
        ['R5', 'No floating inputs.', 'A floating input reads as unknown and spreads errors.'],
        ['R6', 'One driver per signal (controlled buffers excepted).', 'Two drivers make a short (red wire).'],
    ], cls='compact', widths=['7%', '53%', '40%']))
    d.md('`tools/check_design.py` checks R1–R6 on the saved file.')
    d.h2('Logisim techniques used in the guides', num='5')
    d.add(table(['Task', 'How (Logisim-Evolution 5.0.0)'], [
        ['Create a subcircuit', '**Project ▸ Add Circuit…**, type the exact name. Double-click a circuit in the '
         'Design tree to open it.'],
        ['Place a component', 'Click it in the Design tree (library folders Wiring, Gates, Plexers, Arithmetic, '
         'Memory, Input/Output; or a circuit of this project), then click on the canvas.'],
        ['Set attributes', 'Select the part and edit the Properties panel (bottom left). Set Data Bits and inputs '
         'before wiring.'],
        ['Text captions', 'The **Label** tool (“A” in the toolbar), then click and type.'],
        ['Copy a group', 'Select, **Edit ▸ Copy** (Ctrl+C), **Edit ▸ Paste** (Ctrl+V), drag, then rename the '
         'tunnels.'],
        ['Delete everything', '**Edit ▸ Select All** (Ctrl+A), Delete.'],
        ['Main circuit', 'Right-click a circuit in the Design tree ▸ **Set As Main Circuit** (also in the Project '
         'menu).'],
        ['Operate inputs', 'The hand (**poke**) tool: click an input pin bit to toggle it, click a button to press '
         'it.'],
        ['Read a value', 'Hover a wire, or place a temporary **Wiring ▸ Probe** on it.'],
        ['Clock by hand', '**Simulate ▸ Manual Tick Half Cycle** (Ctrl+T) / **Manual Tick Full Cycle** (Ctrl+F9) '
         'step the Clock component; for a subcircuit tested alone, poke its CLK input pin 0 → 1 → 0.'],
        ['Run in real time', '**Simulate ▸ Auto-Tick Frequency ▸ 64.0 Hz** and **Simulate ▸ Auto-Tick Enabled** '
         '(Ctrl+K). **Simulate ▸ Reset Simulation** (Ctrl+R) returns every flip-flop to 0.'],
        ['Count parts', '**Project ▸ Get Circuit Statistics** lists each component type of the circuit on screen '
         '(Simple = placed directly in it).'],
    ], cls='compact', widths=['22%', '78%']))
    d.h2('The testing method', num='6')
    d.md("""
Every subcircuit is tested on its own, as soon as it is built, with a **Logisim test vector**: a text
file whose first line names the circuit's pins (with widths, e.g. `D[4]`) and whose rows give input
values and expected outputs. `<DC>` means "don't care", `<FLOAT>` means the output must be floating.
The CHRONOS vectors are *sequential*: the `<set>` and `<seq>` columns make Logisim apply the rows in
order without resetting, so flip-flop state carries from one row to the next. A clock edge is two rows
(`CLK` 1, then 0), and inputs only ever change while `CLK` is 0, so no test depends on a race.

**Run a vector in the GUI** (checked in Logisim-Evolution 5.0.0):

1. Open the subcircuit (double-click it in the Design tree).
2. **Simulate ▸ Test Vector…**, press **Load Vector** and choose the `.txt` file.
3. Logisim runs it immediately and shows **Passed: N Failed: M**; failing rows are listed. **Run** repeats it.
""")
    d.add(figure(SCR + '/gui_testvector.png', 'The Test Vector window after loading `cell_MOD10_Counter.txt` on '
                 '`MOD10_Counter` in Logisim-Evolution 5.0.0: Passed: 128 Failed: 0.', 'shot', width='120mm'))
    d.md("""
**Run every vector without the GUI** (the same Logisim engine, headless):

```
java -jar logisim-evolution-5.0.0-all.jar -w MOD10_Counter tests/vectors/cell_MOD10_Counter.txt CHRONOS.circ
```

(On a computer without a display, prefix the command with `xvfb-run -a`.) Replace the circuit name,
the vector file and the project file to test your own work.

The script `python3 tools/run_all_tests.py` is for the **reference** design: it first regenerates
`CHRONOS.circ` from the generator in `tools/chronos/`, then runs the design-rule check and every vector
and writes `tests/RESULTS.md`. Never run it in a folder where `CHRONOS.circ` is your own hand-built file —
it would be overwritten. Test your own file with the GUI or the command above.

| Check | Command (reference design) | What it proves |
|---|---|---|
| Test vectors | `python3 tools/run_all_tests.py` | behaviour of every subcircuit and of the whole system |
| Design rules R1–R6 | `python3 tools/check_design.py` | one clock, no gated clocks, resets, mode isolation, no floating inputs, no shorts |
| Guide cross-check | `python3 tools/docs/crosscheck.py` | the guide tables match the saved file pin by pin |
""")
    d.h2('Build order', num='7')
    d.add(sequence_table(seq))
    d.md("""
Cells come first (guides 02–03), then the control blocks (04), the four independent timing engines
(05–08), the display (09), and finally the motherboard and front panel (10). Guide 11 verifies the
complete system and rehearses the demonstration.
""")
    d.h2('Troubleshooting', num='8')
    d.add(table(['Symptom', 'Likely cause', 'Fix'], [
        ['A dialog appears or a label vanishes when you type a Label', 'Logisim rejects a label equal to a '
         'component name (e.g. “Register”) or one used twice in the same circuit', 'Use the labels given in the '
         'guides (they were all accepted by 5.0.0)'],
        ['A tunnel name changed by itself (e.g. to `L_H10_3fd8…`)', 'The name contained a character such as `+` '
         'or a space', 'Use letters, digits and underscores only'],
        ['Orange wire, “Incompatible widths”', 'Data Bits differ between a pin and its tunnel', 'Match the widths'],
        ['Blue value (floating) on an input', 'Tunnel name with no driver (typo, wrong case)', 'Compare with the '
         'connection table'],
        ['Red wire / “E”', 'Two outputs drive one signal name', 'Each signal has exactly one source'],
        ['Test vector: “pin not found”', 'A pin label differs from the vector header', 'Rename the pin exactly'],
        ['Clock runs 8× too fast', 'Auto-tick frequency still 512 Hz from Lab 4', 'Choose 64.0 Hz and save'],
    ], cls='compact', widths=['30%', '40%', '30%']))
    d.h2('Completion checklist', num='9')
    d.add(G.checklist([
        'Logisim-Evolution 5.0.0 runs on your computer.',
        'Your working copy (e.g. `CHRONOS_build.circ`) exists; `original/Lab4.circ` is unchanged.',
        '`main` is empty and is still the main circuit (red magnifier icon in the Design tree).',
        'Simulate ▸ Auto-Tick Frequency shows 64.0 Hz ticked, and the file is saved.',
        'You can load and run a test vector (try `cell_MOD10_Counter.txt` on the reference file: Passed 128).',
    ]))
    return d


def results_table():
    path = os.path.join(ROOT, 'tests', 'RESULTS.md')
    rows = []
    import re
    for m in re.finditer(r'(\w+):(\S+\.txt)\s+passed\s+(\d+)\s+failed\s+(\d+)', open(path).read()):
        rows.append([m.group(1), '`%s`' % m.group(2), m.group(3), m.group(4)])
    tot_p = sum(int(r[2]) for r in rows)
    tot_f = sum(int(r[3]) for r in rows)
    return rows, tot_p, tot_f


def guide11(seq):
    d = Doc('11_System_Verification', 'CHRONOS · Build guide 11 / %02d' % TOTAL,
            'System Verification and Demonstration Rehearsal',
            'Prove the finished circuit works, then rehearse the required demonstration step by step',
            'CHRONOS · Build guide 11',
            meta('11', 'System Verification', 'nothing new — verification of the complete design', 'Guide 10',
                 '— (end of the build sequence)'))
    rows, tp, tf = results_table()
    d.h2('Introduction', num='1')
    d.md("""
This guide verifies the complete design in four independent ways and then walks through the demonstration
sequence required by the brief, with the exact button presses and what the display must show.

1. **Automated simulation** of every subcircuit and of the whole system with Logisim test vectors.
2. **Design-rule check** of the saved file (one clock, resets, mode isolation, floating inputs, shorts).
3. **Guide cross-check**: the build guides compared pin by pin with the saved file.
4. **Interactive run** of the front panel in the Logisim GUI with real mouse clicks (buttons cannot be
   driven by test vectors).
""")
    d.h2('Automated simulation results', num='2')
    d.md('All vectors below were run by Logisim-Evolution 5.0.0 (headless test-vector mode) on the reference '
         '`CHRONOS.circ` by `python3 tools/run_all_tests.py`. **Total: %s rows passed, %s failed.**'
         % (format(tp, ','), tf))
    d.add(table(['Circuit', 'Vector', 'Passed', 'Failed'], rows, cls='compact', widths=['30%', '46%', '12%', '12%']))
    d.md("""
The three system vectors run on `CHRONOS_CORE` (which has every front-panel signal as a pin):

- `system_demo.txt` — the whole demonstration sequence (about 2 min 45 s of simulated time); all 34 core
  outputs are compared with an independent Python reference model on every row, plus hand-written checks
  at key moments (for example: the alarm rings exactly 150 s after the clock is started at 14:23:00).
- `system_concurrency.txt` — stopwatch, countdown and alarm running together while the mode changes every
  3 s; reset isolation; midnight rollover with the stopwatch running; every error-light case;
  hold-to-repeat; split while switching modes; the alarm while disarmed and while SET is on.
- `system_procedures.txt` — the operating procedures of the user manual: SET on after the clock has run
  (seconds freeze at 03), RESET ALL with SET on (12:00:00 A, still frozen), +1 keys to 14:23:00, SET off
  (first second is a full second); and zeroing the seconds with the seconds +1 key instead.

The `manual_*.txt` vectors are the “manual check with the poke tool” tables of guides 02–09, each run
exactly as printed.
""")
    d.h2('Design rules and guide cross-check', num='3')
    d.md("""
```
python3 tools/check_design.py
  R1 single clock: every clock input is on CLK                  PASS
  R2 no gated clocks: only the CLK pin / Clock drives CLK       PASS
  R3 async resets only from the global RST                      PASS
  R4 mode isolation: MODE / M_* never reach the four engines    PASS
  R5 no floating inputs                                         PASS
  R6 no short circuits (one driver per net)                     PASS

python3 tools/docs/crosscheck.py
  cross-check: 903 components, 2558 component pins and every attribute compared with CHRONOS.circ -> 0 mismatches
```

Both checkers were themselves tested by deliberately breaking copies of the file: the design-rule checker
catches a wrongly wired clock and a mode signal leaking into an engine; the cross-check catches a renamed
tunnel, a moved wire end and a changed gate attribute, and it also fails if any attribute saved in the file is
not printed in a guide.
""")
    d.h2('Interactive run in the Logisim GUI', num='4')
    d.md("""
The front panel was operated in the real Logisim-Evolution 5.0.0 window (64 Hz auto-tick) with mouse
clicks sent by a script, and screenshots were taken at each stage. What was observed:

| Stage | Observed in the GUI |
|---|---|
| Power-on | `CL 12:00:00 A`, CLOCK light on |
| SET on, +1 keys | ` 2:23:01 P` (the seconds were already at 01 when SET was switched on — see the procedure below) |
| 24-HOUR on / off | `14:23:04` with the 24-HOUR light, then back to 12-hour |
| Alarm set to 14:25:30 and armed | `AL  2:25:30 P`, ARMED light |
| Stopwatch ~10 s | `St 00:00:10.2` (stopped by a scripted click about 10 s after starting) |
| Timer 00:01:05 started, back to CLOCK | small display counts down `00:49` … with “showing TIMER” lit |
| Countdown end in CLOCK mode | small display `00:00`, DONE flashing; first seen about 65.8 s after START |
| Alarm | RINGING first seen 150.5 s after SET was switched off |
| DISMISS | RINGING stops; DONE keeps flashing |
| TIMER mode | `Cd 00:00:00`, DONE |
| +1 key in CLOCK mode without SET | ERROR light |

**Timing accuracy.** The clock had been set to 14:23:01, so the alarm at 14:25:30 was due 149 s after SET
was switched off; it was first observed at 150.5 s. Part of the difference is measurement latency (the
script polled screenshots, up to about 0.5 s apart, and the RINGING lamp is dark half of the time); the
rest shows that Logisim ran slightly slower than real time on the virtual display used for testing
(the 65 s countdown similarly took about 65.8 s). Expect real-time behaviour to depend on how fast your
computer runs Logisim.
""")
    d.add(figure(SCR + '/panel_both_lit.png', 'Both alerts at once (staged run: alarm set 20 s ahead, 10 s timer). '
                 'The simulation was paused with Auto-Tick and single-stepped until both lamps were in their on '
                 'phase: RINGING (2 Hz) and DONE (4 Hz) lit together, the background display shows the finished '
                 'timer.', 'shot', width='120mm'))
    d.h2('Demonstration rehearsal (required sequence)', num='5')
    d.md("""
Prepare: open `CHRONOS.circ`, check **Simulate ▸ Auto-Tick Frequency** is 64.0 Hz, press **Ctrl+K**
(Auto-Tick Enabled), choose the hand tool. Decide the recording time — the example uses **14:23:00**.
Steps 1–8 must take less than 2 min 30 s so that the alarm (start + 2:30) rings after them.
""")
    d.add(table(['Step', 'Do this', 'The panel must show'], [
        ['1', 'Turn **SET** on. Press **RESET ALL** (the clock clears to 12:00:00 A and stays frozen because SET '
              'is on).', '`CL 12:00:00 A`, SETTING CLOCK lit'],
        ['2', '+1 keys: hours tens ×1, hours units ×4, minutes tens ×2, minutes units ×3. Turn SET **off** when your '
              'reference clock shows 14:23:00.', '` 2:23:00 P`, then counting'],
        ['3', 'Turn **24-HOUR** on, then off.', '`14:23:xx`, then ` 2:23:xx P`'],
        ['4', 'Press **ALARM**, then **COPY TIME**, then +1 on minutes units, seconds tens and seconds units until it '
              'reads 14:25:30 (start + 2:30). Turn **ALARM ON** on.', '`AL  2:25:30 P`, ARMED lit'],
        ['5', 'Press **STOPWATCH**, then **START/STOP**.', 'counting, RUNNING lit'],
        ['6', 'At 10.0 s press **START/STOP** again.', '`St 00:00:10.0` (± your reaction time)'],
        ['7', 'Press **TIMER**; +1 minutes units ×1, seconds units ×5; press **START/PAUSE**.', '`Cd 00:01:05`, then '
              'counting down, RUNNING lit'],
        ['8', 'After about 15 s press **CLOCK**.', 'the clock; small display shows the timer counting down'],
        ['9', 'Wait in CLOCK mode.', '1 min 05 s after step 7: DONE flashes (4 Hz), small display `00:00`'],
        ['10', 'At 14:25:30.', 'RINGING flashes (2 Hz) in CLOCK mode'],
        ['11', 'About 10 s later press **DISMISS**.', 'RINGING stops, **DONE keeps flashing**'],
        ['12', 'Press **TIMER**.', '`Cd 00:00:00`, DONE flashing'],
    ], cls='compact', widths=['7%', '58%', '35%']))
    d.md("""
**Why step 1 uses RESET ALL.** SET freezes the seconds where they are. If the clock has been running, the
seconds are not 00 (in the GUI run above they were 01). Pressing RESET ALL while SET is on clears the time
to 00:00:00 and it stays frozen, so the +1 keys give exactly 14:23:00. Alternatively press the seconds-units
+1 key until the seconds read 00 (it wraps 9 → 0 without changing the tens). Both procedures were checked
by `system_procedures.txt` (1,003 rows, all passed), and RESET ALL with SET on was also checked in the GUI.
""")
    d.h2('Acceptance checklist (requirements → evidence)', num='6')
    d.add(table(['Requirement', 'Evidence'], [
        ['HH:MM:SS 24-hour clock, setting, rollover', '`block_CLOCK_ENGINE.txt` (midnight, 09:59:59, 19:59:59, hour '
         'rules); GUI run'],
        ['12/24-hour switching with A/P', '`block_HOUR12.txt` (all 24 hours), `block_DISPLAY.txt`; GUI screenshots'],
        ['Alarm: set, compare, flash, disable, 30 s auto-off, no re-trigger, feedback',
         '`block_ALARM_ENGINE.txt`, `system_demo.txt`; GUI: rang at the set time, DISMISS'],
        ['Stopwatch: start/stop/resume/reset, keeps value, background', '`block_STOPWATCH_ENGINE.txt`, '
         '`system_concurrency.txt`'],
        ['Countdown: set, start/pause/resume/reset, stop at zero, completion, background', '`block_COUNTDOWN_ENGINE.txt`,'
         ' `system_demo.txt`; GUI: finished while CLOCK was shown'],
        ['Concurrency: the display never gates a function', 'Rule R4 (check_design.py); `system_concurrency.txt`; '
         'GUI run'],
        ['Only permitted components', 'Component inventory in `Final_System_Architecture.pdf` (buttons are used '
         'because the brief asks for button inputs)'],
    ], cls='compact', widths=['45%', '55%']))
    d.h2('Troubleshooting the demonstration', num='7')
    d.add(table(['Symptom', 'Fix'], [
        ['Nothing moves', 'Auto-tick is off: Simulate ▸ Auto-Tick Enabled (Ctrl+K)'],
        ['Seconds too fast or slow', 'Simulate ▸ Auto-Tick Frequency must be 64.0 Hz'],
        ['A button seems ignored', 'Use the hand tool; check the ERROR light — the press may have been refused '
         '(e.g. +1 in CLOCK mode without SET)'],
        ['Clock frozen, SETTING CLOCK lit', 'SET is still on'],
        ['Alarm did not ring', 'ALARM ON off, SET on at the alarm time, or the alarm time had already passed'],
    ], cls='compact', widths=['35%', '65%']))
    d.h2('Completion checklist', num='8')
    d.add(G.checklist([
        '`python3 tools/run_all_tests.py` reports 0 failed rows (or every vector passes in the Test Vector window).',
        '`python3 tools/check_design.py` reports R1–R6 PASS.',
        'The front panel runs in real time at 64 Hz and the demonstration table above works from start to end.',
        'You have rehearsed steps 1–8 in under 2 min 30 s.',
    ]))
    return d
