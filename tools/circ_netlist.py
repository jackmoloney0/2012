"""Reconstruct per-circuit netlists from a Logisim-Evolution (3.8/3.9) .circ file.

Port geometry is taken from the Logisim-Evolution v3.9.0 source. Usage:
    python3 -I circ_netlist.py FILE.circ [CIRCUIT_NAME ...]
Prints every net (after merging tunnels with equal labels) with the component ports on it.
"""
import sys, collections
import xml.etree.ElementTree as ET

DIRS = {'east': (1, 0), 'west': (-1, 0), 'north': (0, -1), 'south': (0, 1)}


def rot(dx, dy, frm, to):
    """Rotate an offset defined for facing `frm` to facing `to` (Logisim's Location.rotate)."""
    order = ['east', 'north', 'west', 'south']  # counter-clockwise
    steps = (order.index(to) - order.index(frm)) % 4
    for _ in range(steps):  # 90 deg CCW in screen coords (y down): (x,y)->(y,-x)
        dx, dy = dy, -dx
    return dx, dy


def attrs_of(comp):
    return {a.get('name'): a.get('val') for a in comp.findall('a')}


def gate_ports(name, a):
    facing = a.get('facing', 'east')
    n = int(a.get('inputs', '2'))
    size = {'30': 30, '50': 50, '70': 70}.get(a.get('size', '50'), 50)
    bonus = 10 if name in ('XOR Gate', 'XNOR Gate', 'Odd Parity', 'Even Parity') else 0
    neg_out = name in ('NAND Gate', 'NOR Gate', 'XNOR Gate')
    axis = size + bonus + (10 if neg_out else 0)
    ports = [('out', 0, 0)]
    for i in range(n):
        if n <= 3:
            if size < 40:
                s0, sd, sle = -5, 10, 10
            elif size < 60 or n <= 2:
                s0, sd, sle = -10, 20, 20
            else:
                s0, sd, sle = -15, 30, 30
        elif n == 4 and size >= 60:
            s0, sd, sle = -5, 20, 0
        else:
            s0, sd, sle = -5, 10, 10
        if n & 1:
            dy = s0 * (n - 1) + sd * i
        else:
            dy = s0 * n + sd * i
            if i >= n // 2:
                dy += sle
            if n == 4 and size >= 60:
                dy -= 10
        dx = axis
        negated = a.get('negate%d' % i, 'false') == 'true'
        if negated:
            dx += 10
        if facing == 'north':
            p = (dy, dx)
        elif facing == 'south':
            p = (dy, -dx)
        elif facing == 'west':
            p = (dx, dy)
        else:
            p = (-dx, dy)
        ports.append(('in%d%s' % (i, '~' if negated else ''), p[0], p[1]))
    return ports


def not_ports(a):
    facing = a.get('facing', 'east')
    d = -20 if a.get('size') == '20' else -30
    dx, dy = rot(d, 0, 'east', facing)
    return [('out', 0, 0), ('in', dx, dy)]


def ff_ports(name, a):
    classic = a.get('appearance', 'logisim_evolution') == 'classic'
    two = name in ('J-K Flip-Flop', 'S-R Flip-Flop')
    names = {'J-K Flip-Flop': ('J', 'K'), 'S-R Flip-Flop': ('S', 'R'), 'D Flip-Flop': ('D',), 'T Flip-Flop': ('T',)}[name]
    if classic:
        if two:
            ins = [(names[0], -40, 0), (names[1], -40, 20), ('CLK', -40, 10)]
        else:
            ins = [(names[0], -40, 20), ('CLK', -40, 0)]
        rest = [('Q', 0, 0), ('Qn', 0, 20), ('R', -10, 30), ('S', -30, 30)]
    else:
        if two:
            ins = [(names[0], -10, 10), (names[1], -10, 30), ('CLK', -10, 50)]
        else:
            ins = [(names[0], -10, 10), ('CLK', -10, 50)]
        rest = [('Q', 50, 10), ('Qn', 50, 50), ('R', 20, 60), ('S', 20, 0)]
    return ins + rest


