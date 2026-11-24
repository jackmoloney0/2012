"""HTML building blocks + print stylesheet for the CHRONOS PDF documents."""
import html
import re

ACCENT = '#2f6db5'
INK = '#2b3036'

CSS = r"""
@page { size: A4; margin: 19mm 15mm 17mm 15mm; }
@page landscape { size: A4 landscape; margin: 14mm 13mm 14mm 13mm; }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { margin: 0; font-family: 'Inter', 'DejaVu Sans', sans-serif; font-size: 9.3pt; line-height: 1.42;
       color: #24282c; background: #ffffff; font-feature-settings: 'tnum' 1, 'cv11' 1; }
h1 { font-size: 21pt; line-height: 1.15; color: #2b3036; margin: 0 0 3pt; font-weight: 700; letter-spacing: -0.01em; }
h2 { font-size: 13.5pt; color: #2b3036; margin: 17pt 0 7pt; padding-bottom: 3pt;
     border-bottom: 1.2pt solid #2f6db5; font-weight: 700; break-after: avoid; page-break-after: avoid; }
h2.newpage { break-before: page; page-break-before: always; margin-top: 0; }
h3 { font-size: 10.6pt; color: #2b3036; margin: 13pt 0 5pt; font-weight: 650; break-after: avoid; page-break-after: avoid; }
h4 { font-size: 9.6pt; color: #2b3036; margin: 10pt 0 4pt; font-weight: 650; break-after: avoid; }
h3 .num, h2 .num { color: #2f6db5; font-weight: 700; margin-right: 5pt; }
p { margin: 0 0 6pt; orphans: 3; widows: 3; }
ul, ol { margin: 0 0 7pt; padding-left: 15pt; }
li { margin: 0 0 2.5pt; }
code, .sig, .mono { font-family: 'JetBrains Mono', 'DejaVu Sans Mono', monospace; font-size: 0.86em; }
code { background: #f1f4f7; padding: 0 2pt; border-radius: 2pt; color: #1f2b38; }
pre { font-family: 'JetBrains Mono', 'DejaVu Sans Mono', monospace; font-size: 7.8pt; line-height: 1.35;
      background: #f5f7f9; border: 0.5pt solid #d9dee4; padding: 6pt 8pt; margin: 0 0 8pt; white-space: pre-wrap;
      break-inside: avoid; }
table { border-collapse: collapse; width: 100%; margin: 3pt 0 9pt; font-size: 8.2pt; line-height: 1.32; }
thead { display: table-header-group; }
th { text-align: left; font-weight: 650; color: #2b3036; background: #edf2f8; border-bottom: 1pt solid #2f6db5;
     padding: 3pt 4.5pt; vertical-align: bottom; }
td { border-bottom: 0.5pt solid #d8dde3; padding: 2.6pt 4.5pt; vertical-align: top; }
tr { break-inside: avoid; page-break-inside: avoid; }
table.compact td, table.compact th { padding: 1.8pt 4pt; }
table.kv td:first-child { width: 31%; color: #3a4148; font-weight: 600; }
td.n, th.n { text-align: right; white-space: nowrap; }
td.c, th.c { text-align: center; }
.small { font-size: 7.6pt; color: #59626b; }
.muted { color: #6b737c; }
.pos { font-family: 'JetBrains Mono', monospace; font-size: 6.9pt; color: #7a838c; white-space: nowrap; }
.callout { border-left: 2.6pt solid #2f6db5; background: #f3f7fc; padding: 5pt 8pt; margin: 3pt 0 9pt;
           break-inside: avoid; }
.callout.warn { border-left-color: #b7791f; background: #fcf7ee; }
.callout.check { border-left-color: #2f855a; background: #f1f8f4; }
.callout.honest { border-left-color: #6b46c1; background: #f6f3fc; }
.callout p:last-child, .callout ul:last-child { margin-bottom: 0; }
.callout .ttl { font-weight: 700; color: #2b3036; margin-right: 4pt; }
figure { margin: 4pt 0 10pt; break-inside: avoid; page-break-inside: avoid; text-align: center; }
figure img, figure svg { max-width: 100%; }
figcaption { font-size: 7.8pt; color: #555e67; margin-top: 3pt; text-align: left; }
.tag { display: inline-block; font-size: 6.6pt; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase;
       color: #ffffff; background: #2f6db5; padding: 0.6pt 4pt; border-radius: 2pt; margin-right: 5pt; vertical-align: 1pt; }
.tag.concept { background: #6b737c; }
.tag.simpl { background: #8a6d1f; }
.tag.actual { background: #2f6db5; }
.tag.shot { background: #2f855a; }
.titleblock { border-bottom: 1.2pt solid #2f6db5; padding-bottom: 8pt; margin-bottom: 10pt; }
.eyebrow { font-size: 8pt; font-weight: 700; color: #2f6db5; letter-spacing: 0.08em; text-transform: uppercase;
           margin-bottom: 4pt; }
.subtitle { font-size: 10.5pt; color: #4a525a; margin-top: 2pt; }
.toc { margin: 4pt 0 6pt; }
.toc .row { display: flex; align-items: baseline; font-size: 8.9pt; margin: 1.2pt 0; }
.toc .row.l2 { padding-left: 12pt; font-size: 8.3pt; color: #3d444b; }
.toc .row a { color: inherit; text-decoration: none; }
.toc .dots { flex: 1; border-bottom: 0.6pt dotted #a9b1b9; margin: 0 4pt; transform: translateY(-2pt); }
.toc .pg { font-variant-numeric: tabular-nums; min-width: 14pt; text-align: right; }
.mk { font-size: 1px; color: #ffffff; line-height: 0; }
.step-io td:first-child { white-space: nowrap; }
.conn { font-family: 'JetBrains Mono', monospace; font-size: 7.4pt; line-height: 1.38; }
.conn .io { color: #2f6db5; }
.conn .nc { color: #8a929a; }
.place { font-weight: 650; }
.lib { color: #6b737c; font-size: 7.4pt; }
.grid2 { display: flex; gap: 10pt; }
.grid2 > div { flex: 1; min-width: 0; }
.landscape { page: landscape; }
.pagebreak { break-before: page; page-break-before: always; }
.pagebreak > h2 { margin-top: 0; }
.keep { break-inside: avoid; page-break-inside: avoid; }
.keepnext { break-inside: avoid; page-break-inside: avoid; }
.checklist li { list-style: none; margin-left: -13pt; }
.checklist li::before { content: '\2610'; margin-right: 6pt; color: #2f6db5; }
.score { font-weight: 700; color: #2f6db5; }
a { color: #2f6db5; text-decoration: none; }
.booklet h2 { border-bottom: none; font-size: 15pt; color: #2b3036; }
.booklet h2::after { content: ''; display: block; width: 36pt; height: 2pt; background: #2f6db5; margin-top: 4pt; }
.big-steps { counter-reset: bs; padding-left: 0; }
.big-steps > li { list-style: none; counter-increment: bs; position: relative; padding-left: 22pt; margin-bottom: 5pt; }
.big-steps > li::before { content: counter(bs); position: absolute; left: 0; top: -0.5pt; width: 15pt; height: 15pt;
    border-radius: 8pt; background: #2f6db5; color: #fff; font-weight: 700; font-size: 8pt; text-align: center;
    line-height: 15pt; }
"""

