"""Assemble a document from numbered markdown chapters.

Usage: ms <command> [options]

  ms build [OUTPUT...]   write outputs: md, html, stats, docx (or `all`),
                         named after the book: <name>.md, <name>.html, ...
                         With none given, builds the `outputs` list from ms.toml
                         (default: md html stats).
  ms watch [OUTPUT...]   build, then rebuild on every change and serve the HTML
                         with live reload (default output: html).
  ms lint [--fix]        report straight quotes and other problems; exits 1 if any.
                         --fix curls quotes in the chapter files (snapshots first).
  ms snapshot            zip the current project state into snapshots/
  ms clean               delete the output directory
  ms init                scaffold ms.toml and chapters/ in the current directory

Chapter files are named like 1-foo.md, 2-bar.md, 4-baz.md. Numbers may be
missing; gaps become placeholder chapters in the output. Source files are only
ever modified by `ms lint --fix`.

Run `ms <command>` from the book's directory (or pass --root). Options live in
ms.toml; command-line flags override it.
"""
import argparse
import html
import re
import shutil
import sys
import time
import threading
import tomllib
import webbrowser
import zipfile
from datetime import datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from rich.console import Console
from rich.text import Text

console = Console(highlight=False)
errconsole = Console(stderr=True, highlight=False)


class BuildError(Exception):
    """A fatal problem with the project (bad config, no chapters, ...)."""


# Text.assemble keeps file names and [1, 2, 3] lists from being read as rich markup.
def ok(msg: str) -> None:
    console.print(Text.assemble(("✓ ", "bold green"), msg))


def note(msg: str) -> None:
    console.print(Text(msg, style="dim"))


_seen_warnings: set[str] = set()


def reset_warnings() -> None:
    _seen_warnings.clear()


def warn(msg: str) -> None:
    if msg in _seen_warnings:   # `build` loads the chapters once per output
        return
    _seen_warnings.add(msg)
    errconsole.print(Text.assemble(("warning ", "bold yellow"), msg))


def fail(msg: str) -> None:
    errconsole.print(Text.assemble(("error ", "bold red"), msg))

BUNDLED_TEMPLATE = Path(__file__).parent / "templates" / "default.html"
CHAPTER_RE = re.compile(r"^(\d+)-(.+)\.md$")
H1_RE = re.compile(r"^#\s+(.+?)\s*#*\s*$", re.MULTILINE)
# scene break: a line of three or more -, * or _ (optionally space-separated)
HR_RE = re.compile(r"^\s*([-*_])(?:\s*\1){2,}\s*$")


def load_chapters(chapters_dir: Path, start: int, pad_to: int | None):
    """Return a list of dicts, one per chapter number from `start` to the max,
    including placeholders for missing numbers."""
    found = {}
    for p in sorted(chapters_dir.glob("*.md")):
        m = CHAPTER_RE.match(p.name)
        if not m:
            continue
        n = int(m.group(1))
        if n in found:
            raise BuildError(f"chapter {n} appears twice: {found[n]['path'].name} and {p.name}")
        text = p.read_text(encoding="utf-8")
        h1 = H1_RE.search(text)
        title = h1.group(1) if h1 else m.group(2).replace("-", " ").replace("_", " ").title()
        found[n] = {"num": n, "path": p, "text": text.strip("\n"), "title": title, "missing": False}

    if not found and not pad_to:
        raise BuildError(f"no chapter files like 1-name.md in {chapters_dir}")

    last = max(max(found, default=0), pad_to or 0)
    chapters = []
    for n in range(start, last + 1):
        chapters.append(found.get(n) or {
            "num": n, "path": None, "text": "", "title": f"Chapter {n}", "missing": True,
        })
    check_chapters(chapters)
    return chapters


def prose_lines(text: str) -> str:
    """Chapter text without heading lines."""
    return "\n".join(l for l in text.splitlines() if not l.lstrip().startswith("#"))


