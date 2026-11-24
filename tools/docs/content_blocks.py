"""Guide content: TIMEBASE, INPUT_CONDITIONER, MODE_CONTROL, KEY_ROUTER, ERROR_LIGHT."""

UPKEYS = ['H10', 'H1', 'M10', 'M1', 'S10', 'S1']
KEYS = ['K_H10', 'K_H1', 'K_M10', 'K_M1', 'K_S10', 'K_S1', 'K_CLOCK', 'K_ALARM', 'K_SW', 'K_CD',
        'K_COPY', 'K_DISMISS', 'K_SW_SS', 'K_SW_SPLIT', 'K_SW_RST', 'K_CD_SS', 'K_CD_RST']
COMMON = {'CLK': 'master clock (32 Hz)', 'RST': 'global asynchronous reset (RESET ALL button)'}


def timebase():
    g = dict(COMMON)
    g.update({'ONE': 'constant 1 (prescaler always enabled)', 'ZERO': 'constant 0 (never cleared)',
              'Q': 'free-running count 0–31', 'Q0': 'count bit 0', 'Q1': 'count bit 1', 'Q2': 'count bit 2',
              'Q3': 'count bit 3',
              'BLINK_2HZ': '2 Hz square wave, on for the first quarter-second of each half second',
              'BLINK_4HZ': '4 Hz square wave', 'CE_8HZ': 'one-cycle pulse 8 times a second (key repeat)'})
    return dict(
        role='free-running 32-cycle counter that provides the flash rates and the key-repeat pulse',
        purpose='Supplies the timing signals that are *shared* by the whole design and must never stop: the '
                '2 Hz and 4 Hz flash signals for the alarm and countdown lights and the last-10-seconds '
                'warning, and an 8 Hz pulse for hold-to-repeat. Because these come from their own prescaler, '
                'setting or resetting the clock never disturbs them.',
        theory="""
One `MOD32_Prescaler` (instance label `TB_PRESCALER`) counts every clock cycle (EN tied to 1, CLR
tied to 0). At 32 Hz the count bits are square waves of halving frequency:

| Signal | Logic | Frequency | Use |
|---|---|---|---|
| `BLINK_2HZ` | `Q3'` | 2 Hz (8 cycles on, 8 off) | alarm RINGING light, last-10-s digit flash |
| `BLINK_4HZ` | `Q2'` | 4 Hz (4 on, 4 off) | countdown DONE light |
| `CE_8HZ` | `Q0·Q1` | 8 one-cycle pulses per second | hold-to-repeat |

The bits are inverted so that each flash starts in its *on* half: a light that starts ringing is lit
immediately rather than a quarter-second later.
""",
        steps={'TITLE NOTES': 'Create the subcircuit `TIMEBASE`.',
               'PINS': 'Two inputs (CLK, RST) and three 1-bit outputs.',
               'FREE-RUNNING PRESCALER + FLASH / REPEAT SIGNALS':
                   'Place the two constants, one `MOD32_Prescaler` instance (from guide 03, part 1) with Label '
                   '`TB_PRESCALER`, a splitter that takes bits 0–3 of its Q bus, two NOT gates and one AND gate.'},
        glossary=g, vector='block_TIMEBASE.txt',
        covers='runs 80 clock cycles from power-on and checks all three outputs against the formulas above on '
               'every cycle',
        manual=[('1', 'Reset state, CLK = 0.', 'BLINK_2HZ = 1, BLINK_4HZ = 1, CE_8HZ = 0'),
                ('2', 'Give 3 clock pulses.', 'CE_8HZ = 1 (count = 3)'),
                ('3', 'Give 1 more pulse.', 'CE_8HZ = 0, BLINK_4HZ = 0 (count = 4)'),
                ('4', 'Give 4 more pulses (count = 8).', 'BLINK_2HZ = 0, BLINK_4HZ = 1')],
        trouble=[('Lights flash at the wrong rate', 'Splitter bits mapped to the wrong ends',
                  'Probe Q2/Q3 against the count', 'Bit n: 0→end 0 … 3→end 3, bit 4 → none'),
                 ('Nothing flashes', 'Prescaler EN tied to ZERO instead of ONE', 'Probe the Q bus',
                  'EN ← ONE, CLR ← ZERO')])


