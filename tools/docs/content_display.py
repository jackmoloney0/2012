"""Guide content: HOUR12_CONVERTER, ALERT_FLASHER, DISPLAY_CONTROLLER, CHRONOS_CORE, main."""


def hour12():
    g = {'HT': 'hours tens (24-hour, BCD)', 'HU': 'hours units (24-hour, BCD)', 'T12': 'hours tens, 12-hour (0 or 1)',
         'U12': 'hours units, 12-hour', 'PM': '1 from 12:00 to 23:59',
         'HT_1': 'tens = 1', 'HT_2': 'tens = 2', 'nHT_1': "HT_1'", 'nHT_2': "HT_2'", 'HT_IS0': 'tens = 0',
         'HU_IS0': 'units = 0', 'GE2': 'units ≥ 2', 'nGE2': 'units < 2', 'U10': 'U1·U0', 'GE3': 'units ≥ 3',
         'MIDNIGHT': 'hour 00 (shown as 12 AM)', 'H13_19': 'hours 13–19', 'H20_21': 'hours 20–21', 'H22_23': 'hours 22–23',
         'H12_19': 'hours 12–19', 'SUB2': 'units − 2 case (13–19, 22–23)', 'SEL0': 'MUX select bit 0', 'SEL1': 'MUX select bit 1',
         'SEL': '2-bit MUX select', 'nH13_19': "H13_19'", 'KEEP_TEN': 'tens stays 1 (10, 11, 12)', 'TEN': '12-hour tens = 1',
         'TWO': 'constant 2', 'EIGHT': 'constant 8', 'ZERO': 'constant 0 (no borrow in)', 'ZERO3': 'constant 000',
         'HU_M2': 'HU − 2', 'HU_P8': 'HU + 8 (OR with 8: 0→8, 1→9)'}
    for i in range(4):
        g['U%d' % i] = 'hours units bit %d' % i
        g['nU%d' % i] = "U%d'" % i
    return dict(
        role='combinational 24-hour → 12-hour converter with PM flag',
        purpose='Converts the two hour digits from 24-hour to 12-hour form for the display. It stores nothing, '
                'so switching between 12 and 24-hour view can never disturb the time (the clock always counts in '
                '24-hour time).',
        theory="""
| 24-hour | 12-hour | Units rule (MUX select) | Tens | PM |
|---|---|---|---|---|
| 00 | 12 | constant 2 (11) | 1 | 0 |
| 01–09 | 1–9 | unchanged (00) | 0 (blanked) | 0 |
| 10, 11 | 10, 11 | unchanged (00) | 1 | 0 |
| 12 | 12 | unchanged (00) | 1 | 1 |
| 13–19 | 1–7 | HU − 2 (01) | 0 (blanked) | 1 |
| 20, 21 | 8, 9 | HU + 8 (10) | 0 (blanked) | 1 |
| 22, 23 | 10, 11 | HU − 2 (01) | 1 | 1 |

The four-input MUX chooses the units: `SEL0 = SUB2 + MIDNIGHT`, `SEL1 = H20_21 + MIDNIGHT`. HU − 2 uses
the Arithmetic **Subtractor** (4 bits, borrow-in 0); HU + 8 is a 4-bit OR with 8 (only used for 0 and 1).
The tens digit `T12 = TEN` is 1 for 00, 10–12 and 22–23.
""",
        steps={'TITLE NOTES': 'Create the subcircuit `HOUR12_CONVERTER`.', 'PINS': 'Inputs HT, HU (4 bits each); outputs T12, U12 (4 bits) and PM.',
               'SPLIT THE HOUR DIGITS': 'Two splitters: HT bits 0 and 1, and all four bits of HU.',
               'DECODE THE HOUR': 'Inverters and the range tests (tens = 0, units = 0, units ≥ 2, ≥ 3).',
               'CASES': 'The hour ranges, PM, the two MUX select bits and the tens digit.',
               'UNITS': 'Constants, the subtractor, the 4-bit OR, the select joiner, the 4-input MUX (its d3 input is '
                        'wired straight to a constant 2) and the joiner that makes T12.'},
        glossary=g, vector='block_HOUR12.txt', covers='checks all 24 hours (T12, U12 and PM)',
        manual=[('1', 'HT = 0000, HU = 0000.', 'T12 = 1, U12 = 2, PM = 0 (12 AM)'),
                ('2', 'HT = 0001, HU = 0011 (13).', 'T12 = 0, U12 = 1, PM = 1'),
                ('3', 'HT = 0010, HU = 0001 (21).', 'T12 = 0, U12 = 9, PM = 1'),
                ('4', 'HT = 0010, HU = 0011 (23).', 'T12 = 1, U12 = 1, PM = 1')],
        trouble=[('13:00 shows 11', 'MUX inputs in the wrong order', 'd0 HU, d1 HU−2, d2 HU+8, d3 const 2', 'Reorder'),
                 ('Midnight shows 00', 'MIDNIGHT not in both select ORs', 'Probe SEL at 00', 'SEL0 and SEL1 both include MIDNIGHT')])


