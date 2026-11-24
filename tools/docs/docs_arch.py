"""Final_System_Architecture.pdf (the implementation specification) and 00_Master_Build_Guide_Index.pdf."""
import collections, os, re
from htmlkit import table, figure, svg_figure, inline, md, callout, esc
from pdfbuild import Doc
import guidekit as G
import diagrams as DG
import netdata, stats

ROOT = netdata.ROOT
SCR = 'file://' + os.path.join(ROOT, 'docs', 'pdf_assets', 'screens')
EXP = 'file://' + os.path.join(ROOT, 'docs', 'pdf_assets', 'export_svg')

LEVEL = {'main': 'Panel', 'CHRONOS_CORE': 'Motherboard', 'TIMEBASE': 'Control', 'INPUT_CONDITIONER': 'Control',
         'MODE_CONTROL': 'Control', 'KEY_ROUTER': 'Control', 'ERROR_LIGHT': 'Control', 'CLOCK_ENGINE': 'Engine',
         'ALARM_ENGINE': 'Engine', 'STOPWATCH_ENGINE': 'Engine', 'COUNTDOWN_ENGINE': 'Engine',
         'DISPLAY_CONTROLLER': 'Display', 'ALERT_FLASHER': 'Display', 'HOUR12_CONVERTER': 'Display'}


def guide_of(name, seq):
    for num, fname, title, circuits, req in seq:
        if name in circuits:
            return num
    return '—'


def pin_summary(d, out):
    pins = sorted([c for c in d.parts if c.name == 'Pin' and (c.attrs.get('type') == 'output') == out],
                  key=lambda c: c.y)
    return ', '.join('%s%s' % (c.attrs.get('label', '?'), '[%s]' % c.attrs['width'] if 'width' in c.attrs else '')
                     for c in pins if 'label' in c.attrs)


