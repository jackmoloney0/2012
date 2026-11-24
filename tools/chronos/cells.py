"""Counter cells for CHRONOS, drawn in the same style as the Lab 4 counters:
T flip-flops in a column, AND/OR gates feeding each T input, signals joined by
named tunnels (Q0, Q1, EN, CLK, RST ...).

The up-counters keep the EXACT Lab 4 next-state equations; the only addition is
a synchronous LOAD (copy D into the counter on the next clock edge):
        T_i = LOAD' * T_count_i  +  LOAD * (Q_i XOR D_i)
"""
from circ import Circuit

HEIGHT = {2: 70, 3: 70, 4: 90}


def place(c, x, y, specs):
    """Place gate specs top-to-bottom in a column whose outputs sit at x."""
    for s in specs:
        kind = s[0]
        if kind == 'NOT':
            c.NOT(x, y + 20, s[1], s[2])
            y += 50
        else:
            n = len(s[1])
            h = HEIGHT[n]
            c.gate(kind, x, y + h // 2, s[1], s[2])
            y += h
    return y


def load_mux_specs(i, tc):
    """Per-bit load logic: T_i = nLOAD*TC_i + LOAD*(Q_i xor D_i)."""
    return [('XOR', ['Q%d' % i, 'D%d' % i], 'DIFF%d' % i),
            ('AND', ['nLOAD', tc], 'A%d' % i),
            ('AND', ['LOAD', 'DIFF%d' % i], 'B%d' % i),
            ('OR', ['A%d' % i, 'B%d' % i], 'T%d' % i)]


def make_counter(name, nbits, count_specs, co_specs, co_name, title, eqs, tc):
    c = Circuit(name)
    c.text(420, 20, title, 16, bold=True)
    for i, e in enumerate(eqs):
        c.text(420, 45 + 18 * i, e, 12)
    # pins (order = port order on the subcircuit box: CLK, EN, RST, LOAD, D)
    c.step('PINS')
    c.pin_in('CLK', 100, 160)
    c.pin_in('EN', 100, 200)
    c.pin_in('RST', 100, 240)
    c.pin_in('LOAD', 100, 280)
    c.pin_in('D', 100, 320, 4)
    c.pin_out('Q', 1500, 160, 4)
    c.pin_out(co_name, 1500, 200)
    # D bus -> D0..D3, and LOAD'
    c.step('INPUT SPLIT + LOAD INVERTER')
    c.split_bus(220, 420, 'D', 4, [([0], 'D0'), ([1], 'D1'), ([2], 'D2'), ([3], 'D3')])
    place(c, 260, 520, [('NOT', 'LOAD', 'nLOAD')])
    used = {x for spec in count_specs + co_specs for x in spec[1] if isinstance(spec[1], list)}
    inv = [('NOT', 'Q%d' % i, 'nQ%d' % i) for i in range(nbits) if 'nQ%d' % i in used]
    if inv:
        c.text(200, 600, 'inverted Q bits', 12, bold=True)
        place(c, 260, 620, inv)
    # column 1: counting logic (same equations as Lab 4)
    c.text(520, 140, 'COUNT LOGIC (T when counting)', 12, bold=True)
    yend = place(c, 560, 160, count_specs)
    c.text(520, yend + 30, 'CARRY / BORROW OUT', 12, bold=True)
    place(c, 560, yend + 50, co_specs)
    # column 2: synchronous load
    c.text(860, 140, 'SYNCHRONOUS LOAD', 12, bold=True)
    y = 160
    for i in range(nbits):
        y = place(c, 900, y, load_mux_specs(i, tc[i])) + 10
    # column 3: flip-flops
    c.text(1150, 140, 'T FLIP-FLOPS', 12, bold=True)
    for i in range(nbits):
        c.tff(1150, 160 + 130 * i, 'T%d' % i, 'Q%d' % i)
    # Q0..Q3 -> Q bus (unused upper bits tied to 0)
    parts = [([i], 'Q%d' % i) for i in range(nbits)]
    if nbits < 4:
        parts.append((list(range(nbits, 4)), 'ZERO_HI'))
        c.const(1180, 760, 0, 4 - nbits, label='ZERO_HI')
    c.join_bus(1400, 700, 'Q', 4, parts)
    return c


def mod10_up():
    count = [('AND', ['Q1', 'Q2'], 'Q12'),
             ('OR', ['Q3', 'Q12'], 'X3'),
             ('AND', ['EN', 'Q0', 'nQ3'], 'TC1'),
             ('AND', ['EN', 'Q0', 'Q1'], 'TC2'),
             ('AND', ['EN', 'Q0', 'X3'], 'TC3')]
    co = [('AND', ['EN', 'Q3', 'Q0'], 'CO')]
    return make_counter('MOD10_Counter', 4, count, co, 'CO',
                        'MOD10_Counter  (Lab 4 cell + synchronous LOAD)',
                        ['Counts 0-9 when EN=1.  CO = EN*Q3*Q0 (=9).  LOAD copies D on the next clock.',
                         'T0=EN  T1=EN*Q0*Q3\'  T2=EN*Q0*Q1  T3=EN*Q0*(Q3+Q1*Q2)   (unchanged from Lab 4)'],
                        ['EN', 'TC1', 'TC2', 'TC3'])


def mod6_up():
    count = [('OR', ['Q1', 'Q2'], 'X2'),
             ('AND', ['EN', 'Q0', 'nQ2'], 'TC1'),
             ('AND', ['EN', 'Q0', 'X2'], 'TC2')]
    co = [('AND', ['EN', 'Q2', 'Q0'], 'CO')]
    return make_counter('MOD6_Counter', 3, count, co, 'CO',
                        'MOD6_Counter  (Lab 4 cell + synchronous LOAD)',
                        ['Counts 0-5 when EN=1.  CO = EN*Q2*Q0 (=5).  LOAD copies D on the next clock.',
                         'T0=EN  T1=EN*Q0*Q2\'  T2=EN*Q0*(Q1+Q2)   (unchanged from Lab 4)'],
                        ['EN', 'TC1', 'TC2'])


def mod3_up():
    count = [('OR', ['Q0', 'Q1'], 'X1'),
             ('AND', ['EN', 'nQ1'], 'TC0'),
             ('AND', ['EN', 'X1'], 'TC1')]
    co = [('AND', ['EN', 'Q1'], 'CO')]
    return make_counter('MOD3_Counter', 2, count, co, 'CO',
                        'MOD3_Counter  (Lab 4 cell + synchronous LOAD)',
                        ['Counts 0-2 when EN=1.  CO = EN*Q1 (=2).  LOAD copies D on the next clock.',
                         'T0=EN*Q1\'  T1=EN*(Q0+Q1)   (unchanged from Lab 4)'],
                        ['TC0', 'TC1'])


def mod10_down():
    count = [('OR', ['Q1', 'Q2', 'Q3'], 'Y1'),
             ('OR', ['Q2', 'Q3'], 'Y2'),
             ('AND', ['EN', 'nQ0', 'Y1'], 'TC1'),
             ('AND', ['EN', 'nQ0', 'nQ1', 'Y2'], 'TC2'),
             ('AND', ['EN', 'nQ0', 'nQ1', 'nQ2'], 'TC3')]
    co = [('AND', ['nQ0', 'nQ1'], 'Z01'),
          ('AND', ['EN', 'Z01', 'nQ2', 'nQ3'], 'BO')]
    return make_counter('MOD10_Down', 4, count, co, 'BO',
                        'MOD10_Down  (counts 9,8,...,0,9 - for the countdown)',
                        ['Counts DOWN when EN=1.  BO (borrow) = EN*(Q=0): the next digit must count down too.',
                         'T0=EN  T1=EN*Q0\'*(Q1+Q2+Q3)  T2=EN*Q0\'*Q1\'*(Q2+Q3)  T3=EN*Q0\'*Q1\'*Q2\'',
                         'LOAD copies D on the next clock (used to load the preset time).'],
                        ['EN', 'TC1', 'TC2', 'TC3'])


def mod6_down():
    count = [('OR', ['Q1', 'Q2'], 'Y1'),
             ('AND', ['EN', 'nQ0', 'Y1'], 'TC1'),
             ('AND', ['EN', 'nQ0', 'nQ1'], 'TC2')]
    co = [('AND', ['EN', 'nQ0', 'nQ1', 'nQ2'], 'BO')]
    return make_counter('MOD6_Down', 3, count, co, 'BO',
                        'MOD6_Down  (counts 5,4,...,0,5 - for the countdown)',
                        ['Counts DOWN when EN=1.  BO (borrow) = EN*(Q=0).',
                         'T0=EN  T1=EN*Q0\'*(Q1+Q2)  T2=EN*Q0\'*Q1\'',
                         'LOAD copies D on the next clock (used to load the preset time).'],
                        ['EN', 'TC1', 'TC2'])


def mod32():
    """5-bit binary prescaler: 32 clock cycles = 1 second at a 32 Hz master clock."""
    c = Circuit('MOD32_Prescaler')
    c.text(420, 20, 'MOD32_Prescaler  (divides the 32 Hz clock by 32 = one pulse per second)', 16, bold=True)
    c.text(420, 45, 'Binary counter 0-31.  CO = EN*(Q=31) is high for ONE clock cycle each second.', 12)
    c.text(420, 63, 'CLR (synchronous) restarts the second from 0 - used to start timers on a full second.', 12)
    c.step('PINS')
    c.pin_in('CLK', 100, 160)
    c.pin_in('EN', 100, 200)
    c.pin_in('RST', 100, 240)
    c.pin_in('CLR', 100, 280)
    c.pin_out('Q', 1500, 160, 5)
    c.pin_out('CO', 1500, 200)
    c.step('CLR INVERTER')
    place(c, 260, 360, [('NOT', 'CLR', 'nCLR')])
    c.text(520, 140, 'COUNT LOGIC', 12, bold=True)
    specs = [('AND', ['EN', 'Q0'], 'TC1'),
             ('AND', ['EN', 'Q0', 'Q1'], 'TC2'),
             ('AND', ['EN', 'Q0', 'Q1', 'Q2'], 'TC3'),
             ('AND', ['Q0', 'Q1', 'Q2', 'Q3'], 'ALL4'),
             ('AND', ['EN', 'ALL4'], 'TC4'),
             ('AND', ['TC4', 'Q4'], 'CO')]
    place(c, 560, 160, specs)
    c.text(860, 140, 'SYNCHRONOUS CLEAR  (T=Q when CLR=1)', 12, bold=True)
    y = 160
    for i in range(5):
        y = place(c, 900, y, [('AND', ['nCLR', 'EN' if i == 0 else 'TC%d' % i], 'A%d' % i),
                              ('AND', ['CLR', 'Q%d' % i], 'B%d' % i),
                              ('OR', ['A%d' % i, 'B%d' % i], 'T%d' % i)]) + 10
    c.text(1150, 140, 'T FLIP-FLOPS', 12, bold=True)
    for i in range(5):
        c.tff(1150, 160 + 130 * i, 'T%d' % i, 'Q%d' % i)
    c.join_bus(1400, 860, 'Q', 5, [([i], 'Q%d' % i) for i in range(5)])
    return c


def key_sync():
    """Button conditioner: 2 D flip-flops -> clean level S and a ONE-clock pulse P per press."""
    c = Circuit('KEY_SYNC')
    c.text(330, 20, 'KEY_SYNC  (button -> one clean pulse per press)', 16, bold=True)
    c.text(330, 45, 'FF1 samples the button on each clock edge (S).  FF2 remembers last cycle (PREV).', 12)
    c.text(330, 63, 'P = S * PREV\'  is high for exactly one clock cycle when the button is pressed.', 12)
    c.step('PINS')
    c.pin_in('CLK', 100, 140)
    c.pin_in('RST', 100, 180)
    c.pin_in('BTN', 100, 220)
    c.pin_out('S', 900, 140)
    c.pin_out('P', 900, 180)
    c.step('SAMPLE FLIP-FLOP, HISTORY FLIP-FLOP + EDGE GATE')
    c.dff(300, 300, 'BTN', 'S')
    c.dff(500, 300, 'S', 'PREV', 'nPREV')
    c.gate('AND', 760, 330, ['S', 'nPREV'], 'P')
    return c


def all_cells():
    return [mod10_up(), mod6_up(), mod3_up(), mod10_down(), mod6_down(), mod32(), key_sync()]
