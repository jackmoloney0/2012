"""Tiny Logisim-Evolution 5.0.0 .circ generator used to build CHRONOS.

Style rule (matches the user's Lab 4 file): components are joined by short
wire "stubs" to labelled tunnels, so every connection is visible by name.

Port geometry below is taken from the Logisim-Evolution 5.0.0 source code and
is checked by running real Logisim test vectors on every subcircuit.
"""
from xml.sax.saxutils import escape

LIB = {'wiring': '0', 'gates': '1', 'plexers': '2', 'arith': '3', 'memory': '5',
       'io': '6', 'base': '9', 'bfh': '10'}
OPP = {'E': 'W', 'W': 'E', 'N': 'S', 'S': 'N'}
VEC = {'E': (1, 0), 'W': (-1, 0), 'N': (0, -1), 'S': (0, 1)}
FACING = {'E': 'east', 'W': 'west', 'N': 'north', 'S': 'south'}


class Comp:
    def __init__(self, circ, lib, name, x, y, attrs, ports):
        self.circ, self.lib, self.name, self.x, self.y = circ, lib, name, x, y
        self.attrs = dict(attrs)
        self.ports = {p[0]: p for p in ports}   # name -> (name, dx, dy, side, width)
        self.out_ports = set()                  # for subcircuit instances
        self.role = None                        # for splitters: 'split' or 'join'

    def drives(self, port):
        """True if this port is an OUTPUT (drives the net it is attached to)."""
        n = self.name
        if self.lib is None:
            return port in self.out_ports
        if n.endswith('Gate') or n in ('Controlled Buffer', 'Multiplexer', 'Subtractor'):
            return port in ('out', 'bout')
        if n.endswith('Flip-Flop'):
            return port in ('Q', 'Qn')
        if n == 'Register':
            return port == 'OUT'
        if n == 'Comparator':
            return port in ('gt', 'eq', 'lt')
        if n == 'Pin':
            return self.attrs.get('type') != 'output'
        if n in ('Constant', 'Clock', 'Button'):
            return True
        if n == 'BCD_to_7_Segment_decoder':
            return port in 'abcdefg'
        if n == 'Splitter':
            return (port == 'comb') == (self.role == 'join')
        return False

    def p(self, port):
        _, dx, dy, _, _ = self.ports[port]
        return (self.x + dx, self.y + dy)

    def side(self, port):
        return self.ports[port][3]

    def width(self, port):
        return self.ports[port][4]


