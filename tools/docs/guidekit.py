"""Turn a subcircuit (CircuitDoc + hand-written content) into build-guide HTML sections."""
import collections, os, re
from htmlkit import table, figure, inline, esc, md, callout
import netdata
from netdata import settings, port_label, LIBRARY, GATES

ROOT = netdata.ROOT
VEC_DIR = os.path.join(ROOT, 'tests', 'vectors')

# What a component is called in the Logisim explorer / toolbar, and which library folder holds it
PLACE_NAME = {'Text': 'Label'}


def vector_rows(fname):
    path = os.path.join(VEC_DIR, fname)
    n = 0
    for line in open(path):
        s = line.strip()
        if s and not s.startswith('#') and not s.startswith('CLK ') and not re.match(r'^[A-Za-z_]', s):
            n += 1
    return n


def results():
    """{vector file: (circuit, passed, failed)} parsed from tests/RESULTS.md."""
    out = {}
    path = os.path.join(ROOT, 'tests', 'RESULTS.md')
    for m in re.finditer(r'(\w+):(\S+\.txt)\s+passed\s+(\d+)\s+failed\s+(\d+)', open(path).read()):
        out[m.group(2)] = (m.group(1), int(m.group(3)), int(m.group(4)))
    return out


def library_of(c):
    if c.lib is None:
        return 'this project'
    return LIBRARY.get(c.lib, '?')


def gate_settings(c):
    s = settings(c)
    if c.name in GATES and not any(k == 'Number Of Inputs' for k, _ in s):
        s.insert(0, ('Number Of Inputs', '2'))
    if c.name in GATES + ('NOT Gate',) and not any(k == 'Data Bits' for k, _ in s):
        pass
    return s


def purpose_of(d, net, glossary):
    lab = sorted(net.labels)[0]
    auto = d.describe(net)
    g = glossary.get(lab)
    if g and auto and auto not in g and not auto.startswith(('output ', 'input pin', 'bus joined', 'flip-flop state')):
        if len(auto) < 48:
            return '%s (= %s)' % (g, auto)
    return g or auto


def conn_html(d, comp):
    rows = d.connections(comp)
    out = []
    order = {'in': 0, 'out': 1}
    rows = sorted(rows, key=lambda r: (order[r[1]], natural_port(r[0])))
    for (pl, io, txt, w, pname) in rows:
        wtxt = ' <span class="muted">(%d-bit)</span>' % w if w > 1 else ''
        if txt is None:
            out.append('<span class="nc">%s — not connected</span>' % esc(pl))
        else:
            arrow = '→' if io == 'out' else '←'
            out.append('%s <span class="io">%s</span> <b>%s</b>%s' % (esc(pl), arrow, esc(txt), wtxt))
    return '<div class="conn">%s</div>' % '<br>'.join(out)


