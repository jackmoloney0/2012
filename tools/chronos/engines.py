"""CHRONOS functional blocks (each one is a Logisim subcircuit).

Every block runs from the same 32 Hz clock (CLK).  Nothing in here ever gates
a clock - blocks are told WHEN to act with enable signals and one-cycle pulses.
"""
from circ import Circuit
from cells import place

# 7-segment glyphs, bit0=a ... bit6=g
G = {'A': 0x77, 'C': 0x39, 'L': 0x38, 'S': 0x6D, 't': 0x78, 'd': 0x5E, 'P': 0x73}

UPKEYS = ['H10', 'H1', 'M10', 'M1', 'S10', 'S1']


def pins(c, ins, outs, x_out=1900, y0=100, pitch=40):
    """ins/outs = list of (label, width).  Pin order on the box = list order."""
    c.step('PINS')
    for i, (l, w) in enumerate(ins):
        c.pin_in(l, 120, y0 + pitch * i, w)
    for i, (l, w) in enumerate(outs):
        c.pin_out(l, x_out, y0 + pitch * i, w)


def header(c, x, title, lines):
    c.text(x, 20, title, 16, bold=True)
    for i, l in enumerate(lines):
        c.text(x, 44 + 18 * i, l, 12)


def digits_join(c, x, y, bus, names):
    """names = [least significant ... most significant] 4-bit labels -> bus."""
    c.join_bus(x, y, bus, 4 * len(names), [(list(range(4 * i, 4 * i + 4)), n) for i, n in enumerate(names)])


def digits_split(c, x, y, bus, names):
    c.split_bus(x, y, bus, 4 * len(names), [(list(range(4 * i, 4 * i + 4)), n) for i, n in enumerate(names)])


def bits_split(c, x, y, bus, width, names):
    """names[i] = label for bit i (None = unused)."""
    parts = [([i], n) for i, n in enumerate(names) if n is not None]
    c.split_bus(x, y, bus, width, parts)


# --------------------------------------------------------------------- TIMEBASE
def timebase(cl):
    c = Circuit('TIMEBASE')
    header(c, 600, 'TIMEBASE  -  free-running 32 Hz reference for flashing lights and key repeat',
           ['MOD32 counts every clock.  Q3 toggles at 2 Hz, Q2 at 4 Hz.  Q1*Q0 is a one-cycle pulse 8 times a second.',
            'Set Logisim to Simulate > Auto-Tick Frequency = 64 Hz  ->  the Clock component runs at 32 Hz.'])
    pins(c, [('CLK', 1), ('RST', 1)], [('BLINK_2HZ', 1), ('BLINK_4HZ', 1), ('CE_8HZ', 1)], 1300)
    c.step('FREE-RUNNING PRESCALER + FLASH / REPEAT SIGNALS')
    c.const(300, 300, 1, 1, 'ONE')
    c.const(300, 340, 0, 1, 'ZERO')
    c.sub(cl['MOD32_Prescaler'], 700, 300, {'CLK': 'CLK', 'EN': 'ONE', 'RST': 'RST', 'CLR': 'ZERO',
                                            'Q': 'Q', 'CO': None}, 'TB_PRESCALER')
    bits_split(c, 820, 450, 'Q', 5, ['Q0', 'Q1', 'Q2', 'Q3', None])
    place(c, 1100, 400, [('NOT', 'Q3', 'BLINK_2HZ'), ('NOT', 'Q2', 'BLINK_4HZ'),
                         ('AND', ['Q0', 'Q1'], 'CE_8HZ')])
    return c


# ------------------------------------------------------------ INPUT_CONDITIONER
KEYS = ['K_H10', 'K_H1', 'K_M10', 'K_M1', 'K_S10', 'K_S1',
        'K_CLOCK', 'K_ALARM', 'K_SW', 'K_CD',
        'K_COPY', 'K_DISMISS', 'K_SW_SS', 'K_SW_SPLIT', 'K_SW_RST', 'K_CD_SS', 'K_CD_RST']
SWITCHES = ['SW_24H', 'SW_SET', 'SW_ARM']


