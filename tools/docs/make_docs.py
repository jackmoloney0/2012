"""Build the CHRONOS PDF documentation set.

    python3 tools/docs/make_docs.py [doc-number ...]        e.g.  python3 tools/docs/make_docs.py 02

Inputs: the generator objects (exact same objects that write CHRONOS.circ), Logisim's own SVG
exports of every subcircuit (docs/pdf_assets/export_svg), the real screenshots, tests/RESULTS.md.
"""
import os, sys, shutil, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import netdata
from netdata import settings
import guidekit as G
from htmlkit import table, figure, inline, esc, md, callout
from pdfbuild import Doc, render_all
import svgcrop

ROOT = netdata.ROOT
ASSETS = os.path.join(ROOT, 'docs', 'pdf_assets')
OUT = os.path.join(ROOT, 'CHRONOS_Documentation')
CROPS = os.path.join(ASSETS, 'crops')
TOTAL_GUIDES = 11

ORDERED, DOCS = netdata.load_all()
RES = G.results()
_EXPORTS = {}


def export(name):
    if name not in _EXPORTS:
        _EXPORTS[name] = svgcrop.Export(os.path.join(ASSETS, 'export_svg', name + '.svg'), DOCS[name].circ)
    return _EXPORTS[name]


def asset(*p):
    return 'file://' + os.path.join(ASSETS, *p)


def step_crop(name, title, comps, idx):
    """Crop Logisim's SVG export to the area of one build step."""
    d = DOCS[name]
    members = [c for c in d.circ.comps if c.step == title or (c in comps)]
    if title == 'PINS':
        return None
    boxes = [svgcrop.comp_box(c) for c in members if c.name != 'Text' or c.step == title]
    if not boxes:
        return None
    box = svgcrop.union_box(boxes)
    w, h = box[2] - box[0], box[3] - box[1]
    ex = export(name)
    if w > 0.8 * ex.w and h > 0.5 * ex.h:
        return None
    os.makedirs(CROPS, exist_ok=True)
    parts = max(1, min(3, int(round((w / max(h, 1.0)) / 2.6))))   # very wide rows are cut into stacked pieces
    if w < 900:
        parts = 1
    out_list = []
    for k in range(parts):
        x0 = box[0] + (box[2] - box[0]) * k / parts
        x1 = box[0] + (box[2] - box[0]) * (k + 1) / parts
        out = os.path.join(CROPS, '%s_step%02d%s.svg' % (name, idx, '' if parts == 1 else chr(97 + k)))
        cw, ch = ex.crop((x0, box[1], x1, box[3]), out)
        scale = min(0.15, 178.0 / cw, 165.0 / ch)          # mm per circuit pixel (same text size everywhere)
        out_list.append((out, cw * scale))
    return out_list


# --------------------------------------------------------------------------------------------
def subcircuit_steps(doc, name, content, stepno):
    """Numbered build steps for one subcircuit. Returns the next free step number."""
    d = DOCS[name]
    doc.h3('%s — build steps' % name, toc=True)
    glossary = content.get('glossary', {})
    for idx, (title, comps) in enumerate(d.steps()):
        nice = {'TITLE NOTES': 'Create the subcircuit', 'PINS': 'Interface pins'}.get(title, title)
        doc.h3('%s · %s' % (name, nice), num='Step %d' % stepno)
        text = content.get('steps', {}).get(title)
        if text:
            doc.add('<p>%s</p>' % inline(text))
        if title == 'TITLE NOTES':
            doc.add('<ol><li>%s</li><li>%s</li></ol>' % (
                inline('**Project ▸ Add Circuit…** and type the name `%s` exactly (names are case-sensitive and '
                       'are used by the parent circuits).' % name),
                inline('Optional: with the **Label** tool (the “A” in the toolbar) add the title lines shown on '
                       'the reference canvas: ' + ' / '.join('“%s”' % t for t in G.captions_in(comps)))))
            stepno += 1
            continue
        if title == 'PINS':
            doc.add(G.pins_table(d, glossary))
            doc.add('<p class="small">%s</p>' % inline(
                'Place each with **Wiring ▸ Pin**: set **Type** (Input/Output), **Label** and **Data Bits**; the '
                'reference pins use **Facing** East for inputs and West for outputs and **Appearance** = Classic '
                'Logisim (the look of your Lab 4 pins). Draw a short wire from the pin and end it on a **Wiring ▸ '
                'Tunnel** with the same Label and Data Bits (inputs: tunnel to the right of the pin; outputs: tunnel '
                'to the left).'))
            stepno += 1
            continue
        caps = G.captions_in(comps)
        if caps:
            doc.add('<p class="small">Canvas caption%s (Label tool): %s</p>' % (
                's' if len(caps) > 1 else '', ' · '.join('“%s”' % esc(t) for t in caps)))
        crops = step_crop(name, title, comps, idx)
        if crops:
            imgs = ''.join('<img src="file://%s" style="width:%.0fmm;display:block;margin:0 auto 3pt">' % (p, w)
                           for p, w in crops)
            doc.add('<figure>%s<figcaption><span class="tag actual">Actual implementation</span>Where these parts sit '
                    'in the reference circuit (Logisim export, cropped to this step%s).</figcaption></figure>'
                    % (imgs, '; shown in %d pieces, left to right' % len(crops) if len(crops) > 1 else ''))
        doc.add(G.placement_table(d, comps, stepno))
        stepno += 1
    return stepno


