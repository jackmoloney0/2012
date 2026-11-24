"""Extract everything the build guides need from the CHRONOS generator objects.

Connectivity is rebuilt GEOMETRICALLY (port positions + wires + equal tunnel labels),
exactly the way Logisim does it, so the guides describe the file that is written, not
the generator's intentions.  tools/docs/crosscheck.py then compares the result with an
independent parse of the saved CHRONOS.circ.
"""
import os, sys, collections

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'chronos'))
import build  # noqa: E402

LIBRARY = {'0': 'Wiring', '1': 'Gates', '2': 'Plexers', '3': 'Arithmetic', '5': 'Memory',
           '6': 'Input/Output', '9': 'Base', None: 'this project (subcircuit)'}
GUI_NAME = {'Text': 'Label (text)'}                      # Base library: the "A" tool is called Label
GATES = ('AND Gate', 'OR Gate', 'XOR Gate', 'NOR Gate', 'NAND Gate', 'XNOR Gate')
FACING = {'east': 'East', 'west': 'West', 'north': 'North', 'south': 'South'}
SHORT = {'AND Gate': 'AND', 'OR Gate': 'OR', 'XOR Gate': 'XOR', 'NOR Gate': 'NOR', 'NAND Gate': 'NAND',
         'XNOR Gate': 'XNOR', 'NOT Gate': 'NOT', 'Controlled Buffer': 'BUF', 'Multiplexer': 'MUX',
         'Comparator': 'CMP', 'Subtractor': 'SUB', 'D Flip-Flop': 'DFF', 'T Flip-Flop': 'TFF',
         'Register': 'REG', 'Hex Digit Display': 'HEX', '7-Segment Display': '7SEG', 'LED': 'LED',
         'Button': 'BTN', 'Clock': 'CLOCK', 'Constant': 'CONST', 'Pin': 'PIN', 'Splitter': 'SPLITTER'}


def port_label(comp, port):
    """The pin name used in the guides (what you see on / next to the Logisim symbol)."""
    n = comp.name
    if comp.lib is None:
        return port                                     # subcircuit: its pin label
    if n in GATES:
        return 'in%d' % (int(port[2:]) + 1) if port.startswith('in') else 'out'
    if n == 'NOT Gate':
        return port
    if n == 'Controlled Buffer':
        return {'in': 'in', 'en': 'control', 'out': 'out'}[port]
    if n == 'Multiplexer':
        return 'd' + port[2:] if port.startswith('in') else port
    if n == 'Comparator':
        return {'A': 'A', 'B': 'B', 'gt': '>', 'eq': '=', 'lt': '<'}[port]
    if n == 'Subtractor':
        return {'A': 'A', 'B': 'B', 'out': 'out', 'bin': 'b-in', 'bout': 'b-out'}[port]
    if n.endswith('Flip-Flop'):
        return {'Qn': "Q'"}.get(port, port)
    if n == 'Register':
        return {'IN': 'D', 'OUT': 'Q', 'EN': 'WE', 'CK': 'CLK', 'CLR': 'R'}[port]
    if n == 'Splitter':
        if port == 'comb':
            return 'combined'
        e = int(port[3:])
        bits = [int(k[3:]) for k, v in comp.attrs.items() if k.startswith('bit') and v == str(e)]
        return 'end %d %s' % (e, bitrange(bits))
    if n == 'Hex Digit Display':
        return {'hex': 'data', 'dp': 'DP'}[port]
    if n == '7-Segment Display':
        return 'seg ' + port
    if n in ('LED',):
        return 'in'
    if n in ('Button', 'Clock', 'Constant'):
        return 'out'
    if n == 'Pin':
        return 'pin'
    return port


def bitrange(bits):
    bits = sorted(bits)
    if not bits:
        return '[-]'
    if len(bits) == 1:
        return '[bit %d]' % bits[0]
    if bits == list(range(bits[0], bits[-1] + 1)):
        return '[bits %d-%d]' % (bits[0], bits[-1])
    return '[bits %s]' % ','.join(map(str, bits))


