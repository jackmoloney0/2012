"""Hand-written guide content for the counter cells, the prescaler and KEY_SYNC."""

UP_EQ = {
    'MOD10_Counter': [('T0', 'EN'), ('T1', "EN·Q0·Q3'"), ('T2', 'EN·Q0·Q1'), ('T3', 'EN·Q0·(Q3 + Q1·Q2)'),
                      ('CO', 'EN·Q3·Q0  (Q = 9)')],
    'MOD6_Counter': [('T0', 'EN'), ('T1', "EN·Q0·Q2'"), ('T2', 'EN·Q0·(Q1 + Q2)'), ('CO', 'EN·Q2·Q0  (Q = 5)')],
    'MOD3_Counter': [('T0', "EN·Q1'"), ('T1', 'EN·(Q0 + Q1)'), ('CO', 'EN·Q1  (Q = 2)')],
    'MOD10_Down': [('T0', 'EN'), ('T1', "EN·Q0'·(Q1 + Q2 + Q3)"), ('T2', "EN·Q0'·Q1'·(Q2 + Q3)"),
                   ('T3', "EN·Q0'·Q1'·Q2'"), ('BO', "EN·Q0'·Q1'·Q2'·Q3'  (Q = 0)")],
    'MOD6_Down': [('T0', 'EN'), ('T1', "EN·Q0'·(Q1 + Q2)"), ('T2', "EN·Q0'·Q1'"), ('BO', "EN·Q0'·Q1'·Q2'  (Q = 0)")],
}

CELL_INFO = {
    'MOD10_Counter': dict(n=10, down=False, bits=4, carry='CO', uses=16,
                          where='clock HU, MU, SU · alarm A_HU, A_MU, A_SU · alarm timeout units · stopwatch '
                                'W_HT, W_HU, W_MU, W_SU, W_T · countdown preset P_HT, P_HU, P_MU, P_SU'),
    'MOD6_Counter': dict(n=6, down=False, bits=3, carry='CO', uses=8,
                         where='clock MT, ST · alarm A_MT, A_ST · stopwatch W_MT, W_ST · countdown preset P_MT, P_ST'),
    'MOD3_Counter': dict(n=3, down=False, bits=2, carry='CO', uses=3,
                         where='clock HT · alarm A_HT · alarm timeout tens'),
    'MOD10_Down': dict(n=10, down=True, bits=4, carry='BO', uses=4, where='countdown C_HT, C_HU, C_MU, C_SU'),
    'MOD6_Down': dict(n=6, down=True, bits=3, carry='BO', uses=2, where='countdown C_MT, C_ST'),
}


def cell_tables(name):
    """State table generated from the counting rule (T_i = Q_i XOR next Q_i)."""
    info = CELL_INFO[name]
    n, bits, down = info['n'], info['bits'], info['down']
    rows = []
    for q in range(n):
        nq = (q - 1) % n if down else (q + 1) % n
        t = q ^ nq
        carry = int(q == (0 if down else n - 1))
        rows.append((format(q, '0%db' % bits) + '  (%d)' % q, format(nq, '0%db' % bits) + '  (%d)' % nq,
                     ' '.join(str((t >> i) & 1) for i in reversed(range(bits))), str(carry)))
    head = ['Q now (Q%d…Q0)' % (bits - 1), 'Q after the clock edge',
            'T%s needed' % ('…'.join(['%d' % (bits - 1), '0'])), info['carry'] + ' (with EN = 1)']
    return head, rows


