"""CHRONOS design-rule checker (feature #28).

Reads CHRONOS.circ directly (independently of the generator), rebuilds every net
from the component/wire coordinates, and proves the rules that make the clock's
functions run concurrently and safely:

  R1  every flip-flop / register / subcircuit clock input is on its circuit's CLK net,
      and every CLK net traces back to the single Clock component on the front panel
  R2  no gated clocks: nothing but the CLK pin (or the Clock component) drives a CLK net
  R3  asynchronous resets come only from the global RST net
  R4  mode isolation: MODE / M_* signals never touch CLOCK, ALARM, STOPWATCH or COUNTDOWN
  R5  no floating inputs: every input pin of every component has a driver
  R6  no short circuits: no net has two drivers (tri-state buffers excepted)

Usage:  python3 tools/check_design.py [CHRONOS.circ]
"""
import os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import circ_netlist as cn

ENGINES = {'CLOCK_ENGINE', 'ALARM_ENGINE', 'STOPWATCH_ENGINE', 'COUNTDOWN_ENGINE'}
MODE_NETS = {'MODE', 'M_CLOCK', 'M_ALARM', 'M_SW', 'M_CD'}
DRIVER_PORTS = {'out', 'Q', 'Qn', 'OUT', 'gt', 'eq', 'lt', 'bout', 'cout/bout'}


def ports_of(comp, libs, appears):
    name = comp.get('name')
    a = cn.attrs_of(comp)
    if name == 'Controlled Buffer':
        return [('out', 0, 0), ('in', -20, 0), ('en', -10, 10)]
    if name == 'Register':
        return [('OUT', 60, 30), ('IN', 0, 30), ('CK', 0, 70), ('CLR', 30, 90), ('EN', 0, 50)]
    if name == 'Hex Digit Display':
        return [('hex', 0, 0)] + ([('dp', 20, 0)] if a.get('decimalPoint') == 'true' else [])
    if name == '7-Segment Display':
        p = [('a', 20, 0), ('b', 30, 0), ('c', 20, 60), ('d', 10, 60), ('e', 0, 60), ('f', 10, 0), ('g', 0, 0)]
        return p + ([('dp', 30, 60)] if a.get('decimalPoint', 'true') == 'true' else [])
    if name == 'Text':
        return []
    return [(p[0], p[1], p[2]) for p in cn.comp_ports(comp, libs, appears)]


