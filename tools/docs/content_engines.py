"""Guide content: CLOCK_ENGINE, ALARM_ENGINE, STOPWATCH_ENGINE, COUNTDOWN_ENGINE."""

UP = ['H10', 'H1', 'M10', 'M1', 'S10', 'S1']
DIG = {'HT': 'hours tens', 'HU': 'hours units', 'MT': 'minutes tens', 'MU': 'minutes units',
       'ST': 'seconds tens', 'SU': 'seconds units', 'T': 'tenths'}
COMMON = {'CLK': 'master clock (32 Hz)', 'RST': 'global asynchronous reset (RESET ALL)',
          'ZERO': 'constant 0', 'ZERO4': 'constant 0000 (load value)', 'ONE': 'constant 1'}


def clock_engine():
    g = dict(COMMON)
    g.update({'SET': 'clock SET switch (S_SET): stop and edit', 'TIME': '24-bit BCD time HH MM SS (SU = bits 0–3)',
              'TICK': 'one-cycle pulse per clock second', 'HEART': 'colon heartbeat: 1 for the first half of each second',
              'PQ': 'clock prescaler count 0–31', 'PQ4': 'prescaler bit 4 (second half of the second)',
              'nSET': "SET'", 'WRAP': 'midnight: 23:59:59 → 00:00:00 (load 0 into HU and HT)',
              'FIX1': 'setting: hours units +1 at 23 → 20', 'FIX10': 'setting: hours tens 1 → 2 with units ≥ 4 → units 0',
              'LOAD_HU': 'load 0 into hours units', 'HT_1': 'hours tens bit 0 (tens = 1)', 'HT_2': 'hours tens bit 1 (tens = 2)',
              'HU_IS3': 'hours units = 3', 'HU_GE4': 'hours units ≥ 4', 'nHU2': "HU2'", 'nHU3': "HU3'"})
    for i in range(4):
        g['HU%d' % i] = 'hours units bit %d' % i
    for d in ('HT', 'HU', 'MT', 'MU', 'ST', 'SU'):
        g[d] = '%s digit (BCD)' % DIG[d]
        g['EN_' + d] = 'enable for the %s counter' % DIG[d]
        g['CO_' + d] = 'carry out of %s' % DIG[d]
        g['C_' + d] = 'carry into %s (blocked while SET)' % DIG[d]
    for k in UP:
        g['UPC_' + k] = '+1 key for clock digit %s (only while SET)' % k
    return dict(
        role='24-hour master time: your Lab 4 counter chain with time setting and synchronous midnight rollover',
        purpose='Keeps the time of day, HH:MM:SS in 24-hour BCD, exported as one 24-bit bus `TIME`. It never '
                'stops for any other function: the display mode does not reach it.',
        theory="""
**Seconds.** A private `MOD32_Prescaler` (`CLOCK_PRESCALER`) divides the 32 Hz clock: its carry `TICK`
is one clock cycle long, once per second, and is the EN of the seconds-units digit. While `SET` is on,
the prescaler is held cleared (`CLR = SET`), so the seconds stop; when SET is switched off the next
`TICK` comes exactly 32 cycles (1 s) later — the clock restarts on a full second ("hack" setting).

**Enable chain (Lab 4).** `EN_SU = TICK + UPC_S1`, and for every other digit
`EN_x = (CO of the digit to the right)·SET' + UPC_x`. In normal running the +1 keys are 0 (the router
only passes them while SET is on), so this is exactly your Lab 4 CO → EN chain. While SET is on the
carries are blocked, so a +1 key changes one digit only (9 → 0 does not carry).

**Hour rules.** Hours must never show 24–29. Three load conditions put 0 into the hours-units digit:

| Signal | Condition | Meaning |
|---|---|---|
| `WRAP` | `C_HU·HT_2·HU_IS3` | 23:59:59 + 1 s → 00:00:00 (also loads HT = 0) |
| `FIX1` | `UPC_H1·HT_2·HU_IS3` | setting: units +1 at 23 → 20 |
| `FIX10` | `UPC_H10·HT_1·HU_GE4` | setting: tens 1 → 2 while units ≥ 4 → 20 |

`LOAD_HU = WRAP + FIX1 + FIX10`. All three are *synchronous* loads, replacing Lab 4's asynchronous
reset at "24", so the counters never pass through an illegal state.

**Heartbeat.** `HEART = PQ4'` is 1 for the first 16 cycles of every second; the display uses it to
blink the colons. While SET is on, PQ = 0, so HEART stays 1 (steady colons).

**Digits.** `HT` = MOD3, `HU` = MOD10, `MT` = MOD6, `MU` = MOD10, `ST` = MOD6, `SU` = MOD10, joined
into `TIME` = HT HU MT MU ST SU (SU in bits 0–3).
""",
        steps={'TITLE NOTES': 'Create the subcircuit `CLOCK_ENGINE`.',
               'PINS': 'Inputs CLK, RST, SET and the six UPC_ keys; outputs TIME (24 bits), TICK, HEART.',
               'CONSTANTS': 'ONE (1 bit), ZERO (1 bit) and ZERO4 (4 bits, value 0x0).',
               'CLOCK PRESCALER (1 pulse per second = TICK)': 'One MOD32_Prescaler (Label `CLOCK_PRESCALER`) with '
                   'EN ← ONE and CLR ← SET; its carry is TICK. The splitter takes bit 4 of the count.',
               'HEARTBEAT (#23)': 'One NOT gate: HEART = PQ4\'.',
               'ENABLE CHAIN  (Lab 4: CO of one digit = EN of the next; blocked while SET)':
                   'One NOT (nSET), then for each digit from SU up to HT an AND (carry blocked while SET) and an OR '
                   '(add the +1 key).',
               'HOUR RULES + MIDNIGHT ROLLOVER': 'Two splitters take bits of HT and HU; the gates compute HU = 3, '
                   'HU ≥ 4 and the three load conditions, combined into LOAD_HU.',
               'DIGIT COUNTERS   HT  HU : MT  MU : ST  SU': 'Six counter instances left to right with Labels HT, HU, '
                   'MT, MU, ST, SU, and one splitter joining their Q outputs into TIME. HT has no carry output '
                   'connection (nothing above it).'},
        glossary=g, vector='block_CLOCK_ENGINE.txt',
        covers='checks TICK timing and HEART from power-on, freezing while SET, every +1 key without carries, the '
               'hour rules (23 → 20, 15 → 20, 2 → 0), the full-second restart after SET, the midnight rollover '
               '23:59:59 → 00:00:00, 09:59:59 → 10:00:00, 19:59:59 → 20:00:00 and 61 s of free running',
        manual=[('1', 'Reset. CLK = 0, SET = 0. Give 31 clock pulses, then one more.',
                 'After 31 pulses TICK = 1; after the 32nd, TIME = 000001 (00:00:01)'),
                ('2', 'SET = 1; give UPC_H10 two one-cycle pulses and UPC_H1 three.', 'TIME = 230001'),
                ('3', 'One more UPC_H1 pulse.', 'TIME = 200001 (never 24)'),
                ('4', 'SET = 0, give 32 pulses.', 'TIME = 200002')],
        trouble=[('Clock runs while SET is on', 'Prescaler CLR not wired to SET', 'Probe PQ while SET = 1', 'CLR ← SET'),
                 ('Setting a digit changes the next one', 'Carry AND gates miss nSET', 'Probe C_x while SET = 1',
                  'C_x = CO_prev·nSET'),
                 ('Hours reach 24', 'WRAP/LOAD_HU wiring', 'Run to 23:59:59 and probe WRAP', 'Check the hour-rule gates'),
                 ('Seconds tick twice per second', 'TICK taken from the wrong prescaler output', 'Probe TICK',
                  'TICK must be the CO output')])


