"""The "manual check with the poke tool" tables of the build guides, as Logisim test vectors.

Each function mirrors one table row by row (same actions, same expected values), so the
tables printed in the guides are checked by real Logisim-Evolution 5.0.0 runs on CHRONOS.circ.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tv import TV, run, ROOT
from engines import KEYS, SWITCHES

VEC = os.path.join(ROOT, 'tests', 'vectors')
CIRC = os.path.join(ROOT, 'CHRONOS.circ')
UP = ['H10', 'H1', 'M10', 'M1', 'S10', 'S1']


def counter(name, n, down):
    c = 'BO' if down else 'CO'
    t = TV({'CLK': 1, 'EN': 1, 'RST': 1, 'LOAD': 1, 'D': 4}, {'Q': 4, c: 1})
    last = 0 if down else n - 1
    t.set(EN=1)                                               # 1
    t.expect(Q=0, **{c: int(down)})
    q = 0
    for k in (1, 2, 3):                                       # 2
        t.tick(1)
        q = (-k if down else k) % n
        t.expect(Q=q)
    while q != last:                                          # 3
        t.tick(1)
        q = (q - 1 if down else q + 1) % n
    t.expect(Q=last, **{c: 1})
    t.tick(1)                                                 # 4
    q = (n - 1) if down else 0
    t.expect(Q=q, **{c: 0})
    t.set(EN=0)                                               # 5
    t.tick(3)
    t.expect(Q=q, **{c: 0})
    d = min(5, n - 1)                                         # 6
    t.set(LOAD=1, D=d)
    t.tick(1)
    t.set(LOAD=0)
    t.expect(Q=d)
    t.set(RST=1)                                              # 7
    t.expect(Q=0)
    t.set(RST=0)
    t.expect(Q=0)
    return t


def mod32():
    t = TV({'CLK': 1, 'EN': 1, 'RST': 1, 'CLR': 1}, {'Q': 5, 'CO': 1})
    t.set(EN=1)
    t.tick(31)
    t.expect(Q=31, CO=1)                                      # 1
    t.tick(1)
    t.expect(Q=0, CO=0)                                       # 2
    t.tick(5)
    t.expect(Q=5)
    t.set(CLR=1)
    t.tick(1)
    t.expect(Q=0)                                             # 3
    t.set(CLR=0)
    t.tick(31)
    t.expect(Q=31, CO=1)
    t.set(EN=0)
    t.expect(CO=0)                                            # 4
    t.tick(2)
    t.expect(Q=31, CO=0)
    return t


def key_sync():
    t = TV({'CLK': 1, 'RST': 1, 'BTN': 1}, {'S': 1, 'P': 1})
    t.tick(2)
    t.expect(S=0, P=0)
    t.set(BTN=1)
    t.tick(1)
    t.expect(S=1, P=1)
    t.tick(1)
    t.expect(S=1, P=0)
    t.set(BTN=0)
    t.tick(1)
    t.expect(S=0, P=0)
    return t


def timebase():
    t = TV({'CLK': 1, 'RST': 1}, {'BLINK_2HZ': 1, 'BLINK_4HZ': 1, 'CE_8HZ': 1})
    t.expect(BLINK_2HZ=1, BLINK_4HZ=1, CE_8HZ=0)
    t.tick(3)
    t.expect(CE_8HZ=1)
    t.tick(1)
    t.expect(CE_8HZ=0, BLINK_4HZ=0)
    t.tick(4)
    t.expect(BLINK_2HZ=0, BLINK_4HZ=1)
    return t


def input_conditioner():
    ins = {'CLK': 1, 'RST': 1, 'CE_8HZ': 1}
    ins.update({k: 1 for k in KEYS + SWITCHES})
    outs = {'UP_' + k: 1 for k in UP}
    outs.update({k: 1 for k in ['P_CLOCK', 'P_ALARM', 'P_SW', 'P_CD', 'P_COPY', 'P_DISMISS', 'P_SW_SS',
                                'P_SW_SPLIT', 'P_SW_RST', 'P_CD_SS', 'P_CD_RST', 'S_24H', 'S_SET', 'S_ARM']})
    t = TV(ins, outs)
    t.set(K_DISMISS=1)
    t.tick(1)
    t.expect(P_DISMISS=1)
    t.tick(1)
    t.expect(P_DISMISS=0)
    t.set(K_DISMISS=0, SW_SET=1)
    t.tick(1)
    t.expect(S_SET=1)
    t.set(K_M1=1)
    t.tick(1)
    t.expect(UP_M1=1)
    t.tick(1)
    t.expect(UP_M1=0)
    return t


def mode_control():
    t = TV({'CLK': 1, 'RST': 1, 'P_CLOCK': 1, 'P_ALARM': 1, 'P_SW': 1, 'P_CD': 1},
           {'MODE': 2, 'M_CLOCK': 1, 'M_ALARM': 1, 'M_SW': 1, 'M_CD': 1})
    t.expect(MODE=0, M_CLOCK=1)
    t.pulse('P_SW', gap=0)
    t.expect(MODE=2, M_SW=1)
    t.pulse('P_SW', gap=0)
    t.expect(MODE=2, M_SW=1)
    t.pulse('P_CD', gap=0)
    t.expect(MODE=3, M_CD=1)
    return t


def key_router():
    ins = {'UP_' + k: 1 for k in UP}
    ins.update({'P_COPY': 1, 'M_CLOCK': 1, 'M_ALARM': 1, 'M_SW': 1, 'M_CD': 1, 'S_SET': 1, 'CD_IDLE': 1})
    outs = {p + k: 1 for p in ('UPC_', 'UPA_', 'UPT_') for k in UP}
    outs.update({'COPY_A': 1, 'ERR_KEY': 1})
    t = TV(ins, outs, clk='none')
    t.set(M_CLOCK=1, S_SET=0, UP_M1=1)
    t.expect(UPC_M1=0, ERR_KEY=1)
    t.set(S_SET=1)
    t.expect(UPC_M1=1, ERR_KEY=0)
    t.set(M_CLOCK=0, M_SW=1)
    t.expect(ERR_KEY=1, **{p + k: 0 for p in ('UPC_', 'UPA_', 'UPT_') for k in UP})
    t.set(M_SW=0, M_ALARM=1, UP_M1=0, P_COPY=1)
    t.expect(COPY_A=1, ERR_KEY=0)
    return t


def error_light():
    t = TV({'CLK': 1, 'RST': 1, 'ERR_KEY': 1, 'ERR_CD': 1}, {'ERR_LED': 1})
    t.pulse('ERR_KEY', gap=0)
    t.expect(ERR_LED=1)
    t.tick(31)
    t.expect(ERR_LED=1)
    t.tick(1)
    t.expect(ERR_LED=0)
    return t


def clock_engine():
    ins = {'CLK': 1, 'RST': 1, 'SET': 1}
    ins.update({'UPC_' + k: 1 for k in UP})
    t = TV(ins, {'TIME': 24, 'TICK': 1, 'HEART': 1})
    t.tick(31)
    t.expect(TICK=1, TIME=0)
    t.tick(1)
    t.expect(TIME=0x000001)
    t.set(SET=1)
    t.pulse('UPC_H10', 2)
    t.pulse('UPC_H1', 3)
    t.expect(TIME=0x230001)
    t.pulse('UPC_H1')
    t.expect(TIME=0x200001)
    t.set(SET=0)
    t.tick(32)
    t.expect(TIME=0x200002)
    return t


def alarm_engine():
    ins = {'CLK': 1, 'RST': 1, 'TIME': 24, 'TICK': 1, 'SET': 1, 'ARM': 1, 'DISMISS': 1, 'COPY_A': 1}
    ins.update({'UPA_' + k: 1 for k in UP})
    t = TV(ins, {'ALM': 24, 'RINGING': 1, 'MISSED': 1})
    t.pulse('UPA_H1')
    t.expect(ALM=0x010000)
    t.set(TIME=0x010000, ARM=1)
    t.tick(1)
    t.expect(RINGING=1)
    t.pulse('DISMISS', gap=0)
    t.expect(RINGING=0, MISSED=0)
    t.tick(10)
    t.expect(RINGING=0)
    return t


def stopwatch_engine():
    t = TV({'CLK': 1, 'RST': 1, 'SS': 1, 'SPLIT': 1, 'RESET': 1},
           {'SW': 24, 'TENTHS': 4, 'LIVE': 24, 'RUN': 1, 'HOLD': 1})
    t.pulse('SS', gap=0)
    t.tick(32)
    t.expect(RUN=1, SW=0x000001, TENTHS=0)
    t.pulse('SPLIT', gap=0)
    t.tick(64)
    t.expect(HOLD=1, SW=0x000001, TENTHS=0, LIVE=0x000003)
    t.pulse('SPLIT', gap=0)
    t.expect(HOLD=0, SW=0x000003)
    t.pulse('RESET', gap=0)
    t.expect(RUN=0, SW=0, TENTHS=0)
    return t


def countdown_engine():
    ins = {'CLK': 1, 'RST': 1, 'SS': 1, 'RESET': 1}
    ins.update({'UPT_' + k: 1 for k in UP})
    t = TV(ins, {'CD': 24, 'RUN': 1, 'PAUSED': 1, 'DONE': 1, 'IDLE': 1, 'WARN': 1, 'ERR_CD': 1})
    t.pulse('UPT_S1', 3, gap=0)
    t.tick(1)
    t.expect(CD=0x000003, IDLE=1)
    t.pulse('SS', gap=0)
    t.expect(RUN=1)
    for v in (2, 1, 0):
        t.tick(32)
        t.expect(CD=v, RUN=1)
    t.tick(1)
    t.expect(CD=0, DONE=1, RUN=0)
    t.tick(40)
    t.expect(CD=0, DONE=1)
    t.pulse('RESET', gap=0)
    t.expect(DONE=0, IDLE=1, CD=0x000003)
    return t


def hour12():
    t = TV({'HT': 4, 'HU': 4}, {'T12': 4, 'U12': 4, 'PM': 1}, clk='none')
    for ht, hu, a, b, pm in ((0, 0, 1, 2, 0), (1, 3, 0, 1, 1), (2, 1, 0, 9, 1), (2, 3, 1, 1, 1)):
        t.set(HT=ht, HU=hu)
        t.expect(T12=a, U12=b, PM=pm)
    return t


def flasher():
    t = TV({'RINGING': 1, 'CD_DONE': 1, 'BLINK_2HZ': 1, 'BLINK_4HZ': 1}, {'LED_RING': 1, 'LED_DONE': 1}, clk='none')
    t.set(RINGING=1, BLINK_2HZ=1)
    t.expect(LED_RING=1)
    t.set(BLINK_2HZ=0)
    t.expect(LED_RING=0)
    return t


def display():
    ins = {'MODE': 2, 'M_CLOCK': 1, 'M_ALARM': 1, 'M_SW': 1, 'M_CD': 1, 'TIME': 24, 'ALM': 24, 'SW': 24,
           'TENTHS': 4, 'SW_LIVE': 24, 'SW_RUN': 1, 'CD': 24, 'CD_RUN': 1, 'CD_PAUSED': 1, 'CD_DONE': 1,
           'CD_WARN': 1, 'S_24H': 1, 'HEART': 1, 'BLINK_2HZ': 1}
    outs = {'D_H10': 4, 'D_H1': 4, 'D_M10': 4, 'D_M1': 4, 'D_S10': 4, 'D_S1': 4, 'D_T': 4, 'DP': 1, 'COLON': 1,
            'LEG1': 7, 'LEG2': 7, 'AP': 7, 'P1': 4, 'P2': 4, 'P3': 4, 'P4': 4, 'PIP_COL': 1, 'PIP_CD': 1,
            'PIP_SW': 1}
    t = TV(ins, outs, clk='none')
    t.set(MODE=0, M_CLOCK=1, TIME=0x143059, HEART=1, BLINK_2HZ=1)
    t.expect(D_H10='Z', D_H1=2, AP=0x73, LEG1=0x39, LEG2=0x38)
    t.set(S_24H=1)
    t.expect(D_H10=1, D_H1=4, AP=0)
    t.set(MODE=2, M_CLOCK=0, M_SW=1, TENTHS=7)
    t.expect(D_T=7, DP=1, LEG1=0x6D, LEG2=0x78)
    return t


TESTS = [('MOD10_Counter', lambda: counter('MOD10_Counter', 10, False)),
         ('MOD6_Counter', lambda: counter('MOD6_Counter', 6, False)),
         ('MOD3_Counter', lambda: counter('MOD3_Counter', 3, False)),
         ('MOD10_Down', lambda: counter('MOD10_Down', 10, True)),
         ('MOD6_Down', lambda: counter('MOD6_Down', 6, True)),
         ('MOD32_Prescaler', mod32), ('KEY_SYNC', key_sync), ('TIMEBASE', timebase),
         ('INPUT_CONDITIONER', input_conditioner), ('MODE_CONTROL', mode_control), ('KEY_ROUTER', key_router),
         ('ERROR_LIGHT', error_light), ('CLOCK_ENGINE', clock_engine), ('ALARM_ENGINE', alarm_engine),
         ('STOPWATCH_ENGINE', stopwatch_engine), ('COUNTDOWN_ENGINE', countdown_engine),
         ('HOUR12_CONVERTER', hour12), ('ALERT_FLASHER', flasher), ('DISPLAY_CONTROLLER', display)]


def main(only=None):
    fails = 0
    for name, fn in TESTS:
        if only and name not in only:
            continue
        v = fn().write(os.path.join(VEC, 'manual_%s.txt' % name))
        p, f, _ = run(name, v, CIRC)
        fails += f if f >= 0 else 1
    print('TOTAL FAILURES:', fails)
    return fails


if __name__ == '__main__':
    sys.exit(1 if main(sys.argv[1:]) else 0)
