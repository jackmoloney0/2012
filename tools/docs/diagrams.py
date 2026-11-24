"""Hand-drawn (programmatic) SVG diagrams for the CHRONOS documents.

Each function returns an <svg> string. Every diagram is labelled in the documents as
CONCEPTUAL or SIMPLIFIED; the Logisim exports are the ACTUAL implementation.
"""
from html import escape

BLUE, INK, GREY, LIGHT, PALE = '#2f6db5', '#2b3036', '#6b737c', '#eef3f9', '#f7f9fb'
GREEN, AMBER, RED = '#2f855a', '#b7791f', '#c53030'
FONT = "Inter, 'DejaVu Sans', sans-serif"
MONO = "'JetBrains Mono', 'DejaVu Sans Mono', monospace"


class SVG:
    def __init__(self, w, h, width_mm=None):
        self.w, self.h, self.items = w, h, []
        self.width_mm = width_mm

    def add(self, s):
        self.items.append(s)

    def text(self, x, y, s, size=11, anchor='middle', weight=400, color=INK, mono=False, italic=False):
        self.add('<text x="%g" y="%g" font-family="%s" font-size="%g" font-weight="%s" fill="%s" '
                 'text-anchor="%s"%s>%s</text>' % (x, y, MONO if mono else FONT, size, weight, color, anchor,
                                                   ' font-style="italic"' if italic else '', escape(s)))

    def box(self, x, y, w, h, title=None, lines=(), fill=PALE, stroke=BLUE, sw=1.2, r=4, tsize=11.5, lsize=9.5,
            dash=None, title_color=INK, mono_lines=False):
        self.add('<rect x="%g" y="%g" width="%g" height="%g" rx="%g" fill="%s" stroke="%s" stroke-width="%g"%s/>'
                 % (x, y, w, h, r, fill, stroke, sw, ' stroke-dasharray="%s"' % dash if dash else ''))
        n = (1 if title else 0) + len(lines)
        lh = lsize * 1.3
        y0 = y + h / 2 - (n - 1) * lh / 2 + 4
        if title:
            self.text(x + w / 2, y0, title, tsize, weight=650, color=title_color)
            y0 += lh + 1
        for ln in lines:
            self.text(x + w / 2, y0, ln, lsize, color=GREY if not mono_lines else INK, mono=mono_lines)
            y0 += lh

    def arrow(self, pts, color=INK, dash=None, sw=1.2, label=None, lx=None, ly=None, lsize=9, head=True,
              lanchor='middle', lcolor=None):
        d = 'M%g,%g ' % pts[0] + ' '.join('L%g,%g' % p for p in pts[1:])
        self.add('<path d="%s" fill="none" stroke="%s" stroke-width="%g"%s%s/>' % (
            d, color, sw, ' stroke-dasharray="%s"' % dash if dash else '',
            ' marker-end="url(#ah%s)"' % color.strip('#') if head else ''))
        if label:
            mx = lx if lx is not None else (pts[-2][0] + pts[-1][0]) / 2
            my = ly if ly is not None else (pts[-2][1] + pts[-1][1]) / 2 - 4
            self.text(mx, my, label, lsize, anchor=lanchor, color=lcolor or color, mono=True)

    def circle(self, x, y, r, fill=PALE, stroke=BLUE, sw=1.4, double=False):
        self.add('<circle cx="%g" cy="%g" r="%g" fill="%s" stroke="%s" stroke-width="%g"/>' % (x, y, r, fill, stroke, sw))
        if double:
            self.add('<circle cx="%g" cy="%g" r="%g" fill="none" stroke="%s" stroke-width="%g"/>' % (x, y, r - 4, stroke, sw))

    def render(self):
        colors = {INK, BLUE, GREY, GREEN, AMBER, RED}
        markers = ''.join(
            '<marker id="ah%s" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="%s"/></marker>' % (c.strip('#'), c)
            for c in colors)
        style = 'width:%gmm;max-width:100%%' % self.width_mm if self.width_mm else 'width:100%'
        return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %g %g" style="%s"><defs>%s</defs>%s</svg>'
                % (self.w, self.h, style, markers, ''.join(self.items)))