def counter_content(name):
    info = CELL_INFO[name]
    down = info['down']
    n = info['n']
    word = 'down-counter' if down else 'up-counter'
    carry = info['carry']
    eqs = '\n'.join('| `%s` | `%s` |' % (a, b) for a, b in UP_EQ[name])
    lab4 = '' if down else (
        "This is your Lab 4 `%s` cell. The counting equations below are **identical** to Lab 4 "
        "(they were read out of `original/Lab4.circ`). The only addition is a synchronous LOAD." % name)
    if down:
        lab4 = ('There is no Lab 4 equivalent: the countdown timer needs digits that count **down**. The cell is '
                'drawn with exactly the same template as your Lab 4 cells (T flip-flops in a column, count logic, '
                'synchronous load), so it looks and behaves like a member of the same family.')
    theory = """
%s

**Counting.** A T flip-flop toggles on the rising clock edge when T = 1. For each bit, the count logic
produces a toggle term `TCi` that is 1 exactly when that bit must change to reach the next %s state.
%s

| Signal | Equation |
|---|---|
%s

**Synchronous LOAD.** Each flip-flop input is a two-way choice made with plain gates:

`Ti = LOAD'·TCi + LOAD·(Qi ⊕ Di)`

When LOAD = 1, a bit toggles exactly when it differs from the matching bit of D, so after the next edge
Q = D. LOAD therefore wins over EN. Nothing is ever forced asynchronously, which is why the clock can
roll over at midnight without ever passing through an illegal state.

**Carry/borrow.** `%s` is 1 while EN = 1 and the digit is on its last state (%s). It is fed to the EN of
the next digit, which is exactly the Lab 4 enable chain: every digit sees the same clock, and only digits
whose EN is 1 change.

**Reset.** `RST` goes to the R input of every flip-flop. It is the global "RESET ALL" button and nothing
else (design rule R3).
""" % (lab4, word, '' if not down else 'For a down-counter the borrow-out is the carry equivalent: it says '
       '"I am at 0 and about to wrap, so the next digit must count down too".', eqs, carry,
       'Q = 0' if down else 'Q = %d' % (n - 1))
    tc_name = 'TC0' if name == 'MOD3_Counter' else 'EN'
    steps = {
        'TITLE NOTES': "Create the subcircuit (Project ▸ Add Circuit…, name it exactly `%s`). The three title "
                       "lines are Label (text) components; they are optional but make the canvas match the "
                       "reference." % name,
        'PINS': "Place the five input pins and two output pins **in this top-to-bottom order**. Logisim builds the "
                "subcircuit symbol from the pin order (inputs on the left, outputs on the right, sorted by height), "
                "so keeping the order keeps your symbol identical to the reference. Every pin gets a short wire "
                "and a tunnel with the same name.",
        'INPUT SPLIT + LOAD INVERTER': "Split the 4-bit `D` bus into single bits `D0`…`D3` with one splitter, "
                                       "and make `nLOAD` (LOAD inverted) for the load selector.",
        'inverted Q bits': "Only the inverted state bits that the count logic needs are made. The reference "
                           "circuit uses separate NOT gates (instead of the flip-flops' Q' outputs) to keep the "
                           "Lab 4 look.",
        'COUNT LOGIC (T when counting)': "These gates are the Lab 4 counting equations. Each output `TCi` is "
                                         "the toggle term for bit i while counting. %s" % (
                                             "Bit 0 uses EN directly (T0 = EN)." if tc_name == 'EN' else
                                             "In the MOD3 cell bit 0 has its own term TC0 = EN·Q1'."),
        'CARRY / BORROW OUT': "The %s gate: high when the digit is enabled and on its last state. It drives the "
                              "`%s` output pin." % ('borrow' if down else 'carry', carry),
        'SYNCHRONOUS LOAD': "One identical group of four gates per bit: XOR (does Q differ from D?), two ANDs "
                            "(select count term or load term) and an OR (the final T input). Build bit 0 "
                            "completely, then copy-paste it and rename the tunnels for the other bits.",
        'T FLIP-FLOPS': "One T flip-flop per bit, all on the same `CLK` and `RST`. Leave the S input and "
                        "unused Q' outputs unconnected. The splitter at the bottom joins `Q0`… back into the "
                        "4-bit `Q` output%s." % ('' if info['bits'] == 4 else
                                                 ' (the unused high bits are tied to a 0 constant, `ZERO_HI`)'),
    }
    glossary = {
        'CLK': 'master clock (32 Hz in the running system)', 'EN': 'count enable: count on the next edge',
        'RST': 'global asynchronous reset (RESET ALL)', 'LOAD': 'synchronous load: Q := D on the next edge',
        'D': 'value to load (BCD digit)', 'Q': 'digit value (BCD, 4 bits)',
        'CO': 'carry out: digit is 9/5/2 and enabled (to next digit EN)',
        'BO': 'borrow out: digit is 0 and enabled (to next digit EN)',
        'nLOAD': "LOAD' (selects the count term)", 'ZERO_HI': 'constant 0 for the unused high bits of Q',
    }
    for i in range(4):
        glossary['D%d' % i] = 'bit %d of D' % i
        glossary['Q%d' % i] = 'flip-flop %d state' % i
        glossary['nQ%d' % i] = 'Q%d inverted' % i
        glossary['TC%d' % i] = 'count toggle term for bit %d' % i
        glossary['DIFF%d' % i] = 'Q%d differs from D%d' % (i, i)
        glossary['A%d' % i] = 'count term selected (LOAD = 0)'
        glossary['B%d' % i] = 'load term selected (LOAD = 1)'
        glossary['T%d' % i] = 'final toggle input of flip-flop %d' % i
    glossary.update({'Q12': 'Q1·Q2', 'X3': 'Q3 + Q1·Q2', 'X2': 'Q1 + Q2', 'X1': 'Q0 + Q1',
                     'Y1': 'some higher bit is 1', 'Y2': 'Q2 + Q3', 'Z01': "Q0'·Q1'"})
    vec = 'cell_%s.txt' % name
    covers = ('counts through every state twice from power-on (checking Q after every edge), checks %s on '
              'the last state and that %s needs EN, holds when EN = 0, loads every legal value 0–%d, checks that '
              'LOAD beats EN, and checks the asynchronous reset' % (carry, carry, n - 1))
    last = n - 1
    seq = list(range(n)) if not down else [0] + list(range(n - 1, 0, -1))
    manual = [
        ('1', 'Poke EN = 1 (LOAD = 0, RST = 0, D = 0000). Start with CLK = 0.', 'Q = 0000, %s = %d'
         % (carry, 1 if down else 0)),
        ('2', 'Poke CLK to 1, then back to 0 (one clock). Repeat twice more.',
         'Q goes %s' % ', '.join(str(((-k) if down else k) % n) for k in (1, 2, 3))),
        ('3', 'Keep clocking until Q = %d.' % (last if not down else 0), '%s = 1 while Q = %d' % (carry, last if not down else 0)),
        ('4', 'One more clock.', 'Q = %d (wraps), %s = 0' % (0 if not down else last, carry)),
        ('5', 'Poke EN = 0 and clock three times.', 'Q does not change; %s = 0' % carry),
        ('6', 'Poke LOAD = 1, set D = %s, clock once, then LOAD = 0.' % format(min(5, last), '04b'),
         'Q = %s' % format(min(5, last), '04b')),
        ('7', 'Poke RST = 1 (no clock needed), then RST = 0.', 'Q = 0000 immediately'),
    ]
    trouble = [
        ('Q counts in the wrong order or skips values', 'A count-logic gate is fed from the wrong Q / nQ tunnel',
         'Single-step and compare T0…T%d with the state table' % (info['bits'] - 1),
         'Fix the tunnel names on the AND/OR inputs (they are case-sensitive)'),
        ('Q follows D only sometimes when LOAD = 1', 'A DIFF/A/B gate of one bit uses another bit’s tunnel',
         'Check that bit i only uses Qi, Di, TCi, DIFFi, Ai, Bi', 'Rename the tunnel'),
        ('Q never changes', 'CLK pin not connected to the flip-flops, or RST stuck at 1',
         'Hover/probe the CLK and RST tunnels', 'Connect every flip-flop clock input to the CLK tunnel; poke RST to 0'),
        ('Output Q shows x or E (red)', 'Bit-width mismatch on the Q joiner or the D splitter',
         'Logisim shows "Incompatible widths" on an orange wire', 'Set Bit Width In = 4 and the Bit n mapping as listed'),
        ('%s is 1 when EN = 0' % carry, '%s gate is missing the EN input' % carry, 'Check the gate has 3 (or 4) inputs',
         'Add EN to the gate'),
    ]
    return dict(role='BCD %s, 0–%d, with synchronous load (%d instances)' % (word, n - 1, info['uses']),
                purpose='A single BCD digit that counts %s 0–%d. Used %d times: %s.' % (
                    'down' if down else 'up', n - 1, info['uses'], info['where']),
                theory=theory, steps=steps, glossary=glossary, vector=vec, covers=covers, manual=manual,
                trouble=trouble, state_table=True)