def input_conditioner(cl):
    c = Circuit('INPUT_CONDITIONER')
    header(c, 900, 'INPUT_CONDITIONER  -  every button becomes ONE clean clock-cycle pulse  (feature #26 hold-to-repeat)',
           ['Each KEY_SYNC samples its button on the clock edge, so a press can never be half-seen by the counters.',
            'Holding any up-arrow key for 0.5 s makes it repeat 8 times a second (HOLD timer below).',
            'Switches are also sampled once per clock (S_ outputs).'])
    ins = [('CLK', 1), ('RST', 1), ('CE_8HZ', 1)] + [(k, 1) for k in KEYS + SWITCHES]
    outs = [('UP_' + k, 1) for k in UPKEYS] + \
           [('P_CLOCK', 1), ('P_ALARM', 1), ('P_SW', 1), ('P_CD', 1), ('P_COPY', 1), ('P_DISMISS', 1),
            ('P_SW_SS', 1), ('P_SW_SPLIT', 1), ('P_SW_RST', 1), ('P_CD_SS', 1), ('P_CD_RST', 1),
            ('S_24H', 1), ('S_SET', 1), ('S_ARM', 1)]
    pins(c, ins, outs, 2300)
    # one KEY_SYNC per button / switch, in a column
    c.step('KEY_SYNC COLUMN (one per button and switch)')
    for i, k in enumerate(KEYS + SWITCHES):
        name = k[2:] if k.startswith('K_') else k[3:]
        y = 180 + 140 * i
        conns = {'CLK': 'CLK', 'RST': 'RST', 'BTN': k}
        if k in SWITCHES:
            conns.update({'S': 'S_' + name, 'P': None})
        elif name in UPKEYS:
            conns.update({'S': 'HELD_' + name, 'P': 'EDGE_' + name})
        else:
            conns.update({'S': None, 'P': 'P_' + name})
        c.sub(cl['KEY_SYNC'], 700, y, conns, 'SYNC_' + name)
    # hold-to-repeat for the six up-arrow keys
    c.text(1300, 160, 'HOLD-TO-REPEAT  (#26)', 14, bold=True)
    y = place(c, 1250, 180, [('OR', ['HELD_H10', 'HELD_H1', 'HELD_M10'], 'ANY_A'),
                             ('OR', ['HELD_M1', 'HELD_S10', 'HELD_S1'], 'ANY_B'),
                             ('OR', ['ANY_A', 'ANY_B'], 'ANY_HELD'),
                             ('NOT', 'ANY_HELD', 'NONE_HELD'),
                             ('NOT', 'HQ2', 'nHQ2'),
                             ('AND', ['ANY_HELD', 'CE_8HZ', 'nHQ2'], 'HOLD_EN')])
    c.sub(cl['MOD32_Prescaler'], 1500, y + 60, {'CLK': 'CLK', 'EN': 'HOLD_EN', 'RST': 'RST',
                                                'CLR': 'NONE_HELD', 'Q': 'HQ', 'CO': None}, 'HOLD_TIMER')
    bits_split(c, 1620, y + 200, 'HQ', 5, [None, None, 'HQ2', None, None])
    c.text(1350, y + 300, 'HQ2 = 1 after 4 x 1/8 s = 0.5 s held  ->  REPEAT on every CE_8HZ', 12)
    c.step('REPEAT GATES (one pair per +1 key)')
    y = place(c, 1250, y + 330, [('AND', ['HQ2', 'CE_8HZ'], 'RPT')])
    for k in UPKEYS:
        y = place(c, 1250, y, [('AND', ['HELD_' + k, 'RPT'], 'RPT_' + k),
                               ('OR', ['EDGE_' + k, 'RPT_' + k], 'UP_' + k)])
    return c


# ----------------------------------------------------------------- MODE_CONTROL
def mode_control():
    c = Circuit('MODE_CONTROL')
    header(c, 700, 'MODE_CONTROL  -  which function is SHOWN (it never starts or stops anything)',
           ['Mode keys -> encoder -> 2-bit register (T flip-flops) -> decoder -> one line per mode.',
            '00 CLOCK   01 ALARM   10 STOPWATCH   11 TIMER (countdown).   Power-on = CLOCK.'])
    pins(c, [('CLK', 1), ('RST', 1), ('P_CLOCK', 1), ('P_ALARM', 1), ('P_SW', 1), ('P_CD', 1)],
         [('MODE', 2), ('M_CLOCK', 1), ('M_ALARM', 1), ('M_SW', 1), ('M_CD', 1)], 1500)
    c.text(400, 160, 'ENCODER', 12, bold=True)
    place(c, 450, 180, [('OR', ['P_ALARM', 'P_CD'], 'B0'),
                        ('OR', ['P_SW', 'P_CD'], 'B1'),
                        ('OR', ['P_CLOCK', 'P_ALARM', 'P_SW', 'P_CD'], 'ANY'),
                        ('XOR', ['MQ0', 'B0'], 'CH0'),
                        ('XOR', ['MQ1', 'B1'], 'CH1'),
                        ('AND', ['ANY', 'CH0'], 'MT0'),
                        ('AND', ['ANY', 'CH1'], 'MT1')])
    c.text(760, 160, 'MODE REGISTER', 12, bold=True)
    c.tff(760, 200, 'MT0', 'MQ0', 'nMQ0')
    c.tff(760, 340, 'MT1', 'MQ1', 'nMQ1')
    c.join_bus(1000, 520, 'MODE', 2, [([0], 'MQ0'), ([1], 'MQ1')])
    c.text(1150, 160, 'DECODER', 12, bold=True)
    place(c, 1200, 180, [('AND', ['nMQ1', 'nMQ0'], 'M_CLOCK'),
                         ('AND', ['nMQ1', 'MQ0'], 'M_ALARM'),
                         ('AND', ['MQ1', 'nMQ0'], 'M_SW'),
                         ('AND', ['MQ1', 'MQ0'], 'M_CD')])
    return c


