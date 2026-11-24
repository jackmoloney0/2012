"""Guide specifications (order, prerequisites, guide-level prose)."""
import content_cells as CC
import content_blocks as CB
import content_engines as CE
import content_display as CD

SEQUENCE = [
    ('01', '01_Project_Preparation', 'Project Preparation', [], '—'),
    ('02', '02_Counter_Cells', 'BCD Counter Cells',
     ['MOD10_Counter', 'MOD6_Counter', 'MOD3_Counter', 'MOD10_Down', 'MOD6_Down'], '01'),
    ('03', '03_Timebase_and_Inputs', 'Timebase and Input Conditioning',
     ['MOD32_Prescaler', 'KEY_SYNC', 'TIMEBASE', 'INPUT_CONDITIONER'], '01'),
    ('04', '04_Mode_and_Key_Control', 'Mode Control, Key Routing and Error Light',
     ['MODE_CONTROL', 'KEY_ROUTER', 'ERROR_LIGHT'], '01, 03'),
    ('05', '05_Master_Clock', 'Master Clock Engine', ['CLOCK_ENGINE'], '02, 03'),
    ('06', '06_Alarm', 'Alarm Engine', ['ALARM_ENGINE'], '02'),
    ('07', '07_Stopwatch', 'Stopwatch Engine', ['STOPWATCH_ENGINE'], '02, 03'),
    ('08', '08_Countdown_Timer', 'Countdown Timer Engine', ['COUNTDOWN_ENGINE'], '02, 03'),
    ('09', '09_Display_System', 'Display System', ['HOUR12_CONVERTER', 'ALERT_FLASHER', 'DISPLAY_CONTROLLER'], '01'),
    ('10', '10_System_Integration', 'System Integration and Front Panel', ['CHRONOS_CORE', 'main'], '02–09'),
    ('11', '11_System_Verification', 'System Verification and Demonstration Rehearsal', [], '10'),
]

CONTENT = {}
for n in ['MOD10_Counter', 'MOD6_Counter', 'MOD3_Counter', 'MOD10_Down', 'MOD6_Down']:
    CONTENT[n] = CC.counter_content(n)
CONTENT['MOD32_Prescaler'] = CC.mod32_content()
CONTENT['KEY_SYNC'] = CC.key_sync_content()
CONTENT['TIMEBASE'] = CB.timebase()
CONTENT['INPUT_CONDITIONER'] = CB.input_conditioner()
CONTENT['MODE_CONTROL'] = CB.mode_control()
CONTENT['KEY_ROUTER'] = CB.key_router()
CONTENT['ERROR_LIGHT'] = CB.error_light()
CONTENT['CLOCK_ENGINE'] = CE.clock_engine()
CONTENT['ALARM_ENGINE'] = CE.alarm_engine()
CONTENT['STOPWATCH_ENGINE'] = CE.stopwatch_engine()
CONTENT['COUNTDOWN_ENGINE'] = CE.countdown_engine()
CONTENT['HOUR12_CONVERTER'] = CD.hour12()
CONTENT['ALERT_FLASHER'] = CD.flasher()
CONTENT['DISPLAY_CONTROLLER'] = CD.display_controller()
CONTENT['CHRONOS_CORE'] = CD.core()
CONTENT['main'] = CD.panel()

import diagrams as DG
from htmlkit import svg_figure, figure as _fig
import os as _os
_SCR = 'file://' + _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))),
                                 'docs', 'pdf_assets', 'screens')
FIGS = {
    'MOD10_Counter': [svg_figure(DG.counter_cell(), 'Datapath of a counter cell (the same for all five cells).', 'concept')],
    'MOD32_Prescaler': [svg_figure(DG.clock_distribution(), 'How the prescalers are used: one clock, one-cycle enables.',
                                   'concept')],
    'KEY_SYNC': [svg_figure(DG.timing_keysync(), 'KEY_SYNC timing.', 'simpl')],
    'MODE_CONTROL': [svg_figure(DG.fsm_mode(), 'Mode register as a state machine.', 'concept')],
    'CLOCK_ENGINE': [svg_figure(DG.enable_chain(), 'The digit chain.', 'simpl'),
                     svg_figure(DG.timing_second(), 'Restart after SET.', 'simpl')],
    'ALARM_ENGINE': [svg_figure(DG.fsm_alarm(), 'Alarm states.', 'simpl')],
    'STOPWATCH_ENGINE': [svg_figure(DG.fsm_stopwatch(), 'Stopwatch states.', 'simpl'),
                         svg_figure(DG.timing_tenths(), 'Tenths pattern.', 'simpl')],
    'COUNTDOWN_ENGINE': [svg_figure(DG.fsm_countdown(), 'Countdown control states.', 'simpl')],
    'DISPLAY_CONTROLLER': [svg_figure(DG.display_path(), 'Display path.', 'concept')],
    'CHRONOS_CORE': [svg_figure(DG.system_block(), 'What CHRONOS_CORE connects.', 'concept'),
                     svg_figure(DG.hierarchy(), 'Hierarchy and instance counts.', 'concept')],
    'main': [_fig(_SCR + '/panel_power_on.png', 'The finished front panel running in Logisim-Evolution 5.0.0 '
                  '(power-on state).', 'shot')],
}
for _k, _v in FIGS.items():
    CONTENT[_k]['figures'] = _v