def keyname(k):
    return k[2:] if k.startswith('K_') else k[3:]


def input_conditioner():
    g = dict(COMMON)
    g.update({'CE_8HZ': '8 Hz enable pulse from TIMEBASE',
              'ANY_A': 'one of H10/H1/M10 is held', 'ANY_B': 'one of M1/S10/S1 is held',
              'ANY_HELD': 'some +1 key is held', 'NONE_HELD': 'no +1 key is held (clears the hold timer)',
              'HQ': 'hold timer count (counts 1/8 s steps)', 'HQ2': 'held for 4 × 1/8 s = 0.5 s',
              'nHQ2': "HQ2' (stop the hold timer once it reaches 4)",
              'HOLD_EN': 'advance the hold timer (held, 8 Hz pulse, not yet 0.5 s)',
              'RPT': 'repeat pulse, 8 per second, after 0.5 s held'})
    for k in KEYS:
        g[k] = 'raw front-panel button %s' % keyname(k)
    for s in ('SW_24H', 'SW_SET', 'SW_ARM'):
        g[s] = 'raw front-panel switch %s' % keyname(s)
        g['S_' + keyname(s)] = 'switch %s sampled on the clock edge' % keyname(s)
    for k in UPKEYS:
        g['HELD_' + k] = '+1 key %s is held (sampled level)' % k
        g['EDGE_' + k] = 'one-cycle pulse when %s is pressed' % k
        g['RPT_' + k] = 'repeat pulse for %s while held' % k
        g['UP_' + k] = '+1 event for digit %s (press or repeat)' % k
    for k in KEYS[6:]:
        g['P_' + keyname(k)] = 'one-cycle pulse per press of %s' % keyname(k)
    return dict(
        role='turns 17 buttons and 3 switches into clean clock-synchronous pulses and levels, with hold-to-repeat',
        purpose='Every front-panel input enters the design here and nowhere else. Each button becomes a single '
                'one-clock-cycle pulse (so a press can never be counted twice or half-seen), each switch becomes '
                'a level sampled on the clock edge, and holding a +1 key for half a second makes it repeat eight '
                'times a second (feature #26).',
        theory="""
**Synchronisation.** One `KEY_SYNC` instance per input (20 in total), all on `CLK` and `RST`:

| Input group | KEY_SYNC outputs used | Signal names |
|---|---|---|
| six +1 keys `K_H10` … `K_S1` | S → `HELD_x` (level), P → `EDGE_x` (pulse) | `HELD_H10`, `EDGE_H10`, … |
| 11 function keys (mode keys, COPY, DISMISS, stopwatch, timer) | P only | `P_CLOCK`, `P_DISMISS`, … |
| 3 switches `SW_24H`, `SW_SET`, `SW_ARM` | S only | `S_24H`, `S_SET`, `S_ARM` |

**Hold-to-repeat.** A second `MOD32_Prescaler` (label `HOLD_TIMER`) measures how long a +1 key has
been held, in steps of 1/8 s:

- `ANY_HELD = HELD_H10 + … + HELD_S1` (built as two 3-input ORs and one 2-input OR);
- the timer is cleared while no key is held (`CLR = NONE_HELD`);
- it advances on each 8 Hz pulse while a key is held (`HOLD_EN = ANY_HELD·CE_8HZ·HQ2'`) and stops at
  4 (bit `HQ2`), i.e. after 0.5 s;
- from then on `RPT = HQ2·CE_8HZ` gives 8 pulses per second;
- each key: `UP_x = EDGE_x + HELD_x·RPT`.

So a short press gives exactly one `UP_x` pulse, and a long press gives one pulse, a half-second pause,
then eight per second — the behaviour of a real digital watch.
""",
        steps={'TITLE NOTES': 'Create the subcircuit `INPUT_CONDITIONER`.',
               'PINS': '23 inputs (CLK, RST, CE_8HZ, 17 buttons, 3 switches) and 20 outputs. Keep the order: it '
                       'defines the symbol used in CHRONOS_CORE.',
               'KEY_SYNC COLUMN (one per button and switch)':
                   'Place 20 `KEY_SYNC` instances in a column, one per input, each with the Label shown '
                   '(`SYNC_H10` …). Unused outputs are left unconnected: function keys only use P, switches only '
                   'use S.',
               'HOLD-TO-REPEAT  (#26)': 'The OR tree that detects “any +1 key held”, the hold timer (a '
                                        '`MOD32_Prescaler` labelled `HOLD_TIMER`) and the splitter that picks '
                                        'bit 2 of its count.',
               'REPEAT GATES (one pair per +1 key)': 'One AND makes the 8 Hz repeat pulse; then, for each +1 key, '
                                                     'an AND (repeat only for the key that is held) and an OR '
                                                     '(press edge or repeat).'},
        glossary=g, vector='block_INPUT_CONDITIONER.txt',
        covers='presses every key and switch, holds a key for 40 cycles (repeat must start after 0.5 s) and holds '
               'two keys together; every output is compared with a Python reference model on every row',
        manual=[('1', 'CLK = 0. Poke K_DISMISS = 1, give one clock pulse.', 'P_DISMISS = 1 for that cycle'),
                ('2', 'Give another clock pulse (K_DISMISS still 1).', 'P_DISMISS = 0'),
                ('3', 'K_DISMISS = 0, SW_SET = 1, give one clock pulse.', 'S_SET = 1'),
                ('4', 'K_M1 = 1 (keep it 1; CE_8HZ stays 0), give one clock pulse, then another.',
                 'UP_M1 = 1 after the first pulse, 0 after the second (no repeat before 0.5 s)')],
        trouble=[('A key fires twice per press', 'P taken from S instead of P on the KEY_SYNC',
                  'Probe P_x during a long press', 'Use the P output'),
                 ('Keys never repeat', 'HOLD_TIMER CLR wired to ANY_HELD instead of NONE_HELD', 'Probe HQ while held',
                  'CLR ← NONE_HELD'),
                 ('Wrong key repeats', 'RPT_x AND uses another key’s HELD_ tunnel', 'Check each RPT_x gate',
                  'Rename the tunnel')])