_esc = html.escape


def inline(s):
    """**bold**, *italic*, `code`, [text](href)."""
    s = _esc(s, quote=False)
    s = re.sub(r'`([^`]+)`', lambda m: '<code>%s</code>' % m.group(1), s)
    s = re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', s)
    s = re.sub(r'(?<![\w*])\*([^*\s][^*]*?)\*(?![\w*])', r'<i>\1</i>', s)
    s = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', s)
    return s


def md(text):
    """Small Markdown subset used for all hand-written prose in the documents."""
    return '\n'.join(md_blocks(text))


def md_blocks(text):
    lines = text.strip('\n').split('\n')
    out, i = [], 0
    while i < len(lines):
        ln = lines[i]
        s = ln.strip()
        if not s:
            i += 1
            continue
        if s.startswith('```'):
            j = i + 1
            buf = []
            while j < len(lines) and not lines[j].strip().startswith('```'):
                buf.append(lines[j])
                j += 1
            out.append('<pre>%s</pre>' % _esc('\n'.join(buf)))
            i = j + 1
            continue
        if s.startswith('#### '):
            out.append('<h4>%s</h4>' % inline(s[5:]))
            i += 1
            continue
        if s.startswith('### '):
            out.append('<h3>%s</h3>' % inline(s[4:]))
            i += 1
            continue
        if s.startswith('> '):
            kind = 'note'
            buf = []
            while i < len(lines) and lines[i].strip().startswith('>'):
                buf.append(lines[i].strip()[1:].strip())
                i += 1
            body = ' '.join(buf)
            m = re.match(r'(NOTE|WARNING|CHECK|HONEST|TIP|WHY):\s*(.*)', body)
            title = None
            if m:
                kind = {'NOTE': 'note', 'WARNING': 'warn', 'CHECK': 'check', 'HONEST': 'honest', 'TIP': 'note',
                        'WHY': 'note'}[m.group(1)]
                title = {'NOTE': 'Note.', 'WARNING': 'Warning.', 'CHECK': 'Check.', 'HONEST': 'Verification status.',
                         'TIP': 'Tip.', 'WHY': 'Why.'}[m.group(1)]
                body = m.group(2)
            out.append('<div class="callout %s"><p>%s%s</p></div>' % (
                kind, '<span class="ttl">%s</span>' % title if title else '', inline(body)))
            continue
        if s.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                rows.append(lines[i].strip())
                i += 1
            out.append(md_table(rows))
            continue
        if re.match(r'^(- |\d+\. )', s):
            ordered = bool(re.match(r'^\d+\. ', s))
            items = []
            while i < len(lines) and re.match(r'^\s*(- |\d+\. )', lines[i]):
                item = re.sub(r'^\s*(- |\d+\. )', '', lines[i])
                i += 1
                while i < len(lines) and lines[i].startswith('  ') and lines[i].strip() and \
                        not re.match(r'^\s*(- |\d+\. )', lines[i]):
                    item += ' ' + lines[i].strip()
                    i += 1
                items.append(item)
            tag = 'ol' if ordered else 'ul'
            out.append('<%s>%s</%s>' % (tag, ''.join('<li>%s</li>' % inline(x) for x in items), tag))
            continue
        buf = [s]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r'^(\s*- |\s*\d+\. |\||>|```|###)', lines[i]):
            buf.append(lines[i].strip())
            i += 1
        out.append('<p>%s</p>' % inline(' '.join(buf)))
    return out