def subcircuit_reference(doc, name, content):
    d = DOCS[name]
    doc.h3('%s — connection summary' % name, toc=True)
    doc.add('<p class="small">%s</p>' % inline(
        'Every named signal in `%s`: the one component that drives it and every pin it goes to. This table was '
        'generated from the same data that wrote `CHRONOS.circ` and machine-checked against the saved file '
        '(see the verification note in the introduction).' % name))
    doc.add(G.connection_table(d, content.get('glossary', {})))


def subcircuit_tests(doc, name, content):
    d = DOCS[name]
    doc.h3('%s — testing' % name, toc=True)
    vec = content.get('vector')
    if vec:
        rows = G.vector_rows(vec)
        r = RES.get(vec)
        status = ('**Result on the delivered file: Passed %d, Failed %d** (Logisim-Evolution 5.0.0, %s).'
                  % (r[1], r[2], 'test-vector mode') if r else 'Result: not yet run.')
        doc.md('#### Automated test (Logisim test vector)\n\nFile `tests/vectors/%s` (%d rows). It %s.\n\n%s\n\n'
               'Run it yourself: open `%s` (double-click it in the Design tree), choose **Simulate ▸ Test '
               'Vector…**, press **Load Vector** and pick the file. Logisim runs it at once and shows '
               '“Passed: … Failed: …” at the top of the window. Every row must pass.'
               % (vec, rows, content.get('covers', ''), status, name))
    if content.get('manual'):
        doc.md('#### Manual check with the poke tool\n\n'
               'Use the hand (poke) tool on the input pins of `%s` while it is the circuit on screen. To give '
               'one clock pulse, poke `CLK` to 1 and back to 0 (the flip-flops act on the 0→1 change). Hover '
               'over a tunnel or add a temporary **Wiring ▸ Probe** to read a value.' % name)
        doc.add(table(['#', 'Do this', 'Expected'], [[a, b, c] for a, b, c in content['manual']], cls='compact',
                      widths=['5%', '55%', '40%']))
        mv = 'manual_%s.txt' % name
        r = RES.get(mv)
        if r:
            doc.add('<p class="small">%s</p>' % inline(
                'This exact sequence is also stored as `tests/vectors/%s` and was run in Logisim-Evolution 5.0.0 on '
                'the reference file: Passed %d, Failed %d.' % (mv, r[1], r[2])))
    if content.get('extra_tests'):
        doc.md(content['extra_tests'])


def subcircuit_trouble_rows(name, content):
    return [[name, s, c, k, f] for (s, c, k, f) in content.get('trouble', [])]


def subcircuit_checks(name, content):
    d = DOCS[name]
    if name == 'main':
        return ['`main` is the main circuit (red magnifier in the Design tree).',
                'Contains exactly: %s (tunnels and labels not counted).' % G.count_summary(d),
                'Every one of the 56 CHRONOS_CORE pins ends on a tunnel with the pin’s own name.',
                'With Auto-Tick at 64 Hz the panel shows `CL 12:00:00 A` at power-on and the seconds count.',
                'The demonstration in guide 11 runs from start to end.'] + content.get('checks', [])
    items = ['`%s` exists, spelled exactly like this.' % name,
             'Pins, top to bottom — inputs: %s; outputs: %s.' % (
                 ', '.join('`%s`' % c.attrs.get('label') for c in sorted(
                     [c for c in d.parts if c.name == 'Pin' and c.attrs.get('type') != 'output'], key=lambda c: c.y)),
                 ', '.join('`%s`' % c.attrs.get('label') for c in sorted(
                     [c for c in d.parts if c.name == 'Pin' and c.attrs.get('type') == 'output'], key=lambda c: c.y))),
             'Contains exactly: %s (tunnels and labels not counted).' % G.count_summary(d),
             'With the simulation running, no wire is orange (width mismatch) or red (conflict / error), and '
             'no used input shows a blue (floating) value.']
    if content.get('vector'):
        r = RES.get(content['vector'])
        items.append('Test vector `%s` shows Passed: %s, Failed: 0.' % (content['vector'], r[1] if r else 'all rows'))
    items += content.get('checks', [])
    return items