def flasher():
    return dict(
        role='alert lamps flashing at two different rates',
        purpose='Makes the alarm and countdown alerts flash at different rates (alarm 2 Hz, countdown 4 Hz), so '
                'both can be active together and still be told apart (feature #9).',
        theory="`LED_RING = RINGING·BLINK_2HZ` and `LED_DONE = CD_DONE·BLINK_4HZ` — two AND gates.",
        steps={'TITLE NOTES': 'Create the subcircuit `ALERT_FLASHER`.', 'PINS': 'Four inputs, two outputs.',
               'FLASH GATES': 'Two 2-input AND gates.'},
        glossary={'RINGING': 'alarm ringing', 'CD_DONE': 'countdown finished', 'BLINK_2HZ': '2 Hz square wave',
                  'BLINK_4HZ': '4 Hz square wave', 'LED_RING': 'flashing RINGING lamp', 'LED_DONE': 'flashing DONE lamp'},
        vector='block_FLASHER.txt', covers='checks all 16 input combinations',
        manual=[('1', 'RINGING = 1, BLINK_2HZ = 1.', 'LED_RING = 1'), ('2', 'BLINK_2HZ = 0.', 'LED_RING = 0')],
        trouble=[('Both lamps flash at the same rate', 'BLINK inputs swapped', 'Check the AND inputs', 'RING uses 2 Hz')])