def check_chapters(chapters) -> None:
    """Print non-fatal warnings about the manuscript to stderr."""
    def chapter_warn(ch, msg):
        warn(f"chapter {ch['num']} ({ch['path'].name}): {msg}")

    straight_only, curly_only = [], []
    for ch in chapters:
        if ch["missing"]:
            continue
        text = ch["text"]
        if not H1_RE.search(text):
            chapter_warn(ch, f"no '# Title' heading; using \"{ch['title']}\" from the filename")
        body = prose_lines(text)
        if not WORD_RE.search(body):
            chapter_warn(ch, "has no text beyond its title")
        straight = len(re.findall(r"[\"']", body))
        curly = len(re.findall(r"[“”‘’]", body))
        if straight and curly:
            chapter_warn(ch, f"mixes straight and curly quotes ({straight} straight, {curly} curly)")
        elif straight:
            straight_only.append(ch["num"])
        elif curly:
            curly_only.append(ch["num"])
        lines = ch["text"].splitlines()
        for i in range(1, len(lines)):
            if HR_RE.match(lines[i]) and lines[i - 1].strip() and not HR_RE.match(lines[i - 1]):
                chapter_warn(ch, f"line {i + 1} is a scene break directly under text; add a blank line above it "
                         "or markdown will turn the previous line into a heading")
        doubles = len(re.findall(r"\S {2,}\S", body))
        if doubles:
            chapter_warn(ch, f"{doubles} double space(s) between words")
    if straight_only and curly_only:
        warn(f"chapters {straight_only} use straight quotes but chapters {curly_only} use curly quotes")


WORD_RE = re.compile(r"[\w'’]+")
WORDS_PER_PAGE = 250


def count_words(chapters) -> int:
    """Count words in chapter prose, skipping headings and blockquote markers."""
    total = 0
    for ch in chapters:
        if ch["missing"]:
            continue
        body = "\n".join(l for l in ch["text"].splitlines() if not l.lstrip().startswith("#"))
        body = re.sub(r"^\s*>+", "", body, flags=re.MULTILINE)
        total += len(WORD_RE.findall(body))
    return total


def page_estimate(words: int) -> int:
    return max(1, round(words / WORDS_PER_PAGE)) if words else 0


def placeholder_md(ch):
    return (
        f"<!-- chapter {ch['num']}: MISSING -->\n"
        f"# Chapter {ch['num']}\n\n"
        f"*[Chapter {ch['num']} not written yet]*"
    )


def title_block(args, chapters) -> str:
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [f"# {args.title}"]
    if args.author:
        lines.append(f"*{args.author}*")
    words = count_words(chapters)
    lines.append(f"{words:,} words (~{page_estimate(words)} pages) · Compiled {stamp}")
    return "\n\n".join(lines)


def build_master(chapters, header=""):
    parts = [header] if header else []
    for ch in chapters:
        if ch["missing"]:
            parts.append(placeholder_md(ch))
        else:
            parts.append(f"<!-- chapter {ch['num']}: {ch['path'].name} -->\n{ch['text']}")
    return "\n\n\n".join(parts) + "\n"


def cmd_md(args, root):
    chapters = load_chapters(root / args.chapters, args.start, args.pad_to)
    out = output_path(args, root, "md")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build_master(chapters, title_block(args, chapters)), encoding="utf-8")
    report(chapters, out)


def build_stats(args, chapters) -> str:
    """Markdown table of per-chapter and total word and page counts."""
    def pages(words):
        return f"{words / WORDS_PER_PAGE:.1f}"

    rows = ["| Ch | Title | Words | Pages |", "|---:|:------|------:|------:|"]
    total = 0
    for ch in chapters:
        if ch["missing"]:
            rows.append(f"| {ch['num']} | *not written* | – | – |")
            continue
        words = count_words([ch])
        total += words
        title = ch["title"].replace("|", "\\|")
        rows.append(f"| {ch['num']} | {title} | {words:,} | {pages(words)} |")
    rows.append(f"| | **Total** | **{total:,}** | **{pages(total)}** |")
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    header = (f"# {args.title}: stats\n\n"
              f"Compiled {stamp} · pages estimated at {WORDS_PER_PAGE} words per page\n")
    return header + "\n" + "\n".join(rows) + "\n"