def architecture(seq, content):
    ordered, docs = stats.load()
    flat = stats.flattened()
    inst = stats.instances()
    d = Doc('Final_System_Architecture', 'CHRONOS · System architecture', 'Final System Architecture',
            'The implementation specification of CHRONOS as built: subsystems, interfaces, clocking, reset, '
            'naming, display management and background operation', 'CHRONOS · Architecture',
            [('Status', 'Describes `CHRONOS.circ` exactly as built and tested (Logisim-Evolution 5.0.0)'),
             ('Scope', '21 subcircuits, %d placed components (tunnels and text excluded), %d flip-flops when '
                       'flattened' % (sum(len(docs[c.name].parts) for c in ordered),
                                      flat['D Flip-Flop'] + flat['T Flip-Flop'])),
             ('Companion documents', 'Build guides 01–11, Design_Report.pdf, User_Manual.pdf')])
    d.h2('Purpose and status', num='1')
    d.md("""
This document is the definitive implementation specification of CHRONOS. It describes the architecture
that was planned, approved and built, and it is generated from the same data that wrote the delivered
`CHRONOS.circ`, so every pin list and count below is the file's own. **No architectural change was made
while writing the documentation.** Problems and limitations found along the way are listed in section 12
rather than silently fixed.

**Architecture in one sentence:** four independent timing engines (clock, alarm, stopwatch, countdown)
run continuously from one 32 Hz clock using enable pulses, and the display is only a window that
selects which engine's 24-bit time frame is shown.
""")
    d.add(svg_figure(DG.system_block(), 'Block diagram of `CHRONOS_CORE`.', 'concept'))
    d.h2('Subsystem inventory', num='2')
    rows = []
    for c in ordered:
        dd = docs[c.name]
        inside = collections.Counter(x.name for x in dd.parts if x.lib is None)
        rows.append(['`%s`' % c.name, LEVEL.get(c.name, 'Cell'), inline(content[c.name]['role']),
                     str(len(dd.parts)), ', '.join('%d× %s' % (v, k) for k, v in inside.items()) or '—',
                     str(inst.get(c.name, 1)), guide_of(c.name, seq)])
    d.add(table(['Subcircuit', 'Level', 'Role', 'Parts', 'Contains', 'Used', 'Guide'], rows, cls='compact', raw=True,
                widths=['17%', '9%', '33%', '6%', '21%', '6%', '8%']))
    d.md('*Parts* = components placed directly in the subcircuit (tunnels and text excluded). *Used* = number of '
         'instances in the complete design.')
    d.h2('Hierarchy', num='3')
    d.add(svg_figure(DG.hierarchy(), 'Subcircuit hierarchy and instance counts.', 'concept'))
    d.h2('Interfaces', num='4')
    d.md('Inputs and outputs of every subcircuit, in symbol order (top to bottom). Widths in brackets are bits; '
         'no bracket means 1 bit. Full per-pin meanings are in the build guides.')
    rows = []
    for c in ordered:
        dd = docs[c.name]
        if c.name == 'main':
            rows.append(['`main`', 'Clock component; 18 buttons; 3 switches (SW_SET, SW_24H, SW_ARM)',
                         '11 hex displays, 3 seven-segment displays, 23 LEDs'])
            continue
        rows.append(['`%s`' % c.name, inline('`%s`' % pin_summary(dd, False)), inline('`%s`' % pin_summary(dd, True))])
    d.add(table(['Subcircuit', 'Inputs', 'Outputs'], rows, cls='compact', raw=True, widths=['18%', '41%', '41%']))
    d.h2('Clock distribution', num='5')
    d.add(svg_figure(DG.clock_distribution(), 'One clock, many enables.', 'concept'))
    d.md("""
- **Source.** One Logisim **Clock** component in `main` (Label `CLK_32HZ`, High/Low Duration 1 tick).
  With Simulate ▸ Auto-Tick Frequency = 64 Hz it produces a 32 Hz square wave on the tunnel `CLK`.
- **Distribution.** `CLK` enters `CHRONOS_CORE` and every block through a pin named `CLK`, and reaches
  the clock input of every flip-flop (%d) and of the one register directly. Nothing else ever drives a
  clock input (rules R1, R2).
- **Timing by enables.** Six `MOD32_Prescaler` instances divide by 32 and produce one-cycle enable pulses:
  `TICK` (clock seconds), `CE` (countdown seconds), the stopwatch tenths pattern (`TENTH`), `BLINK_2HZ`,
  `BLINK_4HZ`, `CE_8HZ` (timebase), `ERR_CO` (error lamp) and `HQ2` (hold-to-repeat). Counters move only
  when their EN is 1 at a rising edge.
""" % (flat['D Flip-Flop'] + flat['T Flip-Flop']))
    d.h2('Reset strategy', num='6')
    d.add(table(['Reset', 'Kind', 'Source', 'Affects'], [
        ['RESET ALL', 'asynchronous', 'red button in `main` → tunnel `RST`', 'R input of every flip-flop and the '
         'split register (rule R3). Power-on state is the same: 00:00:00 (12:00:00 A), CLOCK shown, everything '
         'stopped and cleared'],
        ['Clock SET', 'synchronous clear', '`S_SET` → `CLR` of `CLOCK_PRESCALER`', 'freezes the seconds; the next '
         'second after SET is a full second'],
        ['Midnight / hour rules', 'synchronous load', '`WRAP`, `FIX1`, `FIX10`', 'clock hours digits'],
        ['Stopwatch RESET', 'synchronous load + clear', '`P_SW_RST`', 'stopwatch digits, RUN, HOLD, prescaler'],
        ['Timer RESET', 'synchronous load', '`P_CD_RST`', 'count reloaded from preset; RUN/PAUSED/DONE cleared'],
        ['DISMISS', 'synchronous', '`P_DISMISS`', 'RINGING and MISSED flip-flops'],
    ], cls='compact', widths=['15%', '17%', '28%', '40%']))
    d.md('Each functional reset touches only its own engine: this is tested by the reset-isolation part of '
         '`system_concurrency.txt`.')
    d.h2('Signal naming and tunnel conventions', num='7')
    d.md("""
All connections use the Lab 4 style: a short wire from each pin to a tunnel carrying the signal name.
Tunnel names are case-sensitive plain identifiers; each name has exactly one driver per circuit.

| Prefix / name | Meaning |
|---|---|
| `K_*` | raw buttons (`K_H10` … `K_S1`, `K_CLOCK`, `K_ALARM`, `K_SW`, `K_CD`, `K_COPY`, `K_DISMISS`, `K_SW_SS`, `K_SW_SPLIT`, `K_SW_RST`, `K_CD_SS`, `K_CD_RST`) |
| `SW_*` / `S_*` | raw switches / sampled switches (`24H`, `SET`, `ARM`) |
| `P_*` | one-cycle key pulses |
| `UP_*`, `UPC_*`, `UPA_*`, `UPT_*` | +1 pulses: raw, routed to clock / alarm / timer |
| `MODE`, `M_CLOCK`, `M_ALARM`, `M_SW`, `M_CD` | display mode (display controller and key router only) |
| `TIME`, `ALM`, `SW_FRAME`, `CD_FRAME` | 24-bit BCD frames HHMMSS (seconds units in bits 0–3) |
| `HT HU MT MU ST SU T` (with `A_`, `W_`, `P_`, `C_` prefixes) | digits: clock, alarm, stopwatch, preset, count |
| `CO_*` / `BO_*` | carry / borrow out |
| `D_*`, `P1`–`P4`, `LEG1`, `LEG2`, `AP`, `COLON`, `DP` | display buses |
| `LED_*` | status lights |
""")
    d.h2('Display management', num='8')
    d.add(svg_figure(DG.display_path(), 'Path from the four time frames to the displays.', 'concept'))
    d.md("""
- **Frames.** Each engine exports its time as one 24-bit BCD bus. One 4-input 24-bit multiplexer, selected
  by `MODE`, chooses the frame to show; the alarm uses one 24-bit comparator on the same kind of bus.
- **Formatting.** 12/24-hour conversion happens only at the display (`HOUR12_CONVERTER`); the clock always
  counts in 24-hour time, so switching the format can never disturb timekeeping.
- **Blanking.** Hex Digit Displays show nothing when their input floats, so each digit is driven through a
  4-bit Controlled Buffer whose control decides “show” or “blank” (leading zero in 12-hour view,
  last-10-seconds flash, tenths only in STOPWATCH mode, small display only when it has something to show).
- **Letters.** The legend (CL, AL, St, Cd) and the A/P indicator are 7-segment displays driven by 7-bit
  constants through multiplexers.
- **Background display.** The small display shows the countdown when it is active, otherwise the stopwatch
  when it is running, as MM:SS (or HH:MM above one hour), with lights saying which one it is.
""")
    d.h2('Background operation and concurrency', num='9')
    d.md("""
The brief's most heavily weighted requirement is that every function keeps working while another is
shown. CHRONOS meets it **structurally**, not by careful sequencing:

1. All engines are clocked by the same `CLK` and enabled by their own prescalers, which nothing else can
   stop. Their only inputs are the global reset, their own key pulses, their own switches and (for the
   alarm) the clock's `TIME` and `TICK`.
2. The display mode signals (`MODE`, `M_*`) are wired only to `KEY_ROUTER` and `DISPLAY_CONTROLLER`.
   `tools/check_design.py` traces every net of the saved file and proves that no mode signal reaches any
   engine (rule R4).
3. Keys that act on a function (START/STOP, SPLIT, RESET, DISMISS) bypass the router, so they work from any
   screen. Only the six +1 editing keys depend on the screen (“you can only edit what you can see”).
4. Evidence: `system_concurrency.txt` runs stopwatch, countdown and alarm together while switching modes
   every 3 s and checks all of them on every row; the GUI run shows the countdown finishing and the alarm
   ringing while CLOCK is shown, and DISMISS leaving the timer's DONE untouched.
""")
    d.h2('Timing characteristics', num='10')
    d.add(table(['Quantity', 'Value', 'Source'], [
        ['Master clock', '32 Hz (64 Hz auto-tick)', 'Logisim Clock, 1 tick high / 1 tick low'],
        ['Key response', 'pulse 1–2 clock cycles after the press is sampled (≤ 62.5 ms)', 'KEY_SYNC'],
        ['Hold-to-repeat', 'starts after 0.5 s, then 8 steps per second', 'INPUT_CONDITIONER'],
        ['Seconds', 'one TICK every 32 cycles; first second after SET / START is a full second', 'prescalers'],
        ['Stopwatch tenths', '10 per second, each 3 or 4 cycles (94 ms or 125 ms)', 'pattern 2, 5, 8, 11, 15'],
        ['Alarm auto-off', 'exactly 30 clock seconds', 'MOD10 × MOD3 timeout counter'],
        ['Flash rates', 'RINGING 2 Hz, DONE 4 Hz, last-10-s digits 2 Hz, colon 1 Hz', 'TIMEBASE, CLOCK_ENGINE'],
        ['Error lamp', 'exactly 1 s (32 cycles)', 'ERROR_LIGHT'],
        ['Ranges', 'clock 00:00:00–23:59:59 · stopwatch to 99:59:59.9 · countdown to 99:59:59', ''],
    ], cls='compact', widths=['22%', '48%', '30%']))
    d.h2('Resources and permitted components', num='11')
    prim = sorted(flat.items(), key=lambda kv: -kv[1])
    d.add(table(['Component (Logisim name)', 'Total in the flattened design'],
                [[k if k != 'Pin' else 'Pin (subcircuit interface pins and 3 switches)', format(v, ',')]
                 for k, v in prim], cls='compact', widths=['60%', '40%']))
    d.md("""
All component types are from the lecture list (pins, constants, splitters, tunnels, LEDs, hex and 7-segment
displays, AND/OR/NOT/NOR/XOR gates, controlled buffers, multiplexers, comparators, a subtractor, D and T
flip-flops, a register, the clock). **Buttons** are not in that list but the brief explicitly asks for
button inputs. No RAM/ROM, no built-in Counter, and not Logisim's real-time-clock component.
""")
    d.h2('Known limitations and flagged problems', num='12')
    d.add(table(['#', 'Item', 'Effect', 'Handling'], [
        ['1', 'Real time depends on Logisim keeping up with 64 Hz auto-tick', 'In the GUI test on a virtual display '
         'the alarm and timer were about 1 % late', 'Documented; use a reasonably fast computer for the demo'],
        ['2', 'SET freezes the seconds where they are', 'If the clock already ran, the seconds are not 00 (seen in '
         'the GUI run: 14:23:01)', 'Manual procedure: RESET ALL while SET is on, or seconds +1 to 00 (tested)'],
        ['3', 'Setting keys do not carry (9 → 0 leaves the next digit)', 'Deliberate: a key changes one digit only',
         'Documented in the manual'],
        ['4', 'Setting the clock exactly onto the alarm time then switching SET off rings at once', 'It is a genuine '
         'match', 'Documented'],
        ['5', 'Stopwatch wraps after 99:59:59.9; countdown maximum 99:59:59', 'Range limit', 'Documented'],
        ['6', 'Tenths are 3 or 4 clock cycles long', 'Individual tenths are 94 or 125 ms; seconds are exact',
         'Documented'],
        ['7', 'Front panel (`main`) cannot be tested with vectors (buttons are not pins)', 'Panel wiring checked by '
         'the design-rule checker and the GUI run only', 'Documented'],
        ['8', 'Earlier repository text said Logisim does not restore the tick rate from the file', 'Incorrect for '
         '5.0.0 (it restores and saves it)', 'Corrected in `docs/REVIEW_GUIDE.md`'],
    ], cls='compact', widths=['4%', '30%', '36%', '30%']))
    d.h2('Verification summary', num='13')
    rows, tp, tf = G.results(), 0, 0
    tp = sum(v[1] for v in rows.values())
    tf = sum(v[2] for v in rows.values())
    d.md("""
| Kind | What | Result |
|---|---|---|
| Simulation (Logisim 5.0.0, test vectors) | 7 cells, 12 blocks, the whole system (demo, concurrency, procedures) | %s rows passed, %d failed |
| Simulation (Logisim 5.0.0 GUI, interactive) | the front panel driven with real clicks through the demonstration | all stages behaved as specified (guide 11) |
| Static check of the saved file | design rules R1–R6 | all pass |
| Instruction inspection | guide tables vs. saved file (`crosscheck.py`) | 0 differences in 2,558 pins |
| Theoretical | equations and state tables in the guides | derived from the design; behaviour confirmed by the vectors |
""" % (format(tp, ','), tf))
    return d


