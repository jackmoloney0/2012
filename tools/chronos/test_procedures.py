"""Operating procedures from the user manual, run on CHRONOS_CORE in real Logisim-Evolution 5.0.0.

These vectors use hand-written expectations only (no reference model), so they are an
independent check of the exact button sequences the manual tells the user to perform.

P1  "zero the clock before setting it":  the clock has been running for a few seconds,
    SET is switched on (the seconds freeze, but not at 00), RESET ALL is pressed
    -> 12:00:00 A, still frozen because SET is on; then the +1 keys give 14:23:00
    and switching SET off starts the clock on a full second.
P2  "seconds keys": instead of RESET ALL, the seconds are brought to 00 with the
    seconds +1 keys (units wrap 9 -> 0 without changing the tens).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tv import TV, run, ROOT
from engines import KEYS, SWITCHES
from core import CORE_OUTS
from model import G

VEC = os.path.join(ROOT, 'tests', 'vectors')
CIRC = os.path.join(ROOT, 'CHRONOS.circ')
SEC = 32


def new_tv():
    ins = {'CLK': 1, 'RST': 1}
    ins.update({k: 1 for k in KEYS + SWITCHES})
    return TV(ins, {lbl: w for (lbl, w, _) in CORE_OUTS})


def press(t, key, times=1):
    for _ in range(times):
        t.set(**{key: 1})
        t.tick(2)
        t.set(**{key: 0})
        t.tick(2)


def show(t, h10, h1, m10, m1, s10, s1, **kw):
    t.expect(D_H10=h10, D_H1=h1, D_M10=m10, D_M1=m1, D_S10=s10, D_S1=s1, **kw)


def procedures():
    t = new_tv()
    # ---- P1: SET on after the clock has run, then RESET ALL
    t.note('P1: clock runs ~3 s from power-on')
    t.tick(3 * SEC + 8)
    show(t, 1, 2, 0, 0, 0, 3, AP=G['A'], LED_SET=0)          # 12:00:03 A
    t.set(SW_SET=1)
    t.tick(3)
    t.note('P1: SET on -> seconds freeze at 03 (not 00)')
    show(t, 1, 2, 0, 0, 0, 3, LED_SET=1)
    t.tick(2 * SEC)
    show(t, 1, 2, 0, 0, 0, 3, LED_SET=1)                      # still frozen 2 s later
    t.note('P1: press RESET ALL while SET is on')
    t.set(RST=1)
    t.expect(D_H10=1, D_H1=2, D_M10=0, D_M1=0, D_S10=0, D_S1=0)   # asynchronous: immediate
    t.tick(2)
    t.set(RST=0)
    t.tick(3)
    show(t, 1, 2, 0, 0, 0, 0, AP=G['A'], LED_SET=1, LEG1=G['C'], LEG2=G['L'])
    t.tick(3 * SEC)
    t.note('P1: 3 s later the clock is still 12:00:00 A (SET is on)')
    show(t, 1, 2, 0, 0, 0, 0, AP=G['A'], LED_SET=1)
    t.note('P1: +1 keys -> 14:23:00 shown as " 2:23:00 P"')
    press(t, 'K_H10'); press(t, 'K_H1', 4); press(t, 'K_M10', 2); press(t, 'K_M1', 3)
    show(t, 'Z', 2, 2, 3, 0, 0, AP=G['P'], LED_SET=1, LED_ERR=0)
    t.set(SW_SET=0)
    t.tick(SEC - 2)
    show(t, 'Z', 2, 2, 3, 0, 0, LED_SET=0)                    # not yet a full second
    t.tick(4)
    show(t, 'Z', 2, 2, 3, 0, 1)                               # first second after SET off
    t.tick(SEC * 2)
    show(t, 'Z', 2, 2, 3, 0, 3)
    # ---- P2: zero the seconds with the seconds keys instead
    t.note('P2: SET on again at 14:23:03 + about 0.1 s; seconds keys bring 03 -> 00')
    t.set(SW_SET=1)
    t.tick(3)
    show(t, 'Z', 2, 2, 3, 0, 3, LED_SET=1)
    press(t, 'K_S1', 7)                                       # 3 -> 4 ... 9 -> 0 (no carry)
    show(t, 'Z', 2, 2, 3, 0, 0, LED_SET=1, LED_ERR=0)
    t.set(SW_SET=0)
    t.tick(SEC + 2)
    show(t, 'Z', 2, 2, 3, 0, 1, LED_SET=0)
    return t


def main():
    t = procedures()
    v = t.write(os.path.join(VEC, 'system_procedures.txt'))
    print('  procedures: %d rows, %d clock cycles' % (len(t.rows), t.cycles))
    p, f, _ = run('CHRONOS_CORE', v, CIRC)
    print('TOTAL FAILURES:', f if f >= 0 else 1)
    return f if f >= 0 else 1


if __name__ == '__main__':
    sys.exit(1 if main() else 0)