# ------------------------------------------------------------------------------- block diagram
def system_block():
    s = SVG(760, 440)
    s.text(380, 16, 'CHRONOS_CORE — every block runs all the time from the one 32 Hz clock', 11.5, weight=650)
    s.box(10, 95, 115, 110, 'Front panel', ['17 buttons', '3 switches', 'RESET ALL'], fill='#ffffff', stroke=GREY)
    col2 = [('TIMEBASE', ['BLINK_2HZ · BLINK_4HZ · CE_8HZ', 'to display, flasher, inputs'], 30), ('INPUT_CONDITIONER', ['20 × KEY_SYNC', 'hold-to-repeat'], 105),
            ('MODE_CONTROL', ['2-bit mode register'], 205), ('KEY_ROUTER', ['+1 keys → screen'], 280),
            ('ERROR_LIGHT', ['1-second lamp'], 355)]
    for n, ln, y in col2:
        s.box(150, y, 150, 52, n, ln, lsize=8.5)
    s.arrow([(125, 140), (150, 140)])
    s.arrow([(225, 257), (225, 280)], color=AMBER, dash='4 3')
    s.text(232, 272, 'MODE', 7.5, anchor='start', color=AMBER, mono=True)
    s.arrow([(225, 157), (225, 205)], color=INK, label='P_CLOCK … P_CD', lsize=7, lx=232, ly=185, lanchor='start')
    s.arrow([(260, 157), (260, 280)], color=INK)
    s.arrow([(225, 332), (225, 355)], color=INK, label='ERR_KEY', lsize=7, lx=232, ly=348, lanchor='start')
    # engines + input bus
    s.add('<line x1="335" y1="60" x2="335" y2="352" stroke="%s" stroke-width="2.2"/>' % INK)
    s.arrow([(300, 130), (335, 130)])
    s.arrow([(300, 306), (335, 306)], color=BLUE)
    s.text(435, 360, 'inputs: key pulses P_*, switches S_*,', 7.4, color=GREY)
    s.text(435, 370, 'routed +1 keys UPC_ / UPA_ / UPT_', 7.4, color=GREY)
    names = [('CLOCK_ENGINE', 'TIME · TICK · HEART'), ('ALARM_ENGINE', 'ALM · RINGING · MISSED'),
             ('STOPWATCH_ENGINE', 'SW · TENTHS · LIVE · RUN'), ('COUNTDOWN_ENGINE', 'CD · RUN · PAUSED · DONE')]
    for i, (n, sub) in enumerate(names):
        y = 45 + i * 78
        s.box(360, y, 150, 56, n, [sub], fill='#ffffff', stroke=GREEN, sw=1.6, lsize=8)
        s.arrow([(335, y + 28), (360, y + 28)])
        s.arrow([(510, y + 28), (535, y + 28)], head=False)
    s.text(435, 36, 'TIMING ENGINES — independent, never see MODE', 8.5, weight=650, color=GREEN)
    s.add('<line x1="535" y1="73" x2="535" y2="307" stroke="%s" stroke-width="2.2"/>' % INK)
    s.arrow([(535, 120), (585, 120)], label='frames', lsize=7.2, lx=560, ly=113)
    s.arrow([(535, 250), (585, 250)], label='alerts', lsize=7.2, lx=560, ly=243)
    s.box(585, 55, 165, 130, 'DISPLAY_CONTROLLER', ['one frame MUX (sel = MODE)', '12/24 h · blanking', 'legend · A/P',
                                                     'picture-in-picture'], lsize=8.5)
    s.arrow([(610, 205), (610, 185)], color=AMBER, dash='4 3')
    s.text(616, 202, 'MODE', 7.5, anchor='start', color=AMBER, mono=True)
    s.box(585, 225, 165, 52, 'ALERT_FLASHER', ['RINGING 2 Hz · DONE 4 Hz'], lsize=8.5)
    s.box(585, 320, 165, 60, 'Front-panel displays', ['digits · legend · lights'], fill='#ffffff', stroke=GREY)
    s.arrow([(700, 185), (700, 225)], head=False, color=GREY)
    s.arrow([(720, 185), (720, 320)])
    s.arrow([(665, 277), (665, 320)])
    s.arrow([(300, 381), (318, 381), (318, 410), (640, 410), (640, 380)], color=INK)
    s.text(380, 432, 'Amber dashed = MODE: it reaches only KEY_ROUTER and DISPLAY_CONTROLLER (rule R4). START/STOP, '
                     'RESET, SPLIT and DISMISS go straight to their engine.', 7.8, color=INK)
    return s.render()