def natural_port(p):
    return [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', p)]


def place_cell(d, c):
    name = PLACE_NAME.get(c.name, c.name)
    lib = library_of(c)
    ref = d.refname(c)
    return ('<span class="place">%s</span> <span class="lib">%s</span><br>'
            '<span class="small">%s</span> <span class="pos">@(%d,%d)</span>' % (esc(name), esc(lib), esc(ref), c.x, c.y))


def settings_cell(c):
    s = gate_settings(c)
    if c.name == 'Pin' and c.attrs.get('type') != 'output' and not c.attrs.get('label'):
        s = [('Type', 'Input (used as a toggle switch)'), ('Facing', 'East'), ('Appearance', 'Classic Logisim')]
    if not s:
        return '<span class="muted">defaults</span>'
    return '<br>'.join('%s = <b>%s</b>' % (esc(k), esc(v)) for k, v in s)


def placement_table(d, comps, stepno):
    rows = []
    k = 0
    for c in comps:
        if c.name == 'Text':
            continue
        k += 1
        rows.append(['%d.%d' % (stepno, k), place_cell(d, c), settings_cell(c), conn_html(d, c)])
    if not rows:
        return ''
    return table(['#', 'Place (library) · reference name · position', 'Set these attributes',
                  'Connect each pin to a tunnel'], rows, cls='compact step-io', raw=True,
                 widths=['6%', '27%', '23%', '44%'])


def captions_in(comps):
    return [c.attrs['text'] for c in comps if c.name == 'Text']


def pins_table(d, glossary):
    rows = []
    ins = sorted([c for c in d.parts if c.name == 'Pin' and c.attrs.get('type') != 'output'], key=lambda c: c.y)
    outs = sorted([c for c in d.parts if c.name == 'Pin' and c.attrs.get('type') == 'output'], key=lambda c: c.y)
    for i, c in enumerate(ins):
        lab = c.attrs.get('label', '')
        rows.append([str(i + 1), 'in', '<code>%s</code>' % esc(lab), c.attrs.get('width', '1'), inline(glossary.get(lab, ''))])
    for i, c in enumerate(outs):
        lab = c.attrs.get('label', '')
        net = d.signal(c, 'p')
        note = glossary.get(lab, '')
        if net and net != lab:
            note = (note + ' ' if note else '') + '(shows internal signal `%s`)' % net
        rows.append([str(i + 1), 'out', '<code>%s</code>' % esc(lab), c.attrs.get('width', '1'), inline(note)])
    return table(['Order', 'Dir.', 'Pin label', 'Bits', 'Meaning'], rows, cls='compact', raw=True,
                 widths=['8%', '7%', '20%', '7%', '58%'])


def inventory_rows(d, step_titles=None):
    rows = []
    for (name, lib, key), comps in d.inventory().items():
        cfg = ', '.join('%s %s' % (k, v) for k, v in key) or 'defaults'
        if name in GATES and 'Number Of Inputs' not in cfg:
            cfg = ('Number Of Inputs 2' + (', ' + cfg if cfg != 'defaults' else ''))
        steps = collections.Counter()
        for c in comps:
            steps[c.step or 'TITLE NOTES'] += 1
        used = '; '.join(('%s' % (s if s != 'PINS' else 'interface pins')) for s in steps)
        if name == 'Pin':
            used = 'interface pins'
        nm = PLACE_NAME.get(name, name)
        if lib is None:
            used = ', '.join(c.attrs.get('label', '') for c in comps)
        rows.append([nm, library_of(comps[0]), str(len(comps)), cfg, used])
    return rows


def connection_rows(d, glossary):
    rows = []
    for net in d.labelled_nets():
        lab = sorted(net.labels)[0]
        drv = net.drivers()
        snk = net.sinks()
        dtxt = ', '.join('%s.%s' % (d.refname(c), port_label(c, p)) for c, p in drv) or '—'
        stxt = ', '.join('%s.%s' % (d.refname(c), port_label(c, p)) for c, p in snk) or '—'
        rows.append(['<code>%s</code>' % esc(lab), str(net.width), '<span class="conn">%s</span>' % esc(dtxt),
                     '<span class="conn">%s</span>' % esc(stxt), inline(purpose_of(d, net, glossary))])
    return rows


def connection_table(d, glossary):
    return table(['Signal (tunnel)', 'Bits', 'Source (driver)', 'Destinations', 'Purpose'],
                 connection_rows(d, glossary), cls='compact', raw=True, widths=['14%', '5%', '22%', '33%', '26%'])


def checklist(items):
    return '<ul class="checklist">%s</ul>' % ''.join('<li>%s</li>' % inline(i) for i in items)


def count_summary(d):
    cnt = collections.Counter()
    for c in d.parts:
        cnt[PLACE_NAME.get(c.name, c.name) + (' (Label %s)' % c.attrs.get('label') if c.lib is None and False else '')] += 1
    parts = ['%d × %s' % (v, k) for k, v in sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))]
    return ', '.join(parts)