def alarm_engine():
    g = dict(COMMON)
    g.update({'TIME': 'current time from CLOCK_ENGINE', 'TICK': 'one-second pulse from CLOCK_ENGINE',
              'SET': 'clock SET switch (alarm suppressed while setting)', 'ARM': 'ALARM ON switch (S_ARM)',
              'DISMISS': 'DISMISS key pulse', 'COPY_A': 'COPY TIME pulse (ALARM mode only)',
              'ALM': '24-bit BCD alarm time', 'RINGING': 'alarm is ringing', 'MISSED': 'alarm timed out unanswered',
              'EQ': 'ALM = TIME (24-bit comparator)', 'nSET': "SET'", 'MATCH': 'times equal and not setting',
              'MPREV': 'MATCH one cycle ago', 'nMPREV': "MPREV'", 'RISE': 'MATCH just became 1',
              'TRIG': 'start ringing (rising edge and armed)', 'nDISMISS': "DISMISS'", 'nTIMEOUT': "TIMEOUT'",
              'K1': 'ringing, not dismissed, not timed out', 'KEEP': 'keep ringing', 'RING_D': 'next RINGING',
              'nRINGING': "RINGING' (holds the timeout counter at 0)", 'TO_EN': 'count a second while ringing',
              'TO_CO': 'timeout units carry (9 → 0)', 'TO_T': 'timeout tens digit', 'TO_T2': 'timeout tens = 2',
              'TIMEOUT': 'the 30th second of ringing', 'MKEEP': 'keep MISSED until DISMISS', 'MISS_D': 'next MISSED',
              'LOAD_AHU': 'load the alarm hours units (copy or hour rule)', 'D_AHU': 'value loaded into A_HU',
              'AFIX1': 'alarm hours units +1 at 23 → 20', 'AFIX10': 'alarm hours tens 1 → 2 with units ≥ 4 → 20'})
    for d in ('HT', 'HU', 'MT', 'MU', 'ST', 'SU'):
        g['T_' + d] = 'current time, %s' % DIG[d]
        g['A_' + d] = 'alarm %s digit' % DIG[d]
    for k in UP:
        g['UPA_' + k] = '+1 key for alarm digit %s' % k
    return dict(
        role='alarm time, single 24-bit comparator, ring / dismiss / 30-second timeout / missed light',
        purpose='Stores the alarm time and rings when the clock reaches it. Ringing stops on DISMISS, when the '
                'alarm is switched off, when the clock is being set, or automatically after exactly 30 seconds '
                '(then MISSED lights until DISMISS). It cannot re-trigger while the clock still shows the alarm '
                'time.',
        theory="""
**Alarm time.** Six counters that never tick: their EN inputs are the routed +1 keys `UPA_x`, so they
only move when you press a key in ALARM mode. COPY TIME (`COPY_A`) loads the current time into all six
at once through the counters' synchronous LOAD (the hours units go through a 2-input MUX because they
can also be loaded with 0 by the hour rules `AFIX1`/`AFIX10`, the same rules as the clock).

**Match.** One `Comparator` (24 bits, unsigned) compares `ALM` with `TIME` → `EQ`. `MATCH = EQ·SET'`.

**Rising edge only.** A D flip-flop remembers MATCH from the previous cycle: `RISE = MATCH·MPREV'`, and
`TRIG = RISE·ARM`. Because only the 0 → 1 change of MATCH can start the alarm, it cannot re-trigger
during the second in which the clock still equals the alarm time, nor after a DISMISS.

**Ringing flip-flop.** `RING_D = TRIG + RINGING·DISMISS'·TIMEOUT'·ARM·SET'`.

| Event | Effect |
|---|---|
| clock reaches the alarm time with ARM on | RINGING = 1 |
| DISMISS | RINGING = 0, MISSED = 0 |
| ARM switched off, or SET switched on | RINGING = 0 |
| 30 clock seconds of ringing | RINGING = 0, MISSED = 1 |

**30-second timeout.** A MOD10 and a MOD3 counter (`TIMEOUT_UNITS`, `TIMEOUT_TENS`) count TICKs while
ringing (`TO_EN = RINGING·TICK`) and are held at 0 otherwise (LOAD = RINGING'). On the 30th tick,
`TIMEOUT = TO_CO·TO_T2` ends the ringing and sets MISSED.
""",
        steps={'TITLE NOTES': 'Create the subcircuit `ALARM_ENGINE`.',
               'PINS': 'Inputs CLK, RST, TIME (24), TICK, SET, ARM, DISMISS, COPY_A and the six UPA_ keys; outputs '
                       'ALM (24), RINGING, MISSED.',
               'CONSTANT + TIME BUS SPLIT': 'ZERO4, and a splitter that breaks TIME into six 4-bit digits T_SU … T_HT '
                                            '(the values COPY loads).',
               'HOUR RULES (same as the clock)': 'The same hour-rule gates as in the clock, driven by the alarm '
                   'digits and the UPA_ keys, plus LOAD_AHU and the MUX that chooses between 0 and T_HU.',
               'ALARM TIME COUNTERS (never tick)': 'Six counter instances (A_HT … A_SU) and the joiner that makes ALM. '
                                                   'Their CO outputs stay unconnected: alarm digits never carry.',
               'MATCH + RISING-EDGE TRIGGER': 'The 24-bit comparator (only its = output is used), three gates and the '
                                              'MPREV flip-flop.',
               'RINGING FLIP-FLOP': 'Seven gates and the RINGING D flip-flop.',
               '30-SECOND TIMEOUT (#7) and MISSED light (#8)': 'Two counter instances, a splitter for bit 1 of the '
                   'tens, three gates and the MISSED flip-flop.'},
        glossary=g, vector='block_ALARM_ENGINE.txt',
        covers='sets the alarm with every key, checks the hour rules, COPY TIME, ringing at the match, exactly 30 '
               'clock seconds then MISSED, no re-trigger while the time still matches, DISMISS, ARM off, and '
               'suppression while SET is on',
        manual=[('1', 'Pulse UPA_H1 once (one cycle).', 'ALM = 010000'),
                ('2', 'Set TIME = 010000 (poke the 24-bit pin), ARM = 1, give one clock.', 'RINGING = 1'),
                ('3', 'Pulse DISMISS.', 'RINGING = 0, MISSED = 0'),
                ('4', 'Leave TIME = 010000 and clock 10 times.', 'RINGING stays 0 (no re-trigger)')],
        trouble=[('Alarm rings again right after DISMISS', 'TRIG uses MATCH instead of RISE',
                  'Probe RISE: it must be a single-cycle pulse', 'TRIG = RISE·ARM'),
                 ('Alarm never stops by itself', 'TO_EN or the timeout LOAD wrong', 'Probe TO_T while ringing',
                  'TO_EN = RINGING·TICK; LOAD ← nRINGING'),
                 ('COPY puts wrong hours', 'MUX inputs swapped', 'd0 must be ZERO4, d1 T_HU', 'Swap the tunnels')])