def hierarchy():
    s = SVG(760, 300)
    s.box(310, 10, 140, 34, 'main', ['front panel'], fill='#ffffff', stroke=GREY, lsize=8)
    s.box(300, 70, 160, 34, 'CHRONOS_CORE', ['motherboard'], lsize=8)
    s.arrow([(380, 44), (380, 70)], head=False)
    blocks = [('TIMEBASE', 'MOD32'), ('INPUT_COND.', '20 KEY_SYNC, MOD32'), ('MODE_CONTROL', ''), ('KEY_ROUTER', ''),
              ('ERROR_LIGHT', 'MOD32'), ('CLOCK', 'MOD32, 3×MOD10, 2×MOD6, MOD3'),
              ('ALARM', '4×MOD10, 2×MOD6, 2×MOD3'), ('STOPWATCH', 'MOD32, 5×MOD10, 2×MOD6'),
              ('COUNTDOWN', '4×MOD10, 2×MOD6, 4×MOD10_Down, 2×MOD6_Down, MOD32'),
              ('DISPLAY_CTRL', 'HOUR12_CONVERTER'), ('ALERT_FLASHER', '')]
    w = 64
    for i, (n, sub) in enumerate(blocks):
        x = 10 + i * 68
        s.box(x, 140, w, 40, n, [], lsize=7, tsize=7.2, fill=PALE)
        s.arrow([(380, 104), (380, 120), (x + w / 2, 120), (x + w / 2, 140)], head=False, color=GREY, sw=0.8)
        if sub:
            for j, part in enumerate(sub.split(', ')):
                s.text(x + w / 2, 196 + j * 10, part, 6.6, color=GREY)
    s.text(380, 268, 'Instances: MOD10_Counter 16 · MOD6_Counter 8 · MOD3_Counter 3 · MOD10_Down 4 · MOD6_Down 2 · '
                     'MOD32_Prescaler 6 · KEY_SYNC 20', 8.4, color=INK)
    s.text(380, 284, '21 subcircuits in total (main, CHRONOS_CORE, 12 blocks, 7 cells)', 8.4, color=GREY)
    return s.render()


def clock_distribution():
    s = SVG(760, 250)
    s.box(10, 90, 130, 60, 'Clock component', ['main: CLK_32HZ', '64 Hz ticks → 32 Hz'], fill='#ffffff', stroke=GREY)
    s.arrow([(140, 120), (230, 120)], label='CLK', lsize=9, ly=114)
    s.box(230, 20, 520, 210, None, [], fill='#fbfcfd', stroke=GREY, dash='4 3')
    s.text(490, 38, 'Every flip-flop (197 + one register) is clocked by CLK — nothing else ever reaches a clock input',
           9, color=INK, weight=600)
    rows = [('MOD32 in CLOCK_ENGINE', 'TICK: 1 cycle per second', 'seconds-units EN'),
            ('MOD32 in STOPWATCH (+ pattern)', 'TENTH: 10 cycles per second', 'tenths EN'),
            ('MOD32 in COUNTDOWN', 'CE: 1 cycle per second', 'seconds-units borrow EN'),
            ('MOD32 in TIMEBASE', 'BLINK_2HZ, BLINK_4HZ, CE_8HZ', 'flash + key repeat'),
            ('MOD32 in ERROR_LIGHT / INPUT_COND.', 'ERR_CO, HQ2', '1 s lamp, 0.5 s hold')]
    for i, (a, b, c) in enumerate(rows):
        y = 55 + i * 34
        s.box(250, y, 175, 26, a, [], tsize=8.2, fill=PALE)
        s.arrow([(425, y + 13), (470, y + 13)], color=GREEN)
        s.text(475, y + 17, b, 8.4, anchor='start', mono=True, color=GREEN)
        s.text(740, y + 17, '→ ' + c, 8.2, anchor='end', color=GREY)
    s.text(380, 246, 'Prescalers make one-cycle ENABLE pulses (green). A gated or divided clock is never used (rule R2).',
           8.6, color=INK)
    return s.render()