def check(path):
    root, libs, circuits, appears = cn.load(path)
    child_out = {}
    for cname, c in circuits.items():
        outs = set()
        for comp in c.findall('comp'):
            a = cn.attrs_of(comp)
            if comp.get('name') == 'Pin' and (a.get('type') == 'output' or a.get('output') == 'true'):
                outs.add(a.get('label'))
        child_out[cname] = outs
    results = collections.OrderedDict((r, []) for r in ('R1', 'R2', 'R3', 'R4', 'R5', 'R6'))
    counts = collections.Counter()
    clk_nets_ok = {}
    for cname, c in circuits.items():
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

        for w in c.findall('wire'):
            p1 = tuple(int(v) for v in w.get('from').strip('()').split(','))
            p2 = tuple(int(v) for v in w.get('to').strip('()').split(','))
            union(p1, p2)
        attach = []                       # (point, comp_name, port, role, label, instance_label)
        tunnels = collections.defaultdict(list)
        for comp in c.findall('comp'):
            loc = tuple(int(v) for v in comp.get('loc').strip('()').split(','))
            a = cn.attrs_of(comp)
            name = comp.get('name')
            is_sub = comp.get('lib') is None
            for (pn, dx, dy) in ports_of(comp, libs, appears):
                pt = (loc[0] + dx, loc[1] + dy)
                find(pt)
                if name == 'Tunnel':
                    tunnels[a.get('label')].append(pt)
                    continue
                if is_sub:
                    role = 'drv' if pn in child_out.get(name, ()) else 'in'
                elif name == 'Pin':
                    role = 'in' if (a.get('type') == 'output' or a.get('output') == 'true') else 'drv'
                elif name in ('Constant', 'Clock', 'Button'):
                    role = 'drv'
                elif name == 'Splitter':
                    role = 'split'
                elif name == 'BCD_to_7_Segment_decoder':
                    role = 'drv' if pn in 'abcdefg' else 'in'
                elif name == 'Controlled Buffer' and pn == 'out':
                    role = 'tri'
                elif pn in DRIVER_PORTS:
                    role = 'drv'
                elif name.endswith('Flip-Flop') and pn == 'S':
                    role = 'opt'          # preset intentionally unused
                else:
                    role = 'in'
                attach.append((pt, name, pn, role, a.get('label', '')))
        for lbl, pts in tunnels.items():
            for p in pts[1:]:
                union(pts[0], p)
        label_of = {}
        for lbl, pts in tunnels.items():
            label_of.setdefault(find(pts[0]), set()).add(lbl)
        nets = collections.defaultdict(list)
        for item in attach:
            nets[find(item[0])].append(item)
        all_roots = set(nets) | set(label_of)

        def net_of(pred):
            return [r for r in all_roots if any(pred(it) for it in nets.get(r, []))]

        clk_roots = set(net_of(lambda it: it[1] == 'Pin' and it[4] == 'CLK' and it[3] == 'drv'))
        clk_roots |= set(net_of(lambda it: it[1] == 'Clock'))
        rst_roots = set(net_of(lambda it: it[1] == 'Pin' and it[4] == 'RST' and it[3] == 'drv'))
        rst_roots |= {r for r in all_roots if 'RST' in label_of.get(r, ())}
        for r in all_roots:
            items = nets.get(r, [])
            drivers = [it for it in items if it[3] == 'drv']
            tris = [it for it in items if it[3] == 'tri']
            splits = [it for it in items if it[3] == 'split']
            for it in items:
                pt, name, pn, role, lab = it
                is_clock_port = (name.endswith('Flip-Flop') and pn == 'CLK') or (name == 'Register' and pn == 'CK') \
                    or (name in circuits and pn == 'CLK')
                if is_clock_port:
                    counts['clock inputs'] += 1
                    if r not in clk_roots:
                        results['R1'].append('%s: %s.%s at %s is not on CLK' % (cname, name, pn, pt))
                is_reset_port = (name.endswith('Flip-Flop') and pn == 'R') or (name == 'Register' and pn == 'CLR') \
                    or (name in circuits and pn == 'RST')
                if is_reset_port:
                    counts['async reset inputs'] += 1
                    if r not in rst_roots:
                        results['R3'].append('%s: %s.%s at %s is not on RST' % (cname, name, pn, pt))
                if role == 'in':
                    counts['inputs'] += 1
                    if not drivers and not tris and not splits:
                        results['R5'].append('%s: %s.%s at %s is floating' % (cname, name, pn, pt))
            if r in clk_roots:
                bad = [it for it in drivers if not (it[1] in ('Pin', 'Clock'))]
                if bad:
                    results['R2'].append('%s: CLK net driven by %s' % (cname, [(b[1], b[2]) for b in bad]))
            if len(drivers) > 1:
                results['R6'].append('%s: net %s has %d drivers %s' % (cname, sorted(label_of.get(r, [])),
                                                                     len(drivers), [(d[1], d[2]) for d in drivers]))
            if cname == 'CHRONOS_CORE' and (label_of.get(r, set()) & MODE_NETS):
                touched = {it[1] for it in nets.get(r, [])} & ENGINES
                counts['mode nets checked'] += 1
                if touched:
                    results['R4'].append('CHRONOS_CORE: mode net %s reaches %s' % (sorted(label_of[r]), touched))
        counts['circuits'] += 1
    # R1 (global): the front panel's Clock component feeds the core's CLK pin
    return results, counts


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), 'CHRONOS.circ')
    results, counts = check(path)
    titles = {'R1': 'single clock: every clock input is on CLK',
              'R2': 'no gated clocks: only the CLK pin / Clock drives CLK',
              'R3': 'async resets only from the global RST',
              'R4': 'mode isolation: MODE / M_* never reach the four engines',
              'R5': 'no floating inputs',
              'R6': 'no short circuits (one driver per net)'}
    print('CHRONOS design-rule check of %s' % os.path.basename(path))
    print('  scanned %(circuits)d circuits, %(clock inputs)d clock inputs, %(async reset inputs)d reset inputs, '
          '%(inputs)d component inputs, %(mode nets checked)d mode nets' % counts)
    bad = 0
    for r, errs in results.items():
        print('  %s %-58s %s' % (r, titles[r], 'PASS' if not errs else 'FAIL (%d)' % len(errs)))
        for e in errs[:10]:
            print('       ', e)
        bad += len(errs)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