def index(seq, pages, scores):
    d = Doc('00_Master_Build_Guide_Index', 'CHRONOS · Documentation set', 'Master Build Guide Index',
            'Where to start, the build order, every document in the set and how it was checked',
            'CHRONOS · Index',
            [('Project', 'CHRONOS multi-function digital clock (Logisim-Evolution 5.0.0), evolved from the Lab 4 clock'),
             ('Documents', '11 build guides, the architecture specification, the design report and the user manual'),
             ('Reference design', '`CHRONOS.circ` (21 subcircuits) — the authority if a guide and the file disagree')])
    d.h2('How to use this set', num='1')
    d.md("""
1. Read **Final_System_Architecture.pdf** for the big picture.
2. Work through the build guides **in order**, testing each block before the next guide.
3. Use **11_System_Verification.pdf** to verify the whole clock and rehearse the demonstration.
4. Give **User_Manual.pdf** to anyone who only needs to operate the clock; the **Design_Report.pdf**
   explains the design decisions and the test evidence.
""")
    d.h2('Build sequence', num='2')
    rows = []
    for num, fname, title, circuits, req in seq:
        rows.append([num, inline('`%s.pdf`' % fname), esc(title), inline(', '.join('`%s`' % c for c in circuits) or '—'),
                     req, str(pages.get(fname, '—'))])
    d.add(table(['#', 'File', 'Guide', 'Subcircuits', 'Needs', 'Pages'], rows, cls='compact', raw=True,
                widths=['4%', '26%', '22%', '34%', '7%', '7%']))
    d.md("""
**Dependencies.** 02 (counter cells) and 03 (prescaler, key synchroniser) are needed by every engine. 04
needs the prescaler from 03. The four engines (05–08) are independent of each other and can be built in
any order once 02 and 03 are done. 09 (display) only needs 01. 10 joins everything; 11 verifies it.
""")
    d.h2('Other documents', num='3')
    d.add(table(['File', 'Contents', 'Pages'], [
        ['`Final_System_Architecture.pdf`', 'Implementation specification: subsystems, interfaces, clock distribution, '
         'reset strategy, naming, display management, background operation, limitations', str(pages.get('Final_System_Architecture', '—'))],
        ['`Design_Report.pdf`', 'Objectives, architecture, Lab 4 reuse, every subsystem and why it is built that way, '
         'testing methodology and results, limitations, conclusion', str(pages.get('Design_Report', '—'))],
        ['`User_Manual.pdf`', 'How to operate CHRONOS: the panel, every function, the demonstration script, '
         'troubleshooting and a quick-reference card', str(pages.get('User_Manual', '—'))],
    ], cls='compact', widths=['30%', '58%', '12%']))
    d.h2('What every build guide contains', num='4')
    d.md("""
1. Introduction — purpose, role of each subcircuit, verification status.
2. Components required — Logisim component, library, quantity, configuration, where it is used.
3. Initial setup — which circuits to create, what is reused.
4. How it works — equations, tables, conceptual diagrams and the actual circuit exported from Logisim.
5. Build steps — numbered, one per canvas section, with a cropped picture of the real circuit and one row per
   part: what to place, which attributes to set, and which tunnel each pin connects to.
6. Connection summary — every signal with its driver, destinations and purpose.
7. Testing — the Logisim test vector with its result on the reference file, plus a short manual check.
8. Troubleshooting — symptom, likely cause, diagnosis, fix.
9. Completion checklist.
""")
    d.h2('How the documentation was checked', num='5')
    d.md("""
| Check | Method | Result |
|---|---|---|
| Connections and attributes in the guides | generated from the generator objects, then compared pin by pin and attribute by attribute with an independent parse of the saved `CHRONOS.circ` (`tools/docs/crosscheck.py`); the checker also fails if a saved attribute is not printed, and was itself tested with three deliberately broken files | 0 differences (903 components, 2,558 pins) |
| Logisim names | menu items, library folders and attribute names read from the Logisim-Evolution 5.0.0 program files and checked in the running GUI | used verbatim |
| Behaviour | every subcircuit and the whole system simulated in Logisim-Evolution 5.0.0 with test vectors | all rows pass (see guide 11) |
| Front panel and demonstration | operated in the Logisim GUI with real clicks; screenshots in the manual and report are from these runs | as specified |
| Manual checks in the guides | every “manual check with the poke tool” table also run as its own Logisim vector (`tests/vectors/manual_*.txt`) | 19 tables, all rows pass |
| Not done | rebuilding the circuit by hand from the guides | — |
""")
    if scores:
        d.h2('Document quality review', num='6')
        d.md('Each document was rendered, inspected page by page and scored out of 10 on six criteria. Any score '
             'below 9 was revised before release; the table shows the final scores and the main remaining '
             'weakness of each document.')
        d.md('Columns: **Acc.** accuracy, **Comp.** completeness, **Clar.** clarity, **Use** usability, **Pres.** '
             'presentation, **Cons.** consistency.')
        d.add(table(['Document', 'Acc.', 'Comp.', 'Clar.', 'Use', 'Pres.', 'Cons.', 'Main remaining weakness'], scores,
                    cls='compact', widths=['29%', '5.5%', '6%', '5.5%', '5%', '5.5%', '5.5%', '38%']))
    return d