def mode_control():
    g = dict(COMMON)
    g.update({'P_CLOCK': 'CLOCK mode key pulse', 'P_ALARM': 'ALARM mode key pulse', 'P_SW': 'STOPWATCH mode key pulse',
              'P_CD': 'TIMER mode key pulse', 'B0': 'bit 0 of the requested mode', 'B1': 'bit 1 of the requested mode',
              'ANY': 'some mode key was pressed', 'CH0': 'requested bit 0 differs from the current bit',
              'CH1': 'requested bit 1 differs from the current bit', 'MT0': 'toggle mode bit 0',
              'MT1': 'toggle mode bit 1', 'MQ0': 'mode register bit 0', 'MQ1': 'mode register bit 1',
              'nMQ0': "MQ0'", 'nMQ1': "MQ1'", 'MODE': '2-bit mode code: 00 CLOCK, 01 ALARM, 10 STOPWATCH, 11 TIMER',
              'M_CLOCK': 'CLOCK is shown', 'M_ALARM': 'ALARM is shown', 'M_SW': 'STOPWATCH is shown',
              'M_CD': 'TIMER (countdown) is shown'})
    return dict(
        role='2-bit mode register: which function the display shows',
        purpose='Remembers which of the four functions is on screen. It is deliberately tiny and only reaches '
                'the display controller and the key router — never an engine — which is the heart of the '
                'concurrency guarantee (design rule R4).',
        theory="""
**Encoder.** The four mode keys are encoded into a 2-bit code: `B0 = P_ALARM + P_CD`,
`B1 = P_SW + P_CD`, and `ANY` = any mode key.

**Register.** Two T flip-flops hold the code (`MQ1 MQ0`). A T flip-flop can only toggle, so each bit
toggles exactly when a key is pressed *and* the requested bit differs from the stored one:
`MT0 = ANY·(MQ0 ⊕ B0)`, `MT1 = ANY·(MQ1 ⊕ B1)`. After the edge the register holds the requested code.

**Decoder.** Four 2-input ANDs give one line per mode:

| MODE (MQ1 MQ0) | Line high | Display legend |
|---|---|---|
| 00 (power-on) | `M_CLOCK` | CL |
| 01 | `M_ALARM` | AL |
| 10 | `M_SW` | St |
| 11 | `M_CD` | Cd |
""",
        steps={'TITLE NOTES': 'Create the subcircuit `MODE_CONTROL`.',
               'PINS': 'Six inputs, outputs MODE (2 bits) and the four decoded lines.',
               'ENCODER': 'Two 2-input ORs (B0, B1), one 4-input OR (Gate Size Wide), two XORs and two ANDs.',
               'MODE REGISTER': 'Two T flip-flops; their Q\' outputs give nMQ0/nMQ1 for the decoder. The splitter '
                                'joins MQ0 (bit 0) and MQ1 (bit 1) into the 2-bit MODE bus.',
               'DECODER': 'Four 2-input ANDs, one per mode line.'},
        glossary=g, vector='block_MODE_CONTROL.txt',
        covers='checks the power-on mode (CLOCK) and nine mode-key presses in a mixed order, including pressing '
               'the current mode again (must not change)',
        manual=[('1', 'After reset.', 'MODE = 00, M_CLOCK = 1'),
                ('2', 'P_SW = 1, one clock, P_SW = 0.', 'MODE = 10, M_SW = 1'),
                ('3', 'P_SW again.', 'MODE stays 10'),
                ('4', 'P_CD.', 'MODE = 11, M_CD = 1')],
        trouble=[('Pressing the current mode key changes the mode', 'MT gate uses B instead of CH',
                  'Probe CH0/CH1', 'MT0 = ANY·CH0, MT1 = ANY·CH1'),
                 ('Two mode lights at once', 'Decoder uses Q instead of Q\' (or vice versa)', 'Compare with the table',
                  'Rewire the decoder ANDs')])