# ------------------------------------------------------------------- KEY_ROUTER
def key_router():
    c = Circuit('KEY_ROUTER')
    header(c, 800, 'KEY_ROUTER  -  "you can only edit what you can see"',
           ['The six up-arrow keys go ONLY to the function on screen:  CLOCK (needs SET switch on),',
            'ALARM, or TIMER (only while the timer is idle).  Anything else is refused -> ERR_KEY (#24).'])
    ins = [('UP_' + k, 1) for k in UPKEYS] + [('P_COPY', 1), ('M_CLOCK', 1), ('M_ALARM', 1), ('M_SW', 1),
                                             ('M_CD', 1), ('S_SET', 1), ('CD_IDLE', 1)]
    outs = [('UPC_' + k, 1) for k in UPKEYS] + [('UPA_' + k, 1) for k in UPKEYS] + \
           [('UPT_' + k, 1) for k in UPKEYS] + [('COPY_A', 1), ('ERR_KEY', 1)]
    pins(c, ins, outs, 1700)
    c.step('EDIT PERMISSION + REFUSED-KEY DETECTION')
    place(c, 450, 200, [('AND', ['M_CLOCK', 'S_SET'], 'CLK_EDIT'),
                        ('AND', ['M_CD', 'CD_IDLE'], 'CD_EDIT'),
                        ('OR', ['CLK_EDIT', 'M_ALARM', 'CD_EDIT'], 'EDIT_OK'),
                        ('NOT', 'EDIT_OK', 'NO_EDIT'),
                        ('OR', ['UP_H10', 'UP_H1', 'UP_M10'], 'ANY_A'),
                        ('OR', ['UP_M1', 'UP_S10', 'UP_S1'], 'ANY_B'),
                        ('OR', ['ANY_A', 'ANY_B'], 'ANY_UP'),
                        ('AND', ['ANY_UP', 'NO_EDIT'], 'ERR_UP'),
                        ('NOT', 'M_ALARM', 'nM_ALARM'),
                        ('AND', ['P_COPY', 'M_ALARM'], 'COPY_A'),
                        ('AND', ['P_COPY', 'nM_ALARM'], 'ERR_COPY'),
                        ('OR', ['ERR_UP', 'ERR_COPY'], 'ERR_KEY')])
    c.step('ROUTING GATES (UPC_ clock, UPA_ alarm, UPT_ timer)')
    for j, (dst, en) in enumerate([('UPC_', 'CLK_EDIT'), ('UPA_', 'M_ALARM'), ('UPT_', 'CD_EDIT')]):
        place(c, 850 + 300 * j, 200, [('AND', ['UP_' + k, en], dst + k) for k in UPKEYS])
    return c


# ------------------------------------------------------------------ ERROR_LIGHT
def error_light(cl):
    c = Circuit('ERROR_LIGHT')
    header(c, 600, 'ERROR_LIGHT  (#24)  -  lights for 1 second when a key press is refused',
           ['ERR_LED is set by any error event and restarts a 1-second MOD32 timer; the timer carry clears it.'])
    pins(c, [('CLK', 1), ('RST', 1), ('ERR_KEY', 1), ('ERR_CD', 1)], [('ERR_LED', 1)], 1300)
    c.step('ERROR LATCH + 1-SECOND TIMER')
    place(c, 450, 200, [('OR', ['ERR_KEY', 'ERR_CD'], 'ERR_EV'),
                        ('NOT', 'ERR_CO', 'nERR_CO'),
                        ('AND', ['ERR_LED', 'nERR_CO'], 'ERR_KEEP'),
                        ('OR', ['ERR_EV', 'ERR_KEEP'], 'ERR_D')])
    c.dff(700, 200, 'ERR_D', 'ERR_LED')
    c.sub(cl['MOD32_Prescaler'], 1100, 380, {'CLK': 'CLK', 'EN': 'ERR_LED', 'RST': 'RST', 'CLR': 'ERR_EV',
                                             'Q': None, 'CO': 'ERR_CO'}, 'ERR_TIMER')
    return c


