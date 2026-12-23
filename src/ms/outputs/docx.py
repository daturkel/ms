"""Standard-format manuscript (.docx)."""

import re
from argparse import Namespace
from pathlib import Path
from typing import TYPE_CHECKING

from ms.chapters import HR_RE, count_words, load, span
from ms.config import output_path
from ms.matter import Page, visible_pages
from ms.notes import Note, find_notes, replace_notes
from ms.outputs.common import report
from ms.quotes import smarten
from ms.ui import warn

if TYPE_CHECKING:  # python-docx is imported lazily in the functions that use it
    from docx.document import Document
    from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
    from docx.section import Section
    from docx.styles.style import ParagraphStyle
    from docx.text.paragraph import Paragraph

MS_FONT = "Times New Roman"


NOTE_MARK = "\x00note:"  # stands in for a note until its Word comment is attached


def blocks_with_notes(
    text: str, joiner: str = " "
) -> tuple[list[tuple[str, str, int | None]], list[Note]]:
    """`parse_blocks`, with a ('note', index) block where each note was."""
    marked = replace_notes(text, lambda i, _: f"{NOTE_MARK}{i}")
    return parse_blocks(marked, joiner), find_notes(text)


def add_comment(doc: "Document", par: "Paragraph", note: Note):
    runs = par.runs or [par.add_run("")]
    doc.add_comment(runs, text=f"{note['type']}: {note['body']}", author="ms", initials="ms")


def parse_blocks(text: str, joiner: str = " ") -> list[tuple[str, str, int | None]]:
    """Split chapter markdown into (kind, text, group) blocks.

    kinds: 'h1'..'h6' headings, 'para', 'quote', 'break' (scene break), 'note' (a marker).
    Soft-wrapped lines are joined with `joiner`
    (a newline keeps them as line breaks). `group` separates distinct blockquotes."""
    blocks: list[tuple[str, str, int | None]] = []
    buf: list[str] = []
    qbuf: list[str] = []
    group = 0

    def flush_p():
        if buf:
            blocks.append(("para", joiner.join(buf), None))
            buf.clear()

    def flush_q():
        if qbuf:
            blocks.append(("quote", joiner.join(qbuf), group))
            qbuf.clear()

    for raw in text.splitlines():
        line = raw.rstrip()
        if line.startswith(NOTE_MARK):
            flush_p()
            flush_q()
            blocks.append(("note", line.removeprefix(NOTE_MARK), None))
            continue
        if HR_RE.match(line):
            flush_p()
            flush_q()
            group += 1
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
            flush_p()
            flush_q()
            group += 1
            continue
        h = re.match(r"^(#{1,6})\s+(.+?)\s*#*\s*$", line)
        if h:
            flush_p()
            flush_q()
            group += 1
            blocks.append((f"h{len(h.group(1))}", h.group(2), None))
            continue
        if qbuf:  # lazy blockquote continuation
            qbuf.append(line.strip())
        else:
            buf.append(line.strip())
    flush_p()
    flush_q()
    return blocks


# Inline emphasis, as markdown reads it: *italic*, **bold**, _italic_ and __bold__. The underscore
# forms only count at word edges, so snake_case_names are left alone.
UNDERSCORED = r"[^_\s](?:[^_]*[^_\s])?"
INLINE_RE = re.compile(
    r"\*\*(?P<bold>[^*]+)\*\*"
    rf"|(?<!\w)__(?P<bold_u>{UNDERSCORED})__(?!\w)"
    r"|\*(?P<italic>[^*]+)\*"
    rf"|(?<!\w)_(?P<italic_u>{UNDERSCORED})_(?!\w)"
)


def add_inline(par: "Paragraph", text: str, bold: bool = False):
    """Add text to a paragraph, honouring *italic* and **bold** (or the underscore forms)."""
    text = smarten(text)
    pos = 0
    for m in INLINE_RE.finditer(text):
        if m.start() > pos:
            par.add_run(text[pos : m.start()]).bold = bold or None
        if m.group("bold") or m.group("bold_u"):
            par.add_run(m.group("bold") or m.group("bold_u")).bold = True
        else:
            run = par.add_run(m.group("italic") or m.group("italic_u"))
            run.italic = True
            run.bold = bold or None
        pos = m.end()
    if pos < len(text):
        par.add_run(text[pos:]).bold = bold or None


def _style_font(style: "ParagraphStyle", size: float = 12, bold: bool | None = None):
    from docx.oxml.ns import qn
    from docx.shared import Pt, RGBColor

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


def _page_number_field(par: "Paragraph"):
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