# --------------------------------------------------------------------------------------------
def build_guide(spec):
    """spec: dict(num, file, title, subtitle, circuits=[...], content={name: dict}, intro md, setup md,
    extra sections...)"""
    num = spec['num']
    spec.setdefault('subtitle', '')
    meta = [('Document', 'Build guide %s of %02d — %s' % (num, TOTAL_GUIDES, spec['title'])),
            ('Builds', inline(', '.join('`%s`' % c for c in spec['circuits'])) if spec['circuits'] else '—'),
            ('Requires', inline(spec.get('requires', '—'))),
            ('Next', inline(spec.get('next', '—'))),
            ('Logisim', 'Logisim-Evolution 5.0.0 (the version your Lab 4 file was saved with)')]
    doc = Doc(spec['file'], 'CHRONOS · Build guide %s / %02d' % (num, TOTAL_GUIDES), spec['title'], spec['subtitle'],
              'CHRONOS · Build guide %s' % num, meta)
    # 1. introduction
    doc.h2('Introduction', num='1')
    doc.md(spec['intro'])
    doc.add(callout(
        'Every component, attribute and connection in this guide was generated from the data that wrote '
        '`CHRONOS.circ` and then compared, pin by pin and attribute by attribute, with an independent re-reading of '
        'the saved file (`tools/docs/crosscheck.py`: 0 differences). The finished subcircuits were simulated in '
        'Logisim-Evolution 5.0.0 with the test vectors listed in section 7. Nobody has yet rebuilt the circuit '
        'by hand from this guide, so if a step is unclear, the reference file is the authority.', 'honest',
        'Verification status.'))
    for name in spec['circuits']:
        c = spec['content'][name]
        doc.h3(name, toc=False)
        doc.md('**Role:** %s.\n\n%s' % (c['role'], c['purpose']))
    # 2. components
    doc.h2('Components required', num='2')
    doc.md(spec.get('components_intro', 'All parts come from the standard Logisim-Evolution libraries named in '
                                         'the table (Library column). Tunnels and text labels are not counted.'))
    for name in spec['circuits']:
        d = DOCS[name]
        doc.h3('Parts for %s' % name)
        doc.add(table(['Component', 'Library', 'Qty', 'Configuration', 'Purpose / where used'],
                      G.inventory_rows(d), cls='compact', widths=['17%', '12%', '6%', '30%', '35%']))
    # 3. initial setup
    doc.h2('Initial setup', num='3')
    doc.md(spec['setup'])
    # 4. theory + steps
    doc.h2('How it works', num='4')
    for name in spec['circuits']:
        c = spec['content'][name]
        doc.h3(name, toc=True)
        doc.md(c['theory'])
        if c.get('state_table'):
            from content_cells import cell_tables
            head, rows = cell_tables(name)
            doc.add(table(head, rows, cls='compact'))
        for f in c.get('figures', []):
            doc.add(f)
        ex = export(name)
        cap = ('The finished `%s` subcircuit, exported from Logisim-Evolution 5.0.0 (File ▸ Export Image, SVG, '
               'printer view). Vector image: zoom in to read every label.' % name)
        if ex.w > 1700 and ex.w / float(ex.h) > 1.3:
            doc.add('<div class="landscape">%s</div>' % figure(asset('export_svg', name + '.svg'), cap, 'actual',
                                                               style='max-width:100%;max-height:165mm'))
        else:
            doc.add(figure(asset('export_svg', name + '.svg'), cap, 'actual', style='max-height:225mm'))
    doc.h2('Build steps', num='5', newpage=True)
    doc.md(spec.get('steps_intro', STEPS_INTRO))
    stepno = 1
    for name in spec['circuits']:
        stepno = subcircuit_steps(doc, name, spec['content'][name], stepno)
    # connection summary
    doc.h2('Connection summary', num='6', newpage=True)
    for name in spec['circuits']:
        subcircuit_reference(doc, name, spec['content'][name])
    # testing
    doc.h2('Testing procedure', num='7')
    doc.md(spec.get('testing_intro', TESTING_INTRO))
    for name in spec['circuits']:
        subcircuit_tests(doc, name, spec['content'][name])
    if spec.get('testing_extra'):
        doc.md(spec['testing_extra'])
    # troubleshooting
    doc.h2('Troubleshooting', num='8')
    rows = []
    for name in spec['circuits']:
        rows += subcircuit_trouble_rows(name, spec["content"][name])
    rows += [['any', s, c, k, f] for (s, c, k, f) in COMMON_TROUBLE]
    doc.add(table(['Where', 'Symptom', 'Likely cause', 'How to diagnose', 'Fix'], rows, cls='compact',
                  widths=['12%', '22%', '22%', '22%', '22%']))
    # checklist
    doc.h2('Completion checklist', num='9')
    for name in spec['circuits']:
        doc.h4(name)
        doc.add(G.checklist(subcircuit_checks(name, spec["content"][name])))
    doc.add(G.checklist(['File ▸ Save (Ctrl+S). Keep a dated copy before starting the next guide.']))
    return doc