def hours_rules(c, x, y, prefix, ht, hu, up_h1, up_h10, carry_in=None):
    """Hour-digit validity (24-hour clock): hours can never show 24..29.
    Returns the y below the block.  Creates <prefix>FIX1, <prefix>FIX10 (+ WRAP if carry_in)."""
    bits_split(c, x - 260, y + 20, ht, 4, [prefix + 'HT_1', prefix + 'HT_2', None, None])
    bits_split(c, x - 260, y + 160, hu, 4, [prefix + 'HU0', prefix + 'HU1', prefix + 'HU2', prefix + 'HU3'])
    specs = [('NOT', prefix + 'HU2', prefix + 'nHU2'),
             ('NOT', prefix + 'HU3', prefix + 'nHU3'),
             ('AND', [prefix + 'HU0', prefix + 'HU1', prefix + 'nHU2', prefix + 'nHU3'], prefix + 'HU_IS3'),
             ('OR', [prefix + 'HU2', prefix + 'HU3'], prefix + 'HU_GE4'),
             ('AND', [up_h1, prefix + 'HT_2', prefix + 'HU_IS3'], prefix + 'FIX1'),
             ('AND', [up_h10, prefix + 'HT_1', prefix + 'HU_GE4'], prefix + 'FIX10')]
    if carry_in:
        specs.append(('AND', [carry_in, prefix + 'HT_2', prefix + 'HU_IS3'], prefix + 'WRAP'))
    return place(c, x + 100, y, specs)


def counter_row(c, cl, x0, y, specs, pitch=420):
    """specs: list of (label, cell, EN, LOAD, D, Q, CO) placed left to right."""
    for i, (lbl, cell, en, load, d, q, co) in enumerate(specs):
        conns = {'CLK': 'CLK', 'EN': en, 'RST': 'RST', 'LOAD': load, 'D': d, 'Q': q}
        conns['BO' if 'Down' in cell else 'CO'] = co
        c.sub(cl[cell], x0 + pitch * i, y, conns, lbl)


# ------------------------------------------------------------------ CLOCK_ENGINE
def clock_engine(cl):
    c = Circuit('CLOCK_ENGINE')
    header(c, 1300, 'CLOCK_ENGINE  -  24-hour master time (your Lab 4 counter chain)   features #1, #14',
           ['The clock has its OWN 1-second prescaler.  SET switch on = prescaler held at 0 (seconds frozen,',
            'up-arrow keys edit single digits, no carries).  SET off = the next second is a full second ("hack").',
            'Rollover 23:59:59 -> 00:00:00 is done SYNCHRONOUSLY with LOAD (replaces Lab 4\'s async reset at 24).',
            'Hour rules: units wrap 3->0 when tens=2; tens 1->2 with units>=4 clears units.  So 24..29 can never appear.'])
    pins(c, [('CLK', 1), ('RST', 1), ('SET', 1)] + [('UPC_' + k, 1) for k in UPKEYS],
         [('TIME', 24), ('TICK', 1), ('HEART', 1)], 3000)
    c.step('CONSTANTS')
    c.const(300, 560, 1, 1, 'ONE')
    c.const(300, 600, 0, 1, 'ZERO')
    c.const(300, 640, 0, 4, 'ZERO4')
    c.text(560, 660, 'CLOCK PRESCALER (1 pulse per second = TICK)', 12, bold=True)
    c.sub(cl['MOD32_Prescaler'], 700, 700, {'CLK': 'CLK', 'EN': 'ONE', 'RST': 'RST', 'CLR': 'SET',
                                            'Q': 'PQ', 'CO': 'TICK'}, 'CLOCK_PRESCALER')
    bits_split(c, 820, 860, 'PQ', 5, [None, None, None, None, 'PQ4'])
    c.step('HEARTBEAT (#23)')
    c.text(760, 1030, 'HEARTBEAT (#23): colon on for the first half of each second', 11)
    place(c, 760, 1050, [('NOT', 'PQ4', 'HEART')])
    c.text(1100, 180, 'ENABLE CHAIN  (Lab 4: CO of one digit = EN of the next; blocked while SET)', 12, bold=True)
    place(c, 1100, 200, [('NOT', 'SET', 'nSET'),
                         ('OR', ['TICK', 'UPC_S1'], 'EN_SU'),
                         ('AND', ['CO_SU', 'nSET'], 'C_ST'), ('OR', ['C_ST', 'UPC_S10'], 'EN_ST'),
                         ('AND', ['CO_ST', 'nSET'], 'C_MU'), ('OR', ['C_MU', 'UPC_M1'], 'EN_MU'),
                         ('AND', ['CO_MU', 'nSET'], 'C_MT'), ('OR', ['C_MT', 'UPC_M10'], 'EN_MT'),
                         ('AND', ['CO_MT', 'nSET'], 'C_HU'), ('OR', ['C_HU', 'UPC_H1'], 'EN_HU'),
                         ('AND', ['CO_HU', 'nSET'], 'C_HT'), ('OR', ['C_HT', 'UPC_H10'], 'EN_HT')])
    c.text(1700, 180, 'HOUR RULES + MIDNIGHT ROLLOVER', 12, bold=True)
    y = hours_rules(c, 1700, 200, '', 'HT', 'HU', 'UPC_H1', 'UPC_H10', carry_in='C_HU')
    place(c, 1800, y, [('OR', ['WRAP', 'FIX1', 'FIX10'], 'LOAD_HU')])
    c.text(1900, 1150, 'DIGIT COUNTERS   HT  HU : MT  MU : ST  SU', 14, bold=True)
    counter_row(c, cl, 600, 1200, [
        ('HT', 'MOD3_Counter', 'EN_HT', 'WRAP', 'ZERO4', 'HT', None),
        ('HU', 'MOD10_Counter', 'EN_HU', 'LOAD_HU', 'ZERO4', 'HU', 'CO_HU'),
        ('MT', 'MOD6_Counter', 'EN_MT', 'ZERO', 'ZERO4', 'MT', 'CO_MT'),
        ('MU', 'MOD10_Counter', 'EN_MU', 'ZERO', 'ZERO4', 'MU', 'CO_MU'),
        ('ST', 'MOD6_Counter', 'EN_ST', 'ZERO', 'ZERO4', 'ST', 'CO_ST'),
        ('SU', 'MOD10_Counter', 'EN_SU', 'ZERO', 'ZERO4', 'SU', 'CO_SU')])
    digits_join(c, 2800, 1500, 'TIME', ['SU', 'ST', 'MU', 'MT', 'HU', 'HT'])
    return c