def counter_cell():
    s = SVG(760, 200)
    s.box(20, 50, 125, 70, 'Count logic', ['Lab 4 equations', 'TCi = f(EN, Q)'])
    s.box(195, 35, 175, 100, 'Load selector (per bit)', ["Ti = LOAD'·TCi", '+ LOAD·(Qi ⊕ Di)', 'XOR · 2 AND · OR'])
    s.box(420, 50, 110, 70, 'T flip-flops', ['one per bit', 'CLK · RST'])
    s.box(575, 50, 70, 70, 'Q', ['digit'], fill='#ffffff', stroke=GREY)
    s.box(670, 50, 80, 70, 'CO / BO', ['EN · last', 'state'], lsize=8.5)
    s.arrow([(145, 85), (195, 85)], label='TCi', lsize=8.5)
    s.arrow([(370, 85), (420, 85)], label='Ti', lsize=8.5)
    s.arrow([(530, 85), (575, 85)])
    s.arrow([(645, 85), (670, 85)])
    s.arrow([(610, 120), (610, 155), (82, 155), (82, 120)], color=GREY, dash='3 3')
    s.arrow([(475, 120), (475, 140), (282, 140), (282, 135)], color=GREY, dash='3 3')
    s.text(380, 170, 'Q is fed back to the count logic and to the XOR of the load selector', 8.4, color=GREY)
    s.text(380, 190, 'CO / BO drives the EN of the next digit — the Lab 4 enable chain', 8.4, color=INK)
    s.text(282, 20, 'LOAD, D', 9, mono=True, color=BLUE)
    s.arrow([(282, 23), (282, 35)], color=BLUE)
    s.text(82, 35, 'EN', 9, mono=True, color=BLUE)
    s.arrow([(82, 38), (82, 50)], color=BLUE)
    return s.render()


def enable_chain():
    s = SVG(760, 200)
    names = ['HT', 'HU', 'MT', 'MU', 'ST', 'SU']
    mods = ['MOD3', 'MOD10', 'MOD6', 'MOD10', 'MOD6', 'MOD10']
    for i, (n, m) in enumerate(zip(names, mods)):
        x = 20 + i * 120
        s.box(x, 60, 90, 56, n, [m])
        if i < 5:
            s.arrow([(x + 120, 88), (x + 90, 88)], label='CO', lsize=7.5, ly=82)
        s.text(x + 45, 140, '+ UPC_%s' % ['H10', 'H1', 'M10', 'M1', 'S10', 'S1'][i], 8.5, mono=True, color=BLUE)
        s.arrow([(x + 45, 132), (x + 45, 116)], color=BLUE)
    s.box(640, 10, 110, 34, 'CLOCK_PRESCALER', ['CLR = SET'], tsize=8.5, lsize=7.5)
    s.arrow([(695, 44), (695, 60)], label='TICK', lsize=8, lx=720, ly=55)
    s.text(380, 175, 'EN_SU = TICK + UPC_S1;  EN_x = CO(right)·SET\' + UPC_x.  Running: +1 keys are 0 → pure Lab 4 '
                     'chain.  SET on: TICK stops, carries blocked.', 8.6, color=INK)
    s.text(380, 192, 'Hour rules load 0 into HU synchronously: WRAP (23:59:59 → 00:00:00), FIX1, FIX10.', 8.6, color=GREY)
    return s.render()


