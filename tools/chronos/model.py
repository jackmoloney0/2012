"""Cycle-accurate Python model of CHRONOS_CORE - the SPECIFICATION the Logisim
circuit is compared against on every test-vector row.

One call to edge() = one rising edge of the 32 Hz clock.  comb() returns every
CORE output for the current state and inputs.  'Z' = blank (floating) digit.
"""
from engines import KEYS, SWITCHES, UPKEYS
from test_engines import SWModel, CDModel

G = {'A': 0x77, 'C': 0x39, 'L': 0x38, 'S': 0x6D, 't': 0x78, 'd': 0x5E, 'P': 0x73}
LEGEND = [(G['C'], G['L']), (G['A'], G['L']), (G['S'], G['t']), (G['C'], G['d'])]
LIMS = [10, 6, 10, 6, 10, 3]        # SU ST MU MT HU HT  (clock / alarm)


def pack(d):
    return sum(v << (4 * i) for i, v in enumerate(d))


def unpack(v, n=6):
    return [(v >> (4 * i)) & 15 for i in range(n)]


def to12(ht, hu):
    """HOUR12_CONVERTER behaviour for a valid 24-hour BCD hour."""
    h = ht * 10 + hu
    if h > 23:
        return 0, 0, 0
    h12 = h % 12 or 12
    return h12 // 10, h12 % 10, int(h >= 12)