def cmd_stats(args, root):
    chapters = load_chapters(root / args.chapters, args.start, args.pad_to)
    out = output_path(args, root, "md", "-stats")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build_stats(args, chapters), encoding="utf-8")
    report(chapters, out)


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "book"


def output_path(args, root: Path, ext: str, suffix: str = "") -> Path:
    """build/<name><suffix>.<ext>, where <name> is `name` from ms.toml or a slug of the title."""
    return root / args.out / f"{args.name or slug(args.title)}{suffix}.{ext}"


def template_file(args, root: Path) -> Path:
    """The project's own template if ms.toml names one, else the bundled default."""
    return root / args.template if args.template else BUNDLED_TEMPLATE


def inline_html(md, text: str) -> str:
    """Render a one-line markdown string (e.g. a chapter title) as inline HTML.
    Falls back to escaped text if markdown would make a block of it (e.g. "1. Foo")."""
    md.reset()
    out = md.convert(text).strip()
    m = re.fullmatch(r"<p>(.*)</p>", out, flags=re.S)
    return m.group(1) if m else html.escape(text)


def cmd_html(args, root):
    try:
        import markdown
    except ImportError:
        raise BuildError("the 'markdown' package is required (pip install markdown)")

    chapters = load_chapters(root / args.chapters, args.start, args.pad_to)
    template_path = template_file(args, root)
    if not template_path.exists():
        raise BuildError(f"template not found: {template_path}")
    template = template_path.read_text(encoding="utf-8")

    md = markdown.Markdown(extensions=["extra", "sane_lists", "smarty", "toc", "footnotes"])
    toc_items, sections = [], []
    for i, ch in enumerate(chapters):
        cid = f"ch{ch['num']}"
        cls = "chapter missing" if ch["missing"] else "chapter"
        if ch["missing"]:
            body = (f"<h1>Chapter {ch['num']}</h1>"
                    f'<p class="placeholder">Not written yet.</p>')
        else:
            md.reset()
            body = md.convert(ch["text"])
        sections.append(f'<section id="{cid}" class="{cls}" data-index="{i}">\n{body}\n</section>')
        label = inline_html(md, ch["title"])
        item_cls = ' class="missing"' if ch["missing"] else ""
        toc_items.append(f'<li{item_cls}><a href="#{cid}">{label}</a></li>')

    subs = {
        "title": html.escape(args.title),
        "author": html.escape(args.author),
        "toc": "<ol>\n" + "\n".join(toc_items) + "\n</ol>",
        "chapters": "\n".join(sections),
        "words": f"{count_words(chapters):,}",
        "pages": str(page_estimate(count_words(chapters))),
        "built": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    page = re.sub(r"\{\{(\w+)\}\}", lambda m: subs.get(m.group(1), m.group(0)), template)

    out = output_path(args, root, "html")
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    tmp.write_text(page, encoding="utf-8")
    tmp.replace(out)   # atomic, so the live-reload server never serves a half-written page
    report(chapters, out)


# ---------------------------------------------------------------- manuscript (.docx)

MS_FONT = "Times New Roman"


def parse_blocks(text: str):
    """Split chapter markdown into (kind, text, group) blocks.

    kinds: 'h1'..'h6' headings, 'para', 'quote', 'break' (scene break).
    Soft-wrapped lines are joined. `group` separates distinct blockquotes."""
    blocks, buf, qbuf = [], [], []
    group = 0

    def flush_p():
        if buf:
            blocks.append(("para", " ".join(buf), None))
            buf.clear()

    def flush_q():
        if qbuf:
            blocks.append(("quote", " ".join(qbuf), group))
            qbuf.clear()

    for raw in text.splitlines():
        line = raw.rstrip()
        if HR_RE.match(line):
            flush_p(); flush_q(); group += 1
            blocks.append(("break", "", None))
            continue
        m = re.match(r"^\s*>\s?(.*)$", line)
        if m:
            flush_p()
            inner = m.group(1).strip()
            if inner:
                qbuf.append(inner)
            else:
                flush_q()
            continue
        if not line.strip():
            flush_p(); flush_q(); group += 1
            continue
        h = re.match(r"^(#{1,6})\s+(.+?)\s*#*\s*$", line)
        if h:
            flush_p(); flush_q(); group += 1
            blocks.append((f"h{len(h.group(1))}", h.group(2), None))
            continue
        if qbuf:  # lazy blockquote continuation
            qbuf.append(line.strip())
        else:
            buf.append(line.strip())
    flush_p(); flush_q()
    return blocks


OPENERS = set("([{—–-*“‘")
ELISION_RE = re.compile(r"(?:em|til|tis|twas|cause|round)\b|n(?=['’])|\d")


def curl_quotes(s: str) -> str:
    """Convert straight quotes to curly, deciding direction from context.

    A quote opens when it follows the start of text, whitespace or an opening
    bracket/dash/asterisk AND is followed by a non-space; otherwise it closes.
    So `"I thought—"` closes, while `—"Hello` opens. An apostrophe inside a word
    (don't) or before a known elision ('em, 'til, '90s) is always ’."""
    out = []
    for i, ch in enumerate(s):
        if ch not in "\"'":
            out.append(ch)
            continue
        prev = s[i - 1] if i else ""
        nxt = s[i + 1] if i + 1 < len(s) else ""
        opening = (not prev or prev.isspace() or prev in OPENERS) and bool(nxt) and not nxt.isspace()
        if ch == '"':
            out.append("“" if opening else "”")
        elif prev.isalnum():
            out.append("’")
        elif opening and not ELISION_RE.match(s[i + 1:]):
            out.append("‘")
        else:
            out.append("’")
    return "".join(out)


def smarten(s: str) -> str:
    """Straight quotes -> curly, -- -> em dash."""
    return curl_quotes(s.replace("--", "—"))


INLINE_RE = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*)")