def md_table(rows, cls=''):
    cells = [[c.strip() for c in r.strip('|').split('|')] for r in rows]
    head = cells[0]
    body = [r for r in cells[1:] if not all(re.fullmatch(r':?-+:?', c) for c in r)]
    h = ''.join('<th>%s</th>' % inline(c) for c in head)
    b = ''.join('<tr>%s</tr>' % ''.join('<td>%s</td>' % inline(c) for c in r) for r in body)
    return '<table class="%s"><thead><tr>%s</tr></thead><tbody>%s</tbody></table>' % (cls, h, b)


def table(head, rows, cls='', raw=False, widths=None):
    """rows of cells; cells are escaped unless raw=True (then they are trusted HTML)."""
    f = (lambda x: x) if raw else (lambda x: inline(str(x)))
    cols = ''
    if widths:
        cols = '<colgroup>%s</colgroup>' % ''.join('<col style="width:%s">' % w for w in widths)
    h = ''.join('<th>%s</th>' % f(c) for c in head)
    b = ''.join('<tr>%s</tr>' % ''.join('<td>%s</td>' % f(c) for c in r) for r in rows)
    return '<table class="%s">%s<thead><tr>%s</tr></thead><tbody>%s</tbody></table>' % (cls, cols, h, b)


def figure(src, caption, kind='actual', width=None, style=''):
    tag = {'actual': ('actual', 'Actual implementation'), 'concept': ('concept', 'Conceptual'),
           'simpl': ('simpl', 'Simplified'), 'shot': ('shot', 'Logisim screenshot')}[kind]
    w = ' style="width:%s;%s"' % (width, style) if width else (' style="%s"' % style if style else '')
    return ('<figure><img src="%s"%s><figcaption><span class="tag %s">%s</span>%s</figcaption></figure>'
            % (src, w, tag[0], tag[1], inline(caption)))


def svg_figure(svg, caption, kind='concept'):
    tag = {'actual': ('actual', 'Actual implementation'), 'concept': ('concept', 'Conceptual'),
           'simpl': ('simpl', 'Simplified'), 'shot': ('shot', 'Logisim screenshot')}[kind]
    return ('<figure>%s<figcaption><span class="tag %s">%s</span>%s</figcaption></figure>'
            % (svg, tag[0], tag[1], inline(caption)))


def callout(text, kind='note', title=None):
    t = '<span class="ttl">%s</span>' % title if title else ''
    return '<div class="callout %s"><p>%s%s</p></div>' % (kind, t, inline(text))


def esc(s):
    return _esc(str(s), quote=False)