# ------------------------------------------------------------------ ALARM_ENGINE
def alarm_engine(cl):
    c = Circuit('ALARM_ENGINE')
    header(c, 1300, 'ALARM_ENGINE   features #7 (controller), #8 (missed), #11 (copy now), #27 (one 24-bit comparator)',
           ['Alarm time = six counters that never tick (only the up-arrow keys move them).  COPY loads the clock time.',
            'MATCH = (ALARM == TIME) using ONE 24-bit comparator.  It fires on MATCH\'s RISING edge only, so it can',
            'never re-trigger while the clock still shows the alarm time.  RINGING stops on DISMISS, ARM off, SET on,',
            'or after exactly 30 clock seconds (TIMEOUT counter = MOD3 x MOD10).  A timeout lights MISSED until DISMISS.'])
    ins = [('CLK', 1), ('RST', 1), ('TIME', 24), ('TICK', 1), ('SET', 1), ('ARM', 1), ('DISMISS', 1),
           ('COPY_A', 1)] + [('UPA_' + k, 1) for k in UPKEYS]
    pins(c, ins, [('ALM', 24), ('RINGING', 1), ('MISSED', 1)], 3000)
    c.step('CONSTANT + TIME BUS SPLIT')
    c.const(300, 720, 0, 4, 'ZERO4')
    digits_split(c, 300, 850, 'TIME', ['T_SU', 'T_ST', 'T_MU', 'T_MT', 'T_HU', 'T_HT'])
    c.text(800, 180, 'HOUR RULES (same as the clock)', 12, bold=True)
    y = hours_rules(c, 800, 200, 'A', 'A_HT', 'A_HU', 'UPA_H1', 'UPA_H10')
    y = place(c, 900, y, [('OR', ['COPY_A', 'AFIX1', 'AFIX10'], 'LOAD_AHU')])
    c.mux(900, y + 40, ['ZERO4', 'T_HU'], 'COPY_A', 'D_AHU', 4)
    c.text(1900, 1150, 'ALARM TIME COUNTERS (never tick)', 14, bold=True)
    counter_row(c, cl, 600, 1200, [
        ('A_HT', 'MOD3_Counter', 'UPA_H10', 'COPY_A', 'T_HT', 'A_HT', None),
        ('A_HU', 'MOD10_Counter', 'UPA_H1', 'LOAD_AHU', 'D_AHU', 'A_HU', None),
        ('A_MT', 'MOD6_Counter', 'UPA_M10', 'COPY_A', 'T_MT', 'A_MT', None),
        ('A_MU', 'MOD10_Counter', 'UPA_M1', 'COPY_A', 'T_MU', 'A_MU', None),
        ('A_ST', 'MOD6_Counter', 'UPA_S10', 'COPY_A', 'T_ST', 'A_ST', None),
        ('A_SU', 'MOD10_Counter', 'UPA_S1', 'COPY_A', 'T_SU', 'A_SU', None)])
    digits_join(c, 2800, 1500, 'ALM', ['A_SU', 'A_ST', 'A_MU', 'A_MT', 'A_HU', 'A_HT'])
    c.text(1500, 180, 'MATCH + RISING-EDGE TRIGGER', 12, bold=True)
    c.comparator(1500, 230, 'ALM', 'TIME', 24, eq='EQ')
    place(c, 1500, 300, [('NOT', 'SET', 'nSET'),
                         ('AND', ['EQ', 'nSET'], 'MATCH'),
                         ('AND', ['MATCH', 'nMPREV'], 'RISE'),
                         ('AND', ['RISE', 'ARM'], 'TRIG')])
    c.dff(1700, 300, 'MATCH', 'MPREV', 'nMPREV')
    c.text(2100, 180, 'RINGING FLIP-FLOP', 12, bold=True)
    place(c, 2100, 200, [('NOT', 'DISMISS', 'nDISMISS'),
                         ('NOT', 'TIMEOUT', 'nTIMEOUT'),
                         ('AND', ['RINGING', 'nDISMISS', 'nTIMEOUT'], 'K1'),
                         ('AND', ['K1', 'ARM', 'nSET'], 'KEEP'),
                         ('OR', ['TRIG', 'KEEP'], 'RING_D'),
                         ('NOT', 'RINGING', 'nRINGING'),
                         ('AND', ['RINGING', 'TICK'], 'TO_EN')])
    c.dff(2350, 220, 'RING_D', 'RINGING')
    c.text(2650, 460, '30-SECOND TIMEOUT (#7) and MISSED light (#8)', 12, bold=True)
    c.sub(cl['MOD10_Counter'], 2650, 500, {'CLK': 'CLK', 'EN': 'TO_EN', 'RST': 'RST', 'LOAD': 'nRINGING',
                                          'D': 'ZERO4', 'Q': None, 'CO': 'TO_CO'}, 'TIMEOUT_UNITS')
    c.sub(cl['MOD3_Counter'], 2650, 660, {'CLK': 'CLK', 'EN': 'TO_CO', 'RST': 'RST', 'LOAD': 'nRINGING',
                                         'D': 'ZERO4', 'Q': 'TO_T', 'CO': None}, 'TIMEOUT_TENS')
    bits_split(c, 2770, 800, 'TO_T', 4, [None, 'TO_T2', None, None])
    place(c, 2400, 820, [('AND', ['TO_CO', 'TO_T2'], 'TIMEOUT'),
                         ('AND', ['MISSED', 'nDISMISS'], 'MKEEP'),
                         ('OR', ['TIMEOUT', 'MKEEP'], 'MISS_D')])
    c.dff(2560, 950, 'MISS_D', 'MISSED')
    return c