# CHRONOS_CORE and main use the block signal names: merge the block glossaries, then core-level names
_G = {}
for _n in ['INPUT_CONDITIONER', 'TIMEBASE', 'MODE_CONTROL', 'KEY_ROUTER', 'ERROR_LIGHT', 'CLOCK_ENGINE',
           'ALARM_ENGINE', 'STOPWATCH_ENGINE', 'COUNTDOWN_ENGINE', 'ALERT_FLASHER', 'DISPLAY_CONTROLLER']:
    for _k, _v in CONTENT[_n]['glossary'].items():
        _G.setdefault(_k, _v)
_G.update({'CLK': 'master clock (32 Hz)', 'RST': 'global reset (RESET ALL button)',
           'SW_FRAME': 'stopwatch time to display (STOPWATCH_ENGINE.SW)', 'SW_LIVE': 'stopwatch live time (for PiP)',
           'SW_RUN': 'stopwatch running', 'SW_HOLD': 'stopwatch split held', 'CD_FRAME': 'countdown time (COUNTDOWN_ENGINE.CD)',
           'CD_RUN': 'countdown running', 'CD_PAUSED': 'countdown paused', 'CD_DONE': 'countdown finished',
           'CD_IDLE': 'countdown idle (may be edited)', 'CD_WARN': 'countdown in its last 10 s',
           'TENTHS': 'stopwatch tenths digit', 'TIME': 'clock time (24-bit BCD)', 'ALM': 'alarm time (24-bit BCD)',
           'RINGING': 'alarm ringing', 'MISSED': 'alarm missed', 'LED_RING': 'RINGING lamp (flashing 2 Hz)',
           'LED_DONE': 'DONE lamp (flashing 4 Hz)', 'LED_CLOCK': 'CLOCK mode light', 'LED_ALARM': 'ALARM mode light',
           'LED_SW': 'STOPWATCH mode light', 'LED_CD': 'TIMER mode light', 'LED_24H': '24-HOUR light',
           'LED_SET': 'SETTING CLOCK light', 'LED_ARMED': 'ARMED light', 'LED_MISSED': 'MISSED light',
           'LED_SW_RUN': 'stopwatch RUNNING light', 'LED_SPLIT': 'SPLIT HELD light', 'LED_CD_RUN': 'timer RUNNING light',
           'LED_CD_PAUSE': 'timer PAUSED light', 'LED_CD_DONE': 'timer DONE light (flashing)', 'LED_ERR': 'ERROR light',
           'ERR_LED': 'error light (1 s)', 'COLON': 'main display colons', 'DP': 'decimal point (stopwatch)'})
CONTENT['CHRONOS_CORE']['glossary'] = _G
CONTENT['main']['glossary'] = dict(_G, CLK='master clock from the Clock component (32 Hz)')

NEXT = {s[0]: 'Guide %s (%s)' % (SEQUENCE[i + 1][0], SEQUENCE[i + 1][2]) if i + 1 < len(SEQUENCE) else '—'
        for i, s in enumerate(SEQUENCE)}


def spec(num, intro, setup, **kw):
    s = [x for x in SEQUENCE if x[0] == num][0]
    d = dict(num=num, file=s[1], title=s[2], circuits=s[3], content={c: CONTENT[c] for c in s[3]},
             requires=('Guide%s %s' % ('s' if ',' in s[4] or '–' in s[4] else '', s[4])) if s[4] != '—' else '—',
             next=NEXT[num], intro=intro, setup=setup)
    d.update(kw)
    return d


def new_circuits(names, extra=''):
    lines = ['1. Open your working project `CHRONOS.circ`.']
    lines.append('2. Create the subcircuits with **Project ▸ Add Circuit…**, using exactly these names: %s.'
                 % ', '.join('`%s`' % n for n in names))
    lines.append('3. Build them in the order of this guide. Test each one (section 7) before you place it inside '
                 'another circuit: a fault found in a small block is far easier to locate.')
    if extra:
        lines.append('4. ' + extra)
    return '\n'.join(lines)