class Circuit:
    def __init__(self, name, sim_freq=1.0):
        self.name = name
        self.comps = []
        self.wires = []
        self.sim_freq = sim_freq
        self.in_pins = []    # (y, x, label, width)
        self.out_pins = []
        self.links = []      # (label, comp, port) for lint()
        self.cur_step = None  # build-guide step tag (documentation only, never written to the file)
        self.auto_steps = True  # a bold caption (size < 16) starts a new step

    def step(self, title):
        """Start a new build-guide step.  Python-side metadata only: the .circ XML is unchanged."""
        self.cur_step = title

    # ------------------------------------------------------------------ basics
    def add(self, lib, name, x, y, attrs=None, ports=()):
        c = Comp(self, lib, name, x, y, attrs or {}, ports)
        c.step = self.cur_step
        self.comps.append(c)
        return c

    def wire(self, a, b):
        (x1, y1), (x2, y2) = a, b
        if (x1, y1) == (x2, y2):
            return
        if x1 != x2 and y1 != y2:          # L-route: horizontal first
            self.wires.append(((x1, y1), (x2, y1)))
            self.wires.append(((x2, y1), (x2, y2)))
        else:
            self.wires.append(((x1, y1), (x2, y2)))

    def tunnel(self, label, x, y, facing, width=1):
        attrs = {'facing': FACING[facing], 'label': label}
        if width != 1:
            attrs['width'] = str(width)
        return self.add(LIB['wiring'], 'Tunnel', x, y, attrs, [('p', 0, 0, facing, width)])

    def stub(self, comp, port, label, length=20):
        """Short wire from a component port out to a tunnel carrying `label`."""
        if label is None:
            return
        side = comp.side(port)
        px, py = comp.p(port)
        vx, vy = VEC[side]
        tx, ty = px + vx * length, py + vy * length
        self.tunnel(label, tx, ty, OPP[side], comp.width(port))
        self.wire((px, py), (tx, ty))
        self.links.append((label, comp, port))

    def fan(self, comp, ports, labels, spread=None):
        """Route a row of closely spaced ports (10 px apart) out to tunnels that
        are `spread` px apart, using non-crossing dog-leg wires.
        labels[i] may be a net label, None (skip) or ('const', value, width)."""
        side = comp.side(ports[0])
        horiz = side in ('W', 'E')
        if spread is None:
            spread = 30 if horiz else 70
        pts = [comp.p(p) for p in ports]
        along = [y if horiz else x for (x, y) in pts]
        base = pts[0][0] if horiz else pts[0][1]
        order = sorted(range(len(ports)), key=lambda i: along[i])
        n = len(ports)
        c = (along[order[0]] + along[order[-1]]) / 2.0
        sgn = -1 if side in ('W', 'N') else 1
        U = 30 + 10 * n

        def g(u, v):              # local (outward u, along v) -> global (x, y)
            return (base + sgn * u, v) if horiz else (v, base + sgn * u)

        for rank, i in enumerate(order):
            lbl = labels[i]
            if lbl is None:
                continue
            v = along[i]
            t = int(round((c + (rank - (n - 1) / 2.0) * spread) / 10.0)) * 10
            k = rank if t < v else (n - 1 - rank)
            ub = 10 + 10 * k
            p0, p1, p2, p3 = g(0, v), g(ub, v), g(ub, t), g(U, t)
            if t == v:
                self.wires.append((p0, p3))
            else:
                self.wires.append((p0, p1))
                self.wires.append((p1, p2))
                self.wires.append((p2, p3))
            facing = OPP[side]
            w = comp.width(ports[i])
            if isinstance(lbl, tuple):
                attrs = {'facing': FACING[facing], 'value': hex(lbl[1])}
                if lbl[2] != 1:
                    attrs['width'] = str(lbl[2])
                self.add(LIB['wiring'], 'Constant', p3[0], p3[1], attrs, [('p', 0, 0, facing, lbl[2])])
            else:
                self.tunnel(lbl, p3[0], p3[1], facing, w)
                self.links.append((lbl, comp, ports[i]))

    def text(self, x, y, txt, size=12, bold=False, color=None, halign='center'):
        if bold and size < 16 and self.auto_steps:
            self.cur_step = txt
        font = 'SansSerif %s%d' % ('bold ' if bold else 'plain ', size)
        attrs = {'text': txt, 'font': font}
        if color:
            attrs['color'] = color
        if halign != 'center':
            attrs['halign'] = halign
        return self.add(LIB['base'], 'Text', x, y, attrs, [])

    # ------------------------------------------------------------------- pins
    def pin_in(self, label, x, y, width=1, stub=True):
        attrs = {'appearance': 'classic', 'facing': 'east', 'label': label}
        if width != 1:
            attrs['width'] = str(width)
        c = self.add(LIB['wiring'], 'Pin', x, y, attrs, [('p', 0, 0, 'E', width)])
        self.in_pins.append((y, x, label, width))
        if stub:
            self.stub(c, 'p', label, 30)
        return c

    def pin_out(self, label, x, y, width=1, stub=True, net=None):
        """Output pin.  `net` lets the pin show an existing signal under another name."""
        attrs = {'appearance': 'classic', 'facing': 'west', 'label': label, 'type': 'output'}
        if width != 1:
            attrs['width'] = str(width)
        c = self.add(LIB['wiring'], 'Pin', x, y, attrs, [('p', 0, 0, 'W', width)])
        self.out_pins.append((y, x, label, width))
        if stub:
            self.stub(c, 'p', net or label, 30)
        return c

    def const(self, x, y, value, width=1, label=None):
        attrs = {'value': hex(value)}
        if width != 1:
            attrs['width'] = str(width)
        c = self.add(LIB['wiring'], 'Constant', x, y, attrs, [('p', 0, 0, 'E', width)])
        if label:
            self.stub(c, 'p', label)
        return c

    # ------------------------------------------------------------------ gates
    def gate(self, kind, x, y, ins, out, width=1):
        """kind: AND/OR/NAND/NOR/XOR/XNOR. `ins` = list of net labels."""
        n = len(ins)
        assert 2 <= n <= 4, (kind, ins)
        size = 70 if n == 4 else 50
        bonus = 10 if kind in ('XOR', 'XNOR') else 0
        neg = kind in ('NAND', 'NOR', 'XNOR')
        axis = size + bonus + (10 if neg else 0)
        ports = [('out', 0, 0, 'E', width)]
        for i in range(n):
            if n <= 3:
                s0, sd, sle = (-10, 20, 20)
            else:                           # n == 4, size 70
                s0, sd, sle = (-5, 20, 0)
            if n & 1:
                dy = s0 * (n - 1) + sd * i
            else:
                dy = s0 * n + sd * i
                if i >= n // 2:
                    dy += sle
                if n == 4:
                    dy -= 10
            ports.append(('in%d' % i, -axis, dy, 'W', width))
        attrs = {}
        if n != 2:
            attrs['inputs'] = str(n)
        if size != 50:
            attrs['size'] = str(size)
        if width != 1:
            attrs['width'] = str(width)
        c = self.add(LIB['gates'], '%s Gate' % kind, x, y, attrs, ports)
        for i, lbl in enumerate(ins):
            self.stub(c, 'in%d' % i, lbl)
        self.stub(c, 'out', out)
        return c

    def NOT(self, x, y, a, out, width=1):
        attrs = {} if width == 1 else {'width': str(width)}
        c = self.add(LIB['gates'], 'NOT Gate', x, y, attrs,
                     [('out', 0, 0, 'E', width), ('in', -30, 0, 'W', width)])
        self.stub(c, 'in', a)
        self.stub(c, 'out', out)
        return c

    def buf3(self, x, y, a, en, out, width=1):
        """Controlled buffer (tri-state): out = a when en=1, floating when en=0."""
        attrs = {} if width == 1 else {'width': str(width)}
        c = self.add(LIB['gates'], 'Controlled Buffer', x, y, attrs,
                     [('out', 0, 0, 'E', width), ('in', -20, 0, 'W', width), ('en', -10, 10, 'S', 1)])
        self.stub(c, 'in', a)
        self.stub(c, 'en', en)
        self.stub(c, 'out', out)
        return c

    # ------------------------------------------------------------ flip-flops
    def dff(self, x, y, d, q, qn=None, clk='CLK', rst='RST'):
        ports = [('D', -10, 10, 'W', 1), ('CLK', -10, 50, 'W', 1), ('Q', 50, 10, 'E', 1),
                 ('Qn', 50, 50, 'E', 1), ('R', 20, 60, 'S', 1), ('S', 20, 0, 'N', 1)]
        c = self.add(LIB['memory'], 'D Flip-Flop', x, y, {'appearance': 'logisim_evolution'}, ports)
        self.stub(c, 'D', d)
        self.stub(c, 'CLK', clk)
        self.stub(c, 'Q', q)
        self.stub(c, 'Qn', qn)
        self.stub(c, 'R', rst)
        return c

    def tff(self, x, y, t, q, qn=None, clk='CLK', rst='RST'):
        ports = [('T', -10, 10, 'W', 1), ('CLK', -10, 50, 'W', 1), ('Q', 50, 10, 'E', 1),
                 ('Qn', 50, 50, 'E', 1), ('R', 20, 60, 'S', 1), ('S', 20, 0, 'N', 1)]
        c = self.add(LIB['memory'], 'T Flip-Flop', x, y, {'appearance': 'logisim_evolution'}, ports)
        self.stub(c, 'T', t)
        self.stub(c, 'CLK', clk)
        self.stub(c, 'Q', q)
        self.stub(c, 'Qn', qn)
        self.stub(c, 'R', rst)
        return c

    def register(self, x, y, d, q, we, width, clk='CLK', clr='RST', label=None):
        ports = [('OUT', 60, 30, 'E', width), ('IN', 0, 30, 'W', width), ('CK', 0, 70, 'W', 1),
                 ('CLR', 30, 90, 'S', 1), ('EN', 0, 50, 'W', 1)]
        attrs = {'appearance': 'logisim_evolution', 'width': str(width)}
        if label:
            attrs['label'] = label
        c = self.add(LIB['memory'], 'Register', x, y, attrs, ports)
        self.stub(c, 'IN', d)
        self.stub(c, 'CK', clk)
        self.stub(c, 'EN', we)
        self.stub(c, 'CLR', clr)
        self.stub(c, 'OUT', q)
        return c

    # ---------------------------------------------------- plexers / arithmetic
    def mux(self, x, y, ins, sel, out, width=1):
        """East-facing multiplexer (wide). len(ins) must be 2, 4 or 8."""
        n = len(ins)
        selw = {2: 1, 4: 2, 8: 3}[n]
        ports = [('out', 0, 0, 'E', width)]
        if n == 2:
            ports += [('in0', -30, -10, 'W', width), ('in1', -30, 10, 'W', width),
                      ('sel', -20, 20, 'S', selw)]
        else:
            dy = -(n // 2) * 10
            for i in range(n):
                ports.append(('in%d' % i, -40, dy + 10 * i, 'W', width))
            ports.append(('sel', -20, dy + 10 * n, 'S', selw))
        attrs = {'select': str(selw), 'enable': 'false'}
        if width != 1:
            attrs['width'] = str(width)
        c = self.add(LIB['plexers'], 'Multiplexer', x, y, attrs, ports)
        if n == 2:
            for i, lbl in enumerate(ins):
                if isinstance(lbl, tuple):
                    self.fan(c, ['in%d' % i], [lbl])
                else:
                    self.stub(c, 'in%d' % i, lbl)
        else:
            self.fan(c, ['in%d' % i for i in range(n)], list(ins))
        self.stub(c, 'sel', sel)
        self.stub(c, 'out', out)
        return c

    def comparator(self, x, y, a, b, width, eq=None, lt=None, gt=None):
        ports = [('A', -40, -10, 'W', width), ('B', -40, 10, 'W', width), ('gt', 0, -10, 'E', 1),
                 ('eq', 0, 0, 'E', 1), ('lt', 0, 10, 'E', 1)]
        c = self.add(LIB['arith'], 'Comparator', x, y, {'width': str(width), 'mode': 'unsigned'}, ports)
        for port, lbl in (('A', a), ('B', b)):
            if isinstance(lbl, tuple):
                self.fan(c, [port], [lbl])
            else:
                self.stub(c, port, lbl)
        outs = [(p, l) for p, l in (('gt', gt), ('eq', eq), ('lt', lt)) if l is not None]
        if len(outs) == 1:
            self.stub(c, outs[0][0], outs[0][1])
        elif outs:
            self.fan(c, ['gt', 'eq', 'lt'], [gt, eq, lt])
        return c

    def subtractor(self, x, y, a, b, out, width, bin_=None):
        ports = [('A', -40, -10, 'W', width), ('B', -40, 10, 'W', width), ('out', 0, 0, 'E', width),
                 ('bin', -20, -20, 'N', 1), ('bout', -20, 20, 'S', 1)]
        c = self.add(LIB['arith'], 'Subtractor', x, y, {'width': str(width)}, ports)
        self.stub(c, 'A', a)
        self.stub(c, 'B', b)
        self.stub(c, 'out', out)
        self.stub(c, 'bin', bin_)
        return c

    def bcd7(self, x, y, bcd, segs):
        """BCD -> 7-segment decoder (BFH). segs = dict seg_letter -> label."""
        ports = [('a', 20, 0, 'N', 1), ('b', 30, 0, 'N', 1), ('c', 20, 60, 'S', 1),
                 ('d', 10, 60, 'S', 1), ('e', 0, 60, 'S', 1), ('f', 10, 0, 'N', 1),
                 ('g', 0, 0, 'N', 1), ('BCD', 10, 80, 'S', 4)]
        c = self.add(LIB['bfh'], 'BCD_to_7_Segment_decoder', x, y, {}, ports)
        self.stub(c, 'BCD', bcd)
        for k, v in segs.items():
            self.stub(c, k, v)
        return c

    # ---------------------------------------------------------------- splitters
    def splitter(self, x, y, facing, incoming, ends, appear='center'):
        """`ends` = list of bit lists (one per end, LSB first)."""
        fanout = len(ends)
        justify = 0 if appear in ('center', 'legacy') else (1 if appear == 'right' else -1)
        width, gap = 20, 10
        if facing in ('N', 'S'):
            m = 1 if facing == 'N' else -1
            dx0 = gap * ((fanout + 1) // 2 - 1) if justify == 0 else (-10 if m * justify < 0 else (10 + gap * (fanout - 1)))
            dy0, ddx, ddy = -m * width, -gap, 0
        else:
            m = -1 if facing == 'W' else 1
            dx0 = m * width
            dy0 = -gap * (fanout // 2) if justify == 0 else (10 if m * justify > 0 else -(10 + gap * (fanout - 1)))
            ddx, ddy = 0, gap
        attrs = {'facing': FACING[facing], 'fanout': str(fanout), 'incoming': str(incoming), 'appear': appear}
        bitmap = {}
        for e, bits in enumerate(ends):
            for b in bits:
                bitmap[b] = e
        for b in range(incoming):
            attrs['bit%d' % b] = str(bitmap[b]) if b in bitmap else 'none'
        comb_side = OPP[facing]
        ports = [('comb', 0, 0, comb_side, incoming)]
        for e, bits in enumerate(ends):
            ports.append(('end%d' % e, dx0 + e * ddx, dy0 + e * ddy, facing, max(1, len(bits))))
        return self.add(LIB['wiring'], 'Splitter', x, y, attrs, ports)

    def split_bus(self, x, y, bus, incoming, parts):
        """East-facing splitter: bus enters on the left, `parts` = [(bits, label)] leave right."""
        s = self.splitter(x, y, 'E', incoming, [b for b, _ in parts])
        s.role = 'split'
        self.stub(s, 'comb', bus)
        self.fan(s, ['end%d' % e for e in range(len(parts))], [l for _, l in parts])
        return s

    def join_bus(self, x, y, bus, incoming, parts):
        """West-facing splitter that MERGES `parts` (entering left) into `bus` (leaving right)."""
        s = self.splitter(x, y, 'W', incoming, [b for b, _ in parts])
        s.role = 'join'
        self.stub(s, 'comb', bus)
        self.fan(s, ['end%d' % e for e in range(len(parts))], [l for _, l in parts])
        return s

    # ---------------------------------------------------------- subcircuits
    def sub(self, child, x, y, conns, label=None):
        """Place an instance of Circuit `child`; conns = {pin_label: net_label}."""
        ports = []
        for i, (yy, xx, lbl, w) in enumerate(sorted(child.out_pins)):
            ports.append((lbl, 0, 20 * i, 'E', w))
        for i, (yy, xx, lbl, w) in enumerate(sorted(child.in_pins)):
            ports.append((lbl, -220, 20 * i, 'W', w))
        assert child.out_pins, child.name
        attrs = {'label': label} if label else {}
        c = self.add(None, child.name, x, y, attrs, ports)
        c.out_ports = {lbl for (_, _, lbl, _) in child.out_pins}
        for k in conns:
            assert k in c.ports, (child.name, k)
        for k, v in conns.items():
            self.stub(c, k, v, 30)
        return c

    # ------------------------------------------------------------------ I/O
    def led(self, x, y, net, label=None, color=None, stub=True, labelloc='east'):
        attrs = {'facing': 'west'}
        if label:
            attrs['label'] = label
            attrs['labelloc'] = labelloc
        if color:
            attrs['color'] = color
        c = self.add(LIB['io'], 'LED', x, y, attrs, [('p', 0, 0, 'W', 1)])
        if stub:
            self.stub(c, 'p', net)
        return c

    def button(self, x, y, net, label=None, color=None, facing='E', labelloc='north', length=20):
        """Push button.  The output is on the `facing` side of the button."""
        attrs = {'facing': FACING[facing]}
        if label:
            attrs['label'] = label
            attrs['labelloc'] = labelloc
        if color:
            attrs['color'] = color
        c = self.add(LIB['io'], 'Button', x, y, attrs, [('p', 0, 0, facing, 1)])
        self.stub(c, 'p', net, length)
        return c

    def switch(self, x, y, net, label=None):
        """A toggle switch = an input pin (click it with the hand tool to flip 0/1)."""
        attrs = {'appearance': 'classic', 'facing': 'east'}
        if label:
            attrs['label'] = label
        c = self.add(LIB['wiring'], 'Pin', x, y, attrs, [('p', 0, 0, 'E', 1)])
        self.stub(c, 'p', net)
        return c

    def hexdisp(self, x, y, net, dp=None, length=20):
        attrs = {'decimalPoint': 'true' if dp else 'false'}
        ports = [('hex', 0, 0, 'S', 4)]
        if dp:
            ports.append(('dp', 20, 0, 'S', 1))
        c = self.add(LIB['io'], 'Hex Digit Display', x, y, attrs, ports)
        self.stub(c, 'hex', net, length)
        if dp:
            self.stub(c, 'dp', dp, 75)
        return c

    def seg7(self, x, y, bus7):
        """7-segment display driven by a 7-bit bus (bit0=a ... bit6=g).
        Two splitters sit directly on the display's pins (no wires needed)."""
        self.add(LIB['io'], '7-Segment Display', x, y, {'decimalPoint': 'false'},
                 [('g', 0, 0, 'N', 1), ('f', 10, 0, 'N', 1), ('a', 20, 0, 'N', 1), ('b', 30, 0, 'N', 1),
                  ('e', 0, 60, 'S', 1), ('d', 10, 60, 'S', 1), ('c', 20, 60, 'S', 1)])
        top = self.splitter(x + 20, y - 20, 'S', 7, [[1], [0], [5], [6]])     # b a f g
        bot = self.splitter(x + 10, y + 80, 'N', 7, [[2], [3], [4]])          # c d e
        top.role = bot.role = 'split'
        self.stub(top, 'comb', bus7)
        self.stub(bot, 'comb', bus7)

    def clock(self, x, y, net, label='CLK'):
        c = self.add(LIB['wiring'], 'Clock', x, y, {'facing': 'east', 'label': label},
                     [('p', 0, 0, 'E', 1)])
        self.stub(c, 'p', net)
        return c

    # ------------------------------------------------------------------ lint
    def lint(self):
        """Every tunnel label must have exactly one driver (tri-state buffers may
        share), and every input attached to a label must have a driver."""
        drv, snk = {}, {}
        for label, comp, port in self.links:
            (drv if comp.drives(port) else snk).setdefault(label, []).append((comp.name, port))
        errs = []
        # Logisim label rules: non-tunnel labels unique (case-insensitive) and never equal
        # to the name of a component type used in the same circuit (else a dialog pops up)
        factory = {c.name.lower() for c in self.comps}
        seen = {}
        for comp in self.comps:
            lab = comp.attrs.get('label')
            if lab and comp.name == 'Tunnel' and (not all(ch.isalnum() or ch == '_' for ch in lab) or lab[0].isdigit()):
                errs.append('%s: tunnel label %r is not a plain identifier' % (self.name, lab))
            if not lab or comp.name == 'Tunnel':
                continue
            if lab.lower() in factory:
                errs.append('%s: label %r equals a component type name' % (self.name, lab))
            if lab.lower() in seen:
                errs.append('%s: label %r used twice (%s, %s)' % (self.name, lab, seen[lab.lower()], comp.name))
            seen[lab.lower()] = comp.name
            if not all(ch.isalnum() or ch == '_' for ch in lab) or lab[0].isdigit():
                errs.append('%s: label %r is not a plain identifier' % (self.name, lab))
        for lbl in sorted(set(drv) | set(snk)):
            d = drv.get(lbl, [])
            if len(d) > 1 and not all(n == 'Controlled Buffer' for n, _ in d):
                errs.append('%s: label %s has %d drivers %s' % (self.name, lbl, len(d), d))
            if not d and snk.get(lbl):
                errs.append('%s: label %s is never driven (used by %s)' % (self.name, lbl, snk[lbl][:3]))
        return errs

    def geo_lint(self):
        """Rebuild nets from coordinates (as Logisim does) and report any net that
        joins two different tunnel labels (an accidental short), plus any wire
        that runs THROUGH a pin or wire end (ambiguous junction)."""
        parent = {}

        def find(a):
            parent.setdefault(a, a)
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb

        labels_at = {}
        points = set()
        for comp in self.comps:
            for pname in comp.ports:
                pt = comp.p(pname)
                points.add(pt)
                find(pt)
                if comp.name == 'Tunnel':
                    labels_at.setdefault(pt, set()).add(comp.attrs['label'])
        segs = set()
        for a, b in self.wires:
            union(a, b)
            points.add(a)
            points.add(b)
            segs.add((a, b))
        errs = []
        for (a, b) in segs:
            for pt in points:
                if pt in (a, b):
                    continue
                if a[0] == b[0] == pt[0] and min(a[1], b[1]) < pt[1] < max(a[1], b[1]):
                    errs.append('%s: wire %s-%s passes through point %s' % (self.name, a, b, pt))
                elif a[1] == b[1] == pt[1] and min(a[0], b[0]) < pt[0] < max(a[0], b[0]):
                    errs.append('%s: wire %s-%s passes through point %s' % (self.name, a, b, pt))
        nets = {}
        for pt, lbls in labels_at.items():
            nets.setdefault(find(pt), set()).update(lbls)
        for root, lbls in nets.items():
            if len(lbls) > 1:
                errs.append('%s: SHORT between labels %s at %s' % (self.name, sorted(lbls), root))
        return errs

    # ------------------------------------------------------------------- XML
    def xml(self):
        out = ['  <circuit name="%s">' % self.name,
               '    <a name="appearance" val="logisim_evolution"/>',
               '    <a name="circuit" val="%s"/>' % self.name,
               '    <a name="circuitnamedboxfixedsize" val="true"/>',
               '    <a name="simulationFrequency" val="%s"/>' % self.sim_freq]
        for c in self.comps:
            libattr = '' if c.lib is None else ' lib="%s"' % c.lib
            if c.attrs:
                out.append('    <comp%s loc="(%d,%d)" name="%s">' % (libattr, c.x, c.y, c.name))
                for k, v in c.attrs.items():
                    out.append('      <a name="%s" val="%s"/>' % (k, escape(str(v), {'"': '&quot;'})))
                out.append('    </comp>')
            else:
                out.append('    <comp%s loc="(%d,%d)" name="%s"/>' % (libattr, c.x, c.y, c.name))
        seen = set()
        for (a, b) in self.wires:
            key = tuple(sorted((a, b)))
            if key in seen:
                continue
            seen.add(key)
            out.append('    <wire from="(%d,%d)" to="(%d,%d)"/>' % (a[0], a[1], b[0], b[1]))
        out.append('  </circuit>')
        return '\n'.join(out)


def write_project(path, circuits, header_src):
    """Write a Logisim 5.0.0 project. `circuits[0]` is the main circuit."""
    hdr = open(header_src).read()
    hdr = hdr[:hdr.index('  <circuit ')]
    hdr = hdr.replace('<main name="main"/>', '<main name="%s"/>' % circuits[0].name)
    body = '\n'.join(c.xml() for c in circuits)
    with open(path, 'w') as f:
        f.write(hdr + body + '\n</project>\n')