def add_inline(par, text: str, bold=False):
    """Add text to a paragraph, honouring *italic* and **bold**."""
    for part in INLINE_RE.split(smarten(text)):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            run = par.add_run(part[2:-2]); run.bold = True
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            run = par.add_run(part[1:-1]); run.italic = True
            run.bold = bold or None
        else:
            run = par.add_run(part); run.bold = bold or None


def _style_font(style, size=12, bold=None):
    from docx.shared import Pt, RGBColor
    from docx.oxml.ns import qn
    style.font.name = MS_FONT
    style.font.size = Pt(size)
    style.font.color.rgb = RGBColor(0, 0, 0)
    if bold is not None:
        style.font.bold = bold
    style.font.italic = False
    rfonts = style.element.get_or_add_rPr().find(qn("w:rFonts"))
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        rfonts.attrib.pop(qn(a), None)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(a), MS_FONT)


def _page_number_field(par):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    r = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.text = "1"
    r.append(t)
    fld.append(r)
    par._p.append(fld)


def cmd_docx(args, root):
    try:
        from docx import Document
        from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT
        from docx.shared import Inches, Pt
    except ImportError:
        raise BuildError("the 'python-docx' package is required (reinstall ms)")

    chapters = load_chapters(root / args.chapters, args.start, args.pad_to)
    skipped = [c["num"] for c in chapters if c["missing"]]
    if skipped:
        warn(f"chapters {skipped} are not written; skipped in the manuscript")
    chapters = [c for c in chapters if not c["missing"]]

    byline = args.byline or args.author
    surname = args.surname or (byline.split()[-1] if byline else "")
    short_title = args.short_title or args.title
    address = [args.address] if isinstance(args.address, str) else list(args.address or [])
    if not (args.author and (address or args.email or args.phone)):
        warn("no contact details in ms.toml (author, address, email, phone); "
             "the title page will be sparse")

    doc = Document()
    sec = doc.sections[0]
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(sec, side, Inches(1))
    sec.different_first_page_header_footer = True  # no running header on the title page

    normal = doc.styles["Normal"]
    _style_font(normal)
    pf = normal.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.DOUBLE
    pf.space_before = pf.space_after = Pt(0)
    pf.first_line_indent = Inches(0.5)
    pf.widow_control = True

    chap = doc.styles["Heading 1"]
    _style_font(chap, bold=True)
    cf = chap.paragraph_format
    cf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    cf.first_line_indent = Inches(0)
    cf.page_break_before = True
    cf.space_before = Inches(2.5)   # start about a third of the way down the page
    cf.space_after = Pt(24)
    cf.keep_with_next = True

    _style_font(doc.styles["Header"])

    # running header: Surname / Title / page
    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hp.paragraph_format.first_line_indent = Inches(0)
    hp.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    hp.add_run(f"{surname} / {short_title} / " if surname else f"{short_title} / ")
    _page_number_field(hp)

    def single(par, align=None):
        par.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
        par.paragraph_format.first_line_indent = Inches(0)
        if align is not None:
            par.alignment = align
        return par

    # title page: contact block top-left, approx. word count top-right, title centered
    words = count_words(chapters)
    approx = round(words, -2) if words >= 100 else words
    contact = [args.author] + address + [x for x in (args.email, args.phone) if x]
    contact = [c for c in contact if c] or [""]
    first = single(doc.add_paragraph())
    first.paragraph_format.tab_stops.add_tab_stop(Inches(6.5), WD_TAB_ALIGNMENT.RIGHT)
    first.add_run(f"{contact[0]}\tapprox. {approx:,} words")
    for line in contact[1:]:
        single(doc.add_paragraph(line))
    tp = single(doc.add_paragraph(), WD_ALIGN_PARAGRAPH.CENTER)
    tp.paragraph_format.space_before = Inches(2.5)
    tp.add_run(args.title.upper())
    if byline:
        single(doc.add_paragraph(f"by {byline}"), WD_ALIGN_PARAGRAPH.CENTER)

    # chapters
    for ch in chapters:
        blocks = parse_blocks(ch["text"])
        if blocks and blocks[0][0] == "h1":   # the chapter title is emitted below
            blocks = blocks[1:]
        add_inline(doc.add_paragraph(style="Heading 1"), ch["title"])
        prev = None  # (kind, group) of the previous block
        for kind, text, group in blocks:
            if kind == "break":
                single(doc.add_paragraph("#"), WD_ALIGN_PARAGRAPH.CENTER)
            elif kind.startswith("h"):
                p = single(doc.add_paragraph(), WD_ALIGN_PARAGRAPH.CENTER)
                add_inline(p, text, bold=True)
            else:
                p = doc.add_paragraph()
                if kind == "quote":
                    p.paragraph_format.left_indent = Inches(0.5)
                # book convention: only a paragraph right after another of the same
                # kind is indented; chapter openings, quotes and breaks are flush left
                if prev != (kind, group):
                    p.paragraph_format.first_line_indent = Inches(0)
                add_inline(p, text)
            prev = (kind, group)

    doc.core_properties.title = args.title
    doc.core_properties.author = args.author
    out = output_path(args, root, "docx")
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out)
    report(chapters, out)


