"""CHRONOS 2.0 — visual two-person build plan (PDF).   python3 tools/docs/plan2.py

Writes 2.0/CHRONOS_2.0_Team_Build_Plan.pdf. Hours come from plan2_data (computed from the
reference circuit's part and tunnel counts); test numbers come from tests/RESULTS.md.
"""
import html, json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import plan2_data as P
import plan2_content as C

ROOT = os.path.dirname(os.path.dirname(HERE))
OUTDIR = os.path.join(ROOT, '2.0')
PDF = os.path.join(OUTDIR, 'CHRONOS_2.0_Team_Build_Plan.pdf')
SCR = 'file://' + os.path.join(ROOT, 'docs', 'pdf_assets', 'screens')
INK, INK2, GRID, SURF = '#1f2328', '#5b6670', '#e3e7eb', '#ffffff'
FONT = "Inter, 'DejaVu Sans', sans-serif"
MONO = "'JetBrains Mono', 'DejaVu Sans Mono', monospace"
esc = lambda s: html.escape(str(s), quote=False)


def md(s):
    s = esc(s)
    s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
    s = re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', s)
    return s


def fmt_h(h):
    return ('%.2f' % h).rstrip('0').rstrip('.') + ' h'


# ----------------------------------------------------------------------------- data
SCHED = P.schedule()
TOT = P.totals(SCHED)
RES = P.results()
STEPS = []                     # chronological numbered steps (rows of the timeline)
for s in SCHED:
    off = {'A': 0.0, 'B': 0.0, 'AB': 0.0}
    for who in ('AB', 'A', 'B'):
        for g in s['segs']:
            if g['who'] != who:
                continue
            STEPS.append(dict(n=len(STEPS) + 1, session=s['id'], week=s['week'], start=off[who], **g))
            off[who] += g['hours']
SESS_IDS = [s['id'] for s in SCHED] + ['W4']
PHASE_ORDER = ['setup'] + [k for k, _, _ in P.PHASES]
PHASE_NAME = dict(P.PHASE_LABEL, setup='Team set-up & merges')


def vec_text(key):
    v = P.VECTOR.get(key)
    if not v:
        return None
    r = RES.get(v)
    return v, (r[1] if r else None)


# ----------------------------------------------------------------------------- SVG helpers
def svg(w, h, body, style='width:100%'):
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" style="%s" font-family="%s">%s</svg>'
            % (w, h, style, FONT, body))


def text(x, y, s, size=10, anchor='start', weight=400, fill=INK, mono=False):
    return ('<text x="%.1f" y="%.1f" font-size="%s" text-anchor="%s" font-weight="%s" fill="%s"%s>%s</text>'
            % (x, y, size, anchor, weight, fill, ' font-family="%s"' % MONO if mono else '', esc(s)))


def badge(x, y, who, r=8):
    """Owner badge: A = solid ink, B = ink ring, A+B = half/half. Never colour-only."""
    if who == 'A':
        return ('<circle cx="%g" cy="%g" r="%g" fill="%s"/>' % (x, y, r, INK) +
                text(x, y + 3.4, 'A', 9, 'middle', 700, '#ffffff'))
    if who == 'B':
        return ('<circle cx="%g" cy="%g" r="%g" fill="#ffffff" stroke="%s" stroke-width="1.6"/>' % (x, y, r - 0.8, INK) +
                text(x, y + 3.4, 'B', 9, 'middle', 700, INK))
    return ('<rect x="%g" y="%g" width="%g" height="%g" rx="%g" fill="#ffffff" stroke="%s" stroke-width="1.4"/>'
            % (x - r - 7, y - r + 0.7, 2 * r + 14, 2 * r - 1.4, r - 1, INK) +
            text(x, y + 3.4, 'A+B', 8.5, 'middle', 700, INK))


def bar(x, y, w, h, color, r=4):
    return '<rect x="%.1f" y="%.1f" width="%.1f" height="%g" rx="%g" fill="%s"/>' % (x, y, max(w, 2), h, r, color)