def fsm(states, edges, w=760, h=260, title=None):
    """states: {name: (x, y, label_lines, initial)} ; edges: [(a, b, label, bend)]"""
    s = SVG(w, h)
    if title:
        s.text(w / 2, 16, title, 10.5, weight=650)
    r = 34
    for name, (x, y, lines, init) in states.items():
        s.circle(x, y, r, fill='#ffffff' if not init else LIGHT, double=init)
        s.text(x, y - 2 + (0 if len(lines) == 1 else -4), name, 10, weight=650)
        for i, ln in enumerate(lines[1:]):
            s.text(x, y + 10 + 10 * i, ln, 7.5, color=GREY)
    import math
    for (a, b, label, bend) in edges:
        x1, y1 = states[a][0], states[a][1]
        x2, y2 = states[b][0], states[b][1]
        if a == b:
            s.add('<path d="M%g,%g C%g,%g %g,%g %g,%g" fill="none" stroke="%s" stroke-width="1.1" '
                  'marker-end="url(#ah%s)"/>' % (x1 - 12, y1 - r + 2, x1 - 40, y1 - r - 40, x1 + 40, y1 - r - 40,
                                                 x1 + 12, y1 - r + 2, INK, INK.strip('#')))
            s.text(x1, y1 - r - 30, label, 7.8, mono=True)
            continue
        dx, dy = x2 - x1, y2 - y1
        d = math.hypot(dx, dy)
        ux, uy = dx / d, dy / d
        sx, sy = x1 + ux * r, y1 + uy * r
        ex, ey = x2 - ux * (r + 2), y2 - uy * (r + 2)
        mx, my = (sx + ex) / 2 - uy * bend, (sy + ey) / 2 + ux * bend
        s.add('<path d="M%g,%g Q%g,%g %g,%g" fill="none" stroke="%s" stroke-width="1.1" marker-end="url(#ah%s)"/>'
              % (sx, sy, mx, my, ex, ey, INK, INK.strip('#')))
        lx, ly = (sx + 2 * mx + ex) / 4, (sy + 2 * my + ey) / 4
        for i, part in enumerate(label.split('\n')):
            s.text(lx, ly - 3 + 9 * i, part, 7.6, mono=True, color=BLUE)
    return s.render()


def fsm_mode():
    st = {'CL': (110, 105, ['CL', 'MODE 00'], True), 'AL': (290, 105, ['AL', 'MODE 01'], False),
          'St': (470, 105, ['St', 'MODE 10'], False), 'Cd': (650, 105, ['Cd', 'MODE 11'], False)}
    e = [('CL', 'AL', 'ALARM', 30), ('AL', 'CL', 'CLOCK', 30), ('AL', 'St', 'STOPWATCH', 30), ('St', 'AL', 'ALARM', 30),
         ('St', 'Cd', 'TIMER', 30), ('Cd', 'St', 'STOPWATCH', 30), ('CL', 'Cd', 'TIMER', -95), ('Cd', 'CL', 'CLOCK', -95)]
    return fsm(st, e, h=200, title='MODE_CONTROL — any mode key selects its mode directly (every pair of states is '
                                   'connected; four arcs shown)')


def fsm_alarm():
    st = {'IDLE': (110, 75, ['IDLE', 'RINGING 0'], True), 'RINGING': (380, 75, ['RINGING', 'lamp 2 Hz'], False),
          'MISSED': (650, 75, ['MISSED', 'lamp on'], False)}
    e = [('IDLE', 'RINGING', 'MATCH↑ · ARM', 30), ('RINGING', 'IDLE', "DISMISS + ARM' + SET", 30),
         ('RINGING', 'MISSED', '30 s (TIMEOUT)', 30), ('MISSED', 'IDLE', 'DISMISS', -110)]
    return fsm(st, e, h=175, title='ALARM_ENGINE — RINGING flip-flop and MISSED flip-flop (MATCH↑ = rising edge of '
                                   'ALM = TIME while SET is off)')


