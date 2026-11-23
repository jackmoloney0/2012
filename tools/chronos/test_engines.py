"""Logisim test vectors for every CHRONOS block (run in real Logisim-Evolution 5.0.0)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from circ import write_project
from tv import TV, run, ROOT
import cells, engines

VEC = os.path.join(ROOT, 'tests', 'vectors')
UP = engines.UPKEYS


def bcd(*d):
    v = 0
    for x in d:
        v = v * 16 + x
    return v


class ModelTV(TV):
    """TV whose expected outputs come from a Python model on EVERY row."""
    def __init__(self, ins, outs, model, check):
        super().__init__(ins, outs)
        self.model, self.check = model, check

    def _exp(self):
        o = self.model.comb(self.cur)
        return {k: o[k] for k in self.check}

    def set(self, **kw):
        for k, v in kw.items():
            self.cur[k] = v
        self._row(self._exp())

    def tick(self, n=1, exp=None):
        for _ in range(n):
            self.model.edge(self.cur)
            self.cur['CLK'] = 1
            self._row(self._exp())
            self.cur['CLK'] = 0
            self._row(self._exp())


# ------------------------------------------------------------------ TIMEBASE
def t_timebase():
    t = TV({'CLK': 1, 'RST': 1}, {'BLINK_2HZ': 1, 'BLINK_4HZ': 1, 'CE_8HZ': 1})
    for k in range(80):
        q = k % 32
        exp = {'BLINK_2HZ': int(not (q >> 3) & 1), 'BLINK_4HZ': int(not (q >> 2) & 1), 'CE_8HZ': int(q & 3 == 3)}
        if k == 0:
            t.expect(**exp)
        else:
            t.tick(1, exp=exp)
    return t


# --------------------------------------------------------- INPUT_CONDITIONER
class CondModel:
    def __init__(self):
        self.S = {}
        self.PREV = {}
        self.h = 0

    def comb(self, i):
        out = {}
        hq2 = self.h >= 4
        for k in engines.KEYS + engines.SWITCHES:
            s, p = self.S.get(k, 0), self.PREV.get(k, 0)
            name = k[2:] if k.startswith('K_') else k[3:]
            edge = s and not p
            if k in engines.SWITCHES:
                out['S_' + name] = s
            elif name in UP:
                out['UP_' + name] = int(bool(edge or (s and hq2 and i['CE_8HZ'])))
            else:
                out['P_' + name] = int(bool(edge))
        return out

    def edge(self, i):
        any_held = any(self.S.get('K_' + k, 0) for k in UP)
        if not any_held:
            self.h = 0
        elif i['CE_8HZ'] and self.h < 4:
            self.h += 1
        for k in engines.KEYS + engines.SWITCHES:
            self.PREV[k] = self.S.get(k, 0)
            self.S[k] = i[k]


def t_input():
    ins = {'CLK': 1, 'RST': 1, 'CE_8HZ': 1}
    ins.update({k: 1 for k in engines.KEYS + engines.SWITCHES})
    outs = {'UP_' + k: 1 for k in UP}
    outs.update({k: 1 for k in ['P_CLOCK', 'P_ALARM', 'P_SW', 'P_CD', 'P_COPY', 'P_DISMISS', 'P_SW_SS',
                                'P_SW_SPLIT', 'P_SW_RST', 'P_CD_SS', 'P_CD_RST', 'S_24H', 'S_SET', 'S_ARM']})
    t = ModelTV(ins, outs, CondModel(), list(outs))

    def run_cycles(n):
        for _ in range(n):
            t.set(CE_8HZ=int(t.cycles % 4 == 3))   # CE changes only while CLK is low
            t.tick(1)

    run_cycles(3)
    for k in engines.KEYS:                       # every key: short press
        t.set(**{k: 1}); run_cycles(3); t.set(**{k: 0}); run_cycles(2)
    for k in engines.SWITCHES:
        t.set(**{k: 1}); run_cycles(2)
    t.set(K_M1=1); run_cycles(40); t.set(K_M1=0); run_cycles(6)     # hold -> repeat
    t.set(K_H10=1); run_cycles(3); t.set(K_S1=1); run_cycles(30)    # two held keys
    t.set(K_H10=0, K_S1=0); run_cycles(8)
    for k in engines.SWITCHES:
        t.set(**{k: 0}); run_cycles(2)
    return t


# -------------------------------------------------------------- MODE_CONTROL
def t_mode():
    t = TV({'CLK': 1, 'RST': 1, 'P_CLOCK': 1, 'P_ALARM': 1, 'P_SW': 1, 'P_CD': 1},
           {'MODE': 2, 'M_CLOCK': 1, 'M_ALARM': 1, 'M_SW': 1, 'M_CD': 1})
    t.expect(MODE=0, M_CLOCK=1, M_ALARM=0, M_SW=0, M_CD=0)
    for key, m in [('P_ALARM', 1), ('P_SW', 2), ('P_CD', 3), ('P_ALARM', 1), ('P_CD', 3), ('P_CLOCK', 0),
                   ('P_SW', 2), ('P_SW', 2), ('P_CLOCK', 0)]:
        t.pulse(key, gap=2)
        t.expect(MODE=m, M_CLOCK=int(m == 0), M_ALARM=int(m == 1), M_SW=int(m == 2), M_CD=int(m == 3))
    return t


# ---------------------------------------------------------------- KEY_ROUTER
def t_router():
    ins = {'UP_' + k: 1 for k in UP}
    ins.update({'P_COPY': 1, 'M_CLOCK': 1, 'M_ALARM': 1, 'M_SW': 1, 'M_CD': 1, 'S_SET': 1, 'CD_IDLE': 1})
    outs = {p + k: 1 for p in ('UPC_', 'UPA_', 'UPT_') for k in UP}
    outs.update({'COPY_A': 1, 'ERR_KEY': 1})
    t = TV(ins, outs, clk='none')
    modes = [('M_CLOCK', 0, 0), ('M_CLOCK', 1, 0), ('M_ALARM', 0, 0), ('M_SW', 1, 1), ('M_CD', 0, 1),
             ('M_CD', 0, 0)]
    for mode, sset, idle in modes:
        for key in UP + ['COPY']:
            setv = {m: int(m == mode) for m in ('M_CLOCK', 'M_ALARM', 'M_SW', 'M_CD')}
            setv.update({'S_SET': sset, 'CD_IDLE': idle})
            setv.update({'UP_' + k: int(k == key) for k in UP})
            setv['P_COPY'] = int(key == 'COPY')
            t.set(**setv)
            clk_ok = mode == 'M_CLOCK' and sset
            alm_ok = mode == 'M_ALARM'
            cd_ok = mode == 'M_CD' and idle
            exp = {}
            for k in UP:
                exp['UPC_' + k] = int(key == k and clk_ok)
                exp['UPA_' + k] = int(key == k and alm_ok)
                exp['UPT_' + k] = int(key == k and cd_ok)
            exp['COPY_A'] = int(key == 'COPY' and alm_ok)
            exp['ERR_KEY'] = int((key == 'COPY' and not alm_ok) or (key != 'COPY' and not (clk_ok or alm_ok or cd_ok)))
            t.expect(**exp)
    return t


# --------------------------------------------------------------- ERROR_LIGHT
def t_error():
    t = TV({'CLK': 1, 'RST': 1, 'ERR_KEY': 1, 'ERR_CD': 1}, {'ERR_LED': 1})
    t.tick(3, exp={'ERR_LED': 0})
    for src in ('ERR_KEY', 'ERR_CD'):
        t.pulse(src, gap=0)
        t.expect(ERR_LED=1)
        t.tick(31, exp={'ERR_LED': 1})              # on for exactly 32 cycles = 1 s
        t.tick(1, exp={'ERR_LED': 0})
        t.tick(5, exp={'ERR_LED': 0})
    t.pulse('ERR_KEY', gap=0); t.tick(20); t.pulse('ERR_KEY', gap=0)   # a 2nd error restarts the second
    t.tick(30, exp={'ERR_LED': 1}); t.tick(2, exp={'ERR_LED': 0})
    return t


# -------------------------------------------------------------- CLOCK_ENGINE
def t_clock():
    ins = {'CLK': 1, 'RST': 1, 'SET': 1}
    ins.update({'UPC_' + k: 1 for k in UP})
    t = TV(ins, {'TIME': 24, 'TICK': 1, 'HEART': 1})
    t.expect(TIME=0, HEART=1, TICK=0)
    t.tick(16, exp={'HEART': 0})
    t.tick(15, exp={'TIME': 0, 'TICK': 1})          # 31 clocks: TICK is high for this one cycle
    t.tick(1, exp={'TIME': 1, 'TICK': 0, 'HEART': 1})
    t.tick(32 * 5, exp={'TIME': 6})
    t.set(SET=1)
    t.tick(1, exp={'TIME': 6, 'HEART': 1})
    t.tick(70, exp={'TIME': 6, 'TICK': 0})            # frozen while SET
    t.pulse('UPC_S1', 3); t.expect(TIME=9)
    t.pulse('UPC_S1'); t.expect(TIME=0)               # 9 -> 0, NO carry into tens while setting
    t.pulse('UPC_H10', 2); t.pulse('UPC_H1', 3)
    t.pulse('UPC_M10', 5); t.pulse('UPC_M1', 9); t.pulse('UPC_S10', 5); t.pulse('UPC_S1', 9)
    t.expect(TIME=bcd(2, 3, 5, 9, 5, 9))
    t.pulse('UPC_H1'); t.expect(TIME=bcd(2, 0, 5, 9, 5, 9))      # 23 -> 20 (never 24)
    t.pulse('UPC_H1', 3); t.expect(TIME=bcd(2, 3, 5, 9, 5, 9))
    t.set(SET=0)
    t.tick(31, exp={'TIME': bcd(2, 3, 5, 9, 5, 9), 'TICK': 1})   # the first second is a FULL second
    t.tick(1, exp={'TIME': 0})                                    # midnight rollover
    t.set(SET=1)
    t.pulse('UPC_H1', 5); t.pulse('UPC_H10'); t.expect(TIME=bcd(1, 5, 0, 0, 0, 0))
    t.pulse('UPC_H10'); t.expect(TIME=bcd(2, 0, 0, 0, 0, 0))     # 15 -> 20, not 25
    t.pulse('UPC_H10'); t.expect(TIME=0)                         # 2 -> 0
    t.pulse('UPC_H1', 9); t.pulse('UPC_M10', 5); t.pulse('UPC_M1', 9); t.pulse('UPC_S10', 5); t.pulse('UPC_S1', 9)
    t.set(SET=0); t.tick(32, exp={'TIME': bcd(1, 0, 0, 0, 0, 0)})  # 09:59:59 -> 10:00:00
    t.set(SET=1); t.pulse('UPC_H1', 9); t.pulse('UPC_M10', 5); t.pulse('UPC_M1', 9)
    t.pulse('UPC_S10', 5); t.pulse('UPC_S1', 9)
    t.set(SET=0); t.tick(32, exp={'TIME': bcd(2, 0, 0, 0, 0, 0)})  # 19:59:59 -> 20:00:00
    t.tick(32 * 61, exp={'TIME': bcd(2, 0, 0, 1, 0, 1)})          # 61 s later: 20:01:01
    return t


# -------------------------------------------------------------- ALARM_ENGINE
def t_alarm():
    ins = {'CLK': 1, 'RST': 1, 'TIME': 24, 'TICK': 1, 'SET': 1, 'ARM': 1, 'DISMISS': 1, 'COPY_A': 1}
    ins.update({'UPA_' + k: 1 for k in UP})
    t = TV(ins, {'ALM': 24, 'RINGING': 1, 'MISSED': 1})
    t.expect(ALM=0, RINGING=0, MISSED=0)
    t.pulse('UPA_H10'); t.pulse('UPA_H1', 2); t.pulse('UPA_M10', 3); t.pulse('UPA_M1', 4)
    t.expect(ALM=bcd(1, 2, 3, 4, 0, 0))
    t.pulse('UPA_H10'); t.expect(ALM=bcd(2, 2, 3, 4, 0, 0))
    t.pulse('UPA_H1'); t.expect(ALM=bcd(2, 3, 3, 4, 0, 0))
    t.pulse('UPA_H1'); t.expect(ALM=bcd(2, 0, 3, 4, 0, 0))      # never 24
    t.set(TIME=bcd(0, 7, 1, 5, 3, 0))
    t.pulse('COPY_A'); t.expect(ALM=bcd(0, 7, 1, 5, 3, 0))     # copy current time (#11)
    t.set(TIME=bcd(1, 8, 4, 6, 5, 9)); t.pulse('COPY_A'); t.expect(ALM=bcd(1, 8, 4, 6, 5, 9))
    t.pulse('UPA_H10'); t.expect(ALM=bcd(2, 0, 4, 6, 5, 9))     # 18 -> 2x with units>=4 -> 20
    t.set(TIME=bcd(0, 7, 1, 5, 3, 0)); t.pulse('COPY_A')
    # --- trigger, 30 s timeout, no re-trigger, missed light
    t.set(ARM=1, TIME=bcd(0, 7, 1, 5, 2, 9)); t.tick(3, exp={'RINGING': 0})
    t.set(TIME=bcd(0, 7, 1, 5, 3, 0)); t.tick(1, exp={'RINGING': 1})
    for i in range(29):
        t.pulse('TICK', gap=3)
    t.expect(RINGING=1, MISSED=0)
    t.pulse('TICK', gap=0); t.expect(RINGING=0, MISSED=1)        # exactly 30 clock seconds
    t.tick(10, exp={'RINGING': 0, 'MISSED': 1})                  # clock still on alarm time: no re-trigger
    t.pulse('DISMISS'); t.expect(MISSED=0, RINGING=0)
    # --- manual dismiss
    t.set(TIME=bcd(0, 7, 1, 5, 3, 1)); t.tick(2)
    t.set(TIME=bcd(0, 7, 1, 5, 3, 0)); t.tick(1, exp={'RINGING': 1})
    t.pulse('TICK', 5, gap=2)
    t.pulse('DISMISS', gap=0); t.expect(RINGING=0, MISSED=0)
    t.tick(5, exp={'RINGING': 0})
    # --- ARM off stops ringing; disarmed alarm does not ring
    t.set(TIME=bcd(0, 7, 1, 5, 3, 1)); t.tick(2); t.set(TIME=bcd(0, 7, 1, 5, 3, 0)); t.tick(1, exp={'RINGING': 1})
    t.set(ARM=0); t.tick(1, exp={'RINGING': 0})
    t.set(TIME=bcd(0, 7, 1, 5, 3, 1)); t.tick(2); t.set(TIME=bcd(0, 7, 1, 5, 3, 0)); t.tick(3, exp={'RINGING': 0})
    # --- SET (clock being set) suppresses the alarm
    t.set(ARM=1, SET=1, TIME=bcd(0, 7, 1, 5, 3, 1)); t.tick(2)
    t.set(TIME=bcd(0, 7, 1, 5, 3, 0)); t.tick(3, exp={'RINGING': 0})
    t.set(SET=0, TIME=bcd(0, 7, 1, 5, 3, 1)); t.tick(2)
    return t


# ---------------------------------------------------------- STOPWATCH_ENGINE
class SWModel:
    LIM = [10, 10, 6, 10, 6, 10, 10]      # T, SU, ST, MU, MT, HU, HT

    def __init__(self):
        self.run = self.hold = self.pq = 0
        self.d = [0] * 7
        self.reg = 0

    def live28(self):
        return sum(v << (4 * i) for i, v in enumerate(self.d))

    def comb(self, i):
        live = self.live28()
        disp = self.reg if self.hold else live
        return {'SW': disp >> 4, 'TENTHS': disp & 15, 'LIVE': live >> 4, 'RUN': self.run, 'HOLD': self.hold}

    def edge(self, i):
        tenth = self.run and (self.pq & 15) in (2, 5, 8, 11, 15)
        live = self.live28()
        if i['SPLIT'] and not self.hold:
            self.reg = live
        nrun = (self.run ^ i['SS']) & (1 - i['RESET'])
        nhold = (self.hold ^ i['SPLIT']) & (1 - i['RESET'])
        if i['RESET']:
            self.pq = 0
            self.d = [0] * 7
        else:
            if self.run:
                self.pq = (self.pq + 1) % 32
            if tenth:
                for k in range(7):
                    self.d[k] = (self.d[k] + 1) % self.LIM[k]
                    if self.d[k] != 0:
                        break
        self.run, self.hold = nrun, nhold


def t_stopwatch():
    t = ModelTV({'CLK': 1, 'RST': 1, 'SS': 1, 'SPLIT': 1, 'RESET': 1},
                {'SW': 24, 'TENTHS': 4, 'LIVE': 24, 'RUN': 1, 'HOLD': 1}, SWModel(),
                ['SW', 'TENTHS', 'LIVE', 'RUN', 'HOLD'])
    t.tick(3)
    t.pulse('SS', gap=0)
    t.tick(32 * 10)                     # 10 seconds -> 00:00:10.0 exactly
    t.expect(SW=bcd(0, 0, 0, 0, 1, 0), TENTHS=0)
    t.pulse('SS', gap=0); t.tick(50)    # stopped: holds
    t.pulse('SS', gap=0); t.tick(37)    # resume
    t.pulse('SPLIT', gap=0); t.tick(70)  # split: display frozen, live keeps counting
    t.pulse('SPLIT', gap=0); t.tick(20)
    t.pulse('RESET', gap=0); t.tick(10)
    t.pulse('SS', gap=0); t.tick(32 * 65)   # past a minute
    t.pulse('RESET', gap=0); t.tick(5)
    return t


# ---------------------------------------------------------- COUNTDOWN_ENGINE
class CDModel:
    LIM = [10, 6, 10, 6, 10, 10]   # SU, ST, MU, MT, HU, HT
    KEY = {'S1': 0, 'S10': 1, 'M1': 2, 'M10': 3, 'H1': 4, 'H10': 5}

    def __init__(self):
        self.p = [0] * 6
        self.c = [0] * 6
        self.run = self.paused = self.done = self.pq = 0

    @staticmethod
    def pack(d):
        return sum(v << (4 * i) for i, v in enumerate(d))

    def sig(self, i):
        zc = self.pack(self.c) == 0
        zp = self.pack(self.p) == 0
        start = i['SS'] and not self.run
        end = self.run and zc
        pause = i['SS'] and self.run and not end
        can = (not zc) or (not zp)
        idle = not self.run and not self.paused and not self.done
        restart = start and zc and not zp
        return dict(zc=zc, zp=zp, start=start, end=end, pause=pause, can=can, idle=idle,
                    loadc=idle or i['RESET'] or restart, err=start and zc and zp,
                    warn=self.run and self.pack(self.c) < 0x10, preclr=not self.run and not self.paused,
                    ce=self.run and self.pq == 31)

    def comb(self, i):
        s = self.sig(i)
        return {'CD': self.pack(self.c), 'RUN': self.run, 'PAUSED': self.paused, 'DONE': self.done,
                'IDLE': int(s['idle']), 'WARN': int(bool(s['warn'])), 'ERR_CD': int(bool(s['err']))}

    def edge(self, i):
        s = self.sig(i)
        r = i['RESET']
        nrun = int(not r and ((self.run and not i['SS'] and not s['end']) or (s['start'] and s['can'])))
        npaused = int(not r and (s['pause'] or (self.paused and not s['start'])))
        ndone = int(not r and (s['end'] or (self.done and not i['SS'])))
        if s['preclr']:
            npq = 0
        else:
            npq = (self.pq + 1) % 32 if self.run else self.pq
        newp = list(self.p)
        for k, idx in self.KEY.items():
            if i['UPT_' + k]:
                newp[idx] = (newp[idx] + 1) % self.LIM[idx]
        if s['loadc']:
            newc = list(self.p)
        else:
            newc = list(self.c)
            if s['ce'] and not s['zc']:
                for k in range(6):
                    borrow = newc[k] == 0
                    newc[k] = (newc[k] - 1) % self.LIM[k]
                    if not borrow:
                        break
        self.p, self.c = newp, newc
        self.run, self.paused, self.done, self.pq = nrun, npaused, ndone, npq


def t_countdown():
    ins = {'CLK': 1, 'RST': 1, 'SS': 1, 'RESET': 1}
    ins.update({'UPT_' + k: 1 for k in UP})
    outs = {'CD': 24, 'RUN': 1, 'PAUSED': 1, 'DONE': 1, 'IDLE': 1, 'WARN': 1, 'ERR_CD': 1}
    t = ModelTV(ins, outs, CDModel(), list(outs))
    t.tick(2)
    t.pulse('SS', gap=2)                       # START with nothing set -> ERR_CD
    t.pulse('UPT_M1'); t.pulse('UPT_S1', 5)    # 00:01:05 (the demo value)
    t.expect(CD=bcd(0, 0, 0, 1, 0, 5))
    t.pulse('SS', gap=0)
    t.tick(32 * 15 + 7)                        # ~15 s
    t.pulse('SS', gap=0); t.tick(40)            # pause
    t.pulse('UPT_S1'); t.tick(3)                # (router would block this; engine ignores while paused)
    t.pulse('SS', gap=0)                        # resume
    t.tick(32 * 52)                             # runs into the last 10 s and reaches 0
    t.expect(CD=0, DONE=1, RUN=0)
    t.tick(40)                                  # stays at zero, no rollover
    t.pulse('RESET', gap=0); t.tick(3)          # reload preset (#13)
    t.expect(CD=bcd(0, 0, 0, 1, 0, 6), IDLE=1)
    t.pulse('SS', gap=0); t.tick(32 * 3)
    t.pulse('RESET', gap=0); t.tick(2)
    t.pulse('UPT_H10'); t.pulse('UPT_H1'); t.pulse('UPT_M10')     # 11:11:06
    t.pulse('SS', gap=0); t.tick(32 * 7 + 3)
    t.pulse('SS', gap=0); t.tick(5)
    return t


def build_project():
    cl = {c.name: c for c in cells.all_cells()}
    blocks = [engines.timebase(cl), engines.input_conditioner(cl), engines.mode_control(), engines.key_router(),
              engines.error_light(cl), engines.clock_engine(cl), engines.alarm_engine(cl),
              engines.stopwatch_engine(cl), engines.countdown_engine(cl)]
    for b in blocks + list(cl.values()):
        problems = b.lint() + b.geo_lint()
        assert not problems, problems
    return os.path.join(ROOT, 'CHRONOS.circ')          # always test the delivered file


TESTS = [('TIMEBASE', t_timebase), ('INPUT_CONDITIONER', t_input), ('MODE_CONTROL', t_mode),
         ('KEY_ROUTER', t_router), ('ERROR_LIGHT', t_error), ('CLOCK_ENGINE', t_clock),
         ('ALARM_ENGINE', t_alarm), ('STOPWATCH_ENGINE', t_stopwatch), ('COUNTDOWN_ENGINE', t_countdown)]


def main(only=None):
    path = build_project()
    fails = 0
    for name, fn in TESTS:
        if only and name not in only:
            continue
        v = fn().write(os.path.join(VEC, 'block_%s.txt' % name))
        p, f, _ = run(name, v, path)
        fails += f if f >= 0 else 1
    print('TOTAL FAILURES:', fails)
    return fails


if __name__ == '__main__':
    sys.exit(1 if main(sys.argv[1:]) else 0)
