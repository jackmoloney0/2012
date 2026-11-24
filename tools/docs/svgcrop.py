"""Crop Logisim's own SVG exports (File > Export Image, SVG, printer view) to the area of one
build step, so every step can show exactly where its parts sit in the reference circuit."""
import collections, os, re

SRC = os.environ.get('CHRONOS_SVG_DIR', '')
NUM = r'-?\d+(?:\.\d+)?'


def _path_points(d):
    toks = re.findall(r'[A-Za-z]|' + NUM, d)
    pts, i, cmd, cur = [], 0, None, (0, 0)
    while i < len(toks):
        t = toks[i]
        if re.fullmatch('[A-Za-z]', t):
            cmd = t
            i += 1
            if cmd in 'Zz':
                continue
            continue
        if cmd in ('M', 'L'):
            cur = (float(toks[i]), float(toks[i + 1]))
            i += 2
        elif cmd == 'H':
            cur = (float(toks[i]), cur[1])
            i += 1
        elif cmd == 'V':
            cur = (cur[0], float(toks[i]))
            i += 1
        elif cmd == 'Q':
            pts.append((float(toks[i]), float(toks[i + 1])))
            cur = (float(toks[i + 2]), float(toks[i + 3]))
            i += 4
        elif cmd == 'A':
            cur = (float(toks[i + 5]), float(toks[i + 6]))
            i += 7
        else:
            i += 1
            continue
        pts.append(cur)
    return pts


def _bbox(el):
    tag = re.match(r'<(\w+)', el).group(1)
    a = dict(re.findall(r'(\w[\w-]*)="([^"]*)"', el))
    if tag == 'path':
        pts = _path_points(a.get('d', ''))
        if not pts:
            return None
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return min(xs), min(ys), max(xs), max(ys)
    if tag == 'rect':
        x, y, w, h = (float(a.get(k, 0)) for k in ('x', 'y', 'width', 'height'))
        return x, y, x + w, y + h
    if tag == 'circle':
        cx, cy, r = float(a['cx']), float(a['cy']), float(a.get('r', 0))
        return cx - r, cy - r, cx + r, cy + r
    if tag == 'text':
        x, y = float(a.get('x', 0)), float(a.get('y', 0))
        fs = float(a.get('font-size', 12))
        txt = re.sub(r'<[^>]+>', '', el)
        w = 0.6 * fs * len(txt)
        return x, y - fs, x + w, y
    return None


class Export:
    def __init__(self, path, circuit):
        self.text = open(path).read()
        m = re.search(r'viewBox="0 0 (\d+) (\d+)"', self.text)
        self.w, self.h = int(m.group(1)), int(m.group(2))
        self.elements = re.findall(r'<(?:path|rect|circle|text)\b[^>]*?(?:/>|>.*?</text>)', self.text, re.S)
        self.boxes = [_bbox(e) for e in self.elements]
        self.dx, self.dy = self._offset(circuit)

    def _offset(self, circ):
        segs = re.findall(r'<path d="M(-?\d+),(-?\d+) ([HV])(-?\d+)"', self.text)
        sv = []
        for x, y, k, v in segs:
            x, y, v = int(x), int(y), int(v)
            sv.append(('H', min(x, v), y, max(x, v)) if k == 'H' else ('V', x, min(y, v), max(y, v)))
        cw = []
        for (a, b) in circ.wires:
            if a[1] == b[1]:
                cw.append(('H', min(a[0], b[0]), a[1], max(a[0], b[0])))
            else:
                cw.append(('V', a[0], min(a[1], b[1]), max(a[1], b[1])))
        votes = collections.Counter()
        for s in sv[:300]:
            for w in cw[:300]:
                if s[0] != w[0]:
                    continue
                if (s[3] - s[1] if s[0] == 'H' else s[3] - s[2]) == (w[3] - w[1] if w[0] == 'H' else w[3] - w[2]):
                    votes[(s[1] - w[1], s[2] - w[2])] += 1
        (dx, dy), n = votes.most_common(1)[0]
        return dx, dy

    def crop(self, box, out_path, margin=22):
        """box = (x0, y0, x1, y1) in CIRCUIT coordinates."""
        x0, y0, x1, y1 = box
        x0, y0 = max(0, x0 + self.dx - margin), max(0, y0 + self.dy - margin)
        x1, y1 = min(self.w, x1 + self.dx + margin), min(self.h, y1 + self.dy + margin)
        keep = []
        for el, b in zip(self.elements, self.boxes):
            if b is None:
                continue
            if b[2] < x0 - 5 or b[0] > x1 + 5 or b[3] < y0 - 5 or b[1] > y1 + 5:
                continue
            keep.append(el)
        w, h = x1 - x0, y1 - y0
        svg = ('<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n'
               '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="%d %d %d %d">\n'
               '<rect x="%d" y="%d" width="%d" height="%d" fill="#ffffff"/>\n%s\n</svg>\n'
               % (w, h, x0, y0, w, h, x0, y0, w, h, '\n'.join(keep)))
        with open(out_path, 'w') as f:
            f.write(svg)
        return w, h


def tunnel_box(t):
    lab = t.attrs['label']
    w = 12 + 10 * len(lab)
    x, y = t.x, t.y
    f = t.attrs['facing']
    if f == 'east':
        return x - w, y - 12, x, y + 12
    if f == 'west':
        return x, y - 12, x + w, y + 12
    if f == 'north':
        return x - w / 2, y, x + w / 2, y + 24
    return x - w / 2, y - 24, x + w / 2, y


def comp_box(c):
    if c.name == 'Tunnel':
        return tunnel_box(c)
    if c.name == 'Text':
        n = len(c.attrs['text'])
        size = int(re.search(r'(\d+)$', c.attrs.get('font', 'x 12')).group(1))
        w = 0.55 * size * n
        h = c.attrs.get('halign', 'center')
        x0 = c.x - w / 2 if h == 'center' else (c.x - w if h == 'right' else c.x)
        return x0, c.y - size, x0 + w, c.y + 4
    pts = [(c.x, c.y)] + [c.p(p) for p in c.ports]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    pad = 12
    if c.lib is None:                       # subcircuit box: ports on both sides + label above
        return min(xs) - 4, min(ys) - 24, max(xs) + 4, max(ys) + 16
    if c.name.endswith('Flip-Flop'):
        return c.x - 12, c.y - 4, c.x + 52, c.y + 62
    if c.name == 'Register':
        return c.x - 4, c.y - 4, c.x + 64, c.y + 94
    if c.name == 'Pin':
        return c.x - 60, c.y - 14, c.x + 4, c.y + 14
    return min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad


def union_box(boxes):
    boxes = [b for b in boxes if b]
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