def mod32_content():
    theory = """
A 5-bit binary counter (0–31) built from five T flip-flops. At the 32 Hz master clock it produces
one pulse per second: `CO` is high for exactly **one clock cycle** when the count is 31 and EN = 1.
That one-cycle pulse is used as a *clock enable* (never as a clock), so every flip-flop in CHRONOS
stays on the one master clock.

| Signal | Equation |
|---|---|
| `TC1` | `EN·Q0` |
| `TC2` | `EN·Q0·Q1` |
| `TC3` | `EN·Q0·Q1·Q2` |
| `ALL4` | `Q0·Q1·Q2·Q3` |
| `TC4` | `EN·ALL4` |
| `CO` | `TC4·Q4`  (Q = 31) |

**Synchronous clear.** `Ti = CLR'·TCi + CLR·Qi` (bit 0 uses EN instead of TC0). With CLR = 1 every
bit that is 1 toggles, so the count becomes 0 on the next edge. The timers use CLR to start a new
second exactly when they are started, which is why a stopwatch or countdown always begins with a
full second.
"""
    steps = {
        'TITLE NOTES': 'Create the subcircuit `MOD32_Prescaler` and (optionally) its three title lines.',
        'PINS': 'Four 1-bit inputs (CLK, EN, RST, CLR) and two outputs: Q (5 bits) and CO.',
        'CLR INVERTER': '`nCLR` selects the counting term when CLR = 0.',
        'COUNT LOGIC': 'Ripple-free carry terms: each TCi is the AND of EN and all lower bits. ALL4 is reused '
                       'for both TC4 and the carry.',
        'SYNCHRONOUS CLEAR  (T=Q when CLR=1)': 'Per bit: AND(nCLR, count term), AND(CLR, Qi), OR → Ti. Build '
                                               'bit 0, copy it four times and rename the tunnels.',
        'T FLIP-FLOPS': 'Five T flip-flops on CLK and RST, and a splitter joining Q0…Q4 into the 5-bit Q.',
    }
    glossary = {'CLK': 'master clock', 'EN': 'count enable', 'RST': 'global asynchronous reset',
                'CLR': 'synchronous clear (Q := 0 on the next edge)', 'Q': 'count 0–31 (5 bits)',
                'CO': 'one-cycle pulse when Q = 31 and EN = 1', 'nCLR': "CLR'", 'ALL4': 'Q0·Q1·Q2·Q3'}
    for i in range(5):
        glossary['Q%d' % i] = 'flip-flop %d state' % i
        glossary['TC%d' % i] = 'count toggle term for bit %d' % i
        glossary['A%d' % i] = 'count term selected (CLR = 0)'
        glossary['B%d' % i] = 'clear term selected (CLR = 1)'
        glossary['T%d' % i] = 'final toggle input of flip-flop %d' % i
    manual = [('1', 'EN = 1, CLR = 0, RST = 0. Clock 31 times (CLK 1 then 0).', 'Q = 31 (11111), CO = 1'),
              ('2', 'One more clock.', 'Q = 0, CO = 0'),
              ('3', 'Clock 5 times, then CLR = 1 and clock once.', 'Q = 0'),
              ('4', 'CLR = 0; give 31 clock pulses, then EN = 0 and give 2 more.',
               'Q = 31 and CO = 1 after the 31 pulses; CO = 0 as soon as EN = 0; Q stays 31')]
    trouble = [('CO lasts more than one cycle', 'CO gate missing EN (via TC4) or Q4',
                'CO must be TC4·Q4', 'Rewire the CO gate'),
               ('Count stops at 15', 'Bit 4 T input wired to TC3 instead of TC4, or Q4 missing from the joiner',
                'Probe T4 at Q = 15', 'Fix the tunnel names'),
               ('CLR does not clear', 'B gates use nCLR instead of CLR', 'Probe A/B gates with CLR = 1',
                'Swap the tunnels')]
    return dict(role='5-bit ÷32 prescaler with synchronous clear (6 instances)',
                purpose='Divides the 32 Hz master clock by 32 to make a one-cycle-per-second enable pulse. Used 6 '
                        'times: TIMEBASE, INPUT_CONDITIONER (hold timer), ERROR_LIGHT (1-second timer), and the '
                        'clock, stopwatch and countdown engines (one private prescaler each).',
                theory=theory, steps=steps, glossary=glossary, vector='cell_MOD32.txt',
                covers='counts 70 clock edges checking Q after every edge and CO on every row, holds with EN = 0 '
                       '(CO must be 0), clears synchronously with CLR, then counts again',
                manual=manual, trouble=trouble)