def key_router():
    g = {'S_SET': 'clock SET switch (synchronised)', 'CD_IDLE': 'countdown is idle (may be edited)',
         'P_COPY': 'COPY TIME key pulse', 'M_CLOCK': 'CLOCK shown', 'M_ALARM': 'ALARM shown',
         'M_SW': 'STOPWATCH shown', 'M_CD': 'TIMER shown',
         'CLK_EDIT': 'clock may be edited (CLOCK shown and SET on)',
         'CD_EDIT': 'countdown preset may be edited (TIMER shown and idle)',
         'EDIT_OK': 'the function on screen accepts +1 keys', 'NO_EDIT': "EDIT_OK'",
         'ANY_UP': 'some +1 key pulse', 'ERR_UP': '+1 key refused', 'nM_ALARM': "M_ALARM'",
         'COPY_A': 'copy clock time into the alarm', 'ERR_COPY': 'COPY refused (not in ALARM mode)',
         'ERR_KEY': 'a key press was refused (to ERROR_LIGHT)',
         'ANY_A': 'one of UP_H10/H1/M10', 'ANY_B': 'one of UP_M1/S10/S1'}
    for k in UPKEYS:
        g['UP_' + k] = '+1 event for digit %s' % k
        g['UPC_' + k] = '+1 for the clock digit %s' % k
        g['UPA_' + k] = '+1 for the alarm digit %s' % k
        g['UPT_' + k] = '+1 for the countdown preset digit %s' % k
    return dict(
        role='“you can only edit what you can see”: routes the +1 keys and detects refused presses',
        purpose='Sends each +1 key only to the function that is on screen and allowed to be edited, and turns '
                'every refused press into an error event (feature #24). Pure combinational logic.',
        theory="""
| Function on screen | Edit allowed when | +1 keys go to |
|---|---|---|
| CLOCK | SET switch is on (`CLK_EDIT = M_CLOCK·S_SET`) | `UPC_x` → CLOCK_ENGINE |
| ALARM | always (`M_ALARM`) | `UPA_x` → ALARM_ENGINE |
| STOPWATCH | never | — (refused) |
| TIMER | countdown idle (`CD_EDIT = M_CD·CD_IDLE`) | `UPT_x` → COUNTDOWN_ENGINE |

Refused presses: `ERR_UP = ANY_UP·EDIT_OK'` and `ERR_COPY = P_COPY·M_ALARM'`; `ERR_KEY` is their OR.
COPY TIME is only accepted in ALARM mode (`COPY_A = P_COPY·M_ALARM`).

Note that only the *editing* keys depend on the mode. START/STOP, RESET, SPLIT and DISMISS bypass the
router completely, so they work from any screen.
""",
        steps={'TITLE NOTES': 'Create the subcircuit `KEY_ROUTER`.',
               'PINS': '13 inputs and 20 outputs (three groups of six routed keys, COPY_A, ERR_KEY).',
               'EDIT PERMISSION + REFUSED-KEY DETECTION': 'Twelve gates that decide whether the screen accepts '
                                                           'edits, and flag refused +1 and COPY presses.',
               'ROUTING GATES (UPC_ clock, UPA_ alarm, UPT_ timer)':
                   'Eighteen 2-input ANDs in three columns: each +1 pulse ANDed with the permission of one '
                   'function.'},
        glossary=g, vector='block_KEY_ROUTER.txt',
        covers='tries every +1 key and COPY in every mode with SET on/off and the countdown idle/busy (84 '
               'combinations) and checks all 20 outputs',
        manual=[('1', 'M_CLOCK = 1, S_SET = 0, UP_M1 = 1.', 'UPC_M1 = 0, ERR_KEY = 1'),
                ('2', 'S_SET = 1.', 'UPC_M1 = 1, ERR_KEY = 0'),
                ('3', 'M_CLOCK = 0, M_SW = 1.', 'all UPx outputs 0, ERR_KEY = 1'),
                ('4', 'M_SW = 0, M_ALARM = 1, UP_M1 = 0, P_COPY = 1.', 'COPY_A = 1, ERR_KEY = 0')],
        trouble=[('+1 works in STOPWATCH mode', 'EDIT_OK includes M_SW', 'Probe EDIT_OK in STOPWATCH mode',
                  'EDIT_OK = CLK_EDIT + M_ALARM + CD_EDIT'),
                 ('Timer can be edited while running', 'CD_EDIT ignores CD_IDLE', 'Probe CD_EDIT', 'CD_EDIT = M_CD·CD_IDLE')])


