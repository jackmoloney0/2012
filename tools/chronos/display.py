"""Display side of CHRONOS: the 12-hour converter, the display controller and the
alert flasher.  Nothing here stores time - it only decides what is SHOWN."""
from circ import Circuit
from cells import place
from engines import pins, header, digits_split, bits_split, G


def hour12():
    c = Circuit('HOUR12_CONVERTER')
    header(c, 900, 'HOUR12_CONVERTER  (#2)  -  24-hour hours in, 12-hour hours + PM out.  No memory at all.',
           ['00 -> 12 AM    01..11 -> same AM    12 -> 12 PM    13..19 -> 01..07 PM    20,21 -> 08,09 PM    22,23 -> 10,11 PM',
            'Units select (4-input MUX):  00 = HU unchanged,  01 = HU-2 (13..19 and 22,23),  10 = HU+8 (20,21),  11 = 2 (midnight).',
            'Because there is only ONE clock (24-hour) the format switch can never disturb timekeeping.'])
    pins(c, [('HT', 4), ('HU', 4)], [('T12', 4), ('U12', 4), ('PM', 1)], 1900)
    c.step('SPLIT THE HOUR DIGITS')
    bits_split(c, 260, 260, 'HT', 4, ['HT_1', 'HT_2', None, None])
    bits_split(c, 260, 420, 'HU', 4, ['U0', 'U1', 'U2', 'U3'])
    c.text(520, 160, 'DECODE THE HOUR', 12, bold=True)
    place(c, 560, 180, [('NOT', 'HT_1', 'nHT_1'), ('NOT', 'HT_2', 'nHT_2'),
                        ('NOT', 'U0', 'nU0'), ('NOT', 'U1', 'nU1'), ('NOT', 'U2', 'nU2'), ('NOT', 'U3', 'nU3'),
                        ('AND', ['nHT_1', 'nHT_2'], 'HT_IS0'),
                        ('AND', ['nU0', 'nU1', 'nU2', 'nU3'], 'HU_IS0'),
                        ('OR', ['U1', 'U2', 'U3'], 'GE2'),
                        ('NOT', 'GE2', 'nGE2'),
                        ('AND', ['U1', 'U0'], 'U10'),
                        ('OR', ['U2', 'U3', 'U10'], 'GE3')])
    c.text(900, 160, 'CASES', 12, bold=True)
    place(c, 940, 180, [('AND', ['HT_IS0', 'HU_IS0'], 'MIDNIGHT'),
                        ('AND', ['HT_1', 'GE3'], 'H13_19'),
                        ('AND', ['HT_2', 'nGE2'], 'H20_21'),
                        ('AND', ['HT_2', 'GE2'], 'H22_23'),
                        ('AND', ['HT_1', 'GE2'], 'H12_19'),
                        ('OR', ['HT_2', 'H12_19'], 'PM'),
                        ('OR', ['H13_19', 'H22_23'], 'SUB2'),
                        ('OR', ['SUB2', 'MIDNIGHT'], 'SEL0'),
                        ('OR', ['H20_21', 'MIDNIGHT'], 'SEL1'),
                        ('NOT', 'H13_19', 'nH13_19'),
                        ('AND', ['HT_1', 'nH13_19'], 'KEEP_TEN'),
                        ('OR', ['MIDNIGHT', 'H22_23', 'KEEP_TEN'], 'TEN')])
    c.text(1300, 160, 'UNITS', 12, bold=True)
    c.const(1150, 260, 2, 4, 'TWO')
    c.const(1150, 300, 0, 1, 'ZERO')
    c.const(1150, 340, 8, 4, 'EIGHT')
    c.subtractor(1350, 230, 'HU', 'TWO', 'HU_M2', 4, bin_='ZERO')
    c.gate('OR', 1350, 380, ['HU', 'EIGHT'], 'HU_P8', 4)
    c.join_bus(1450, 480, 'SEL', 2, [([0], 'SEL0'), ([1], 'SEL1')])
    c.mux(1650, 600, ['HU', 'HU_M2', 'HU_P8', ('const', 2, 4)], 'SEL', 'U12', 4)
    c.const(1450, 760, 0, 3, 'ZERO3')
    c.join_bus(1600, 760, 'T12', 4, [([0], 'TEN'), ([1, 2, 3], 'ZERO3')])
    return c


