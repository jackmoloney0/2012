"""Whole-system tests of CHRONOS_CORE in real Logisim-Evolution 5.0.0.

Every row of every scenario is compared against model.CoreModel (ALL outputs:
digits, legend, A/P, picture-in-picture, every LED).  On top of that, explicit
spec checks (written by hand, independent of the model) are asserted at key moments.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tv import run, ROOT
from test_engines import ModelTV
from model import CoreModel, G, pack
from engines import KEYS, SWITCHES
from core import CORE_OUTS

VEC = os.path.join(ROOT, 'tests', 'vectors')
CIRC = os.path.join(ROOT, 'CHRONOS.circ')
SEC = 32                      # clock cycles per second


def new_tv():
    ins = {'CLK': 1, 'RST': 1}
    ins.update({k: 1 for k in KEYS + SWITCHES})
    outs = {lbl: w for (lbl, w, _) in CORE_OUTS}
    return ModelTV(ins, outs, CoreModel(), list(outs))


def press(t, key, times=1):
    for _ in range(times):
        t.set(**{key: 1})
        t.tick(2)
        t.set(**{key: 0})
        t.tick(2)


def show(t, h10, h1, m10, m1, s10, s1, **kw):
    """Explicit (hand-written) check of the six main digits."""
    t.expect(D_H10=h10, D_H1=h1, D_M10=m10, D_M1=m1, D_S10=s10, D_S1=s1, **kw)


def run_until(t, cond, limit):
    for _ in range(limit):
        if cond(t.model):
            return True
        t.tick(1)
    raise AssertionError('condition not reached')


def clock_time(m):
    d = m.t
    return '%d%d:%d%d:%d%d' % (d[5], d[4], d[3], d[2], d[1], d[0])


# ---------------------------------------------------------------- the demo
def demo():
    t = new_tv()
    m = t.model
    t.note('power-on: 12:00:00 AM in 12-hour mode, CLOCK shown')
    t.tick(4)
    show(t, 1, 2, 0, 0, 0, 0, AP=G['A'], LEG1=G['C'], LEG2=G['L'], LED_CLOCK=1)
    # 1. set the clock to the recording time (14:23:00)
    t.note('STEP 1: SET on, +1 keys -> 14:23:00 (shown as " 2:23:00 P")')
    t.set(SW_SET=1); t.tick(3)
    press(t, 'K_H10'); press(t, 'K_H1', 4); press(t, 'K_M10', 2); press(t, 'K_M1', 3)
    show(t, 'Z', 2, 2, 3, 0, 0, AP=G['P'], LED_SET=1)
    t.set(SW_SET=0)
    t.tick(1)
    t0 = m.n                                  # the clock restarts its second here
    show(t, 'Z', 2, 2, 3, 0, 0)
    # 2. 12h -> 24h -> 12h
    t.note('STEP 2: 24-hour on, then off again')
    t.tick(2 * SEC)
    t.set(SW_24H=1); t.tick(2)
    t.expect(D_H10=1, D_H1=4, AP=0, LED_24H=1)
    t.tick(2 * SEC)
    t.set(SW_24H=0); t.tick(2)
    t.expect(D_H10='Z', D_H1=2, AP=G['P'], LED_24H=0)
    # 3. alarm = start time + 2:30 = 14:25:30
    t.note('STEP 3: ALARM mode, COPY TIME, then adjust to 14:25:30, ALARM ON')
    press(t, 'K_ALARM')
    t.expect(LEG1=G['A'], LEG2=G['L'], LED_ALARM=1)
    press(t, 'K_COPY')
    assert m.a[5] == 1 and m.a[4] == 4 and m.a[3] == 2 and m.a[2] == 3, m.a
    press(t, 'K_M1', 2)                       # 23 -> 25
    press(t, 'K_S10', (3 - m.a[1]) % 6)       # tens of seconds -> 3
    press(t, 'K_S1', (10 - m.a[0]) % 10)      # units of seconds -> 0
    show(t, 'Z', 2, 2, 5, 3, 0, AP=G['P'])    # alarm shows " 2:25:30 P"
    t.set(SW_ARM=1); t.tick(2)
    t.expect(LED_ARMED=1)
    # 4-5. stopwatch: 0 -> 10.0 s, stop
    t.note('STEP 4-5: STOPWATCH mode, START, exactly 10 s, STOP -> 00:00:10.0')
    press(t, 'K_SW')
    show(t, 0, 0, 0, 0, 0, 0, D_T=0, DP=1, LEG1=G['S'], LEG2=G['t'])
    press(t, 'K_SW_SS')
    t.tick(10 * SEC - 4)
    press(t, 'K_SW_SS')
    show(t, 0, 0, 0, 0, 1, 0, D_T=0, LED_SW_RUN=0)
    # 6-8. countdown 00:01:05, start, ~15 s, back to clock
    t.note('STEP 6-8: TIMER mode, set 00:01:05, START, 15 s later back to CLOCK')
    press(t, 'K_CD')
    press(t, 'K_M1'); press(t, 'K_S1', 5)
    show(t, 0, 0, 0, 1, 0, 5, LEG1=G['C'], LEG2=G['d'])
    press(t, 'K_CD_SS')
    t.tick(15 * SEC - 2)
    show(t, 0, 0, 0, 0, 5, 0, LED_CD_RUN=1)     # exactly 15 s gone
    press(t, 'K_CLOCK')
    t.expect(LED_CLOCK=1, PIP_CD=1, PIP_COL=1)
    # 9-11. stay in clock mode; countdown finishes in the background; alarm fires at 14:25:30
    t.note('STEP 9-11: wait in CLOCK mode; countdown ends in the background; alarm at 14:25:30')
    run_until(t, lambda mm: mm.cd.done == 1, 60 * SEC)
    t.tick(1)
    t.expect(P1=0, P2=0, P3=0, P4=0, PIP_CD=1)  # picture-in-picture shows 00:00
    run_until(t, lambda mm: pack(mm.t) == pack(mm.a), 120 * SEC)
    assert clock_time(m) == '14:25:30'
    assert (m.n - t0) // SEC == 150, (m.n - t0)     # 2 min 30 s after the clock was started
    assert m.ringing == 0
    t.tick(1)
    assert m.ringing == 1
    # 12-13. ring ~10 s, dismiss -> countdown DONE must stay
    t.note('STEP 12-13: alarm rings ~10 s, DISMISS - countdown DONE stays lit')
    t.tick(10 * SEC)
    assert m.ringing == 1 and m.cd.done == 1
    press(t, 'K_DISMISS')
    assert m.ringing == 0 and m.cd.done == 1 and m.missed == 0
    # 14-15. back to the timer: it shows 00:00:00 and is done
    t.note('STEP 14-15: TIMER mode shows 00:00:00 and DONE')
    press(t, 'K_CD')
    show(t, 0, 0, 0, 0, 0, 0, LEG1=G['C'], LEG2=G['d'], LED_CD_RUN=0)
    t.tick(SEC)
    assert m.cd.done == 1
    hh, mm_ = clock_time(m)[:2], clock_time(m)[3:5]
    assert (hh, mm_) == ('14', '25'), clock_time(m)
    return t


# ------------------------------------------------------- concurrency matrix
def concurrency():
    t = new_tv()
    m = t.model
    t.tick(3)
    t.note('C1: stopwatch + 2-min countdown + alarm 40 s ahead; switch modes every 3 s for 70 s')
    press(t, 'K_SW'); press(t, 'K_SW_SS')
    sw_start = m.n
    press(t, 'K_CD'); press(t, 'K_M1', 2); press(t, 'K_CD_SS')
    press(t, 'K_ALARM'); press(t, 'K_COPY')
    press(t, 'K_S10', 4)                     # alarm ~40 s ahead
    t.set(SW_ARM=1)
    for i in range(23):
        press(t, ['K_CLOCK', 'K_ALARM', 'K_SW', 'K_CD'][i % 4])
        t.tick(3 * SEC - 4)
    assert m.sw.run == 1 and m.cd.run == 1
    d = m.sw.d                                # T SU ST MU MT HU HT
    sw_secs = ((d[6] * 10 + d[5]) * 3600 + (d[4] * 10 + d[3]) * 60 + d[2] * 10 + d[1]) + d[0] / 10.0
    assert abs(sw_secs - (m.n - sw_start - 2) / float(SEC)) < 0.2, (sw_secs, (m.n - sw_start) / SEC)
    t.note('C2: reset isolation - each RESET / DISMISS only touches its own function')
    press(t, 'K_SW_RST')
    assert m.sw.run == 0 and pack(m.sw.d) == 0 and m.cd.run == 1
    cd_before = pack(m.cd.c)
    press(t, 'K_DISMISS')
    assert m.cd.run == 1 and pack(m.cd.c) <= cd_before
    press(t, 'K_SW_SS')                      # stopwatch again
    press(t, 'K_CD_RST')
    assert m.cd.run == 0 and m.sw.run == 1
    t.note('C3: midnight rollover while stopwatch runs (set 23:59:50, run 20 s)')
    press(t, 'K_CLOCK'); t.set(SW_SET=1); t.tick(2)
    press(t, 'K_H10', 2); press(t, 'K_H1', 3)
    press(t, 'K_M10', (5 - m.t[3]) % 6); press(t, 'K_M1', (9 - m.t[2]) % 10)
    press(t, 'K_S10', (5 - m.t[1]) % 6); press(t, 'K_S1', (10 - m.t[0]) % 10)
    assert clock_time(m) == '23:59:50', clock_time(m)
    t.set(SW_SET=0)
    t.tick(20 * SEC + 2)
    assert clock_time(m) == '00:00:10', clock_time(m)
    assert m.sw.run == 1
    t.note('C4: refused key presses light ERROR for 1 s')
    press(t, 'K_M1')                          # +1 in CLOCK mode without SET
    assert m.err == 1
    t.tick(2 * SEC)
    assert m.err == 0
    press(t, 'K_SW'); press(t, 'K_S1')        # +1 in STOPWATCH mode
    assert m.err == 1
    t.tick(2 * SEC)
    press(t, 'K_CD'); press(t, 'K_CD_SS')     # timer running ...
    press(t, 'K_S1')                          # ... +1 while running is refused
    assert m.err == 1 and m.cd.run == 1
    press(t, 'K_CD_RST'); t.tick(2 * SEC)
    press(t, 'K_M1', 8)                       # wrap the preset 00:02:00 -> 00:00:00
    assert sum(m.cd.p) == 0, m.cd.p
    press(t, 'K_CD_SS')                       # START with nothing to count is refused
    assert m.err == 1 and m.cd.run == 0
    t.tick(2 * SEC)
    press(t, 'K_COPY')                        # COPY outside alarm mode is refused
    assert m.err == 1
    t.tick(2 * SEC)
    t.note('C5: hold-to-repeat: hold +1 (minutes) for 1 s in ALARM mode -> about 5 steps')
    press(t, 'K_ALARM')
    before = m.a[2]
    t.set(K_M1=1); t.tick(SEC); t.set(K_M1=0); t.tick(3)
    steps = (m.a[2] - before) % 10
    assert 4 <= steps <= 6, (before, m.a[2])
    t.note('C6: split while counting, mode switches during the split')
    press(t, 'K_SW'); press(t, 'K_SW_SPLIT')
    held = m.sw.reg
    press(t, 'K_CLOCK'); t.tick(3 * SEC); press(t, 'K_SW')
    assert m.sw.hold == 1 and m.sw.reg == held and m.sw.live28() != held
    press(t, 'K_SW_SPLIT')
    t.note('C7: alarm suppressed while clock SET is on; disarmed alarm stays silent')
    press(t, 'K_ALARM'); press(t, 'K_COPY')
    assert m.a[1] < 5, m.a
    press(t, 'K_S10', 1)                      # alarm ~10 s ahead
    t.set(SW_SET=1); t.tick(SEC)
    t.set(SW_SET=0)
    run_until(t, lambda mm: pack(mm.t) == pack(mm.a), 30 * SEC)
    t.tick(2)
    assert m.ringing == 1
    t.set(SW_ARM=0); t.tick(2)
    assert m.ringing == 0
    t.tick(SEC)
    return t


SCENARIOS = [('demo', demo), ('concurrency', concurrency)]


def main(only=None):
    fails = 0
    for name, fn in SCENARIOS:
        if only and name not in only:
            continue
        t = fn()
        v = t.write(os.path.join(VEC, 'system_%s.txt' % name))
        print('  %s: %d rows, %d clock cycles (%.0f s of simulated time)' % (name, len(t.rows), t.model.n,
                                                                          t.model.n / SEC))
        p, f, _ = run('CHRONOS_CORE', v, CIRC)
        fails += f if f >= 0 else 1
    print('TOTAL FAILURES:', fails)
    return fails


if __name__ == '__main__':
    sys.exit(1 if main(sys.argv[1:]) else 0)