# -------------------------------------------------------------- STOPWATCH_ENGINE
def stopwatch_engine(cl):
    c = Circuit('STOPWATCH_ENGINE')
    header(c, 1300, 'STOPWATCH_ENGINE   features #14 (exact start), #15 (split), #19 (tenths)',
           ['Own prescaler, only runs while RUN=1 and is cleared by RESET -> the first tenth starts from 0.',
            'Tenths from a 32 Hz clock: decode prescaler states 2,5,8,11,15 -> 10 pulses every 32 clocks (exactly',
            '10 per second; each tenth is 3 or 4 clocks long).  SPLIT freezes the display in a register while counting',
            'carries on underneath.  Range 00:00:00.0 - 99:59:59.9.'])
    pins(c, [('CLK', 1), ('RST', 1), ('SS', 1), ('SPLIT', 1), ('RESET', 1)],
         [('SW', 24), ('TENTHS', 4), ('LIVE', 24), ('RUN', 1), ('HOLD', 1)], 3000)
    c.step('CONSTANT')
    c.const(300, 400, 0, 4, 'ZERO4')
    c.text(500, 480, 'START / STOP', 12, bold=True)
    place(c, 500, 500, [('NOT', 'RESET', 'nRESET'),
                        ('XOR', ['RUN', 'SS'], 'RUN_T'),
                        ('AND', ['RUN_T', 'nRESET'], 'RUN_D')])
    c.dff(650, 520, 'RUN_D', 'RUN')
    c.sub(cl['MOD32_Prescaler'], 1000, 500, {'CLK': 'CLK', 'EN': 'RUN', 'RST': 'RST', 'CLR': 'RESET',
                                             'Q': 'PQ', 'CO': None}, 'SW_PRESCALER')
    bits_split(c, 1120, 650, 'PQ', 5, ['PQ0', 'PQ1', 'PQ2', 'PQ3', None])
    c.text(1450, 180, 'TENTHS PATTERN (states 2,5,8,11,15)', 12, bold=True)
    place(c, 1450, 200, [('NOT', 'PQ0', 'nPQ0'), ('NOT', 'PQ1', 'nPQ1'), ('NOT', 'PQ2', 'nPQ2'),
                         ('NOT', 'PQ3', 'nPQ3'),
                         ('AND', ['nPQ3', 'nPQ2', 'PQ1', 'nPQ0'], 'S2'),
                         ('AND', ['nPQ3', 'PQ2', 'nPQ1', 'PQ0'], 'S5'),
                         ('AND', ['PQ3', 'nPQ2', 'nPQ1', 'nPQ0'], 'S8'),
                         ('AND', ['PQ3', 'nPQ2', 'PQ1', 'PQ0'], 'S11'),
                         ('AND', ['PQ3', 'PQ2', 'PQ1', 'PQ0'], 'S15'),
                         ('OR', ['S2', 'S5', 'S8'], 'PAT_A'),
                         ('OR', ['S11', 'S15'], 'PAT_B'),
                         ('OR', ['PAT_A', 'PAT_B'], 'PAT'),
                         ('AND', ['PAT', 'RUN'], 'TENTH')])
    c.text(2000, 1250, 'STOPWATCH COUNTERS   HT HU : MT MU : ST SU . T', 14, bold=True)
    counter_row(c, cl, 500, 1300, [
        ('W_HT', 'MOD10_Counter', 'CO_HU', 'RESET', 'ZERO4', 'W_HT', None),
        ('W_HU', 'MOD10_Counter', 'CO_MT', 'RESET', 'ZERO4', 'W_HU', 'CO_HU'),
        ('W_MT', 'MOD6_Counter', 'CO_MU', 'RESET', 'ZERO4', 'W_MT', 'CO_MT'),
        ('W_MU', 'MOD10_Counter', 'CO_ST', 'RESET', 'ZERO4', 'W_MU', 'CO_MU'),
        ('W_ST', 'MOD6_Counter', 'CO_SU', 'RESET', 'ZERO4', 'W_ST', 'CO_ST'),
        ('W_SU', 'MOD10_Counter', 'CO_T', 'RESET', 'ZERO4', 'W_SU', 'CO_SU'),
        ('W_T', 'MOD10_Counter', 'TENTH', 'RESET', 'ZERO4', 'W_T', 'CO_T')])
    c.join_bus(2900, 1700, 'LIVE28', 28, [(list(range(4 * i, 4 * i + 4)), n) for i, n in
                                         enumerate(['W_T', 'W_SU', 'W_ST', 'W_MU', 'W_MT', 'W_HU', 'W_HT'])])
    c.text(2150, 180, 'SPLIT (#15): freeze the display, keep counting', 12, bold=True)
    place(c, 2150, 200, [('XOR', ['HOLD', 'SPLIT'], 'HOLD_T'),
                         ('AND', ['HOLD_T', 'nRESET'], 'HOLD_D'),
                         ('NOT', 'HOLD', 'nHOLD'),
                         ('AND', ['SPLIT', 'nHOLD'], 'CAPTURE')])
    c.dff(2300, 220, 'HOLD_D', 'HOLD')
    c.register(2250, 500, 'LIVE28', 'SPLIT28', 'CAPTURE', 28, label='SPLIT_REGISTER')
    c.mux(2550, 800, ['LIVE28', 'SPLIT28'], 'HOLD', 'DISP28', 28)
    c.split_bus(2700, 900, 'DISP28', 28, [(list(range(0, 4)), 'TENTHS'), (list(range(4, 28)), 'SW')])
    c.split_bus(2700, 1050, 'LIVE28', 28, [(list(range(0, 4)), None), (list(range(4, 28)), 'LIVE')])
    return c