def fsm_stopwatch():
    st = {'STOPPED': (110, 75, ['STOPPED', 'RUN 0'], True), 'RUNNING': (360, 75, ['RUNNING', 'RUN 1'], False),
          'SPLIT': (620, 75, ['SPLIT', 'RUN 1, HOLD 1'], False)}
    e = [('STOPPED', 'RUNNING', 'START/STOP', 30), ('RUNNING', 'STOPPED', 'START/STOP', 30),
         ('RUNNING', 'SPLIT', 'SPLIT (capture)', 30), ('SPLIT', 'RUNNING', 'SPLIT', 30),
         ('SPLIT', 'STOPPED', 'RESET clears all', -100)]
    return fsm(st, e, h=175, title='STOPWATCH_ENGINE — RUN and HOLD are independent toggles (simplified: RESET from any '
                                   'state clears both)')


def fsm_countdown():
    st = {'IDLE': (110, 70, ['IDLE', 'loads preset'], True), 'RUN': (380, 70, ['RUN', 'counts down'], False),
          'PAUSED': (380, 200, ['PAUSED', 'holds'], False), 'DONE': (650, 70, ['DONE', 'lamp 4 Hz'], False)}
    e = [('IDLE', 'RUN', 'SS · preset≠0', 0), ('RUN', 'PAUSED', 'SS', 22), ('PAUSED', 'RUN', 'SS', 22),
         ('RUN', 'DONE', 'count = 0', 22), ('DONE', 'RUN', 'SS (reload preset)', 22)]
    svg = fsm(st, e, h=265, title='COUNTDOWN_ENGINE — three D flip-flops RUN, PAUSED, DONE (IDLE = none of them set)')
    return svg.replace('</svg>', '<text x="380" y="258" font-family="%s" font-size="8.6" fill="%s" text-anchor="middle">'
                       'RESET from any state → IDLE (count reloaded from the preset).  SS in IDLE with preset = 0 → '
                       'ERR_CD (refused).</text></svg>' % (FONT, INK))


def display_path():
    s = SVG(760, 230)
    s.box(10, 20, 90, 150, 'Frames', ['TIME', 'ALM', 'SW', 'CD'], fill='#ffffff', stroke=GREY, lsize=9)
    s.box(130, 60, 90, 70, 'Frame MUX', ['4 × 24 bit', 'sel = MODE'])
    s.box(250, 30, 120, 60, 'HOUR12', ['converter'], lsize=8.5)
    s.box(250, 110, 120, 50, 'hours MUX', ['sel = USE12'], lsize=8.5)
    s.box(400, 60, 140, 90, 'Controlled buffers', ['ON_H10 · ON_ALL', 'M_SW (tenths)', '0 → blank digit'])
    s.box(570, 60, 170, 90, 'Hex Digit Displays', ['H10 H1 : M10 M1 : S10 S1', '. T'], fill='#ffffff', stroke=GREY)
    s.arrow([(100, 95), (130, 95)])
    s.arrow([(220, 95), (235, 95), (235, 60), (250, 60)])
    s.arrow([(235, 95), (235, 135), (250, 135)])
    s.arrow([(310, 90), (310, 110)])
    s.arrow([(370, 135), (400, 120)])
    s.arrow([(220, 80), (400, 80)], color=GREY, dash='3 3', label='minutes, seconds', lsize=7.5, ly=76)
    s.arrow([(540, 105), (570, 105)])
    s.box(130, 180, 140, 40, 'Legend MUXes', ['CL · AL · St · Cd'], lsize=8)
    s.box(300, 180, 140, 40, 'A/P MUXes', ['A · P · blank'], lsize=8)
    s.box(470, 180, 270, 40, 'Picture-in-picture', ['countdown if active, else stopwatch if running'], lsize=8)
    return s.render()


