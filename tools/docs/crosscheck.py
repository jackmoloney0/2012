"""Cross-check the build-guide data against the SAVED CHRONOS.circ.

The guide tables come from tools/docs/netdata.py (generator objects).  This script
re-reads CHRONOS.circ with the independent parser in tools/circ_netlist.py (port
geometry re-derived from the Logisim-Evolution source), rebuilds every net the way
Logisim does (wires, T-junctions, equal tunnel labels), and checks, for EVERY port of
EVERY component, that the signal the guide prints is the signal in the file.
It also checks that every component in the guides exists in the file with the same
type and attributes, and that the file contains nothing the guides leave out.

    python3 tools/docs/crosscheck.py          (exit code 0 = everything matches)
"""
import os, sys, re, collections
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, HERE)
import circ_netlist as CN          # independent geometry
import netdata

# components that circ_netlist.py does not model (geometry checked by simulation / screenshots)
EXTRA = {
    'Controlled Buffer': [('out', 0, 0), ('in', -20, 0), ('en', -10, 10)],
    'Register': [('OUT', 60, 30), ('IN', 0, 30), ('CK', 0, 70), ('CLR', 30, 90), ('EN', 0, 50)],
    'Hex Digit Display': [('hex', 0, 0), ('dp', 20, 0)],
    '7-Segment Display': [('g', 0, 0), ('f', 10, 0), ('a', 20, 0), ('b', 30, 0), ('e', 0, 60), ('d', 10, 60),
                          ('c', 20, 60)],
}


ATTR_NAMES = {'width': ('Data Bits',), 'inputs': ('Number Of Inputs',), 'size': ('Gate Size',), 'label': ('Label',),
              'type': ('Type',), 'value': ('Value',), 'facing': ('Facing',), 'fanout': ('Fan Out',),
              'incoming': ('Bit Width In',), 'appear': ('Appearance',), 'appearance': ('Appearance',),
              'select': ('Select Bits',), 'enable': ('Include Enable?',), 'mode': ('Numeric Type',),
              'decimalPoint': ('Has decimal point:',), 'color': ('On Color', 'Color'), 'labelloc': ('Label',)}


def norm_port(name):
    name = re.sub(r'\[.*\]$', '', name)
    return {'cin/bin': 'bin', 'cout/bout': 'bout'}.get(name, name)


def file_nets(path):
    root, libs, circuits, appears = CN.load(path)
    return {cname: _one_circuit(c, libs, appears) for cname, c in circuits.items()}


def _one_circuit(c, libs, appears):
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
    wire_pts = {p for s in segs for p in s}
    for p in wire_pts:                                   # T-junctions
        for (a1, a2) in segs:
            if a1[0] == a2[0] == p[0] and min(a1[1], a2[1]) < p[1] < max(a1[1], a2[1]):
                union(p, a1)
            elif a1[1] == a2[1] == p[1] and min(a1[0], a2[0]) < p[0] < max(a1[0], a2[0]):
                union(p, a1)
    comps = []
    tunnels = collections.defaultdict(list)
    for comp in c.findall('comp'):
        loc = tuple(int(v) for v in comp.get('loc').strip('()').split(','))
        name = comp.get('name')
        attrs = CN.attrs_of(comp)
        ports = CN.comp_ports(comp, libs, appears) or EXTRA.get(name, [])
        plist = []
        for (pn, dx, dy) in ports:
            if name == 'Hex Digit Display' and pn == 'dp' and attrs.get('decimalPoint') != 'true':
                continue
            pt = (loc[0] + dx, loc[1] + dy)
            find(pt)
            plist.append((norm_port(pn), pt))
            if name == 'Tunnel':
                tunnels[attrs['label']].append(pt)
        comps.append((name, loc, attrs, plist, comp.get('lib')))
    for lbl, pts in tunnels.items():
        for p in pts[1:]:
            union(pts[0], p)
    labels = collections.defaultdict(set)
    members = collections.defaultdict(list)
    roots = {}
    for (name, loc, attrs, plist, lib) in comps:
        for (pn, pt) in plist:
            r = find(pt)
            roots[pt] = r
            if name == 'Tunnel':
                labels[r].add(attrs['label'])
            else:
                members[r].append((name, loc, pn, attrs))
    return comps, roots.__getitem__, labels, members


def check(path=os.path.join(ROOT, 'CHRONOS.circ')):
    ordered, docs = netdata.load_all()
    fnets = file_nets(path)
    problems, n_ports, n_comps = [], 0, 0
    for cname, d in docs.items():
        comps, find, labels, members = fnets[cname]
        index = {(name, loc): (attrs, dict(plist), lib) for (name, loc, attrs, plist, lib) in comps}
        file_parts = {(name, loc) for (name, loc, a, p, l) in comps if name not in ('Tunnel', 'Text')}
        doc_parts = set()
        for comp in d.parts:
            key = (comp.name, (comp.x, comp.y))
            doc_parts.add(key)
            n_comps += 1
            if key not in index:
                problems.append('%s: %s at %s not found in file' % (cname, comp.name, key[1]))
                continue
            fattrs, fports, flib = index[key]
            for k, v in comp.attrs.items():
                if fattrs.get(k) != str(v):
                    problems.append('%s: %s attr %s=%r in guide, %r in file' % (cname, d.refname(comp), k, v,
                                                                                fattrs.get(k)))
            for (plabel, io, txt, w, pname) in d.connections(comp):
                n_ports += 1
                if pname not in fports:
                    problems.append('%s: %s port %s missing in file geometry' % (cname, d.refname(comp), pname))
                    continue
                r = find(fports[pname])
                flabels = labels.get(r, set())
                net = d.net_of(comp, pname)
                if net.labels or flabels:
                    if set(net.labels) != flabels:
                        problems.append('%s: %s.%s guide says %s, file has %s' % (cname, d.refname(comp), plabel,
                                                                                sorted(net.labels), sorted(flabels)))
                else:
                    gm = sorted((c.name, (c.x, c.y), p) for (c, p) in net.ports if c is not comp)
                    fm = sorted((n, l, p) for (n, l, p, a) in members.get(r, [])
                                if not (n == comp.name and l == (comp.x, comp.y) and p == pname))
                    if gm != fm:
                        problems.append('%s: %s.%s direct connection differs: guide %s file %s'
                                        % (cname, d.refname(comp), plabel, gm, fm))
        for comp in d.parts:                       # every saved attribute must be printed in the guide
            printed = {k for k, v in netdata.settings(comp)}
            for k, v in comp.attrs.items():
                if k.startswith('bit'):
                    continue
                want = ATTR_NAMES.get(k, (k,))
                if not any(w in printed for w in want):
                    problems.append('%s: %s attribute %s=%r is not printed in the guide' % (cname, d.refname(comp), k, v))
        for extra in sorted(file_parts - doc_parts):
            problems.append('%s: file component %s at %s is not described in the guides' % ((cname,) + extra))
    return problems, n_ports, n_comps


if __name__ == '__main__':
    problems, n_ports, n_comps = check()
    for p in problems[:60]:
        print('  MISMATCH', p)
    print('cross-check: %d components, %d component pins and every attribute compared with CHRONOS.circ '
          '-> %d mismatches' % (n_comps, n_ports, len(problems)))
    sys.exit(1 if problems else 0)