def settings(comp):
    """Non-default attributes, in Logisim's own attribute names (Properties panel)."""
    a, n, out = comp.attrs, comp.name, []
    if n == 'Pin':
        out.append(('Type', 'Output' if a.get('type') == 'output' else 'Input'))
        if 'label' in a:
            out.append(('Label', a['label']))
        out.append(('Facing', FACING[a.get('facing', 'east')]))
        if a.get('appearance') == 'classic':
            out.append(('Appearance', 'Classic Logisim'))
    if n == 'Tunnel':
        out.append(('Label', a['label']))
        out.append(('Facing', FACING[a['facing']]))
    if 'width' in a and n not in ('Splitter',):
        out.append(('Data Bits', a['width']))
    if n in GATES:
        if 'inputs' in a:
            out.append(('Number Of Inputs', a['inputs']))
        if a.get('size') == '70':
            out.append(('Gate Size', 'Wide'))
    if n == 'Multiplexer':
        out.append(('Select Bits', a['select']))
        out.append(('Include Enable?', 'No'))
    if n == 'Comparator':
        out.append(('Numeric Type', 'Unsigned'))
    if n == 'Constant':
        out.append(('Value', a['value']))
        if 'facing' in a:
            out.append(('Facing', FACING[a['facing']]))
    if n.endswith('Flip-Flop') and a.get('appearance') == 'logisim_evolution':
        out.append(('Appearance', 'Logisim-Evolution'))
    if n == 'Splitter':
        out.append(('Facing', FACING[a['facing']]))
        out.append(('Fan Out', a['fanout']))
        out.append(('Bit Width In', a['incoming']))
        out.append(('Appearance', 'Centered'))
        groups = collections.OrderedDict()
        for b in range(int(a['incoming'])):
            groups.setdefault(a['bit%d' % b], []).append(b)
        txt = []
        for e, bits in groups.items():
            txt.append('%s to %s' % (bitrange(bits)[1:-1], 'none' if e == 'none' else 'end %s' % e))
        out.append(('Bit n', '; '.join(txt)))
    if n == 'Register':
        out.append(('Label', a.get('label', '')))
        out.append(('Trigger', 'Rising Edge (default)'))
        if a.get('appearance') == 'logisim_evolution':
            out.append(('Appearance', 'Logisim-Evolution'))
    if n in ('Hex Digit Display', '7-Segment Display'):
        out.append(('Has decimal point:', 'Yes' if a.get('decimalPoint') == 'true' else 'No'))
    if n == 'LED':
        out.append(('Facing', FACING[a.get('facing', 'east')]))
        if 'color' in a:
            out.append(('On Color', a['color']))
        if 'label' in a:
            out.append(('Label', a['label']))
    if n == 'Button':
        out.append(('Facing', FACING[a.get('facing', 'east')]))
        if 'color' in a:
            out.append(('Color', a['color']))
    if n == 'Clock':
        out.append(('Label', a['label']))
        out.append(('Facing', FACING[a.get('facing', 'east')]))
        out.append(('High Duration / Low Duration', '1 / 1 tick (defaults)'))
    if comp.lib is None and 'label' in a:
        out.append(('Label', a['label']))
    if n == 'Text':
        out.append(('Text', a['text']))
    return out


class Net:
    def __init__(self):
        self.ports = []      # (comp, port)
        self.labels = set()
        self.width = 1

    def drivers(self):
        return [(c, p) for (c, p) in self.ports if c.name != 'Tunnel' and c.drives(p)]

    def sinks(self):
        return [(c, p) for (c, p) in self.ports if c.name != 'Tunnel' and not c.drives(p)]


def nets_of(circ):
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

    for (a, b) in circ.wires:
        union(a, b)
    first_at = {}
    for comp in circ.comps:
        if comp.name == 'Tunnel':
            lab = comp.attrs['label']
            pt = comp.p('p')
            find(pt)
            if lab in first_at:
                union(first_at[lab], pt)
            else:
                first_at[lab] = pt
    nets = {}
    portnet = {}
    for comp in circ.comps:
        for pname in comp.ports:
            root = find(comp.p(pname))
            net = nets.setdefault(root, Net())
            net.ports.append((comp, pname))
            net.width = max(net.width, comp.width(pname))
            if comp.name == 'Tunnel':
                net.labels.add(comp.attrs['label'])
    for root, net in nets.items():
        for (comp, pname) in net.ports:
            portnet[(id(comp), pname)] = net
    return list(nets.values()), portnet