# ---------------------------------------------------------------- lint

def fix_quotes(text: str) -> str:
    """Curl straight quotes line by line, leaving fenced code blocks alone."""
    out, in_fence = [], False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        out.append(line if in_fence else curl_quotes(line))
    return "\n".join(out)


def cmd_lint(args, root):
    """Report straight quotes; with --fix, convert them to curly (after a snapshot)."""
    reset_warnings()
    chapters = [c for c in load_chapters(root / args.chapters, args.start, args.pad_to) if not c["missing"]]
    problems = bool(_seen_warnings)   # check_chapters already warned about anything it found
    changes = []
    for ch in chapters:
        raw = ch["path"].read_text(encoding="utf-8")
        fixed = fix_quotes(raw)
        if fixed != raw:
            n = sum(1 for a, b in zip(raw, fixed) if a != b)
            changes.append((ch, fixed, n))
    if not changes:
        ok("no straight quotes found")
        return 1 if problems else 0
    for ch, _, n in changes:
        console.print(Text.assemble("  chapter ", (str(ch["num"]), "bold"), f" ({ch['path'].name}): ",
                                    (str(n), "yellow"), " straight quote(s) to curl"))
    if not args.fix:
        note("run `ms lint --fix` to apply; a snapshot is taken first")
        return 1
    cmd_snapshot(args, root)   # chapters are the only copy of your writing; back up first
    for ch, fixed, _ in changes:
        ch["path"].write_text(fixed, encoding="utf-8")
    ok(f"rewrote {len(changes)} chapter file(s)")
    return 0