class CoreModel:
    def __init__(self):
        self.n = 0                                  # rising edges since reset
        self.S = {k: 0 for k in KEYS + SWITCHES}    # KEY_SYNC first flip-flop
        self.PREV = {k: 0 for k in KEYS + SWITCHES}
        self.hold = 0
        self.mode = 0
        self.cpq = 0                                # clock prescaler
        self.t = [0] * 6                            # clock digits SU..HT
        self.a = [0] * 6                            # alarm digits
        self.mprev = self.ringing = self.missed = self.to = 0
        self.sw = SWModel()
        self.cd = CDModel()
        self.err = self.epq = 0

    # ------------------------------------------------------------------ signals
    def sig(self, i):
        s = {}
        tq = self.n % 32
        s['BLINK_2HZ'] = int(not (tq >> 3) & 1)
        s['BLINK_4HZ'] = int(not (tq >> 2) & 1)
        s['CE_8HZ'] = int(tq & 3 == 3)
        hq2 = self.hold >= 4
        for k in KEYS + SWITCHES:
            name = k[2:] if k.startswith('K_') else k[3:]
            edge = int(self.S[k] and not self.PREV[k])
            if k in SWITCHES:
                s['S_' + name] = self.S[k]
            elif name in UPKEYS:
                s['UP_' + name] = int(edge or (self.S[k] and hq2 and s['CE_8HZ']))
            else:
                s['P_' + name] = edge
        m = self.mode
        s.update(M_CLOCK=int(m == 0), M_ALARM=int(m == 1), M_SW=int(m == 2), M_CD=int(m == 3))
        cdo = self.cd.comb({'SS': s['P_CD_SS'], 'RESET': s['P_CD_RST'], **{'UPT_' + k: 0 for k in UPKEYS}})
        s['CD_IDLE'] = cdo['IDLE']
        clk_edit = s['M_CLOCK'] and s['S_SET']
        cd_edit = s['M_CD'] and s['CD_IDLE']
        for k in UPKEYS:
            s['UPC_' + k] = int(s['UP_' + k] and clk_edit)
            s['UPA_' + k] = int(s['UP_' + k] and s['M_ALARM'])
            s['UPT_' + k] = int(s['UP_' + k] and cd_edit)
        any_up = any(s['UP_' + k] for k in UPKEYS)
        s['COPY_A'] = int(s['P_COPY'] and s['M_ALARM'])
        s['ERR_KEY'] = int((any_up and not (clk_edit or s['M_ALARM'] or cd_edit)) or
                           (s['P_COPY'] and not s['M_ALARM']))
        # clock
        s['TICK'] = int(self.cpq == 31)
        s['HEART'] = int(not (self.cpq >> 4) & 1)
        # alarm
        time, alm = pack(self.t), pack(self.a)
        s['TIME'], s['ALM'] = time, alm
        match = int(time == alm and not s['S_SET'])
        s['MATCH'] = match
        s['TRIG'] = int(match and not self.mprev and s['S_ARM'])
        to_en = self.ringing and s['TICK']
        s['TIMEOUT'] = int(bool(to_en and self.to == 29))
        # countdown with routed keys
        cdi = {'SS': s['P_CD_SS'], 'RESET': s['P_CD_RST']}
        cdi.update({'UPT_' + k: s['UPT_' + k] for k in UPKEYS})
        s['cd_in'] = cdi
        s['cdo'] = self.cd.comb(cdi)
        s['swi'] = {'SS': s['P_SW_SS'], 'SPLIT': s['P_SW_SPLIT'], 'RESET': s['P_SW_RST']}
        s['swo'] = self.sw.comb(s['swi'])
        s['ERR_EV'] = int(s['ERR_KEY'] or s['cdo']['ERR_CD'])
        return s

    # ------------------------------------------------------------------ outputs
    def comb(self, i):
        self._sync_inputs(i)
        s = self.sig(i)
        o = {}
        swo, cdo = s['swo'], s['cdo']
        frame = [s['TIME'], s['ALM'], swo['SW'], cdo['CD']][self.mode]
        f = unpack(frame)          # SU ST MU MT HU HT
        use12 = (s['M_CLOCK'] or s['M_ALARM']) and not s['S_24H']
        cht, chu, pm = to12(f[5], f[4])
        ht, hu = (cht, chu) if use12 else (f[5], f[4])
        blank10 = use12 and cht == 0
        warnoff = s['M_CD'] and cdo['WARN'] and not s['BLINK_2HZ']
        on_all = not warnoff
        on10 = not (blank10 or warnoff)
        o['D_H10'] = ht if on10 else 'Z'
        for name, v in (('D_H1', hu), ('D_M10', f[3]), ('D_M1', f[2]), ('D_S10', f[1]), ('D_S1', f[0])):
            o[name] = v if on_all else 'Z'
        o['D_T'] = swo['TENTHS'] if s['M_SW'] else 'Z'
        o['DP'] = s['M_SW']
        o['COLON'] = int((not s['M_CLOCK']) or s['HEART'])
        o['LEG1'], o['LEG2'] = LEGEND[self.mode]
        o['AP'] = (G['P'] if pm else G['A']) if use12 else 0
        cd_act = cdo['RUN'] or cdo['PAUSED'] or cdo['DONE']
        src_sw = (not cd_act) and swo['RUN']
        pip_on = cd_act or src_sw
        pf = cdo['CD'] if cd_act else swo['LIVE']
        p16 = (pf & 0xFFFF) if (pf >> 16) == 0 else ((pf >> 8) & 0xFFFF)
        for j, name in enumerate(['P4', 'P3', 'P2', 'P1']):
            o[name] = ((p16 >> (4 * j)) & 15) if pip_on else 'Z'
        o['PIP_COL'], o['PIP_CD'], o['PIP_SW'] = int(bool(pip_on)), int(bool(cd_act)), int(bool(src_sw))
        o.update(LED_CLOCK=s['M_CLOCK'], LED_ALARM=s['M_ALARM'], LED_SW=s['M_SW'], LED_CD=s['M_CD'],
                 LED_24H=s['S_24H'], LED_SET=s['S_SET'], LED_ARMED=s['S_ARM'],
                 LED_RING=int(self.ringing and s['BLINK_2HZ']), LED_MISSED=self.missed,
                 LED_SW_RUN=swo['RUN'], LED_SPLIT=swo['HOLD'], LED_CD_RUN=cdo['RUN'],
                 LED_CD_PAUSE=cdo['PAUSED'], LED_CD_DONE=int(cdo['DONE'] and s['BLINK_4HZ']), LED_ERR=self.err)
        return o

    def _sync_inputs(self, i):
        self.inp = i

    # ---------------------------------------------------------------- one edge
    def edge(self, i):
        s = self.sig(i)
        # clock digits
        t = list(self.t)
        nset = not s['S_SET']
        en = [0] * 6
        en[0] = s['TICK'] or s['UPC_S1']
        co0 = en[0] and t[0] == 9
        en[1] = (co0 and nset) or s['UPC_S10']
        co1 = en[1] and t[1] == 5
        en[2] = (co1 and nset) or s['UPC_M1']
        co2 = en[2] and t[2] == 9
        en[3] = (co2 and nset) or s['UPC_M10']
        co3 = en[3] and t[3] == 5
        c_hu = co3 and nset
        en[4] = c_hu or s['UPC_H1']
        co4 = en[4] and t[4] == 9
        en[5] = (co4 and nset) or s['UPC_H10']
        ht1, ht2 = t[5] & 1, (t[5] >> 1) & 1
        hu3, hu4 = t[4] == 3, t[4] >= 4
        wrap = c_hu and ht2 and hu3
        load_hu = wrap or (s['UPC_H1'] and ht2 and hu3) or (s['UPC_H10'] and ht1 and hu4)
        nt = [(t[k] + 1) % LIMS[k] if en[k] else t[k] for k in range(6)]
        if load_hu:
            nt[4] = 0
        if wrap:
            nt[5] = 0
        # alarm digits
        a = list(self.a)
        tt = unpack(s['TIME'])
        keys = ['UPA_S1', 'UPA_S10', 'UPA_M1', 'UPA_M10', 'UPA_H1', 'UPA_H10']
        na = [(a[k] + 1) % LIMS[k] if s[keys[k]] else a[k] for k in range(6)]
        aht1, aht2 = a[5] & 1, (a[5] >> 1) & 1
        afix = (s['UPA_H1'] and aht2 and a[4] == 3) or (s['UPA_H10'] and aht1 and a[4] >= 4)
        if afix:
            na[4] = 0
        if s['COPY_A']:
            na = list(tt)
        # alarm control
        keep = self.ringing and not s['P_DISMISS'] and not s['TIMEOUT'] and s['S_ARM'] and not s['S_SET']
        nring = int(bool(s['TRIG'] or keep))
        if not self.ringing:
            nto = 0
        elif self.ringing and s['TICK']:
            nto = (self.to + 1) % 30
        else:
            nto = self.to
        nmissed = int(bool(s['TIMEOUT'] or (self.missed and not s['P_DISMISS'])))
        # error light
        eco = self.err and self.epq == 31
        nerr = int(bool(s['ERR_EV'] or (self.err and not eco)))
        nepq = 0 if s['ERR_EV'] else ((self.epq + 1) % 32 if self.err else self.epq)
        # mode register
        b0 = s['P_ALARM'] or s['P_CD']
        b1 = s['P_SW'] or s['P_CD']
        nmode = (int(b1) * 2 + int(b0)) if (s['P_CLOCK'] or s['P_ALARM'] or s['P_SW'] or s['P_CD']) else self.mode
        # hold-to-repeat timer
        any_held = any(self.S['K_' + k] for k in UPKEYS)
        nhold = 0 if not any_held else (self.hold + 1 if (s['CE_8HZ'] and self.hold < 4) else self.hold)
        # engines
        self.sw.edge(s['swi'])
        self.cd.edge(s['cd_in'])
        # commit
        self.t, self.a = nt, na
        self.cpq = 0 if s['S_SET'] else (self.cpq + 1) % 32
        self.mprev = s['MATCH']
        self.ringing, self.to, self.missed = nring, nto, nmissed
        self.err, self.epq = nerr, nepq
        self.mode = nmode
        self.hold = nhold
        for k in KEYS + SWITCHES:
            self.PREV[k] = self.S[k]
            self.S[k] = i[k]
        self.n += 1