STEPS_INTRO = """
Each step names the caption it belongs to on the reference canvas, shows that area of the real
circuit, and lists every part to place. Work through the rows in order.

- **Place** — the component (library folder in grey). The reference name (for example `AND>TC1`, the
  AND gate that drives `TC1`) is only used in this guide; Logisim itself does not need it. The
  position `@(x,y)` is where the part sits in the reference file. Positions are only a layout aid:
  every connection is made through named tunnels, so the circuit works wherever you put the parts.
- **Set these attributes** — change these in the Properties panel *before* wiring. Anything not
  listed stays at Logisim's default (East facing, Data Bits 1, Medium gate size, Rising Edge trigger).
- **Connect** — `pin ← NAME` means: draw a short wire (one or two grid squares) from that pin and end
  it on a **Wiring ▸ Tunnel** whose Label is NAME (an input reads the signal). `pin → NAME` means the
  pin drives the signal NAME. Give the tunnel the same Data Bits as the pin, and point it at the wire.
  *Not connected* pins are left open.
- Gate inputs are numbered from the top: `in1` is the top input. Multiplexer data inputs are `d0`,
  `d1`, … from the top (the number is the select value that picks them).
"""

TESTING_INTRO = """
Test each subcircuit on its own before using it anywhere else. The automated test vectors are the
same files that were run on the reference `CHRONOS.circ`; the manual checks are quick sanity checks
with the poke tool. If a vector fails, Logisim lists the failing rows: the first failing row number
tells you which behaviour broke (the comment lines at the top of each vector file describe the
sections).
"""

COMMON_TROUBLE = [
    ('A wire is orange; message “Incompatible widths”', 'Tunnel or pin Data Bits differ from the pin it touches',
     'Click the tunnel and read Data Bits', 'Make every tunnel of one name the same width as its pins'),
    ('A value shows blue / “x” (floating)', 'An input tunnel name has no driver (typo or wrong case)',
     'Hover the tunnel; check the spelling against the connection table', 'Rename the tunnel exactly'),
    ('A wire is red / “E” (error)', 'Two outputs drive the same name', 'Look for two drivers in the connection table',
     'Rename one of them; each signal has exactly one source'),
    ('Nothing changes when CLK is poked', 'Simulation paused (Auto-Propagate off) or CLK not on the clock inputs',
     'Simulate menu: Auto-Propagate must be ticked', 'Tick Auto-Propagate (Ctrl+E); connect clock inputs'),
    ('A label disappears or a dialog appears when typing a Label', 'The label equals a component name or is used '
     'twice in the same circuit', 'Logisim rejects labels such as “Register” or duplicates',
     'Use the exact labels from this guide'),
]


def main(argv):
    import json
    import guides
    import docs_guides_custom as GC
    import docs_arch, docs_report, docs_manual
    seq = guides.SEQUENCE
    want = set(argv) if argv else None
    docs = []

    def take(key):
        return want is None or key in want

    if take('01'):
        steps = DOCS['MOD10_Counter'].steps()
        step_crop('MOD10_Counter', steps[4][0], steps[4][1], 4)     # figure used in guide 01
        docs.append(GC.guide01(seq))
    for k in sorted(guides.GUIDES):
        if take(k):
            docs.append(build_guide(guides.GUIDES[k]()))
    if take('11'):
        docs.append(GC.guide11(seq))
    if take('arch'):
        docs.append(docs_arch.architecture(seq, guides.CONTENT))
    if take('report'):
        docs.append(docs_report.report())
    if take('manual'):
        docs.append(docs_manual.manual())
    work = os.environ.get('CHRONOS_HTML_DIR')
    if docs:
        problems, work = render_all(docs, OUT, work)
        for p in problems:
            print('  TOC WARNING', p)
        for d in docs:
            print('built', os.path.join(OUT, d.filename + '.pdf'))
    if take('index'):
        import pypdf
        pages = {}
        for f in sorted(os.listdir(OUT)):
            if f.endswith('.pdf'):
                pages[f[:-4]] = len(pypdf.PdfReader(os.path.join(OUT, f)).pages)
        qa = os.path.join(ASSETS, 'qa_scores.json')
        scores = json.load(open(qa)) if os.path.exists(qa) else None
        idx = docs_arch.index(seq, pages, scores)
        problems, work = render_all([idx], OUT, work)
        for p in problems:
            print('  TOC WARNING', p)
        print('built', os.path.join(OUT, idx.filename + '.pdf'))


if __name__ == '__main__':
    main(sys.argv[1:])