# ----------------------------------------------------------------------------- the timeline
def gantt():
    W, LBL, X0, X1 = 1080, 300, 305, 1066
    ncol = len(SESS_IDS)
    cw = (X1 - X0) / float(ncol)
    hpx = (cw - 6) / 3.0                       # one column holds a 3-hour session
    top, rowh = 60, 17.4
    rows = len(STEPS) + 2                       # + merge row + buffer row
    H = top + rowh * rows + 34
    o = []
    weeks = [(1, 'Week 1', 0, 3), (2, 'Week 2', 3, 6), (3, 'Week 3', 6, 9), (4, 'Week 4', 9, 10)]
    for k, name, a, b in weeks:
        if k % 2 == 1:
            o.append('<rect x="%.1f" y="8" width="%.1f" height="%.1f" fill="#f4f6f8"/>' % (X0 + a * cw, (b - a) * cw,
                                                                                         H - 8 - 30))
        o.append(text(X0 + (a + b) / 2.0 * cw, 24, name, 11, 'middle', 650))
    for i, sid in enumerate(SESS_IDS):
        lab = 'Session %s' % sid[1:] if sid != 'W4' else 'buffer'
        o.append(text(X0 + (i + 0.5) * cw, 42, lab, 9, 'middle', 600, INK2))
        o.append('<line x1="%.1f" y1="48" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>'
                 % (X0 + i * cw, X0 + i * cw, H - 30, GRID))
    o.append('<line x1="%.1f" y1="48" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (X1, X1, H - 30, GRID))
    o.append(text(10, 42, '#   Who    Step', 9, 'start', 600, INK2))
    # merge row
    y = top
    o.append(text(10, y + 13, '◆', 11, 'start', 700))
    o.append(text(52, y + 13, 'Merge + re-test in the master (done by A)', 9.5, 'start', 600))
    for i, s in enumerate(SCHED):
        if s['merge']:
            cx, cy = X0 + (i + 1) * cw - 7, y + 9
            o.append('<path d="M%.1f,%.1f l6,6 l-6,6 l-6,-6 z" fill="%s"/>' % (cx, cy - 6, INK))
            o.append(text(cx - 9, cy + 4, s['merge'], 8.5, 'end', 700))
    y += rowh
    prev_session = None
    for st in STEPS:
        if st['session'] != prev_session:
            o.append('<line x1="8" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (y, X1, y, GRID))
            prev_session = st['session']
        o.append(text(10, y + 12.2, str(st['n']), 9.5, 'start', 700))
        o.append(badge(42, y + 8.6, st['who'], 7.4))
        name = st['label'] if st['key'] in ('KICKOFF', 'POWERON', 'VERIFY') else (
            st['key'] + (' (part %s)' % st['label'][-3:] if '/' in st['label'] else ''))
        o.append(text(64, y + 12.2, name, 9.5, 'start', 500))
        col = SESS_IDS.index(st['session'])
        bx = X0 + col * cw + 3 + st['start'] * hpx
        bw = st['hours'] * hpx - 2                       # 2px surface gap between touching bars
        o.append(bar(bx, y + 2.6, bw, 12, P.color_of(st['phase'])))
        o.append(text(bx + bw + 3, y + 12, fmt_h(st['hours']), 8, 'start', 500, INK2))
        y += rowh
    o.append('<line x1="8" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (y, X1, y, GRID))
    o.append(text(10, y + 13.5, '★', 10, 'start', 700))
    o.append(text(64, y + 13.5, 'Design report, user manual, demo video, spare time', 9.5, 'start', 500))
    bx = X0 + 9 * cw + 3
    o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="13" rx="4" fill="#ffffff" stroke="%s" stroke-width="1.2" '
             'stroke-dasharray="0"/>' % (bx, y + 3.5, cw - 6, INK2))
    o.append(text(bx + (cw - 6) / 2, y + 13.5, 'buffer', 8, 'middle', 600, INK2))
    y += rowh
    o.append('<line x1="8" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.2"/>' % (y, X1, y, INK))
    o.append(text(64, y + 14, 'Hours in the session (A / B)', 9.5, 'start', 700))
    for i, ss in enumerate(SCHED):
        a, b = P.lane_hours(ss, 'A'), P.lane_hours(ss, 'B')
        lab = fmt_h(a) if a == b else '%s / %s' % (fmt_h(a)[:-2], fmt_h(b))
        o.append(text(X0 + (i + 0.5) * cw, y + 14, lab, 9, 'middle', 700))
    o.append(text(X0 + 9.5 * cw, y + 14, '4–6 h', 9, 'middle', 700, INK2))
    y += rowh + 16
    # legend (own line) + note (next line)
    lx = 10
    for key in PHASE_ORDER:
        o.append(bar(lx, y - 9, 18, 10, P.color_of(key), 3))
        o.append(text(lx + 23, y, PHASE_NAME[key], 9.5, 'start', 500))
        lx += 36 + 6.2 * len(PHASE_NAME[key])
    o.append(text(10, y + 17, 'Bar length = estimated hours inside the session (one column = 3 h).  ◆ = A merges B’s new '
                  'circuits into the master and re-runs their tests.  A+B = both of you at one computer.', 9, 'start',
                  400, INK2))
    return svg(W, int(y + 24), ''.join(o), style='width:100%;max-height:150mm;display:block;margin:0 auto')


def hours_chart():
    W, X0, X1 = 1000, 120, 900
    maxh = max(sum(TOT[w].values()) for w in 'AB')
    scale = (X1 - X0) / (maxh * 1.02)
    o = []
    y = 14
    for w in 'AB':
        o.append(badge(22, y + 14, w, 10))
        o.append(text(40, y + 18, 'Partner %s' % w, 12, 'start', 650))
        x = X0
        for key in PHASE_ORDER:
            h = TOT[w].get(key, 0)
            if not h:
                continue
            bw = h * scale - 2
            o.append(bar(x, y, bw, 28, P.color_of(key), 4))
            lab = fmt_h(h)
            if bw > 7.2 * len(lab) + 8:
                o.append(text(x + 6, y + 18.5, lab, 10.5, 'start', 650, INK))
            x += h * scale
        o.append(text(x + 8, y + 19, '≈ %s' % fmt_h(sum(TOT[w].values())), 13, 'start', 700))
        y += 46
    lx, ly = X0, y + 4
    for key in PHASE_ORDER:
        if lx + 30 + 7.3 * len(PHASE_NAME[key]) > W:
            lx, ly = X0, ly + 22
        o.append(bar(lx, ly, 16, 13, P.color_of(key), 3))
        o.append(text(lx + 22, ly + 11.5, PHASE_NAME[key], 12.5, 'start', 500))
        lx += 40 + 7.3 * len(PHASE_NAME[key])
    return svg(W, int(ly + 24), ''.join(o))


def phase_strip():
    """Cover figure: total person-hours by phase (tall segmented bar)."""
    W, X0, X1 = 1000, 0, 1000
    tot = {k: TOT['A'].get(k, 0) + TOT['B'].get(k, 0) for k in PHASE_ORDER}
    s = sum(tot.values())
    o, x = [], X0
    for key in PHASE_ORDER:
        bw = tot[key] / s * (X1 - X0) - 2
        o.append(bar(x, 0, bw, 28, P.color_of(key), 4))
        lab = '%d%%' % round(100 * tot[key] / s)
        if bw > 40:
            o.append(text(x + 7, 19.5, lab, 13, 'start', 700, INK))
        x += tot[key] / s * (X1 - X0)
    lx, ly = 0, 54
    for key in PHASE_ORDER:
        lab = '%s · %s' % (PHASE_NAME[key], fmt_h(tot[key]))
        if lx + 30 + 7.6 * len(lab) > W:
            lx, ly = 0, ly + 24
        o.append(bar(lx, ly - 12, 16, 13, P.color_of(key), 3))
        o.append(text(lx + 22, ly, lab, 13, 'start', 500))
        lx += 40 + 7.6 * len(lab)
    return svg(W, ly + 10, ''.join(o))


def merge_flow():
    steps = [('1', 'B tests, then saves', 'Passed = expected, Failed 0'),
             ('2', 'B sends the file to A', '`CHRONOS_B.circ`'),
             ('3', 'A: File ▸ Merge…', 'tick only the new circuits'),
             ('4', '“Already exists?”', 'click Skip circuit'),
             ('5', 'A re-tests in the master', 'Save, back up, send to B')]
    W, bw, gap = 1000, 176, 30
    o = []
    for i, (n, t1, t2) in enumerate(steps):
        x = i * (bw + gap)
        o.append('<rect x="%d" y="6" width="%d" height="74" rx="8" fill="#f4f6f8" stroke="%s" stroke-width="1"/>'
                 % (x, bw, GRID))
        o.append('<circle cx="%d" cy="26" r="11" fill="%s"/>' % (x + 22, INK) + text(x + 22, 30, n, 11, 'middle', 700,
                                                                                 '#ffffff'))
        o.append(text(x + 39, 31, t1, 12.5, 'start', 700))
        o.append(text(x + 12, 62, t2.replace('`', ''), 12, 'start', 400, INK2))
        if i < len(steps) - 1:
            ax = x + bw + 4
            o.append('<path d="M%d,43 L%d,43" stroke="%s" stroke-width="2"/><path d="M%d,37 l8,6 l-8,6 z" fill="%s"/>'
                     % (ax, ax + gap - 12, INK, ax + gap - 12, INK))
    return svg(W, 86, ''.join(o))


def demo_strip():
    """Vertical timeline of the demonstration (times after SET is switched off)."""
    ev = [('0:00', 'SET off exactly on the reference second', 'clock runs from 14:23:00 ( 2:23:00 P)', False),
          ('≈ 0:10', '24-HOUR on, then off', '14:23:10, then 2:23:10 P', False),
          ('≈ 0:45', 'ALARM · COPY TIME · +1 to 14:25:30 · ALARM ON', 'AL  2:25:30 P, ARMED', False),
          ('≈ 1:00', 'STOPWATCH · START, then STOP at 10 s', 'St 00:00:10.0', False),
          ('≈ 1:10', 'TIMER · +1 to 00:01:05 · START', 'Cd counts down', False),
          ('≈ 1:25', 'CLOCK', 'timer keeps counting in the small display', False),
          ('start + 1:05', 'timer reaches zero (here ≈ 2:15)', 'DONE flashes 4 Hz, small display 00:00', True),
          ('2:30', 'alarm time (start + 2:30)', 'RINGING flashes 2 Hz', True),
          ('≈ 2:40', 'DISMISS', 'ringing stops, DONE keeps flashing', False),
          ('≈ 2:45', 'TIMER', 'Cd 00:00:00, DONE', False)]
    W, rh = 560, 44
    H = len(ev) * rh + 16
    o = ['<line x1="104" y1="14" x2="104" y2="%d" stroke="%s" stroke-width="2"/>' % (H - 14, GRID)]
    for i, (t, do, see, fixed) in enumerate(ev):
        y = 22 + i * rh
        o.append(text(92, y + 5, t, 13, 'end', 700, '#008a17' if fixed else INK))
        o.append('<circle cx="104" cy="%d" r="%g" fill="%s" stroke="#ffffff" stroke-width="2"/>'
                 % (y, 7 if fixed else 5.5, '#008a17' if fixed else INK))
        o.append(text(120, y + 5, do, 13, 'start', 650))
        o.append(text(120, y + 23, '→ ' + see, 12, 'start', 400, INK2))
    return svg(W, H, ''.join(o))


# ----------------------------------------------------------------------------- HTML
CSS = r"""
@page { size: A4; margin: 15mm 14mm 15mm 14mm; }
@page wide { size: A4 landscape; margin: 11mm 11mm 12mm 11mm; }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { margin: 0; font-family: Inter, 'DejaVu Sans', sans-serif; color: #1f2328; font-size: 9.6pt; line-height: 1.42;
       background: #ffffff; }
.wide { page: wide; }
.page { break-after: page; }
.page:last-child { break-after: auto; }
h1 { font-size: 34pt; line-height: 1.02; margin: 0; letter-spacing: -0.02em; font-weight: 800; }
h2 { font-size: 17pt; margin: 0 0 4pt; letter-spacing: -0.01em; font-weight: 750; }
h3 { font-size: 11.5pt; margin: 0 0 3pt; font-weight: 700; }
.kicker { font-size: 8.5pt; font-weight: 700; letter-spacing: 0.12em; text-transform: uppercase; color: #257de0; }
.lead { font-size: 11.5pt; color: #3c444c; margin: 6pt 0 10pt; }
.sub { color: #5b6670; margin: 0 0 8pt; }
p { margin: 0 0 5pt; }
code { font-family: 'JetBrains Mono', monospace; font-size: 0.86em; background: #f1f4f7; padding: 0 2pt; border-radius: 2pt; }
.hero { background: #1f2328; color: #ffffff; border-radius: 10pt; padding: 18pt 20pt 16pt; margin-bottom: 12pt; }
.hero .kicker { color: #8fc0f5; }
.hero h1 { color: #ffffff; }
.hero .lead { color: #d6dbe0; margin-bottom: 0; }
.names { display: flex; gap: 10pt; margin: 12pt 0 0; }
.names div { flex: 1; border: 1.2pt solid #5b6670; border-radius: 6pt; padding: 6pt 9pt; color: #d6dbe0; font-size: 9pt; }
.names b { color: #ffffff; font-size: 11pt; margin-right: 6pt; }
.tiles { display: flex; gap: 8pt; margin: 0 0 12pt; }
.tile { flex: 1; background: #f4f6f8; border-radius: 8pt; padding: 9pt 10pt 8pt; }
.tile .num { font-size: 23pt; font-weight: 800; letter-spacing: -0.02em; line-height: 1.05; }
.tile .cap { font-size: 8.4pt; color: #5b6670; margin-top: 2pt; }
.cols { display: flex; gap: 12pt; }
.cols > div { flex: 1; min-width: 0; }
.box { border: 1pt solid #e3e7eb; border-radius: 8pt; padding: 9pt 11pt; margin-bottom: 10pt; break-inside: avoid; }
.box.tint { background: #f7f9fb; }
.rule { display: flex; gap: 8pt; margin: 0 0 6pt; break-inside: avoid; }
.rule .n { flex: 0 0 18pt; height: 18pt; border-radius: 9pt; background: #1f2328; color: #fff; font-weight: 800;
           text-align: center; line-height: 18pt; font-size: 9pt; }
.rule .rt { display: block; font-weight: 700; }
ul.tight { margin: 2pt 0 0; padding-left: 13pt; }
ul.tight li { margin: 0 0 2pt; }
.session { break-inside: avoid; margin: 0 0 11pt; }
.shead { display: flex; align-items: center; gap: 8pt; background: #1f2328; color: #fff; border-radius: 7pt 7pt 0 0;
         padding: 6pt 10pt; }
.shead .t { font-size: 12.5pt; font-weight: 750; }
.shead .w { color: #aeb6be; font-size: 9pt; }
.shead .chips { margin-left: auto; display: flex; gap: 6pt; }
.chip { font-size: 8.4pt; font-weight: 650; border-radius: 10pt; padding: 1.5pt 7pt; background: #ffffff; color: #1f2328; }
.sbody { border: 1pt solid #e3e7eb; border-top: none; border-radius: 0 0 7pt 7pt; padding: 8pt 9pt 6pt; }
.lanes { display: flex; gap: 10pt; }
.lane { flex: 1; min-width: 0; }
.lanehead { display: flex; align-items: center; gap: 6pt; font-weight: 700; margin: 0 0 5pt; font-size: 10pt; }
.step { display: flex; gap: 7pt; margin: 0 0 7pt; break-inside: avoid; }
.step .bar { flex: 0 0 4pt; border-radius: 2pt; }
.step .c { flex: 1; min-width: 0; }
.step .title { font-weight: 700; font-size: 10pt; }
.step .title .h { font-weight: 600; color: #5b6670; font-size: 8.6pt; margin-left: 4pt; }
.step .from { font-size: 8.6pt; color: #3c444c; background: #f4f6f8; border-radius: 4pt; padding: 2pt 5pt; margin: 2pt 0 3pt; }
.step ol { margin: 0; padding-left: 13pt; font-size: 8.9pt; }
.step ol li { margin: 0 0 1.5pt; }
.step .test { font-size: 8.6pt; margin-top: 2pt; }
.step .test b { color: #008a17; }
.step .num { display: inline-block; min-width: 15pt; font-weight: 800; }
.merge { display: flex; gap: 8pt; align-items: flex-start; background: #f4f6f8; border-radius: 6pt; padding: 6pt 9pt;
         margin-top: 3pt; font-size: 8.9pt; break-inside: avoid; }
.merge .d { font-size: 12pt; line-height: 1; }
table { border-collapse: collapse; width: 100%; font-size: 8.5pt; }
th { text-align: left; font-weight: 700; border-bottom: 1.2pt solid #1f2328; padding: 3pt 4pt; }
td { border-bottom: 0.6pt solid #e3e7eb; padding: 2.6pt 4pt; vertical-align: top; }
thead { display: table-header-group; }
tr { break-inside: avoid; }
td.n, th.n { text-align: right; white-space: nowrap; }
table.est { font-size: 8pt; }
table.est td { padding: 1.7pt 4pt; }
table.est td:first-child { white-space: nowrap; }
.dot { display: inline-block; width: 8pt; height: 8pt; border-radius: 2pt; margin-right: 4pt; vertical-align: -0.5pt; }
.check { display: inline-block; width: 9pt; height: 9pt; border: 1pt solid #1f2328; border-radius: 2pt; }
.note { font-size: 8.4pt; color: #5b6670; }
.big-why { font-size: 10.5pt; }
figure { margin: 0; }
"""


def owner_badge_html(who):
    if who == 'A':
        return ('<span style="display:inline-block;width:15pt;height:15pt;border-radius:8pt;background:#1f2328;color:#fff;'
                'font-weight:800;font-size:8.5pt;text-align:center;line-height:15pt">A</span>')
    if who == 'B':
        return ('<span style="display:inline-block;width:15pt;height:15pt;border-radius:8pt;border:1.3pt solid #1f2328;'
                'color:#1f2328;font-weight:800;font-size:8.5pt;text-align:center;line-height:13pt;background:#fff">B</span>')
    return ('<span style="display:inline-block;border:1.3pt solid #1f2328;border-radius:8pt;padding:0 5pt;font-weight:800;'
            'font-size:8pt;line-height:13pt;background:#fff;color:#1f2328">A+B</span>')


def step_html(st):
    key = st['key']
    frm, todo = C.DO[key]
    if '/' in st['label']:                       # two-session circuit: show only its part
        part = st['label'][-3:]
        todo = [t for t in todo if t.startswith('Part %s' % part[0])] or todo
        if key == 'main' and part == '1/2':
            todo = todo[:1]
    title = st['label'] if key in ('KICKOFF', 'POWERON', 'VERIFY') else key
    if '/' in st['label']:
        title = '%s — part %s' % (key, st['label'][-3:])
    out = ['<div class="step"><div class="bar" style="background:%s"></div><div class="c">' % P.color_of(st['phase'])]
    out.append('<div class="title"><span class="num">%d</span>%s<span class="h">≈ %s</span></div>'
               % (st['n'], esc(title), fmt_h(st['hours'])))
    if frm and not (key == 'main' and st['label'].endswith('2/2')):
        out.append('<div class="from"><b>From your Lab 4 clock:</b> %s</div>' % md(frm))
    out.append('<ol>%s</ol>' % ''.join('<li>%s</li>' % md(t) for t in todo))
    vt = vec_text(key)
    last_part = '/' not in st['label'] or st['label'].endswith('2/2')
    if vt and last_part:
        v, n = vt
        extra = ''
        if key == 'CHRONOS_CORE':
            r2 = RES.get('system_concurrency.txt')
            extra = ' and <code>system_concurrency.txt</code> → <b>Passed %s</b>' % format(r2[1], ',') if r2 else ''
        out.append('<div class="test">✔ <b>Test:</b> load <code>tests/vectors/%s</code> on <code>%s</code> → '
                   '<b>Passed %s, Failed 0</b>%s</div>' % (v, key, format(n, ',') if n else '?', extra))
    if key in P.GUIDE:
        out.append('<div class="note">Exact parts and tunnel names: Guide %s (<code>%s</code>).</div>'
                   % (P.GUIDE[key], esc([f for f in os.listdir(os.path.join(ROOT, 'CHRONOS_Documentation'))
                                         if f.startswith(P.GUIDE[key] + '_')][0])))
    out.append('</div></div>')
    return ''.join(out)


def session_html(s):
    steps = [st for st in STEPS if st['session'] == s['id']]
    a, b = P.lane_hours(s, 'A'), P.lane_hours(s, 'B')
    joint = all(st['who'] == 'AB' for st in steps)
    chips = ('<span class="chip">together ≈ %s</span>' % fmt_h(a)) if joint else (
        '<span class="chip">A ≈ %s</span><span class="chip">B ≈ %s</span>' % (fmt_h(a), fmt_h(b)))
    o = ['<div class="session"><div class="shead"><span class="t">Session %s</span><span class="w">Week %d</span>'
         '<span class="chips">%s</span></div><div class="sbody">' % (s['id'][1:], s['week'], chips)]
    if joint:
        o.append('<div class="lanehead">%s Together</div>' % owner_badge_html('AB'))
        o.extend(step_html(st) for st in steps)
    else:
        o.append('<div class="lanes">')
        for w in ('A', 'B'):
            o.append('<div class="lane"><div class="lanehead">%s Partner %s</div>%s</div>'
                     % (owner_badge_html(w), w, ''.join(step_html(st) for st in steps if st['who'] == w)))
        o.append('</div>')
    if s['merge']:
        new, skip = C.MERGES[s['merge']]
        o.append('<div class="merge"><span class="d">◆</span><div><b>%s — A merges B’s work</b> (≈ 15 min): File ▸ Merge… '
                 '→ choose B’s file → tick <b>%s</b> → %s. Re-run their tests in the master, Save, keep '
                 '<code>CHRONOS_master_%s.circ</code>, send the master to B.</div></div>'
                 % (s['merge'], ', '.join(new), esc(skip), s['merge']))
    o.append('</div></div>')
    return ''.join(o)


def estimates_table():
    rows = []
    for st in STEPS:
        key = st['key']
        if key in ('KICKOFF', 'POWERON', 'VERIFY') or ('/' in st['label'] and not st['label'].endswith('2/2')):
            continue
        p, t, x = P.counts()[key]
        vt = vec_text(key)
        rows.append('<tr><td><span class="dot" style="background:%s"></span>%s</td><td>%s</td><td>%s</td>'
                    '<td class="n">%d</td><td class="n">%d</td><td class="n">%s</td><td>%s</td></tr>'
                    % (P.color_of(st['phase']), esc(key), owner_badge_html(st['who']), st['session'], p, t,
                       fmt_h(P.estimate_h(key)) + ('*' if key in P.REUSE else ''),
                       ('<code>%s</code> · %s rows' % (vt[0], format(vt[1], ','))) if vt else
                       'GUI check in session 8'))
    return ('<table class="est"><thead><tr><th>Circuit</th><th>Who</th><th>Session</th><th class="n">Parts</th>'
            '<th class="n">Tunnels</th><th class="n">Est.</th><th>Its test</th></tr></thead><tbody>%s</tbody></table>'
            % ''.join(rows))


def progress_board():
    rows = []
    for st in STEPS:
        vt = vec_text(st['key'])
        last = '/' not in st['label'] or st['label'].endswith('2/2')
        test = ('%s → %s' % (vt[0], format(vt[1], ','))) if (vt and last) else ('demo + all vectors' if st['key'] ==
                                                                                 'VERIFY' else '—')
        name = st['label'] if st['key'] in ('KICKOFF', 'POWERON', 'VERIFY') else st['key'] + (
            ' (%s)' % st['label'][-3:] if '/' in st['label'] else '')
        rows.append('<tr><td class="n"><b>%d</b></td><td>%s</td><td>S%s</td><td><span class="dot" style="background:%s">'
                    '</span>%s</td><td class="n">%s</td><td><code>%s</code></td><td><span class="check"></span></td>'
                    '<td style="width:20mm"></td></tr>' % (st['n'], owner_badge_html(st['who']), st['session'][1:],
                                                          P.color_of(st['phase']), esc(name), fmt_h(st['hours']),
                                                          esc(test)))
        s = [x for x in SCHED if x['id'] == st['session']][0]
        nxt = [x for x in STEPS if x['n'] == st['n'] + 1]
        if s['merge'] and (not nxt or nxt[0]['session'] != st['session']):
            rows.append('<tr><td class="n">◆</td><td>%s</td><td>S%s</td><td><b>%s</b> merge + re-test</td>'
                        '<td class="n">0.25 h</td><td>merged tests pass</td><td><span class="check"></span></td><td></td>'
                        '</tr>' % (owner_badge_html('A'), st['session'][1:], s['merge']))
    return ('<table><thead><tr><th class="n">#</th><th>Who</th><th>When</th><th>Step</th><th class="n">Est.</th>'
            '<th>Test → must pass</th><th>Done</th><th>Date</th></tr></thead><tbody>%s</tbody></table>' % ''.join(rows))


def build_html():
    ta, tb = sum(TOT['A'].values()), sum(TOT['B'].values())
    total = ta + tb
    n_merges = sum(1 for s in SCHED if s['merge'])
    pages = []
    # ---------------------------------------------------------------- 1 cover
    rules = ''.join('<div class="rule"><div class="n">%d</div><div><span class="rt">%s</span>%s</div></div>' % (i + 1, esc(t), md(d))
                    for i, (t, d) in enumerate(C.RULES[:4]))
    pages.append("""
<div class="page">
 <div class="hero">
  <div class="kicker">CHRONOS 2.0 · team build plan</div>
  <h1>Build CHRONOS<br>together</h1>
  <p class="lead">A step-by-step plan for two people to rebuild the CHRONOS multi-function clock in Logisim, starting
  from your Lab 4 digital clock. Follow the sessions in order, test every block, merge, and it will work.</p>
  <div class="names"><div><b>A</b>master file · name: ______________</div>
  <div><b>B</b>builds alongside · name: ______________</div></div>
 </div>
 <div class="tiles">
  <div class="tile"><div class="num">≈ %d h</div><div class="cap">of work each (estimate, ±30%%)</div></div>
  <div class="tile"><div class="num">9</div><div class="cap">sessions of 2–3 hours</div></div>
  <div class="tile"><div class="num">3 + 1</div><div class="cap">weeks: build, then a buffer week</div></div>
  <div class="tile"><div class="num">21</div><div class="cap">circuits, each tested on its own</div></div>
  <div class="tile"><div class="num">%d</div><div class="cap">merges into one master file</div></div>
 </div>
 <h3>Where the %s of team time goes</h3>
 <figure style="margin:4pt 0 12pt">%s</figure>
 <div class="cols">
  <div><h3>The four rules that make it work</h3>%s</div>
  <div>
   <h3>What you need</h3>
   <ul class="tight">
    <li><b>Logisim-Evolution 5.0.0</b> on both computers (same version as your Lab 4 file).</li>
    <li>Your Lab 4 clock: <code>original/Lab4.circ</code>.</li>
    <li>The finished reference <code>CHRONOS.circ</code> to compare with.</li>
    <li>The test files in <code>tests/vectors/</code>.</li>
    <li>The detailed build guides in <code>CHRONOS_Documentation/</code> — this plan says <i>when</i> and <i>who</i>;
        the guides list every part and tunnel name.</li>
   </ul>
   <h3 style="margin-top:8pt">How to read this plan</h3>
   <ul class="tight">
    <li><b>Page 2</b>: the timeline. <b>Page 3</b>: how long it takes.</li>
    <li><b>Page 4</b>: how two people share one Logisim project.</li>
    <li><b>Pages 5+</b>: every session, step by step.</li>
    <li><b>Last page</b>: a progress board to tick off.</li>
   </ul>
  </div>
 </div>
</div>""" % (round(max(ta, tb)), n_merges, fmt_h(total), phase_strip(), rules))
    # ---------------------------------------------------------------- 2 timeline (landscape)
    pages.append("""
<div class="page wide">
 <div class="kicker">The timeline</div>
 <h2>Who builds what, session by session</h2>
 <p class="sub">Each row is one step, in the order you do them. A and B work side by side in each session, then A merges
 the work (◆). In week 3 you join everything together.</p>
 <figure>%s</figure>
</div>""" % gantt())
    # ---------------------------------------------------------------- 3 how long
    pages.append("""
<div class="page">
 <div class="kicker">How long will it take?</div>
 <h2>About %d hours each — 9 sessions over 3 weeks</h2>
 <p class="lead">%s of work in total (%s for A, %s for B, counting the sessions you do together for both of you).
 At three sessions a week you finish building in three weeks and keep week 4 free for the report, the manual, the demo
 video and any fixes.</p>
 <figure style="margin:2pt 0 10pt">%s</figure>
 <div class="box tint"><b>How we estimated.</b> We counted the finished circuit: %d parts and %s tunnels in 21 circuits.
 We assumed <b>45 s per part</b> (place it and set it up), <b>25 s per tunnel</b> (with its short wire) and <b>15 minutes
 of testing per circuit</b>; circuits marked * reuse a copy of an earlier drawing and get 20–40%% off. People new to the
 tunnel style are slower on the first two sessions and faster afterwards, so treat every number as ±30%%. If a session
 runs long, move the rest to the next one — the order matters, the dates do not.</div>
 %s
</div>""" % (round(max(ta, tb)), fmt_h(total), fmt_h(ta), fmt_h(tb), hours_chart(),
             sum(v[0] for v in P.counts().values()), format(sum(v[1] for v in P.counts().values()), ','),
             estimates_table()))
    # ---------------------------------------------------------------- 4 teamwork
    allrules = ''.join('<div class="rule"><div class="n">%d</div><div><span class="rt">%s</span>%s</div></div>' % (i + 1, esc(t), md(d))
                       for i, (t, d) in enumerate(C.RULES))
    pages.append("""
<div class="page">
 <div class="kicker">Working as two</div>
 <h2>One project, two people</h2>
 <p class="lead">Logisim cannot open one file on two computers at once. So each of you builds in your own file, and
 A copies B’s finished circuits into the master with <b>File ▸ Merge…</b>.</p>
 <figure style="margin:4pt 0 8pt">%s</figure>
 <div class="box tint"><b>Checked in Logisim-Evolution 5.0.0.</b> File ▸ Merge… opens a list “Select circuit(s) to merge
 into the project” with an <i>Include dependencies</i> tick box. For every circuit that is already in the master it asks
 <i>Replace existing circuit / Rename / Skip circuit</i> — choose <b>Skip circuit</b>. We merged a test file this way:
 <code>TIMEBASE</code> (which uses <code>MOD32_Prescaler</code>) still passed all 159 of its test rows afterwards. Use
 <b>Replace</b> only on purpose: in merge M5 for <code>main</code>, or to bring in a fixed version of one circuit.</div>
 <div class="cols">
  <div><h3>Team rules</h3>%s</div>
  <div>
   <h3>Every session</h3>
   <div class="box"><b>Start (5 min)</b><ul class="tight">
     <li>A opens the master. B takes the newest master from A and saves it as <code>CHRONOS_B.circ</code>.</li>
     <li>Open the guide named on your step card.</li></ul></div>
   <div class="box"><b>End (10–15 min)</b><ul class="tight">
     <li>Run the test for each circuit you finished. Failed must be 0.</li>
     <li>B saves and sends <code>CHRONOS_B.circ</code> to A; A merges (◆).</li>
     <li>Two-minute check-in: what is done, what is next, anything odd.</li></ul></div>
   <h3>Why this order</h3>
   <p>Each block is built only after the blocks it uses: the counter cells come first because every timer uses them;
   <code>MOD32_Prescaler</code> before anything that counts seconds; the four engines need only the cells; the display
   needs <code>HOUR12_CONVERTER</code>; <code>CHRONOS_CORE</code> needs everything.</p>
  </div>
 </div>
</div>""" % (merge_flow(), allrules))
    # ---------------------------------------------------------------- 5+ sessions
    sess_html = ''.join(session_html(s) for s in SCHED)
    pages.append("""
<div class="page">
 <div class="kicker">Step by step</div>
 <h2>The sessions</h2>
 <p class="sub">Do the numbered steps in order. Every coloured step ends with a test that must say <b>Failed 0</b>
 before anyone builds on it.</p>
 %s
 <div class="session"><div class="shead"><span class="t">Week 4</span><span class="w">buffer</span>
 <span class="chips"><span class="chip">plan 4–6 h each</span></span></div><div class="sbody">
 <ul class="tight"><li>Write the design report and the user manual in your own words (the documents in
 <code>CHRONOS_Documentation/</code> are your reference).</li>
 <li>Record the demonstration video (up to 6 minutes, presenter visible) — rehearse with the pacing on the next page.</li>
 <li>Spare time for anything that slipped. If you are ahead of plan, rehearse again.</li></ul></div></div>
</div>""" % sess_html)
    # ---------------------------------------------------------------- demo + troubleshooting
    pages.append("""
<div class="page">
 <div class="kicker">Session 9 and demo day</div>
 <h2>The demonstration in under 3 minutes</h2>
 <p class="sub">Example recording time 14:23:00. Before the clock: SET on, RESET ALL, +1 keys to 14:23:00. Green times
 are fixed by the circuit; the others are a pacing that leaves room for mistakes.</p>
 <div class="cols" style="align-items:flex-start">
  <div style="flex:1.15">%s</div>
  <div style="flex:0.85"><img src="%s/panel_both_lit.png" style="width:100%%;border:1pt solid #e3e7eb;border-radius:6pt">
   <div class="note" style="margin-top:3pt">What success looks like: the finished panel (reference circuit, Logisim
   5.0.0) with the alarm RINGING and the timer DONE at the same time.</div></div>
 </div>
 <div class="cols" style="margin-top:8pt">
  <div class="box"><h3>When something does not work</h3>
   <table><thead><tr><th>You see</th><th>Do this</th></tr></thead><tbody>
    <tr><td>Nothing moves</td><td>Simulate ▸ Auto-Tick Enabled (Ctrl+K)</td></tr>
    <tr><td>Seconds too fast or slow</td><td>Simulate ▸ Auto-Tick Frequency must be 64.0 Hz</td></tr>
    <tr><td>Orange wire</td><td>A tunnel’s Data Bits differ from its pin</td></tr>
    <tr><td>Blue value</td><td>A tunnel name has a typo or wrong capital letter</td></tr>
    <tr><td>Red wire</td><td>Two outputs drive the same name</td></tr>
    <tr><td>Test: “pin not found”</td><td>A pin label differs from the test file</td></tr>
    <tr><td>Seconds not 00 after setting</td><td>SET freezes the seconds: press RESET ALL while SET is on</td></tr>
    <tr><td>A merge brought an old copy</td><td>You clicked Replace: merge the right file again, Replace that circuit</td></tr>
   </tbody></table></div>
  <div class="box tint"><h3>You are finished when</h3>
   <ul class="tight">
    <li>every test on the progress board says <b>Failed 0</b>;</li>
    <li><code>CHRONOS_CORE</code> passes <code>system_demo.txt</code> (%s rows) and <code>system_concurrency.txt</code>
        (%s rows);</li>
    <li>the panel shows <code>CL 12:00:00 A</code> at power-on and counts real seconds at 64 Hz;</li>
    <li>you can run the demonstration twice in a row without a mistake.</li></ul>
   <p class="note" style="margin-top:6pt">The reference design behind this plan passes all of these: 39,406 test rows,
   0 failures, plus a click-through of the demo in the Logisim window.</p></div>
 </div>
</div>""" % (demo_strip(), SCR, format(RES['system_demo.txt'][1], ','), format(RES['system_concurrency.txt'][1], ',')))
    # ---------------------------------------------------------------- progress board
    pages.append("""
<div class="page">
 <div class="kicker">Print me</div>
 <h2>Progress board</h2>
 <p class="sub">Tick a step only when its test passes. Estimated hours help you see if you are on track.</p>
 %s
</div>""" % progress_board())
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>CHRONOS 2.0 Team Build Plan</title>'
            '<style>%s</style></head><body>%s</body></html>' % (CSS, ''.join(pages)))


def render():
    os.makedirs(OUTDIR, exist_ok=True)
    work = os.environ.get('CHRONOS_HTML_DIR') or OUTDIR
    os.makedirs(work, exist_ok=True)
    hp = os.path.join(work, 'plan2.html')
    open(hp, 'w').write(build_html())
    style = ("font-family: Inter, sans-serif; font-size: 7pt; color: #5b6670; width: 100%; padding: 0 14mm; "
             "display: flex; justify-content: space-between;")
    jobs = [{'html': hp, 'pdf': PDF,
             'header': '<div style="%s"><span style="font-weight:700;color:#257de0">CHRONOS 2.0</span>'
                       '<span>Team build plan</span></div>' % style,
             'footer': '<div style="%s"><span>Build it together · estimates ±30%%</span><span>Page '
                       '<span class="pageNumber"></span> of <span class="totalPages"></span></span></div>' % style}]
    jp = os.path.join(work, 'plan2_jobs.json')
    json.dump(jobs, open(jp, 'w'))
    subprocess.run(['node', os.path.join(HERE, 'render_pdf.js'), jp], check=True, stdout=subprocess.DEVNULL)
    if work == OUTDIR:
        os.remove(hp)
        os.remove(jp)
    print('wrote', os.path.relpath(PDF, ROOT))


if __name__ == '__main__':
    render()