# ---------------------------------------------------------------- watch + live reload

# Injected into the page as it is served (the HTML file on disk stays clean). Polls the
# server's version endpoint and reloads when the build changes, keeping scroll position.
LIVE_RELOAD_JS = """<script>
(function () {
  var y = sessionStorage.getItem('lr_scroll');
  if (y !== null) { sessionStorage.removeItem('lr_scroll'); window.scrollTo(0, +y); }
  var version = null;
  setInterval(function () {
    fetch('/__version', { cache: 'no-store' })
      .then(function (r) { return r.text(); })
      .then(function (v) {
        if (version === null) version = v;
        else if (v !== version) { sessionStorage.setItem('lr_scroll', window.scrollY); location.reload(); }
      })
      .catch(function () {});
  }, 500);
})();
</script>
"""


class QuietServer(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):  # dropped connections are routine
        pass


def make_handler(directory: Path, html_name: str):
    page = directory / html_name

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=str(directory), **kw)

        def log_message(self, *a):
            pass

        def _send(self, body: bytes, ctype: str, status: int = 200):
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path == "/__version":
                try:
                    version = str(page.stat().st_mtime_ns)
                except OSError:
                    version = "0"
                return self._send(version.encode(), "text/plain")
            if path in ("/", "/" + html_name):
                try:
                    text = page.read_text(encoding="utf-8")
                except OSError:
                    return self._send(b"building...", "text/plain", 503)
                head, sep, tail = text.rpartition("</body>")
                text = head + LIVE_RELOAD_JS + sep + tail if sep else text + LIVE_RELOAD_JS
                return self._send(text.encode("utf-8"), "text/html; charset=utf-8")
            return super().do_GET()

    return Handler


def start_server(directory: Path, html_name: str, port: int):
    """Serve `directory` on localhost in a background thread; try a few ports."""
    handler = make_handler(directory, html_name)
    for p in range(port, port + 10):
        try:
            server = QuietServer(("127.0.0.1", p), handler)
        except OSError:
            continue
        threading.Thread(target=server.serve_forever, daemon=True).start()
        return server, p
    raise BuildError(f"no free port in {port}-{port + 9}")


def cmd_watch(args, root, raw):
    """Rebuild the HTML whenever chapters, the template or the config change, and
    serve it with live reload."""
    names = pick_outputs(args.targets, ["html"])

    def signature(a):
        paths = list((root / a.chapters).glob("*.md")) + [template_file(a, root), root / a.config]
        return tuple((str(p), p.stat().st_mtime_ns) for p in sorted(paths) if p.exists())

    server, port = start_server(root / args.out, output_path(args, root, "html").name, args.port)
    url = f"http://127.0.0.1:{port}/"
    console.print(Text.assemble(("watching ", "bold"), "chapters, template and config  ",
                                ("→ ", "dim"), (url, "underline cyan")))
    note("Ctrl-C to stop")
    if args.open:
        webbrowser.open(url)

    last, last_err = None, None
    try:
        while True:
            try:
                a = resolve(raw, root)   # re-read ms.toml every pass
                sig = signature(a)
                if sig != last:
                    last = sig
                    reset_warnings()
                    console.print(Text.assemble((f"[{datetime.now():%H:%M:%S}] ", "dim"),
                                                "change detected, rebuilding"))
                    build_outputs(a, root, names)
                last_err = None
            except BuildError as e:      # a bad edit shouldn't kill the watcher
                if str(e) != last_err:   # report each distinct error once
                    fail(str(e))
                    last_err = str(e)
            time.sleep(args.interval)
    except KeyboardInterrupt:
        console.print("\nstopped")
    finally:
        server.shutdown()