def g02():
    return spec('02', subtitle='Your Lab 4 MOD10 / MOD6 / MOD3 counters with a synchronous LOAD, plus the two down-counters',
                intro="""
These five cells are the bricks of every time-keeping chain in CHRONOS: 27 up-counter instances
(clock, alarm, stopwatch, countdown preset, alarm timeout) and 6 down-counter instances (countdown).
They are built first because nothing else can be tested without them.

All five share **one template**, taken from your Lab 4 cells:

- a column of T flip-flops on the common `CLK` and `RST`;
- the Lab 4 counting gates, which make one toggle term `TCi` per bit;
- a **new synchronous-load column**: `Ti = LOAD'·TCi + LOAD·(Qi ⊕ Di)`;
- a carry (up) or borrow (down) output that feeds the next digit's `EN` — the Lab 4 enable chain.

The pin order `CLK, EN, RST` is unchanged from Lab 4; `LOAD` and `D` are added underneath, so the
symbol only grows downwards.
""", setup="""
1. Open your working project `CHRONOS.circ` (created in guide 01).
2. The three Lab 4 cells `MOD10_Counter`, `MOD6_Counter` and `MOD3_Counter` are already in the project.
   **Option A (recommended, matches every step below):** open each one, **Edit ▸ Select All**, press
   Delete, and rebuild it from the steps. The circuit keeps its name, so nothing else breaks.
   **Option B (keep your drawing):** keep your Lab 4 gates, add the `LOAD` and `D` pins below `RST`,
   cut the wires from your count gates to the T inputs, name the gate outputs `TC1`… (bit 0: `EN`), add
   the synchronous-load column (step “SYNCHRONOUS LOAD”) and feed each T input from its `Ti` tunnel.
   The equations are identical either way.
3. Create two new circuits with **Project ▸ Add Circuit…**: `MOD10_Down` and `MOD6_Down`.
4. Build the cells in the order of this guide and run each cell's test vector before starting the
   next one. `MOD10_Counter` is described in the most detail; the others repeat the same pattern.

> TIP: Build bit 0 of the load column, select its four gates and their tunnels, copy (Ctrl+C), paste
> (Ctrl+V) three times and rename the tunnels (DIFF0 → DIFF1 …). Tunnel names are case-sensitive.
""")


def g03():
    return spec('03', subtitle='The ÷32 prescaler, the key synchroniser, the free-running timebase and the input conditioner',
                intro="""
This guide builds everything that turns the outside world into clean, clock-synchronous signals:

- `MOD32_Prescaler` — the 5-bit counter that makes one-cycle-per-second enable pulses (used 6 times);
- `KEY_SYNC` — two D flip-flops and one gate that turn a press into exactly one clock-cycle pulse;
- `TIMEBASE` — the free-running source of the 2 Hz / 4 Hz flash signals and the 8 Hz repeat pulse;
- `INPUT_CONDITIONER` — 20 KEY_SYNCs plus hold-to-repeat for the six +1 keys.

**Why this matters for concurrency.** Every flip-flop in CHRONOS is clocked by the one master clock.
Timing is created with *enables* (one-cycle pulses such as `TICK` or `CE_8HZ`), never by deriving new
clocks. That keeps the design free of clock skew and makes every block deterministic in simulation.
""", setup=new_circuits(['MOD32_Prescaler', 'KEY_SYNC', 'TIMEBASE', 'INPUT_CONDITIONER']))


def g04():
    return spec('04', subtitle='Which function is shown, where the +1 keys go, and the one-second error light',
                intro="""
Three small blocks implement the user-interface rules:

- `MODE_CONTROL` — a 2-bit register of T flip-flops that remembers which function is *shown*;
- `KEY_ROUTER` — sends the +1 keys only to the function on screen (“you can only edit what you can
  see”) and flags refused presses;
- `ERROR_LIGHT` — lights ERROR for exactly one second after a refused press.

The mode signals reach **only** the key router and the display controller. They never reach an engine,
so changing what is shown can never start, stop or reset a function (design rule R4, checked on the
saved file by `tools/check_design.py`).
""", setup=new_circuits(['MODE_CONTROL', 'KEY_ROUTER', 'ERROR_LIGHT']))


def g05():
    return spec('05', subtitle='24-hour time of day: the Lab 4 enable chain, time setting, hour rules and midnight rollover',
                intro="""
`CLOCK_ENGINE` is the direct descendant of your Lab 4 clock: six BCD digits HT HU : MT MU : ST SU joined
by the CO → EN enable chain. Three things are new:

1. its own `MOD32_Prescaler`, so a 32 Hz master clock gives exact seconds (`TICK`);
2. time setting: the SET switch freezes the seconds and the +1 keys step single digits;
3. synchronous hour rules, so 24–29 can never appear and midnight rolls over without an asynchronous reset.

It also produces `HEART`, the half-second-on / half-second-off signal that blinks the colons.
""", setup=new_circuits(['CLOCK_ENGINE']) + '\n\nIt uses `MOD32_Prescaler` (guide 03) and `MOD3_Counter`, `MOD10_Counter`, '
                                                '`MOD6_Counter` (guide 02).')