# -------------------------------------------------------------- COUNTDOWN_ENGINE
def countdown_engine(cl):
    c = Circuit('COUNTDOWN_ENGINE')
    header(c, 1400, 'COUNTDOWN_ENGINE   features #13 (preset memory), #14 (exact start), #16 (last-10-s warning)',
           ['PRESET = six up-counters set by the arrow keys.  COUNT = six DOWN-counters (MOD10_Down / MOD6_Down).',
            'Idle: COUNT copies PRESET every clock.  START runs it; START again pauses (prescaler keeps its phase).',
            'At 00:00:00 it stops itself (DONE) - the borrow chain is disabled at zero, so it can never go negative.',
            'RESET reloads PRESET.  START with COUNT = PRESET = 0 is refused (ERR_CD).  WARN = running and < 10 s left.'])
    ins = [('CLK', 1), ('RST', 1), ('SS', 1), ('RESET', 1)] + [('UPT_' + k, 1) for k in UPKEYS]
    outs = [('CD', 24), ('RUN', 1), ('PAUSED', 1), ('DONE', 1), ('IDLE', 1), ('WARN', 1), ('ERR_CD', 1)]
    pins(c, ins, outs, 3100)
    c.step('CONSTANTS')
    c.const(300, 560, 0, 1, 'ZERO')
    c.const(300, 600, 0, 4, 'ZERO4')
    c.text(2000, 1150, 'PRESET (set with the arrow keys while idle)', 14, bold=True)
    counter_row(c, cl, 600, 1200, [
        ('P_HT', 'MOD10_Counter', 'UPT_H10', 'ZERO', 'ZERO4', 'P_HT', None),
        ('P_HU', 'MOD10_Counter', 'UPT_H1', 'ZERO', 'ZERO4', 'P_HU', None),
        ('P_MT', 'MOD6_Counter', 'UPT_M10', 'ZERO', 'ZERO4', 'P_MT', None),
        ('P_MU', 'MOD10_Counter', 'UPT_M1', 'ZERO', 'ZERO4', 'P_MU', None),
        ('P_ST', 'MOD6_Counter', 'UPT_S10', 'ZERO', 'ZERO4', 'P_ST', None),
        ('P_SU', 'MOD10_Counter', 'UPT_S1', 'ZERO', 'ZERO4', 'P_SU', None)])
    digits_join(c, 3000, 1450, 'PRESET', ['P_SU', 'P_ST', 'P_MU', 'P_MT', 'P_HU', 'P_HT'])
    c.text(2000, 1650, 'COUNT (counts DOWN, borrow chain right to left)', 14, bold=True)
    counter_row(c, cl, 600, 1700, [
        ('C_HT', 'MOD10_Down', 'BO_HU', 'LOADC', 'P_HT', 'C_HT', None),
        ('C_HU', 'MOD10_Down', 'BO_MT', 'LOADC', 'P_HU', 'C_HU', 'BO_HU'),
        ('C_MT', 'MOD6_Down', 'BO_MU', 'LOADC', 'P_MT', 'C_MT', 'BO_MT'),
        ('C_MU', 'MOD10_Down', 'BO_ST', 'LOADC', 'P_MU', 'C_MU', 'BO_MU'),
        ('C_ST', 'MOD6_Down', 'BO_SU', 'LOADC', 'P_ST', 'C_ST', 'BO_ST'),
        ('C_SU', 'MOD10_Down', 'EN_CSU', 'LOADC', 'P_SU', 'C_SU', 'BO_SU')])
    digits_join(c, 3000, 1950, 'CD', ['C_SU', 'C_ST', 'C_MU', 'C_MT', 'C_HU', 'C_HT'])
    c.text(500, 680, 'ZERO TESTS', 12, bold=True)
    c.comparator(560, 740, 'CD', ('const', 0, 24), 24, eq='ZERO_CD', lt=None)
    c.comparator(560, 840, 'PRESET', ('const', 0, 24), 24, eq='ZERO_P')
    c.comparator(560, 940, 'CD', ('const', 0x10, 24), 24, lt='LT10')
    c.text(1000, 180, 'CONTROL (state flip-flops RUN, PAUSED, DONE)', 12, bold=True)
    y = place(c, 1000, 200, [('NOT', 'RUN', 'nRUN'), ('NOT', 'PAUSED', 'nPAUSED'), ('NOT', 'DONE', 'nDONE'),
                             ('NOT', 'SS', 'nSS'), ('NOT', 'RESET', 'nRESET'),
                             ('NOT', 'ZERO_CD', 'nZERO_CD'), ('NOT', 'ZERO_P', 'nZERO_P'),
                             ('AND', ['SS', 'nRUN'], 'START'),
                             ('AND', ['RUN', 'ZERO_CD'], 'END'),
                             ('NOT', 'END', 'nEND'),
                             ('AND', ['SS', 'RUN', 'nEND'], 'PAUSE'),
                             ('NOT', 'START', 'nSTART'),
                             ('OR', ['nZERO_CD', 'nZERO_P'], 'CAN_START')])
    place(c, 1350, 200, [('AND', ['RUN', 'nSS', 'nEND'], 'KEEP_RUN'),
                         ('AND', ['START', 'CAN_START'], 'GO'),
                         ('OR', ['KEEP_RUN', 'GO'], 'RUN_A'),
                         ('AND', ['RUN_A', 'nRESET'], 'RUN_D'),
                         ('AND', ['PAUSED', 'nSTART'], 'KEEP_P'),
                         ('OR', ['PAUSE', 'KEEP_P'], 'P_A'),
                         ('AND', ['P_A', 'nRESET'], 'PAUSED_D'),
                         ('AND', ['DONE', 'nSS'], 'KEEP_D'),
                         ('OR', ['END', 'KEEP_D'], 'D_A'),
                         ('AND', ['D_A', 'nRESET'], 'DONE_D')])
    c.step('STATE FLIP-FLOPS (RUN, PAUSED, DONE)')
    c.dff(1650, 220, 'RUN_D', 'RUN')
    c.dff(1650, 360, 'PAUSED_D', 'PAUSED')
    c.dff(1650, 500, 'DONE_D', 'DONE')
    c.step('STATUS OUTPUTS, COUNT LOADING + COUNTDOWN PRESCALER')
    place(c, 2050, 200, [('AND', ['nRUN', 'nPAUSED', 'nDONE'], 'IDLE'),
                         ('AND', ['START', 'ZERO_CD', 'nZERO_P'], 'RESTART'),
                         ('OR', ['IDLE', 'RESET', 'RESTART'], 'LOADC'),
                         ('AND', ['START', 'ZERO_CD', 'ZERO_P'], 'ERR_CD'),
                         ('AND', ['RUN', 'LT10'], 'WARN'),
                         ('AND', ['nRUN', 'nPAUSED'], 'PRE_CLR'),
                         ('AND', ['CE', 'nZERO_CD'], 'EN_CSU')])
    c.sub(cl['MOD32_Prescaler'], 2600, 300, {'CLK': 'CLK', 'EN': 'RUN', 'RST': 'RST', 'CLR': 'PRE_CLR',
                                             'Q': None, 'CO': 'CE'}, 'CD_PRESCALER')
    return c