def display_controller():
    g = {'MODE': '2-bit display mode', 'M_CLOCK': 'CLOCK shown', 'M_ALARM': 'ALARM shown', 'M_SW': 'STOPWATCH shown',
         'M_CD': 'TIMER shown', 'TIME': 'clock time', 'ALM': 'alarm time', 'SW': 'stopwatch display time',
         'TENTHS': 'stopwatch tenths', 'SW_LIVE': 'stopwatch live time', 'SW_RUN': 'stopwatch running',
         'CD': 'countdown time', 'CD_RUN': 'countdown running', 'CD_PAUSED': 'countdown paused', 'CD_DONE': 'countdown done',
         'CD_WARN': 'countdown in its last 10 s', 'S_24H': '24-hour switch', 'HEART': 'heartbeat from the clock',
         'BLINK_2HZ': '2 Hz flash', 'FRAME': 'selected 24-bit time', 'C_HT': '12-hour tens', 'C_HU': '12-hour units',
         'PM': 'afternoon', 'TIMEMODE': 'CLOCK or ALARM shown (12/24 h applies)', 'n24H': "S_24H'",
         'USE12': 'use the 12-hour view', 'H_T': 'hours tens to show', 'H_U': 'hours units to show',
         'CHT0': '12-hour tens bit 0', 'nCHT0': "CHT0'", 'BLANK10': 'blank the leading zero of the hours',
         'nBLINK': "BLINK_2HZ'", 'WARNOFF': 'off-phase of the last-10-seconds flash', 'ON_ALL': 'show the digits',
         'ON_H10': 'show the hours-tens digit', 'nM_CLOCK': "M_CLOCK'", 'COLON': 'colon on',
         'APG': 'A or P glyph', 'AP': 'A/P display segments (blank in 24 h and for timers)',
         'LEG1': 'first legend letter segments', 'LEG2': 'second legend letter segments',
         'CD_ACT': 'countdown is active (running, paused or done)', 'nCD_ACT': "CD_ACT'",
         'SRC_SW': 'show the stopwatch in the small display', 'PIP_ON': 'small display on',
         'PF': 'time chosen for the small display', 'PF_MS': 'its MMSS part', 'PF_H': 'its hours part',
         'PF_HM': 'its HHMM part', 'PF_H0': 'hours are 00', 'PIP16': 'four digits for the small display',
         'D_H10': 'main digit: hours tens', 'D_H1': 'main digit: hours units', 'D_M10': 'main digit: minutes tens',
         'D_M1': 'main digit: minutes units', 'D_S10': 'main digit: seconds tens', 'D_S1': 'main digit: seconds units',
         'D_T': 'tenths digit', 'DP': 'decimal point (stopwatch)', 'P1': 'small display digit 1', 'P2': 'digit 2',
         'P3': 'digit 3', 'P4': 'digit 4', 'PIP_COL': 'small display colon', 'PIP_CD': '“showing TIMER” light',
         'PIP_SW': '“showing STOPWATCH” light'}
    for d, n in (('HT', 'hours tens'), ('HU', 'hours units'), ('MT', 'minutes tens'), ('MU', 'minutes units'),
                 ('ST', 'seconds tens'), ('SU', 'seconds units')):
        g['F_' + d] = 'selected %s' % n
    for k in '1234':
        g['PIP_D' + k] = 'small display digit %s before blanking' % k
    return dict(
        role='the display is only a window: selects, converts, blanks and labels what is shown',
        purpose='Chooses which function is shown and formats it: 12/24-hour view with A/P and leading-zero '
                'blanking, the mode legend (CL, AL, St, Cd), the colon heartbeat, the last-10-seconds flash, the '
                'stopwatch tenths and decimal point, and the picture-in-picture display of a background timer. It '
                'decides only what is *shown*; it cannot start, stop or change any function.',
        theory="""
**One frame MUX.** Every engine exports its time as one 24-bit BCD bus (HHMMSS). A single 4-input,
24-bit Multiplexer picks the bus with `MODE`: d0 `TIME`, d1 `ALM`, d2 `SW`, d3 `CD`.

**12/24 hours.** `USE12 = (M_CLOCK + M_ALARM)·S_24H'`. The hour digits go through the
`HOUR12_CONVERTER` and two 2-input MUXes select the converted or original hours.

**Blanking with controlled buffers.** A Hex Digit Display shows nothing when its input is floating.
Each digit is driven through a 4-bit **Controlled Buffer**: control = 1 shows the digit, 0 blanks it.

| Control | Logic | Purpose |
|---|---|---|
| `ON_H10` | `(BLANK10 + WARNOFF)'` | blank a leading 0 in 12-hour view; last-10-s flash |
| `ON_ALL` | `WARNOFF'` | last-10-s flash (TIMER shown, running, < 10 s, 2 Hz off-phase) |
| `M_SW` | — | tenths digit only in STOPWATCH mode |
| `PIP_ON` | `CD_ACT + SRC_SW` | small display on only when there is something to show |

**Letters.** The legend and the A/P indicator are 7-Segment Displays driven by 7-bit constants
(bit 0 = segment a … bit 6 = g): A = 0x77, C = 0x39, L = 0x38, S = 0x6D, t = 0x78, d = 0x5E, P = 0x73.

**Colon.** `COLON = M_CLOCK' + HEART`: it blinks once a second in CLOCK mode, steady elsewhere.

**Picture-in-picture.** The small display shows the countdown if it is active (running, paused or done),
otherwise the stopwatch if it is running. A comparator checks whether the hours are 00: if so it shows
MM:SS, otherwise HH:MM.
""",
        steps={'TITLE NOTES': 'Create the subcircuit `DISPLAY_CONTROLLER`.',
               'PINS': '19 inputs and 19 outputs. Three outputs show an internal signal under a panel name: DP shows '
                       '`M_SW`, PIP_COL shows `PIP_ON`, PIP_CD shows `CD_ACT`, PIP_SW shows `SRC_SW` (connect the '
                       'output pin to a tunnel with the internal name).',
               'FRAME SELECT (one MUX)': 'The 4-input 24-bit MUX and the splitter that cuts FRAME into six digits.',
               '12 / 24 HOUR VIEW': 'The HOUR12_CONVERTER instance (Label `TO_12H`), three gates for USE12, two 4-bit '
                                    'MUXes and a splitter for bit 0 of the 12-hour tens.',
               'BLANKING (#3 leading zero, #16 last-10-s flash)': 'Three inverters, two ANDs and one NOR.',
               'DIGIT OUTPUTS (controlled buffers)': 'Seven 4-bit Controlled Buffers, one per digit.',
               'COLON (#23 heartbeat in CLOCK mode)': 'One NOT and one OR.',
               'A / P DIGIT': 'Two 7-bit MUXes; the glyph constants are wired straight to the data inputs.',
               'LEGEND (#20):  CL  AL  St  Cd': 'Two 4-input 7-bit MUXes selected by MODE, each data input wired to a '
                                                '7-bit glyph constant.',
               'PICTURE-IN-PICTURE (#22): countdown if active, else stopwatch if running':
                   'Source selection gates, a 24-bit MUX, two splitters, an 8-bit comparator against 0, a 16-bit MUX, '
                   'a 4-way splitter and four 4-bit Controlled Buffers.'},
        glossary=g, vector='block_DISPLAY.txt',
        covers='checks the 12-hour view with blanking and A/P, the heartbeat colon, 24-hour view, midnight and '
               'noon, the ALARM, STOPWATCH (tenths, decimal point) and TIMER screens with their legends, the '
               'last-10-s flash in both phases, and every picture-in-picture case',
        manual=[('1', 'MODE = 00, M_CLOCK = 1, TIME = 0x143059, HEART = 1, BLINK_2HZ = 1.',
                 'D_H10 floating (blank), D_H1 = 2, AP = 0x73 (P), LEG1 = 0x39, LEG2 = 0x38'),
                ('2', 'S_24H = 1.', 'D_H10 = 1, D_H1 = 4, AP = 0'),
                ('3', 'MODE = 10, M_CLOCK = 0, M_SW = 1, TENTHS = 7.', 'D_T = 7, DP = 1, LEG1 = 0x6D, LEG2 = 0x78')],
        trouble=[('A digit shows 0 instead of blank', 'Buffer control tied high', 'Probe ON_H10', 'Use the listed control'),
                 ('Letters look wrong', 'Glyph constant bit order', 'bit 0 = segment a … bit 6 = g', 'Use the hex values above'),
                 ('Small display shows HH:MM for short timers', 'PF_H comparator compares the wrong part',
                  'PF_H = bits 16–23 of PF', 'Fix the splitter')])