def stopwatch_engine():
    g = dict(COMMON)
    g.update({'SS': 'START/STOP key pulse', 'SPLIT': 'SPLIT key pulse', 'RESET': 'stopwatch RESET key pulse',
              'SW': 'displayed time HHMMSS (24 bits)', 'TENTHS': 'displayed tenths digit',
              'LIVE': 'live running time HHMMSS (for picture-in-picture)', 'RUN': 'stopwatch running',
              'HOLD': 'split display held', 'nRESET': "RESET'", 'RUN_T': 'RUN toggled by SS', 'RUN_D': 'next RUN',
              'PQ': 'stopwatch prescaler count', 'S2': 'prescaler state 2', 'S5': 'state 5', 'S8': 'state 8',
              'S11': 'state 11', 'S15': 'state 15', 'PAT_A': 'state 2, 5 or 8', 'PAT_B': 'state 11 or 15',
              'PAT': 'one of the five tenth states', 'TENTH': 'one-cycle pulse: a tenth of a second has passed',
              'LIVE28': 'live 28-bit time (tenths in bits 0–3)', 'SPLIT28': 'time captured at SPLIT',
              'DISP28': 'time to display (live or held)', 'HOLD_T': 'HOLD toggled by SPLIT', 'HOLD_D': 'next HOLD',
              'nHOLD': "HOLD'", 'CAPTURE': 'load the split register (first SPLIT press)',
              'CO_T': 'tenths carry', 'CO_SU': 'seconds units carry', 'CO_ST': 'seconds tens carry',
              'CO_MU': 'minutes units carry', 'CO_MT': 'minutes tens carry', 'CO_HU': 'hours units carry'})
    for i in range(4):
        g['PQ%d' % i] = 'prescaler bit %d' % i
        g['nPQ%d' % i] = "PQ%d'" % i
    for d in ('HT', 'HU', 'MT', 'MU', 'ST', 'SU', 'T'):
        g['W_' + d] = 'stopwatch %s digit' % DIG[d]
    return dict(
        role='HH:MM:SS.t stopwatch with start/stop/resume, split and reset',
        purpose='Counts up to 99:59:59.9 in tenths of a second. START/STOP starts, stops and resumes without '
                'losing the fraction of a second; SPLIT freezes the display while timing continues underneath; '
                'RESET clears everything. It runs in the background in every mode.',
        theory="""
**Run flip-flop.** `RUN_D = (RUN ⊕ SS)·RESET'`: each START/STOP pulse toggles RUN; RESET forces 0.

**Tenths from 32 Hz.** A tenth is 3.2 clock cycles, so the design uses a pattern: the private prescaler
`SW_PRESCALER` (EN = RUN, CLR = RESET) is decoded at its low four bits in states 2, 5, 8, 11 and 15. That
gives 5 pulses every 16 cycles, i.e. exactly **10 per second**, each tenth lasting 3 or 4 cycles
(94 ms or 125 ms). `TENTH = (S2 + S5 + S8 + S11 + S15)·RUN`.

**Exact start.** Because the prescaler only counts while RUN = 1 and is cleared by RESET, the first
tenth after a reset starts from zero, and stopping/restarting keeps the fraction of a second.

**Counters.** Seven digits `W_T` (tenths) → `W_SU` → `W_ST` → `W_MU` → `W_MT` → `W_HU` → `W_HT`, a pure
Lab 4 enable chain (each EN = carry of the digit to its right). RESET loads 0 into all of them.

**Split.** `HOLD_D = (HOLD ⊕ SPLIT)·RESET'`; the first SPLIT press (`CAPTURE = SPLIT·HOLD'`) loads the
28-bit `SPLIT_REGISTER` with the live time; a 2-input MUX shows the register while HOLD = 1 and the
live time otherwise. Counting never stops. `LIVE` (always the running time) feeds the picture-in-picture.
""",
        steps={'TITLE NOTES': 'Create the subcircuit `STOPWATCH_ENGINE`.',
               'PINS': 'Inputs CLK, RST, SS, SPLIT, RESET; outputs SW (24), TENTHS (4), LIVE (24), RUN, HOLD.',
               'CONSTANT': 'ZERO4 (the value loaded on RESET).',
               'START / STOP': 'Three gates and the RUN flip-flop, then the stopwatch prescaler (Label '
                               '`SW_PRESCALER`) and the splitter for its bits 0–3.',
               'TENTHS PATTERN (states 2,5,8,11,15)': 'Four NOT gates, five 4-input ANDs (Gate Size Wide, one per '
                                                     'state), three ORs and the final AND with RUN.',
               'STOPWATCH COUNTERS   HT HU : MT MU : ST SU . T': 'Seven counter instances and the 28-bit joiner LIVE28.',
               'SPLIT (#15): freeze the display, keep counting': 'HOLD logic and flip-flop, the 28-bit Register '
                   '(Label `SPLIT_REGISTER`), the 28-bit MUX and two splitters that cut the 28-bit buses into the '
                   'outputs.'},
        glossary=g, vector='block_STOPWATCH_ENGINE.txt',
        covers='starts, checks exactly 00:00:10.0 after 320 cycles, stops, resumes, splits for 70 cycles, '
               'releases the split, resets, and runs past one minute; all five outputs are compared with a '
               'reference model on every one of the 5,223 rows',
        manual=[('1', 'Pulse SS (one cycle), then give 32 clock pulses.', 'RUN = 1; SW = 000001, TENTHS = 0 (1.0 s)'),
                ('2', 'Pulse SPLIT, then give 64 clock pulses.',
                 'HOLD = 1; SW = 000001 and TENTHS = 0 stay frozen while LIVE reaches 000003'),
                ('3', 'Pulse SPLIT again.', 'HOLD = 0; SW = 000003 (the live time)'),
                ('4', 'Pulse RESET.', 'RUN = 0, SW = 000000, TENTHS = 0')],
        trouble=[('Tenths count 16 or 32 per second', 'Pattern ANDs wrong or TENTH not gated by RUN',
                  'Count TENTH pulses over 32 cycles: must be 10', 'Check S2…S15 gate inputs'),
                 ('Split freezes the counting too', 'Counters fed from DISP28 instead of LIVE28',
                  'LIVE must keep changing while HOLD = 1', 'Counters drive LIVE28; only the MUX sees SPLIT28'),
                 ('First second after RESET is short', 'Prescaler CLR not on RESET', 'Probe PQ after RESET',
                  'CLR ← RESET')])


