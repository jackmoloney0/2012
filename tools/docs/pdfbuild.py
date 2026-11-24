"""Assemble HTML documents and render them to PDF (two passes, so the contents page has real
page numbers taken from the rendered PDF)."""
import json, os, re, subprocess, tempfile
from htmlkit import CSS, md, md_blocks, esc, inline

HERE = os.path.dirname(os.path.abspath(__file__))
DATE = '24 November 2026'
VERSION = '1.0'


class Doc:
    def __init__(self, filename, eyebrow, title, subtitle, header_left, meta=None, extra_css='', booklet=False):
        self.filename, self.eyebrow, self.title, self.subtitle = filename, eyebrow, title, subtitle
        self.header_left, self.meta, self.extra_css, self.booklet = header_left, meta or [], extra_css, booklet
        self.parts, self.toc, self.n = [], [], 0
        self.pages = {}
        self.pending = None            # heading waiting to be kept together with the next block

    def _flush(self):
        if self.pending:
            self.parts.append(self.pending)
            self.pending = None

    def _heading(self, html):
        self._flush()
        self.pending = html

    def _id(self):
        self.n += 1
        return 'h%03d' % self.n

    def h2(self, title, newpage=False, toc=True, num=None):
        i = self._id()
        n = '<span class="num">%s</span>' % esc(num) if num else ''
        self._heading('<h2 id="%s"%s>%s%s<span class="mk">QQ%sQQ</span></h2>' % (
            i, ' class="newpage"' if newpage else '', n, esc(title), i))
        if toc:
            self.toc.append((i, 1, (num + '  ' if num else '') + title))
        return i

    def h3(self, title, toc=False, num=None):
        i = self._id()
        n = '<span class="num">%s</span>' % esc(num) if num else ''
        self._heading('<h3 id="%s">%s%s<span class="mk">QQ%sQQ</span></h3>' % (i, n, esc(title), i))
        if toc:
            self.toc.append((i, 2, (num + '  ' if num else '') + title))
        return i

    def h4(self, title):
        self._heading('<h4>%s</h4>' % esc(title))

    def add(self, html):
        if self.pending is None:
            self.parts.append(html)
            return
        if html.lstrip().startswith('<table') and html.count('<tr>') > 16:
            self._flush()
            self.parts.append(html)
            return
        newpage = 'class="newpage"' in self.pending
        h = self.pending.replace(' class="newpage"', '')
        self.parts.append('<div class="keepnext%s">%s%s</div>' % (' pagebreak' if newpage else '', h, html))
        self.pending = None

    def md(self, text):
        blocks = md_blocks(text)
        if not blocks:
            return
        self.add(blocks[0])
        self.parts.extend(blocks[1:])

    def html(self):
        self._flush()
        meta = ''
        if self.meta:
            meta = '<table class="kv compact">%s</table>' % ''.join(
                '<tr><td>%s</td><td>%s</td></tr>' % (esc(k), v if '<' in v else inline(v)) for k, v in self.meta)
        toc = ''
        if self.toc:
            rows = []
            for (i, lvl, title) in self.toc:
                pg = self.pages.get(i, '00')
                rows.append('<div class="row l%d"><a href="#%s">%s</a><span class="dots"></span>'
                            '<span class="pg">%s</span></div>' % (lvl, i, esc(title), pg))
            toc = '<h2 style="margin-top:12pt">Contents</h2><div class="toc">%s</div>' % ''.join(rows)
        head = ('<div class="titleblock"><div class="eyebrow">%s</div><h1>%s</h1><div class="subtitle">%s</div>'
                '</div>' % (esc(self.eyebrow), esc(self.title), esc(self.subtitle)))
        return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>%s</title><style>%s%s</style>'
                '</head><body class="%s">%s%s%s%s</body></html>' % (
                    esc(self.title), CSS, self.extra_css, 'booklet' if self.booklet else '', head, meta, toc,
                    '\n'.join(self.parts)))

    def header_footer(self):
        style = ("font-family: Inter, sans-serif; font-size: 7pt; color: #6b737c; width: 100%; "
                 "padding: 0 15mm; display: flex; justify-content: space-between;")
        header = ('<div style="%s"><span style="color:#2f6db5;font-weight:600">%s</span><span>%s</span></div>'
                  % (style, esc(self.header_left), esc(self.title)))
        footer = ('<div style="%s"><span>CHRONOS documentation set &middot; v%s &middot; %s</span>'
                  '<span>Page <span class="pageNumber"></span> of <span class="totalPages"></span></span></div>'
                  % (style, VERSION, DATE))
        return header, footer


def _render(docs, outdir, workdir):
    jobs = []
    for d in docs:
        hp = os.path.join(workdir, d.filename + '.html')
        with open(hp, 'w') as f:
            f.write(d.html())
        hdr, ftr = d.header_footer()
        jobs.append({'html': hp, 'pdf': os.path.join(outdir, d.filename + '.pdf'), 'header': hdr, 'footer': ftr})
    jp = os.path.join(workdir, 'jobs.json')
    with open(jp, 'w') as f:
        json.dump(jobs, f)
    subprocess.run(['node', os.path.join(HERE, 'render_pdf.js'), jp], check=True, cwd=HERE,
                   stdout=subprocess.DEVNULL)


def _markers(pdf_path):
    """Page number of every heading marker (poppler's pdftotext; pages are separated by form feeds)."""
    txt = subprocess.run(['pdftotext', '-raw', pdf_path, '-'], capture_output=True, text=True).stdout
    found = {}
    for pno, page in enumerate(txt.split('\f'), start=1):
        for m in re.finditer(r'QQ(h\d{3})QQ', page.replace('\n', '').replace(' ', '')):
            found.setdefault(m.group(1), pno)
    return found


def render_all(docs, outdir, workdir=None):
    workdir = workdir or tempfile.mkdtemp(prefix='chronos_docs_')
    os.makedirs(outdir, exist_ok=True)
    os.makedirs(workdir, exist_ok=True)
    _render(docs, outdir, workdir)                          # pass 1: find the pages
    for d in docs:
        d.pages = _markers(os.path.join(outdir, d.filename + '.pdf'))
    _render(docs, outdir, workdir)                          # pass 2: contents with page numbers
    problems = []
    for d in docs:
        again = _markers(os.path.join(outdir, d.filename + '.pdf'))
        for (i, lvl, title) in d.toc:
            if again.get(i) != d.pages.get(i):
                problems.append('%s: "%s" moved from page %s to %s' % (d.filename, title, d.pages.get(i), again.get(i)))
    return problems, workdir