def g06():
    return spec('06', subtitle='Alarm time, one 24-bit comparator, rising-edge trigger, 30-second timeout and missed light',
                intro="""
`ALARM_ENGINE` stores an alarm time in six counters that never tick, compares it with the clock time
using **one** 24-bit comparator, and rings on the rising edge of the match. It satisfies every alarm
requirement of the brief: button-set HH:MM:SS, flashing indicator (through ALERT_FLASHER), manual
disable (DISMISS or ALARM ON off), automatic stop after 30 seconds, no re-trigger, and visual feedback
(ARMED, RINGING, MISSED).
""", setup=new_circuits(['ALARM_ENGINE']) + '\n\nIt uses `MOD3_Counter`, `MOD10_Counter`, `MOD6_Counter` (guide 02). It '
                                                'does not need the clock to be built: its `TIME` and `TICK` inputs are '
                                                'ordinary pins during testing.')


def g07():
    return spec('07', subtitle='HH:MM:SS.t stopwatch with start / stop / resume, split and reset',
                intro="""
`STOPWATCH_ENGINE` counts tenths of a second from the 32 Hz clock using a decoded prescaler pattern,
keeps its value when stopped, resumes without losing the fraction of a second, and can freeze its
display (SPLIT) while it keeps counting underneath. It runs in the background whatever is on screen.
""", setup=new_circuits(['STOPWATCH_ENGINE']) + '\n\nIt uses `MOD32_Prescaler` (guide 03), `MOD10_Counter` and '
                                                    '`MOD6_Counter` (guide 02), and one **Memory ▸ Register**.')


def g08():
    return spec('08', subtitle='Preset memory, down-counting, start / pause / resume / reset, stop at zero and DONE',
                intro="""
`COUNTDOWN_ENGINE` keeps a preset (six up-counters set with the +1 keys) and a count (six down-counters).
A three-flip-flop state machine (RUN, PAUSED, DONE) controls it. It stops by itself at 00:00:00, lights
DONE, never goes negative, remembers the preset for the next run, and warns in the last 10 seconds.
""", setup=new_circuits(['COUNTDOWN_ENGINE']) + '\n\nIt uses `MOD10_Counter`, `MOD6_Counter`, `MOD10_Down`, `MOD6_Down` '
                                                    '(guide 02) and `MOD32_Prescaler` (guide 03).')


def g09():
    return spec('09', subtitle='12/24-hour conversion, blanking, legend, A/P, colon heartbeat, alert flashing and picture-in-picture',
                intro="""
The display side stores no time at all; it only decides what is *shown*:

- `HOUR12_CONVERTER` — combinational 24 h → 12 h conversion with a PM flag;
- `ALERT_FLASHER` — two AND gates that give the alarm and the countdown different flash rates;
- `DISPLAY_CONTROLLER` — the frame MUX, 12/24-hour view, digit blanking with controlled buffers, the
  mode legend, the A/P letter, the colon and the picture-in-picture display.
""", setup=new_circuits(['HOUR12_CONVERTER', 'ALERT_FLASHER', 'DISPLAY_CONTROLLER']))


def g10():
    return spec('10', subtitle='CHRONOS_CORE (the motherboard) and the front panel in main',
                intro="""
The last two circuits join everything:

- `CHRONOS_CORE` places one instance of each block in three labelled columns (inputs + control, timing
  engines, display) and connects them with named tunnels;
- `main` is the front panel: displays, lights, buttons and switches around one `CHRONOS_CORE`.

`CHRONOS_CORE` is tested with the whole-system vectors (it has every panel signal as a pin, so the
vectors can drive buttons and read displays). `main` cannot be vector-tested because buttons are not
pins; it is checked by running it in the GUI (guide 11).
""", setup="""
1. Open `CHRONOS.circ`. Create `CHRONOS_CORE` with **Project ▸ Add Circuit…**.
2. `main` already exists (it was emptied in guide 01). It must stay the main circuit: if another circuit
   is main, right-click `main` in the Design tree and choose **Set As Main Circuit**.
3. Place blocks by clicking their name in the Design tree and then clicking on the canvas. Set each
   instance’s **Label** as listed (the labels are only names; the circuit type is what matters).
4. Connecting a subcircuit: every pin of every instance gets a short wire and a tunnel. Most CORE tunnels
   have **the same name as the pin**; the exceptions are listed in “How it works”.
""")


def g01():
    return dict(num='01', kind='custom')


def g11():
    return dict(num='11', kind='custom')


GUIDES = {'02': g02, '03': g03, '04': g04, '05': g05, '06': g06, '07': g07, '08': g08, '09': g09, '10': g10}