OUTPUTS = {"md": cmd_md, "html": cmd_html, "stats": cmd_stats, "docx": cmd_docx}


def pick_outputs(requested, configured) -> list[str]:
    """Validate output names; `all` means every output. Order follows OUTPUTS."""
    names = list(requested or configured)
    if "all" in names:
        return list(OUTPUTS)
    unknown = [n for n in names if n not in OUTPUTS]
    if unknown:
        raise BuildError(f"unknown output(s) {unknown}; choose from {[*OUTPUTS, 'all']}")
    return [n for n in OUTPUTS if n in names]


def build_outputs(args, root, names) -> None:
    for name in names:
        OUTPUTS[name](args, root)


def cmd_build(args, root):
    build_outputs(args, root, pick_outputs(args.targets, args.outputs))


def cmd_clean(args, root):
    out = root / args.out
    if out.is_dir():
        shutil.rmtree(out)
        ok(f"removed {args.out}/")
    else:
        note(f"nothing to clean ({args.out}/ does not exist)")


INIT_TOML = """# Book settings. Command-line flags override these. See `ms --help`.

title  = "{title}"
author = ""

# chapters  = "chapters"     # directory containing 1-foo.md, 2-bar.md, ...
# template  = "template.html"  # your own HTML template; default is bundled
# out       = "build"        # output directory
# name      = ""             # base name of the output files; default: slug of the title
# outputs   = ["md", "html", "stats"]   # what a bare `ms build` makes (also: docx)
# snapshots = "snapshots"    # snapshot zips go here
# start     = 1              # first chapter number to expect
# pad_to    = 12             # expect chapters up to this number even if unwritten

# Manuscript (.docx) title page and running header:
# address     = ["123 Main St", "City, ST 12345"]
# email       = "you@example.com"
# phone       = "555-555-5555"
# byline      = "Pen Name"     # defaults to author
# surname     = ""             # page header; defaults to last word of byline/author
# short_title = ""             # page header; defaults to title
"""


def cmd_init(args, root):
    """Scaffold ms.toml and chapters/ in the project directory."""
    toml_path = root / args.config
    if toml_path.exists():
        raise BuildError(f"{toml_path.name} already exists in {root}")
    title = root.name.replace("-", " ").replace("_", " ").title().replace('"', '\\"')
    toml_path.write_text(INIT_TOML.format(title=title), encoding="utf-8")
    chapters = root / args.chapters
    chapters.mkdir(exist_ok=True)
    first = chapters / "1-first-chapter.md"
    if not first.exists():
        first.write_text("# First chapter\n\n", encoding="utf-8")
    ok(f"created {toml_path.name} and {args.chapters}/1-first-chapter.md")
    note("next: write something, then run `ms build` (or `ms watch`)")


def cmd_snapshot(args, root):
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    snap_dir = root / args.snapshots
    snap_dir.mkdir(parents=True, exist_ok=True)
    out = snap_dir / f"snapshot-{stamp}.zip"
    skip_dirs = {args.out, args.snapshots, ".git", "__pycache__"}
    count = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(root.rglob("*")):
            rel = p.relative_to(root)
            if p.is_dir() or rel.parts[0] in skip_dirs:
                continue
            z.write(p, rel.as_posix())
            count += 1
    ok(f"snapshot {out.relative_to(root)} ({count} files)")


def report(chapters, out):
    present = [c["num"] for c in chapters if not c["missing"]]
    missing = [c["num"] for c in chapters if c["missing"]]
    try:
        shown = out.relative_to(Path.cwd())
    except ValueError:
        shown = out
    words = count_words(chapters)
    ok(f"wrote {shown}")
    note(f"  {len(present)} chapters · {words:,} words · ~{page_estimate(words)} pages")
    if missing:
        console.print(Text(f"  missing chapters {missing} (placeholders inserted)", style="yellow"))