def core():
    g = {'CLK': 'master clock', 'RST': 'global reset (RESET ALL)'}
    return dict(
        role='the motherboard: places every block and connects them with named tunnels',
        purpose='Holds one instance of each block and joins them. Its structure is the concurrency argument made '
                'visible: the four timing engines are wired only to the clock, reset, their own keys and each '
                'other’s time buses — the display mode reaches only KEY_ROUTER and DISPLAY_CONTROLLER.',
        theory="""
Every block pin is connected to a CORE tunnel **with the same name**, with a few renames that make the
signal's origin clear:

| Block | Block pin → CORE signal |
|---|---|
| CLOCK_ENGINE | SET → `S_SET` |
| ALARM_ENGINE | SET → `S_SET`, ARM → `S_ARM`, DISMISS → `P_DISMISS` |
| STOPWATCH_ENGINE | SS → `P_SW_SS`, SPLIT → `P_SW_SPLIT`, RESET → `P_SW_RST`, SW → `SW_FRAME`, LIVE → `SW_LIVE`, RUN → `SW_RUN`, HOLD → `SW_HOLD` |
| COUNTDOWN_ENGINE | SS → `P_CD_SS`, RESET → `P_CD_RST`, CD → `CD_FRAME`, RUN → `CD_RUN`, PAUSED → `CD_PAUSED`, DONE → `CD_DONE`, IDLE → `CD_IDLE`, WARN → `CD_WARN` |
| DISPLAY_CONTROLLER | SW → `SW_FRAME`, CD → `CD_FRAME` |

Several CORE outputs simply show an internal signal under a front-panel name (for example
`LED_ARMED` shows `S_ARM`, `LED_CD_DONE` shows `LED_DONE`).
""",
        steps={'TITLE NOTES': 'Create the subcircuit `CHRONOS_CORE` and its five note lines.',
               'PINS': '22 inputs (CLK, RST, 17 keys, 3 switches) and 34 outputs (display buses and lights).',
               'INPUTS + CONTROL': 'TIMEBASE (Label `TB`), INPUT_CONDITIONER (`INPUTS`), MODE_CONTROL (`MODE`), '
                                   'KEY_ROUTER (`ROUTER`), ERROR_LIGHT (`ERROR`).',
               'TIMING ENGINES (independent)': 'CLOCK_ENGINE (`CLOCK`), ALARM_ENGINE (`ALARM`), STOPWATCH_ENGINE '
                                               '(`STOPWATCH`), COUNTDOWN_ENGINE (`COUNTDOWN`).',
               'DISPLAY (only decides what is shown)': 'DISPLAY_CONTROLLER (`DISPLAY`) and ALERT_FLASHER (`FLASHER`).'},
        glossary=g, vector='system_demo.txt',
        covers='replays the whole demonstration sequence (about 2 min 45 s of simulated time) and compares every '
               'one of the 34 outputs with a reference model on every row; `system_concurrency.txt` and '
               '`system_procedures.txt` are run on CHRONOS_CORE as well (see guide 11)',
        manual=[], trouble=[('An engine stops when the mode changes', 'MODE or M_ tunnel connected to an engine pin',
                             'Run tools/check_design.py (rule R4)', 'Engines take no mode signals')])