def splitter_ports(a):
    facing = a.get('facing', 'east')
    appear = a.get('appear', 'left')
    fanout = int(a.get('fanout', '2'))
    incoming = int(a.get('incoming', '2'))
    spacing = int(a.get('spacing', '1'))
    justify = 0 if appear in ('center', 'legacy') else (1 if appear == 'right' else -1)
    width, gap = 20, spacing * 10
    if facing in ('north', 'south'):
        m = 1 if facing == 'north' else -1
        dx0 = gap * ((fanout + 1) // 2 - 1) if justify == 0 else (-10 if m * justify < 0 else (10 + gap * (fanout - 1)))
        dy0, ddx, ddy = -m * width, -gap, 0
    else:
        m = -1 if facing == 'west' else 1
        dx0 = m * width
        dy0 = -gap * (fanout // 2) if justify == 0 else (10 if m * justify > 0 else -(10 + gap * (fanout - 1)))
        ddx, ddy = 0, gap
    # bit -> end mapping
    if fanout >= incoming:
        default = {b: b for b in range(incoming)}
    else:
        per, extra = divmod(incoming, fanout)
        default, cur, left = {}, -1, 0
        for b in range(incoming):
            if left == 0:
                cur += 1
                left = per + (1 if extra > 0 else 0)
                if extra > 0:
                    extra -= 1
            default[b] = cur
            left -= 1
    ends = collections.defaultdict(list)
    for b in range(incoming):
        v = a.get('bit%d' % b)
        e = default[b] if v is None else (None if v == 'none' else int(v))
        if e is not None:
            ends[e].append(b)
    ports = [('comb', 0, 0)]
    for e in range(fanout):
        bits = ends.get(e, [])
        label = 'end%d[%s]' % (e, ','.join(map(str, bits)))
        ports.append((label, dx0 + e * ddx, dy0 + e * ddy))
    return ports


def mux_ports(name, a):
    facing = a.get('facing', 'east')
    size = a.get('size', 'wide')  # PlexersLibrary sizes: 'narrow' / 'wide'
    wide = size != 'narrow'
    botleft = a.get('selloc', 'bl') != 'tr'
    selmult = 1 if botleft else -1
    selw = int(a.get('select', '1'))
    enable = a.get('enable', 'false') == 'true'
    inputs = 1 << selw
    vertical = facing not in ('north', 'south')
    ports = []
    if inputs == 2:
        w = 30 if wide else 20
        s = 20 if wide else 10
        if facing == 'west':
            e0, e1, sel = (w, -10), (w, 10), (s, selmult * 20)
        elif facing == 'north':
            e0, e1, sel = (-10, w), (10, w), (selmult * -20, s)
        elif facing == 'south':
            e0, e1, sel = (-10, -w), (10, -w), (selmult * -20, -s)
        else:
            e0, e1, sel = (-w, -10), (-w, 10), (-s, selmult * 20)
        dlist = [e0, e1]
    else:
        w = 40 if wide else 20
        s = 20 if wide else 10
        dx = -(inputs // 2) * 10
        ddx = 10
        dy = -(inputs // 2) * 10
        ddy = 10
        if facing == 'west':
            dx, ddx = w, 0
            sel = (s, selmult * (dy + 10 * inputs))
        elif facing == 'north':
            dy, ddy = w, 0
            sel = (selmult * dx, s)
        elif facing == 'south':
            dy, ddy = -w, 0
            sel = (selmult * dx, -s)
        else:
            dx, ddx = -w, 0
            sel = (-s, selmult * (dy + 10 * inputs))
        dlist = []
        for i in range(inputs):
            dlist.append((dx, dy))
            dx += ddx
            dy += ddy
    if not wide and vertical and botleft and inputs > 2:
        sel = (sel[0] - 10, sel[1])
    elif not wide and not vertical and not botleft and inputs > 2:
        sel = (sel[0], sel[1] - 10)
    if name == 'Multiplexer':
        for i, d in enumerate(dlist):
            ports.append(('in%d' % i, d[0], d[1]))
        ports.append(('sel', sel[0], sel[1]))
        ports.append(('out', 0, 0))
    else:  # Demultiplexer mirrors: single input at 0,0? (handled approx: list as outs)
        for i, d in enumerate(dlist):
            ports.append(('out%d' % i, -d[0], -d[1]))
        ports.append(('sel', sel[0], sel[1]))
        ports.append(('in', 0, 0))
    return ports


def subcircuit_ports(sub_appear, a):
    facing = a.get('facing', 'east')
    anchor_x, anchor_y, anchor_f, ports = sub_appear
    out = []
    for (pname, px, py) in ports:
        dx, dy = px - anchor_x, py - anchor_y
        dx, dy = rot(dx, dy, anchor_f, facing)
        out.append((pname, dx, dy))
    return out


def load(path):
    root = ET.parse(path).getroot()
    libs = {lib.get('name'): lib.get('desc') for lib in root.findall('lib')}
    circuits = {c.get('name'): c for c in root.findall('circuit')}
    appears = {}
    for cname, c in circuits.items():
        ap = c.find('appear')
        cattrs = {a.get('name'): a.get('val') for a in c.findall('a')}
        if cattrs.get('appearance', 'logisim_evolution') != 'custom':
            ap = None  # auto-generated appearance: saved <appear> is ignored by Logisim
        pins = {}
        for comp in c.findall('comp'):
            if comp.get('name') == 'Pin':
                loc = comp.get('loc').strip('()').split(',')
                pins['%s,%s' % (loc[0], loc[1])] = attrs_of(comp).get('label', '?')
        if ap is None:
            ins, outs = [], []
            for comp in c.findall('comp'):
                if comp.get('name') == 'Pin':
                    at = attrs_of(comp)
                    x, y = (int(v) for v in comp.get('loc').strip('()').split(','))
                    isout = at.get('output') == 'true' or at.get('type') == 'output'
                    (outs if isout else ins).append((y, x, at.get('label', '?')))
            ins.sort(); outs.sort()
            plist = [(lbl, 0, i * 20) for i, (y, x, lbl) in enumerate(outs)]
            plist += [(lbl, -220, i * 20) for i, (y, x, lbl) in enumerate(ins)]
            appears[cname] = (0, 0, 'east', plist)
        if ap is not None:
            anc = ap.find('circ-anchor')
            plist = []
            for p in ap.findall('circ-port'):
                plist.append((pins.get(p.get('pin'), p.get('pin')), int(p.get('x')), int(p.get('y'))))
            appears[cname] = (int(anc.get('x')), int(anc.get('y')), anc.get('facing', 'east'), plist)
    return root, libs, circuits, appears


def comp_ports(comp, libs, appears):
    name = comp.get('name')
    a = attrs_of(comp)
    lib = libs.get(comp.get('lib')) if comp.get('lib') is not None else None
    if lib is None:  # local subcircuit
        if name in appears:
            return subcircuit_ports(appears[name], a)
        return []
    if name in ('Pin', 'Tunnel', 'Constant', 'Probe', 'Pull Resistor', 'Clock', 'Ground', 'Power', 'Button', 'LED'):
        return [('p', 0, 0)]
    if name in ('AND Gate', 'OR Gate', 'NAND Gate', 'NOR Gate', 'XOR Gate', 'XNOR Gate'):
        return gate_ports(name, a)
    if name in ('NOT Gate', 'Buffer'):
        return not_ports(a)
    if name.endswith('Flip-Flop'):
        return ff_ports(name, a)
    if name == 'Splitter':
        return splitter_ports(a)
    if name in ('Multiplexer', 'Demultiplexer'):
        return mux_ports(name, a)
    if name == 'Comparator':
        return [('A', -40, -10), ('B', -40, 10), ('gt', 0, -10), ('eq', 0, 0), ('lt', 0, 10)]
    if name in ('Subtractor', 'Adder'):
        return [('A', -40, -10), ('B', -40, 10), ('out', 0, 0), ('cin/bin', -20, -20), ('cout/bout', -20, 20)]
    if name == 'Bit Extender':
        return [('out', 0, 0), ('in', -40, 0), ('extbit', -20, -20)]
    if name == 'BCD_to_7_Segment_decoder':
        return [('a', 20, 0), ('b', 30, 0), ('c', 20, 60), ('d', 10, 60), ('e', 0, 60), ('f', 10, 0), ('g', 0, 0), ('BCD', 10, 80)]
    if name == 'Binary_to_BCD_converter':
        bits = int(a.get('binvalue', '9'))
        import math
        n = int(math.log10(1 << bits) + 1.0)
        ports = [('BIN', -30, 0)]
        for i in range(1, n + 1):
            ports.append(('digit%d' % (n - i), (n - i) * 60, -20))
        return ports
    return []


def netlist(path, only=None):
    root, libs, circuits, appears = load(path)
    for cname, c in circuits.items():
        if only and cname not in only:
            continue
        parent = {}

        def find(x):
            parent.setdefault(x, x)
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb

        segs = []
        for w in c.findall('wire'):
            p1 = tuple(int(v) for v in w.get('from').strip('()').split(','))
            p2 = tuple(int(v) for v in w.get('to').strip('()').split(','))
            union(p1, p2)
            segs.append((p1, p2))
        pts = set()
        for s in segs:
            pts.add(s[0]); pts.add(s[1])
        attach = collections.defaultdict(list)
        tunnels = collections.defaultdict(list)
        unknown = []
        for comp in c.findall('comp'):
            loc = tuple(int(v) for v in comp.get('loc').strip('()').split(','))
            a = attrs_of(comp)
            label = a.get('label', '')
            cn = comp.get('name')
            ports = comp_ports(comp, libs, appears)
            if not ports:
                unknown.append((cn, loc, label))
                continue
            for (pn, dx, dy) in ports:
                p = (loc[0] + dx, loc[1] + dy)
                pts.add(p)
                find(p)
                desc = cn
                if cn == 'Constant':
                    desc = 'Const(%s,w%s)' % (a.get('value', '0x1'), a.get('width', '1'))
                elif cn == 'Pin':
                    desc = '%sPin"%s"(w%s)' % ('Out' if (a.get('output') == 'true' or a.get('type') == 'output') else 'In', label, a.get('width', '1'))
                elif cn == 'Tunnel':
                    desc = 'Tunnel"%s"' % label
                    tunnels[label].append(p)
                elif cn == 'Multiplexer':
                    desc = 'MUX(sel%s,w%s)' % (a.get('select', '1'), a.get('width', '1'))
                elif label:
                    desc = '%s"%s"' % (cn, label)
                attach[p].append('%s@%s.%s' % (desc, '%d,%d' % loc, pn))
        # T-junctions: only a WIRE endpoint lying inside another segment joins it
        wire_pts = set()
        for s_ in segs:
            wire_pts.add(s_[0]); wire_pts.add(s_[1])
        for p in list(wire_pts):
            for (a1, a2) in segs:
                if a1[0] == a2[0] == p[0] and min(a1[1], a2[1]) < p[1] < max(a1[1], a2[1]):
                    union(p, a1)
                elif a1[1] == a2[1] == p[1] and min(a1[0], a2[0]) < p[0] < max(a1[0], a2[0]):
                    union(p, a1)
        for lbl, plist in tunnels.items():
            for p in plist[1:]:
                union(plist[0], p)
        nets = collections.defaultdict(list)
        for p, items in attach.items():
            nets[find(p)].extend(items)
        print('\n#################### %s ####################' % cname)
        for i, (k, items) in enumerate(sorted(nets.items(), key=lambda kv: sorted(kv[1])[0])):
            if len(items) == 1 and ('Tunnel' not in items[0]):
                tag = '  (UNCONNECTED)'
            else:
                tag = ''
            print('NET %3d:%s' % (i, tag))
            for it in sorted(items):
                print('      ', it)
        if unknown:
            print('  [components without modelled ports]:')
            for u in unknown:
                print('      ', u)


if __name__ == '__main__':
    netlist(sys.argv[1], set(sys.argv[2:]) or None)