def countdown_engine():
    g = dict(COMMON)
    g.update({'SS': 'START/PAUSE key pulse', 'RESET': 'timer RESET key pulse', 'CD': 'countdown value HHMMSS (24 bits)',
              'RUN': 'counting down', 'PAUSED': 'paused', 'DONE': 'reached zero (flashes DONE)',
              'IDLE': 'not running, paused or done (preset may be edited)', 'WARN': 'running with less than 10 s left',
              'ERR_CD': 'START refused: preset and count are both 0', 'PRESET': 'preset time HHMMSS (24 bits)',
              'ZERO_CD': 'count = 00:00:00', 'ZERO_P': 'preset = 00:00:00', 'LT10': 'count < 00:00:10',
              'START': 'SS while not running', 'END': 'running and reached zero',
              'PAUSE': 'SS while running (and not ending)', 'CAN_START': 'there is something to count',
              'KEEP_RUN': 'keep running', 'GO': 'start accepted', 'RUN_A': 'RUN before reset gating',
              'RUN_D': 'next RUN', 'KEEP_P': 'stay paused', 'P_A': 'PAUSED before reset gating',
              'PAUSED_D': 'next PAUSED', 'KEEP_D': 'stay done', 'D_A': 'DONE before reset gating', 'DONE_D': 'next DONE',
              'RESTART': 'START after DONE: reload the preset and run again',
              'LOADC': 'load the count from the preset (idle, RESET or restart)',
              'PRE_CLR': 'hold the prescaler at 0 unless running or paused', 'CE': 'one-second pulse while running',
              'EN_CSU': 'count the seconds units down (not at zero)'})
    for n in ('RUN', 'PAUSED', 'DONE', 'SS', 'RESET', 'ZERO_CD', 'ZERO_P', 'END', 'START'):
        g['n' + n] = "%s'" % n
    for d in ('HT', 'HU', 'MT', 'MU', 'ST', 'SU'):
        g['P_' + d] = 'preset %s digit' % DIG[d]
        g['C_' + d] = 'count %s digit' % DIG[d]
        g['BO_' + d] = 'borrow out of the count %s digit' % DIG[d]
    for k in UP:
        g['UPT_' + k] = '+1 key for preset digit %s (idle only)' % k
    return dict(
        role='countdown timer: preset memory, start / pause / resume / reset, stops at zero, DONE, last-10-s warning',
        purpose='Counts a set duration down to 00:00:00 and stops there by itself, lighting DONE. The duration is '
                'remembered (preset memory), so RESET or a new START after DONE runs the same time again. It runs '
                'in the background in every mode.',
        theory="""
**Two rows of counters.** `PRESET` = six up-counters edited with the routed +1 keys (`UPT_x`, only while
idle). `COUNT` = six down-counters (`MOD10_Down`, `MOD6_Down`) with a borrow chain from right to left.
While the timer is idle, RESET is pressed, or it restarts after DONE, `LOADC` copies PRESET into COUNT.

**Never below zero.** The seconds-units enable is `EN_CSU = CE·ZERO_CD'`: when the count is 00:00:00
no further borrow can start, so it cannot wrap to 99:59:59.

**Control state machine** (three D flip-flops RUN, PAUSED, DONE; at most one is 1):

| State | SS (START/PAUSE) | count reaches 0 | RESET |
|---|---|---|---|
| IDLE | → RUN if preset ≠ 0, else ERR_CD | — | reload |
| RUN | → PAUSED | → DONE | → IDLE (reload) |
| PAUSED | → RUN | — | → IDLE (reload) |
| DONE | → RUN with the preset reloaded (RESTART) | — | → IDLE (reload) |

Equations (all reset by `RESET`): `RUN_D = (RUN·SS'·END' + START·CAN_START)·RESET'`,
`PAUSED_D = (PAUSE + PAUSED·START')·RESET'`, `DONE_D = (END + DONE·SS')·RESET'`.

**Exact seconds.** The private prescaler `CD_PRESCALER` counts only while RUN (EN = RUN) and is cleared
whenever the timer is neither running nor paused (`PRE_CLR = RUN'·PAUSED'`): a fresh start always gets a
full first second, and a pause keeps the fraction of a second.

**Warning.** `WARN = RUN·LT10`, where `LT10` = count < 0x000010 (less than 10 s), drives the digit flash.
""",
        steps={'TITLE NOTES': 'Create the subcircuit `COUNTDOWN_ENGINE`.',
               'PINS': 'Inputs CLK, RST, SS, RESET and the six UPT_ keys; outputs CD (24), RUN, PAUSED, DONE, IDLE, '
                       'WARN, ERR_CD.',
               'CONSTANTS': 'ZERO (1 bit) and ZERO4 (4 bits).',
               'PRESET (set with the arrow keys while idle)': 'Six up-counter instances P_HT … P_SU (LOAD tied to 0) '
                                                             'and the joiner PRESET.',
               'COUNT (counts DOWN, borrow chain right to left)': 'Six down-counter instances C_HT … C_SU, loaded from '
                                                                  'the preset digits, and the joiner CD.',
               'ZERO TESTS': 'Three 24-bit comparators against constants: CD = 0, PRESET = 0, CD < 0x000010. Each '
                             'constant is wired straight to the B input.',
               'CONTROL (state flip-flops RUN, PAUSED, DONE)': 'Next-state logic: seven inverters, the event gates '
                                                               '(START, END, PAUSE, CAN_START) and the three '
                                                               'next-state expressions.',
               'STATE FLIP-FLOPS (RUN, PAUSED, DONE)': 'Three D flip-flops.',
               'STATUS OUTPUTS, COUNT LOADING + COUNTDOWN PRESCALER': 'IDLE, RESTART, LOADC, ERR_CD, WARN, PRE_CLR, '
                   'EN_CSU and the prescaler instance `CD_PRESCALER` (Q unused, CO → CE).'},
        glossary=g, vector='block_COUNTDOWN_ENGINE.txt',
        covers='refuses START with nothing set, sets 00:01:05, runs, pauses (an extra +1 while paused is '
               'ignored), resumes, runs into the last 10 s and to 00:00:00, stays at zero, reloads with RESET, '
               'starts and resets again, and runs an 11:11:06 preset; every output is compared with a reference '
               'model on every one of the 5,241 rows',
        manual=[('1', 'Pulse UPT_S1 three times (one clock each), then give one more clock.', 'CD = 000003, IDLE = 1'),
                ('2', 'Pulse SS, then give 3 × 32 + 1 = 97 clock pulses.',
                 'RUN = 1 while CD counts 2, 1, 0 (one step per 32 pulses); then DONE = 1, RUN = 0'),
                ('3', 'Give 40 more pulses.', 'CD stays 000000 (never wraps)'),
                ('4', 'Pulse RESET.', 'DONE = 0, IDLE = 1, CD = 000003 (preset reloaded)')],
        trouble=[('Count wraps to 99:59:59 at zero', 'EN_CSU not gated by nZERO_CD', 'Probe EN_CSU at zero',
                  'EN_CSU = CE·nZERO_CD'),
                 ('Pause loses part of a second', 'PRE_CLR also active while paused', 'Probe PRE_CLR when paused',
                  'PRE_CLR = nRUN·nPAUSED'),
                 ('Preset changes while counting', 'Preset counter EN fed from UP_ instead of UPT_', 'Check the EN tunnels',
                  'EN ← UPT_x (router allows only when idle)')])