def panel():
    return dict(
        role='the front panel: displays, lights, buttons and switches around one CHRONOS_CORE',
        purpose='Everything the user touches or reads. It contains no logic: each control or display connects '
                'to the CHRONOS_CORE instance through a tunnel with the core pin’s name.',
        theory="""
| Group | Parts |
|---|---|
| Master clock | Logisim **Clock** (Label `CLK_32HZ`), red **RESET ALL** button |
| Main display | 2 × 7-segment legend, 6 × hex digits, 4 colon LEDs, tenths hex digit with decimal point, 7-segment A/P |
| Setting keys | six grey **+1** buttons above the digits |
| Status lights | ERROR (red), 24-HOUR, SETTING CLOCK |
| Background timer | 4 hex digits, 2 colon LEDs, “showing TIMER / STOPWATCH” lights |
| Mode keys | CLOCK, ALARM, STOPWATCH, TIMER buttons, each with a light |
| Function clusters | CLOCK: SET and 24-HOUR switches (input pins used as toggles) · ALARM: ALARM ON switch, COPY TIME, DISMISS, ARMED / RINGING / MISSED · STOPWATCH: START/STOP, SPLIT, RESET, RUNNING / SPLIT HELD · TIMER: START/PAUSE, RESET, RUNNING / PAUSED / DONE |

The 7-segment displays are fed by two splitters placed **directly on their pins** (top: segments
b a f g, bottom: c d e), so no wires are needed between the splitter ends and the segment inputs.
""",
        steps={'TITLE + OPERATING NOTE': 'The circuit `main` already exists (it was emptied in guide 01). Add the '
                                         'title and the operating note with the Label tool.',
               'MASTER CLOCK + RESET ALL': 'Place a **Wiring ▸ Clock** (Label `CLK_32HZ`, durations 1/1) and the red '
                                           'RESET ALL button.',
               '+1 SETTING KEYS (one above each digit)': 'Six buttons facing North (output at the top) with their '
                                                         'captions.',
               'MODE LEGEND (two 7-segment displays)': 'Two 7-Segment Displays, each with its top and bottom splitter '
                                                       'touching the segment pins (see the Bit n mapping).',
               'MAIN DIGITS (hex digit displays)': 'Seven Hex Digit Displays; the seconds-units one has a decimal point '
                                                   '(input DP).',
               'COLONS (four LEDs on one tunnel)': 'Four LEDs, each wired to a COLON tunnel.',
               'A/P INDICATOR (7-segment display)': 'One 7-Segment Display with its two splitters, on the AP bus.',
               'STATUS LIGHTS (ERROR, 24-HOUR, SETTING CLOCK)': 'Three LEDs (ERROR in red).',
               'BACKGROUND TIMER DISPLAY (picture-in-picture)': 'Four Hex Digit Displays, two colon LEDs and two lights.',
               'MODE KEYS + MODE LIGHTS': 'Four buttons and four LEDs.',
               'CLOCK CONTROLS': 'Two input pins used as switches (no label): SW_SET and SW_24H.',
               'ALARM CONTROLS + LIGHTS': 'ALARM ON switch, COPY TIME and DISMISS buttons, three LEDs.',
               'STOPWATCH CONTROLS + LIGHTS': 'Three buttons, two LEDs.',
               'TIMER CONTROLS + LIGHTS': 'Two buttons, three LEDs.',
               'CHRONOS_CORE INSTANCE': 'One CHRONOS_CORE instance (Label `CORE`); every one of its 56 pins gets a '
                                        'tunnel with the pin’s own name.'},
        glossary={}, vector=None, covers='', manual=[],
        trouble=[('Displays stay blank and the clock does not run', 'Auto-tick is off', 'Simulate ▸ Auto-Tick Enabled',
                  'Ctrl+K'),
                 ('Seconds run 8× too fast', 'Auto-tick frequency is not 64 Hz', 'Simulate ▸ Auto-Tick Frequency',
                  'Choose 64 Hz')])