def key_sync_content():
    theory = """
A button press in Logisim can start at any moment and last any number of clock cycles. KEY_SYNC
turns it into a clean, **single-clock-cycle** pulse that every engine can treat as an "event".

- Flip-flop 1 samples the button on every rising edge → `S` (the synchronised level).
- Flip-flop 2 remembers the previous sample → `PREV`.
- `P = S·PREV'` is 1 only in the first cycle after the button is seen pressed.

| Cycle | BTN | S | PREV | P |
|---|---|---|---|---|
| before | 0 | 0 | 0 | 0 |
| 1st edge after press | 1 | 1 | 0 | **1** |
| 2nd edge (still held) | 1 | 1 | 1 | 0 |
| after release | 0 | 0 | 1 | 0 |
"""
    steps = {'TITLE NOTES': 'Create the subcircuit `KEY_SYNC` and (optionally) its title lines.',
             'PINS': 'Inputs CLK, RST, BTN; outputs S and P.',
             'SAMPLE FLIP-FLOP, HISTORY FLIP-FLOP + EDGE GATE': 'Two D flip-flops in series and one 2-input AND. '
             'The second flip-flop uses its Q\' output (`nPREV`) so no NOT gate is needed.'}
    glossary = {'CLK': 'master clock', 'RST': 'global reset', 'BTN': 'raw button / switch level',
                'S': 'button level sampled on the clock edge', 'P': 'one-cycle pulse per press',
                'PREV': 'S one cycle ago', 'nPREV': "PREV'"}
    manual = [('1', 'BTN = 0, clock twice.', 'S = 0, P = 0'),
              ('2', 'BTN = 1 (keep it), clock once.', 'S = 1, P = 1'),
              ('3', 'Clock again with BTN still 1.', 'S = 1, P = 0 (pulse is one cycle long)'),
              ('4', 'BTN = 0, clock once.', 'S = 0, P = 0')]
    trouble = [('P stays 1 while the button is held', 'AND uses PREV instead of nPREV',
                'Probe P after two edges', 'Use the second flip-flop’s Q\' output'),
               ('P never goes high', 'Second flip-flop fed from BTN instead of S', 'Probe PREV',
                'D of flip-flop 2 must be S')]
    return dict(role='button synchroniser + one-cycle edge detector (20 instances)',
                purpose='Turns one button press into exactly one clock-cycle pulse, and gives a clean sampled level '
                        'for switches. Used 20 times inside INPUT_CONDITIONER (17 buttons, 3 switches).',
                theory=theory, steps=steps, glossary=glossary, vector='cell_KEY_SYNC.txt',
                covers='checks that a press gives exactly one pulse in the first cycle after the press, no further '
                       'pulses while held, release, and a second press',
                manual=manual, trouble=trouble)