def wave(signals, cycles, title=None, w=760, unit=None, notes=()):
    """signals: [(name, [v per half-cycle] or 'clk')]"""
    lane, left = 26, 110
    h = 30 + lane * len(signals) + 20 + 12 * len(notes)
    s = SVG(w, h)
    if title:
        s.text(w / 2, 14, title, 10, weight=650)
    unit = unit or (w - left - 15) / (2.0 * cycles)
    for i, (name, vals) in enumerate(signals):
        y = 30 + i * lane
        s.text(left - 10, y + 13, name, 9, anchor='end', mono=True)
        if vals == 'clk':
            vals = [1, 0] * cycles
        pts = []
        for k, v in enumerate(vals):
            x0, x1 = left + k * unit, left + (k + 1) * unit
            yy = y + (3 if v else 18)
            if pts and pts[-1][1] != yy:
                pts.append((x0, yy))
            elif not pts:
                pts.append((x0, yy))
            pts.append((x1, yy))
        d = 'M%g,%g ' % pts[0] + ' '.join('L%g,%g' % p for p in pts[1:])
        s.add('<path d="%s" fill="none" stroke="%s" stroke-width="1.4"/>' % (d, BLUE if vals != 'clk' else INK))
    for k in range(cycles + 1):
        x = left + 2 * k * unit
        s.add('<line x1="%g" y1="26" x2="%g" y2="%g" stroke="#d8dde3" stroke-width="0.6"/>' % (x, x, 30 + lane * len(signals)))
    for i, n in enumerate(notes):
        s.text(left, 30 + lane * len(signals) + 14 + 12 * i, n, 8.4, anchor='start', color=GREY)
    return s.render()


def timing_keysync():
    # half-cycle resolution: CLK high on even half-cycles (rising edge at the start of each cycle)
    n = 8
    btn = [0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0]
    S = [0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0]
    prev = [0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
    P = [a & (1 - b) for a, b in zip(S, prev)]
    return wave([('CLK', 'clk'), ('BTN', btn), ('S', S), ('PREV', prev), ('P', P)], n,
                title='KEY_SYNC — a press of any length gives exactly one clock-cycle pulse P',
                notes=['S samples BTN on each rising edge; PREV is S one cycle later; P = S·PREV\'.'])


def timing_tenths():
    cyc = 32
    pat = {2, 5, 8, 11, 15}
    tenth = []
    for q in range(cyc):
        v = 1 if (q % 16) in pat else 0
        tenth += [v, v]
    pq4 = []
    for q in range(cyc):
        v = 1 if q >= 16 else 0
        pq4 += [v, v]
    return wave([('CLK', 'clk'), ('TENTH', tenth), ('PQ4', pq4)], cyc,
                title='STOPWATCH — prescaler states 2, 5, 8, 11, 15 (and 18 … 31) give 10 TENTH pulses per 32 clocks',
                notes=['Gaps of 3, 3, 3, 4, 3 … cycles: each tenth lasts 94 ms or 125 ms, every second has exactly 10.'])


def timing_second():
    cyc = 36
    sett = [1] * 6 + [0] * (2 * cyc - 6)
    pq = []
    tick = []
    heart = []
    q = 0
    for c in range(cyc):
        if c < 3:
            q = 0
        t = 1 if q == 31 else 0
        hb = 1 if q < 16 else 0
        tick += [t, t]
        heart += [hb, hb]
        if c >= 3:
            q = (q + 1) % 32
    return wave([('CLK', 'clk'), ('SET', sett), ('TICK', tick), ('HEART', heart)], cyc,
                title='CLOCK_ENGINE — after SET is switched off the first TICK comes exactly 32 cycles (1 s) later',
                notes=['TICK is a one-cycle enable for the seconds digit; HEART (colon) is on for the first half of each second.'])