def alert_flasher():
    c = Circuit('ALERT_FLASHER')
    header(c, 500, 'ALERT_FLASHER  (#9)  -  each alert flashes at its own rate',
           ['Alarm ringing = 2 Hz.   Countdown done = 4 Hz.   So both can be active at once and still be told apart.'])
    pins(c, [('RINGING', 1), ('CD_DONE', 1), ('BLINK_2HZ', 1), ('BLINK_4HZ', 1)],
         [('LED_RING', 1), ('LED_DONE', 1)], 900)
    c.step('FLASH GATES')
    place(c, 500, 200, [('AND', ['RINGING', 'BLINK_2HZ'], 'LED_RING'),
                        ('AND', ['CD_DONE', 'BLINK_4HZ'], 'LED_DONE')])
    return c


def display_controller(h12):
    c = Circuit('DISPLAY_CONTROLLER')
    header(c, 1500, 'DISPLAY_CONTROLLER  -  the display is only a WINDOW: MODE picks what is shown, nothing else',
           ['#27: every function hands over its time as one 24-bit BCD bus (HHMMSS); ONE 4-input MUX picks the bus.',
            '#2/#3: in CLOCK/ALARM mode with 24H off, hours go through HOUR12_CONVERTER; a leading 0 is blanked.',
            'Digits are blanked with controlled buffers (a hex display shows nothing when its input floats).',
            '#16: in the last 10 s of the countdown the digits flash.  #20: legend letters.  #22: picture-in-picture.'])
    ins = [('MODE', 2), ('M_CLOCK', 1), ('M_ALARM', 1), ('M_SW', 1), ('M_CD', 1), ('TIME', 24), ('ALM', 24),
           ('SW', 24), ('TENTHS', 4), ('SW_LIVE', 24), ('SW_RUN', 1), ('CD', 24), ('CD_RUN', 1),
           ('CD_PAUSED', 1), ('CD_DONE', 1), ('CD_WARN', 1), ('S_24H', 1), ('HEART', 1), ('BLINK_2HZ', 1)]
    pins(c, ins, [], 3200)
    outs = [('D_H10', 4, None), ('D_H1', 4, None), ('D_M10', 4, None), ('D_M1', 4, None), ('D_S10', 4, None),
            ('D_S1', 4, None), ('D_T', 4, None), ('DP', 1, 'M_SW'), ('COLON', 1, None), ('LEG1', 7, None),
            ('LEG2', 7, None), ('AP', 7, None), ('P1', 4, None), ('P2', 4, None), ('P3', 4, None),
            ('P4', 4, None), ('PIP_COL', 1, 'PIP_ON'), ('PIP_CD', 1, 'CD_ACT'), ('PIP_SW', 1, 'SRC_SW')]
    for i, (l, w, net) in enumerate(outs):
        c.pin_out(l, 3200, 100 + 40 * i, w, net=net)
    # ---- main frame
    c.text(700, 900, 'FRAME SELECT (one MUX)', 12, bold=True)
    c.mux(700, 1000, ['TIME', 'ALM', 'SW', 'CD'], 'MODE', 'FRAME', 24)
    digits_split(c, 900, 1000, 'FRAME', ['F_SU', 'F_ST', 'F_MU', 'F_MT', 'F_HU', 'F_HT'])
    c.text(1300, 900, '12 / 24 HOUR VIEW', 12, bold=True)
    c.sub(h12, 1450, 960, {'HT': 'F_HT', 'HU': 'F_HU', 'T12': 'C_HT', 'U12': 'C_HU', 'PM': 'PM'}, 'TO_12H')
    place(c, 1300, 1100, [('OR', ['M_CLOCK', 'M_ALARM'], 'TIMEMODE'),
                          ('NOT', 'S_24H', 'n24H'),
                          ('AND', ['TIMEMODE', 'n24H'], 'USE12')])
    c.mux(1700, 1100, ['F_HT', 'C_HT'], 'USE12', 'H_T', 4)
    c.mux(1700, 1200, ['F_HU', 'C_HU'], 'USE12', 'H_U', 4)
    bits_split(c, 1300, 1350, 'C_HT', 4, ['CHT0', None, None, None])
    c.text(1900, 900, 'BLANKING (#3 leading zero, #16 last-10-s flash)', 12, bold=True)
    place(c, 1900, 950, [('NOT', 'CHT0', 'nCHT0'),
                         ('AND', ['USE12', 'nCHT0'], 'BLANK10'),
                         ('NOT', 'BLINK_2HZ', 'nBLINK'),
                         ('AND', ['M_CD', 'CD_WARN', 'nBLINK'], 'WARNOFF'),
                         ('NOT', 'WARNOFF', 'ON_ALL'),
                         ('NOR', ['BLANK10', 'WARNOFF'], 'ON_H10')])
    c.text(2400, 900, 'DIGIT OUTPUTS (controlled buffers)', 12, bold=True)
    for i, (src, en, dst) in enumerate([('H_T', 'ON_H10', 'D_H10'), ('H_U', 'ON_ALL', 'D_H1'),
                                        ('F_MT', 'ON_ALL', 'D_M10'), ('F_MU', 'ON_ALL', 'D_M1'),
                                        ('F_ST', 'ON_ALL', 'D_S10'), ('F_SU', 'ON_ALL', 'D_S1'),
                                        ('TENTHS', 'M_SW', 'D_T')]):
        c.buf3(2450, 960 + 60 * i, src, en, dst, 4)
    # ---- colon, A/P digit, legend
    c.text(700, 1500, 'COLON (#23 heartbeat in CLOCK mode)', 12, bold=True)
    place(c, 700, 1520, [('NOT', 'M_CLOCK', 'nM_CLOCK'), ('OR', ['nM_CLOCK', 'HEART'], 'COLON')])
    c.text(1200, 1500, 'A / P DIGIT', 12, bold=True)
    c.mux(1250, 1600, [('const', G['A'], 7), ('const', G['P'], 7)], 'PM', 'APG', 7)
    c.mux(1550, 1600, [('const', 0, 7), 'APG'], 'USE12', 'AP', 7)
    c.text(2000, 1500, 'LEGEND (#20):  CL  AL  St  Cd', 12, bold=True)
    c.mux(2050, 1650, [('const', G['C'], 7), ('const', G['A'], 7), ('const', G['S'], 7), ('const', G['C'], 7)],
          'MODE', 'LEG1', 7)
    c.mux(2450, 1650, [('const', G['L'], 7), ('const', G['L'], 7), ('const', G['t'], 7), ('const', G['d'], 7)],
          'MODE', 'LEG2', 7)
    # ---- picture in picture
    c.text(1200, 1900, 'PICTURE-IN-PICTURE (#22): countdown if active, else stopwatch if running', 12, bold=True)
    place(c, 700, 1950, [('OR', ['CD_RUN', 'CD_PAUSED', 'CD_DONE'], 'CD_ACT'),
                         ('NOT', 'CD_ACT', 'nCD_ACT'),
                         ('AND', ['nCD_ACT', 'SW_RUN'], 'SRC_SW'),
                         ('OR', ['CD_ACT', 'SRC_SW'], 'PIP_ON')])
    c.mux(1100, 2000, ['SW_LIVE', 'CD'], 'CD_ACT', 'PF', 24)
    c.split_bus(1250, 2000, 'PF', 24, [(list(range(0, 16)), 'PF_MS'), (list(range(16, 24)), 'PF_H')])
    c.split_bus(1250, 2150, 'PF', 24, [(list(range(0, 8)), None), (list(range(8, 24)), 'PF_HM')])
    c.comparator(1550, 2100, 'PF_H', ('const', 0, 8), 8, eq='PF_H0')
    c.text(1700, 2200, 'hours = 0 ? show MM:SS : show HH:MM', 12)
    c.mux(1800, 2100, ['PF_HM', 'PF_MS'], 'PF_H0', 'PIP16', 16)
    c.split_bus(1950, 2100, 'PIP16', 16, [([0, 1, 2, 3], 'PIP_D4'), ([4, 5, 6, 7], 'PIP_D3'),
                                          ([8, 9, 10, 11], 'PIP_D2'), ([12, 13, 14, 15], 'PIP_D1')])
    for i, k in enumerate(['1', '2', '3', '4']):
        c.buf3(2450, 2000 + 60 * i, 'PIP_D' + k, 'PIP_ON', 'P' + k, 4)
    return c
