"""Logisim tests for HOUR12_CONVERTER (all 24 hours) and ALERT_FLASHER."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tv import TV, run, ROOT

VEC = os.path.join(ROOT, 'tests', 'vectors')
CIRC = os.path.join(ROOT, 'CHRONOS.circ')


def to12(h):
    pm = int(h >= 12)
    h12 = h % 12 or 12
    return h12 // 10, h12 % 10, pm


def t_hour12():
    t = TV({'HT': 4, 'HU': 4}, {'T12': 4, 'U12': 4, 'PM': 1}, clk='none')
    for h in range(24):
        t.set(HT=h // 10, HU=h % 10)
        a, b, pm = to12(h)
        t.expect(T12=a, U12=b, PM=pm)
    return t


def t_flasher():
    t = TV({'RINGING': 1, 'CD_DONE': 1, 'BLINK_2HZ': 1, 'BLINK_4HZ': 1}, {'LED_RING': 1, 'LED_DONE': 1}, clk='none')
    for r in (0, 1):
        for d in (0, 1):
            for b2 in (0, 1):
                for b4 in (0, 1):
                    t.set(RINGING=r, CD_DONE=d, BLINK_2HZ=b2, BLINK_4HZ=b4)
                    t.expect(LED_RING=r & b2, LED_DONE=d & b4)
    return t


if __name__ == '__main__' and 'display' not in sys.argv:
    f = 0
    f += max(run('HOUR12_CONVERTER', t_hour12().write(os.path.join(VEC, 'block_HOUR12.txt')), CIRC)[1], 0)
    f += max(run('ALERT_FLASHER', t_flasher().write(os.path.join(VEC, 'block_FLASHER.txt')), CIRC)[1], 0)
    print('TOTAL FAILURES:', f)
    sys.exit(1 if f else 0)


G = {'A': 0x77, 'C': 0x39, 'L': 0x38, 'S': 0x6D, 't': 0x78, 'd': 0x5E, 'P': 0x73}


def t_display():
    ins = {'MODE': 2, 'M_CLOCK': 1, 'M_ALARM': 1, 'M_SW': 1, 'M_CD': 1, 'TIME': 24, 'ALM': 24, 'SW': 24,
           'TENTHS': 4, 'SW_LIVE': 24, 'SW_RUN': 1, 'CD': 24, 'CD_RUN': 1, 'CD_PAUSED': 1, 'CD_DONE': 1,
           'CD_WARN': 1, 'S_24H': 1, 'HEART': 1, 'BLINK_2HZ': 1}
    outs = {'D_H10': 4, 'D_H1': 4, 'D_M10': 4, 'D_M1': 4, 'D_S10': 4, 'D_S1': 4, 'D_T': 4, 'DP': 1, 'COLON': 1,
            'LEG1': 7, 'LEG2': 7, 'AP': 7, 'P1': 4, 'P2': 4, 'P3': 4, 'P4': 4, 'PIP_COL': 1, 'PIP_CD': 1,
            'PIP_SW': 1}
    t = TV(ins, outs, clk='none')

    def mode(m):
        t.set(MODE=m, M_CLOCK=int(m == 0), M_ALARM=int(m == 1), M_SW=int(m == 2), M_CD=int(m == 3))

    def digits(h10, h1, m10, m1, s10, s1, **kw):
        t.expect(D_H10=h10, D_H1=h1, D_M10=m10, D_M1=m1, D_S10=s10, D_S1=s1, **kw)

    mode(0)
    t.set(TIME=0x143059, BLINK_2HZ=1, HEART=1)
    digits('Z', 2, 3, 0, 5, 9, AP=G['P'], LEG1=G['C'], LEG2=G['L'], D_T='Z', DP=0, COLON=1)   # 2 PM, blanked 0
    t.set(HEART=0); t.expect(COLON=0)                       # heartbeat colon
    t.set(S_24H=1); digits(1, 4, 3, 0, 5, 9, AP=0)          # 24-hour view
    t.set(S_24H=0, TIME=0x000000); digits(1, 2, 0, 0, 0, 0, AP=G['A'])   # midnight = 12 AM
    t.set(TIME=0x123000); digits(1, 2, 3, 0, 0, 0, AP=G['P'])          # noon = 12 PM
    t.set(TIME=0x093000); digits('Z', 9, 3, 0, 0, 0, AP=G['A'])
    mode(1)
    t.set(ALM=0x221500); digits(1, 0, 1, 5, 0, 0, AP=G['P'], LEG1=G['A'], LEG2=G['L'], COLON=1)  # 10 PM
    mode(2)
    t.set(SW=0x000123, TENTHS=7); digits(0, 0, 0, 1, 2, 3, D_T=7, DP=1, AP=0, LEG1=G['S'], LEG2=G['t'])
    mode(3)
    t.set(CD=0x000105); digits(0, 0, 0, 1, 0, 5, D_T='Z', DP=0, LEG1=G['C'], LEG2=G['d'])
    t.set(CD_WARN=1, BLINK_2HZ=1); digits(0, 0, 0, 1, 0, 5)      # last 10 s: on half the time
    t.set(BLINK_2HZ=0); digits('Z', 'Z', 'Z', 'Z', 'Z', 'Z')     # ... off the other half
    t.set(CD_WARN=0)
    # picture-in-picture
    mode(0)
    t.set(CD_RUN=1, CD=0x000050); t.expect(P1=0, P2=0, P3=5, P4=0, PIP_COL=1, PIP_CD=1, PIP_SW=0)
    t.set(CD=0x012345); t.expect(P1=0, P2=1, P3=2, P4=3)        # over an hour: HH:MM
    t.set(CD_RUN=0, CD_DONE=1, CD=0); t.expect(P1=0, P2=0, P3=0, P4=0, PIP_CD=1)
    t.set(CD_DONE=0, SW_RUN=1, SW_LIVE=0x000210); t.expect(P1=0, P2=2, P3=1, P4=0, PIP_CD=0, PIP_SW=1)
    t.set(SW_RUN=0); t.expect(P1='Z', P2='Z', P3='Z', P4='Z', PIP_COL=0, PIP_SW=0)
    return t


if __name__ == '__main__' and 'display' in sys.argv:
    f = run('DISPLAY_CONTROLLER', t_display().write(os.path.join(VEC, 'block_DISPLAY.txt')), CIRC)[1]
    sys.exit(1 if f else 0)