def error_light():
    g = dict(COMMON)
    g.update({'ERR_KEY': 'refused key press (KEY_ROUTER)', 'ERR_CD': 'START refused: nothing to count (COUNTDOWN)',
              'ERR_EV': 'any error event', 'ERR_CO': '1 second has passed (timer carry)', 'nERR_CO': "ERR_CO'",
              'ERR_KEEP': 'keep the light on', 'ERR_D': 'next state of the error light',
              'ERR_LED': 'error light (on for exactly 1 s)'})
    return dict(
        role='one-second error light',
        purpose='Lights the ERROR lamp for exactly one second whenever a press is refused (feature #24), so the '
                'user knows the key was received but not allowed.',
        theory="""
A D flip-flop holds the light: `ERR_D = ERR_EV + ERR_LED·ERR_CO'`. An error event sets it; it stays
on until the 1-second timer (`MOD32_Prescaler`, label `ERR_TIMER`) produces its carry. The timer only
counts while the light is on (`EN = ERR_LED`) and is cleared by every new error (`CLR = ERR_EV`), so a
second refused press restarts the full second.
""",
        steps={'TITLE NOTES': 'Create the subcircuit `ERROR_LIGHT`.',
               'PINS': 'Four inputs, one output.',
               'ERROR LATCH + 1-SECOND TIMER': 'Four gates, one D flip-flop and one MOD32_Prescaler instance '
                                               '(Q output unused).'},
        glossary=g, vector='block_ERROR_LIGHT.txt',
        covers='checks that each error source lights the lamp for exactly 32 clock cycles (1 s) and that a second '
               'error restarts the second',
        manual=[('1', 'ERR_KEY = 1 for one clock, then 0.', 'ERR_LED = 1'),
                ('2', 'Give 31 more clock pulses.', 'ERR_LED still 1'),
                ('3', 'One more pulse.', 'ERR_LED = 0')],
        trouble=[('Light never goes out', 'Timer EN not ERR_LED, or CO not connected', 'Probe ERR_CO',
                  'EN ← ERR_LED, CO → ERR_CO'),
                 ('Light lasts less than 1 s after a second error', 'CLR not wired to ERR_EV', 'Probe CLR',
                  'CLR ← ERR_EV')])