def add_matter(doc: "Document", pages: list[Page], break_first: bool, notes: bool):
    """Front or back matter: each page on its own, centred (an epigraph indented), partway
    down. `break_first` is False when a new section already starts the first page."""
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Inches

    for i, page in enumerate(pages):
        kind = page["type"]
        joiner = "\n" if kind else " "  # a dedication or epigraph keeps its lines
        parsed, found = blocks_with_notes(page["raw" if notes else "text"], joiner)
        blocks = [(k, t) for k, t, _ in parsed if k != "note"]
        first_par = len(doc.paragraphs)
        if kind == "epigraph" and page["by"]:
            blocks.append(("by", f"— {page['by']}"))
        for j, (block, text) in enumerate(blocks):
            p = doc.add_paragraph()
            pf = p.paragraph_format
            pf.first_line_indent = Inches(0)
            if kind == "epigraph":
                pf.left_indent = pf.right_indent = Inches(1)
                if block == "by":
                    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            add_inline(p, "#" if block == "break" else text, bold=block.startswith("h"))
            if kind and block != "by":  # italics inside italics turn upright
                for run in p.runs:
                    run.italic = not run.italic
            if j == 0:
                pf.page_break_before = break_first or i > 0
                pf.space_before = Inches(2.5)
        if found and blocks:  # a page is short: its notes all go at the top of it
            for note in found:
                add_comment(doc, doc.paragraphs[first_par], note)


def new_section(doc: "Document") -> "Section":
    """Start a new page with its own (empty) running header."""
    from docx.enum.section import WD_SECTION

    sec = doc.add_section(WD_SECTION.NEW_PAGE)
    sec.different_first_page_header_footer = False
    sec.header.is_linked_to_previous = False
    return sec


def cmd_docx(args: Namespace, root: Path):
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT
    from docx.shared import Inches, Pt

    every = load(args, root)
    chapters = [c for c in every if not c["hidden"]]
    skipped = [span(c) for c in chapters if c["missing"]]
    if skipped:
        warn(f"chapters {', '.join(skipped)} are not written; skipped in the manuscript")
    chapters = [c for c in chapters if not c["missing"]]
    front, back = [], []
    if args.docx_matter:
        front, back = visible_pages(root, "front"), visible_pages(root, "back")

    byline = args.byline or args.author
    surname = args.surname or (byline.split()[-1] if byline else "")
    short_title = args.short_title or args.title
    address = [args.address] if isinstance(args.address, str) else list(args.address or [])
    if not (args.author and (address or args.email or args.phone)):
        warn(
            "no contact details in ms.toml (author, address, email, phone); "
            "the title page will be sparse"
        )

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
    cf.space_before = Inches(2.5)  # start about a third of the way down the page
    cf.space_after = Pt(24)
    cf.keep_with_next = True

    _style_font(doc.styles["Header"])

    def running_header(section: "Section"):  # Surname / Title / page
        hp = section.header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hp.paragraph_format.first_line_indent = Inches(0)
        hp.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
        hp.add_run(f"{surname} / {short_title} / " if surname else f"{short_title} / ")
        _page_number_field(hp)

    if not front:  # otherwise the header starts after the front matter
        running_header(sec)

    def single(par: "Paragraph", align: "WD_PARAGRAPH_ALIGNMENT | None" = None) -> "Paragraph":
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

    if front:
        add_matter(doc, front, break_first=True, notes=args.notes)
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn

        body = new_section(doc)
        running_header(body)
        start = OxmlElement("w:pgNumType")
        start.set(qn("w:start"), "2")  # as without front matter: the title page is page 1
        body._sectPr.insert_element_before(start, "w:cols", "w:titlePg", "w:docGrid")

    # chapters
    first_chapter_at = len(doc.paragraphs)
    for ch in chapters:
        blocks, notes = blocks_with_notes(ch["raw" if args.notes else "text"])
        first = next((i for i, b in enumerate(blocks) if b[0] != "note"), None)
        if first is not None and blocks[first][0] == "h1":  # the chapter title is emitted below
            del blocks[first]
        waiting: list[Note] = []  # notes go on the paragraph that follows them
        last = None
        if ch["title"] is not None:
            last = doc.add_paragraph(style="Heading 1")
            add_inline(last, ch["title"])
        # an unnamed chapter has no heading to start the new page, so its first paragraph does
        opening = ch["title"] is None
        prev = None  # (kind, group) of the previous block
        for kind, text, group in blocks:
            if kind == "note":
                waiting.append(notes[int(text)])
                continue
            if kind == "break":
                p = single(doc.add_paragraph("#"), WD_ALIGN_PARAGRAPH.CENTER)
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
            if opening:
                p.paragraph_format.page_break_before = True
                p.paragraph_format.space_before = Inches(2.5)  # same drop as a chapter heading
                opening = False
            prev = (kind, group)
            for note in waiting:
                add_comment(doc, p, note)
            waiting, last = [], p
        for note in waiting:  # at the end of the chapter: the paragraph before
            add_comment(doc, last or doc.add_paragraph(), note)

    if (
        front and chapters
    ):  # the new section already starts a page; a second break would leave a blank one
        doc.paragraphs[first_chapter_at].paragraph_format.page_break_before = False

    if back:
        new_section(doc)
        add_matter(doc, back, break_first=False, notes=args.notes)

    doc.core_properties.title = args.title
    doc.core_properties.author = args.author
    out = output_path(args, root, "docx")
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out))
    report(every, out)