DEFAULTS = {
    "title": "Untitled",
    "author": "",
    "chapters": "chapters",
    "out": "build",
    "snapshots": "snapshots",
    "outputs": ["md", "html", "stats"],   # what a bare `ms build` produces
    "template": None,   # None = the bundled default; set a path to use your own
    "start": 1,
    "pad_to": None,
    "name": "",   # base name of every output file; default: slug of the title
    # manuscript export
    "byline": "",        # name on the title page byline; defaults to author (set for a pen name)
    "surname": "",       # page header; defaults to last word of byline
    "short_title": "",   # page header; defaults to title
    "address": [],       # list of lines (or one string)
    "email": "",
    "phone": "",
}


def resolve(raw: dict, root: Path) -> argparse.Namespace:
    """Merge command-line values over ms.toml over built-in defaults."""
    args = argparse.Namespace(**raw)
    cfg = {}
    cfg_path = root / args.config
    if not cfg_path.exists() and args.config == "ms.toml" and (root / "book.toml").exists():
        warn("found book.toml but no ms.toml; rename it to ms.toml (the default config name)")
    if cfg_path.exists():
        try:
            with open(cfg_path, "rb") as f:
                cfg = tomllib.load(f)
        except tomllib.TOMLDecodeError as e:
            raise BuildError(f"{cfg_path.name}: {e}")
        unknown = set(cfg) - set(DEFAULTS)
        if unknown:
            raise BuildError(f"unknown key(s) in {cfg_path.name}: {', '.join(sorted(unknown))}")
    for key, default in DEFAULTS.items():
        if getattr(args, key, None) is None:
            setattr(args, key, cfg.get(key, default))
    return args


def main():
    ap = argparse.ArgumentParser(prog="ms", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".", help="project directory (default: current)")
    ap.add_argument("--config", default="ms.toml", help="config file, relative to root (default: ms.toml)")
    # every option below falls back to ms.toml, then to the built-in default
    ap.add_argument("--chapters", help="chapters subdirectory")
    ap.add_argument("--out", help="output directory (default: build)")
    ap.add_argument("--start", type=int, help="first chapter number to expect")
    ap.add_argument("--pad-to", dest="pad_to", type=int,
                    help="expect chapters up to this number even if the last ones don't exist yet")
    sub = ap.add_subparsers(dest="cmd", metavar="<command>")

    outputs_help = "outputs to make: md, html, stats, docx, or all"

    p = sub.add_parser("build", help="write outputs (default: md html stats)")
    p.add_argument("targets", nargs="*", metavar="output", help=outputs_help)
    p.set_defaults(fn=cmd_build)

    p = sub.add_parser("watch", help="rebuild on every change and serve the HTML with live reload")
    p.add_argument("targets", nargs="*", metavar="output", help=outputs_help + " (default: html)")
    p.add_argument("--interval", type=float, default=0.5, help="seconds between checks (default 0.5)")
    p.add_argument("--port", type=int, default=8000, help="preview server port (default 8000; next free one if busy)")
    p.add_argument("--open", action="store_true", help="open the preview in your browser")

    p = sub.add_parser("lint", help="report straight quotes and other problems; exits 1 if any")
    p.add_argument("--fix", action="store_true", help="curl quotes in the chapter files (snapshots first)")
    p.set_defaults(fn=cmd_lint)

    p = sub.add_parser("snapshot", help="timestamped zip of the project source")
    p.set_defaults(fn=cmd_snapshot)

    p = sub.add_parser("clean", help="delete the output directory")
    p.set_defaults(fn=cmd_clean)

    p = sub.add_parser("init", help="scaffold ms.toml and chapters/ here")
    p.set_defaults(fn=cmd_init)

    args = ap.parse_args()
    if not args.cmd:
        ap.print_help()
        return
    root = Path(args.root).resolve()
    raw = vars(args).copy()   # CLI values only (None where not given); config is merged in resolve()
    try:
        args = resolve(raw, root)
        if args.cmd == "watch":
            cmd_watch(args, root, raw)
        else:
            status = args.fn(args, root)
            if status:
                sys.exit(status)
    except BuildError as e:
        fail(str(e))
        sys.exit(1)