class CircuitDoc:
    """Guide-ready view of one subcircuit."""

    def __init__(self, circ):
        self.circ = circ
        self.name = circ.name
        self.nets, self.portnet = nets_of(circ)
        self.parts = [c for c in circ.comps if c.name not in ('Tunnel', 'Text')]
        self.texts = [c for c in circ.comps if c.name == 'Text']
        self._name_parts()

    # ---------------------------------------------------------------- naming
    def net_of(self, comp, port):
        return self.portnet[(id(comp), port)]

    def signal(self, comp, port):
        net = self.net_of(comp, port)
        if net.labels:
            return sorted(net.labels)[0]
        return None

    def _name_parts(self):
        used = collections.Counter()
        self.ref = {}
        for c in self.parts:
            n = c.name
            if n == 'Pin':
                r = 'pin ' + c.attrs['label'] if 'label' in c.attrs else 'SWITCH ' + (self.signal(c, 'p') or '?')
            elif c.lib is None:
                r = '%s (%s)' % (c.attrs.get('label', c.name), c.name)
            elif n in GATES or n in ('NOT Gate', 'Controlled Buffer', 'Multiplexer', 'Subtractor'):
                r = '%s>%s' % (SHORT[n], self.signal(c, 'out') or '?')
            elif n == 'Comparator':
                outs = [self.signal(c, p) for p in ('eq', 'lt', 'gt') if self.signal(c, p)]
                r = 'CMP>%s' % (outs[0] if outs else '?')
            elif n.endswith('Flip-Flop'):
                r = '%s>%s' % (SHORT[n], self.signal(c, 'Q'))
            elif n == 'Register':
                r = 'REG %s' % c.attrs.get('label', '')
            elif n == 'Splitter':
                bus = self.signal(c, 'comb')
                r = '%s(%s)' % ('JOIN' if c.role == 'join' else 'SPLIT', bus)
                if c.attrs['facing'] in ('south', 'north'):
                    r += ' top' if c.attrs['facing'] == 'south' else ' bottom'
            elif n == 'Constant':
                s = self.signal(c, 'p')
                r = 'CONST %s' % s if s else 'CONST %s/%sb' % (c.attrs['value'], c.attrs.get('width', '1'))
            elif n in ('LED', 'Button', 'Hex Digit Display', 'Clock'):
                p = list(c.ports)[0]
                s = self.signal(c, p)
                r = '%s %s' % (SHORT[n], s or c.attrs.get('label', '?'))
            elif n == '7-Segment Display':
                bus = None
                for (oc, op) in self.net_of(c, 'a').ports:
                    if oc.name == 'Splitter':
                        bus = self.signal(oc, 'comb')
                r = '7SEG %s' % (bus or '?')
            else:
                r = n
            used[r] += 1
            self.ref[id(c)] = r
        # disambiguate repeats with a running number (in creation order)
        seen = collections.Counter()
        for c in self.parts:
            r = self.ref[id(c)]
            if used[r] > 1:
                seen[r] += 1
                self.ref[id(c)] = '%s #%d' % (r, seen[r])

    def refname(self, comp):
        return self.ref[id(comp)]

    # ----------------------------------------------------------- connections
    def connections(self, comp):
        """[(pin label, 'in'/'out', text, width)] for one placed component."""
        rows = []
        for pname, (_, dx, dy, side, w) in comp.ports.items():
            net = self.net_of(comp, pname)
            drives = comp.drives(pname)
            if net.labels:
                txt = sorted(net.labels)[0]
            else:
                others = [(c, p) for (c, p) in net.ports if c is not comp]
                if not others:
                    txt = None
                else:
                    bits = []
                    for (c, p) in others:
                        if c.name == 'Constant':
                            bits.append('constant %s (%s-bit)' % (c.attrs['value'], c.attrs.get('width', '1')))
                        else:
                            bits.append('%s.%s' % (self.refname(c), port_label(c, p)))
                    txt = ' + '.join(bits)
            rows.append((port_label(comp, pname), 'out' if drives else 'in', txt, w, pname))
        return rows

    def describe(self, net):
        """Automatic one-line description of what drives a net."""
        drv = net.drivers()
        if not drv:
            return 'not driven'
        c, p = drv[0]
        n = c.name
        sig = lambda port: self.signal(c, port) or '?'
        if n in GATES:
            ins = [sig(q) for q in sorted(c.ports) if q.startswith('in')]
            op = {'AND Gate': ' · ', 'OR Gate': ' + ', 'XOR Gate': ' ⊕ ', 'NOR Gate': ' + ', 'NAND Gate': ' · ',
                  'XNOR Gate': ' ⊕ '}[n]
            e = op.join(ins)
            return 'NOT (%s)' % e if n in ('NOR Gate', 'NAND Gate', 'XNOR Gate') else e
        if n == 'NOT Gate':
            return "%s'" % sig('in')
        if n == 'Controlled Buffer':
            return '%s when %s = 1, else floating (blank)' % (sig('in'), sig('en'))
        if n == 'Multiplexer':
            ins = [q for q in sorted(c.ports) if q.startswith('in')]
            choices = []
            for q in ins:
                s2 = self.signal(c, q)
                if s2 is None:
                    k = [oc for (oc, op) in self.net_of(c, q).ports if oc.name == 'Constant']
                    s2 = 'const %s' % k[0].attrs['value'] if k else '?'
                choices.append('%s→%s' % (q[2:], s2))
            return 'MUX on %s: %s' % (sig('sel'), ', '.join(choices))
        if n == 'Comparator':
            b = self.signal(c, 'B')
            if b is None:
                k = [oc for (oc, op) in self.net_of(c, 'B').ports if oc.name == 'Constant']
                b = k[0].attrs['value'] if k else '?'
            rel = {'eq': '=', 'lt': '<', 'gt': '>'}[p]
            return '1 when %s %s %s' % (sig('A'), rel, b)
        if n == 'Subtractor':
            return '%s − %s' % (sig('A'), sig('B'))
        if n.endswith('Flip-Flop'):
            k = 'D' if n.startswith('D') else 'T'
            return ('flip-flop state (%s = %s)' if p == 'Q' else 'inverted flip-flop state (%s = %s)') % (k, sig(k))
        if n == 'Register':
            return 'register (loads %s when %s = 1)' % (sig('IN'), sig('EN'))
        if c.lib is None:
            return 'output %s of %s' % (p, self.refname(c))
        if n == 'Splitter':
            if p == 'comb':
                return 'bus joined from %s' % ', '.join(sig(q) for q in sorted(c.ports) if q != 'comb' and self.signal(c, q))
            return '%s of %s' % (port_label(c, p)[6:].strip('[]'), sig('comb'))
        if n == 'Constant':
            return 'constant %s' % c.attrs['value']
        if n == 'Pin':
            return 'input pin'
        if n == 'Button':
            return 'push button (1 while pressed)'
        if n == 'Clock':
            return 'Logisim clock'
        return n

    def unconnected(self, comp):
        return [r[0] for r in self.connections(comp) if r[2] is None]

    # ------------------------------------------------------------- summaries
    def labelled_nets(self):
        out = []
        for net in self.nets:
            if not net.labels:
                continue
            assert len(net.labels) == 1, (self.name, net.labels)
            out.append(net)
        return sorted(out, key=lambda n: natural(sorted(n.labels)[0]))

    def inventory(self):
        """Component | quantity | configuration, grouped by type + non-default settings."""
        groups = collections.OrderedDict()
        for c in self.parts:
            key_set = tuple((k, v) for k, v in settings(c) if k not in ('Label', 'Type', 'Text', 'Value', 'Bit n'))
            if c.name == 'Pin':
                key_set = (('Type', 'Output' if c.attrs.get('type') == 'output' else 'Input'),
                           ('Data Bits', c.attrs.get('width', '1')))
            if c.name == 'Constant':
                key_set = (('Data Bits', c.attrs.get('width', '1')),)
            key = (c.name, c.lib, key_set)
            groups.setdefault(key, []).append(c)
        return groups

    def steps(self):
        """Ordered build steps: [(title, [components])] ; pins first."""
        order, by = [], collections.OrderedDict()
        for c in self.circ.comps:
            if c.name == 'Tunnel':
                continue
            st = c.step
            if c.name == 'Pin' and self.name != 'main':
                st = 'PINS'
            if st is None:
                st = 'TITLE NOTES'
            if st not in by:
                by[st] = []
                order.append(st)
            by[st].append(c)
        return [(s, by[s]) for s in order]


def natural(s):
    import re
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r'(\d+)', s)]


def load_all():
    ordered, problems = build.build_all()
    assert not problems, problems
    return ordered, {c.name: CircuitDoc(c) for c in ordered}


if __name__ == '__main__':
    ordered, docs = load_all()
    d = docs[sys.argv[1] if len(sys.argv) > 1 else 'MOD10_Counter']
    for title, comps in d.steps():
        print('==', title)
        for c in comps:
            if c.name == 'Text':
                print('   [text] %r' % c.attrs['text'][:70])
                continue
            print('   %-22s %-18s %s' % (d.refname(c), c.name, settings(c)))
            for (pl, io, txt, w, _) in d.connections(c):
                print('        %-12s %-3s %s%s' % (pl, io, txt, '' if w == 1 else ' (%d-bit)' % w))
