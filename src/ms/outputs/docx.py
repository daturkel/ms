"""Standard-format manuscript (.docx)."""

from argparse import Namespace
from pathlib import Path
from typing import TYPE_CHECKING

from ms.chapters import count_words, load, span
from ms.config import output_path
from ms.matter import Page, markdown_text, shown_name, visible_pages
from ms.notes import Note, find_notes
from ms.outputs.blocks import Block, Run, tidy, to_blocks
from ms.outputs.common import report
from ms.ui import count, warn

if TYPE_CHECKING:  # python-docx is imported lazily in the functions that use it
    from docx.document import Document
    from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
    from docx.section import Section
    from docx.styles.style import ParagraphStyle
    from docx.text.paragraph import Paragraph

MS_FONT = "Times New Roman"


CODE_FONT = "Courier New"


def add_comment(doc: "Document", par: "Paragraph", note: Note):
    runs = par.runs or [par.add_run("")]
    doc.add_comment(runs, text=f"{note['type']}: {note['body']}", author="ms", initials="ms")


def add_runs(par: "Paragraph", runs: list[Run], bold: bool = False):
    for piece in runs:
        run = par.add_run(piece.text)
        run.italic = piece.italic or None
        run.bold = piece.bold or bold or None
        if piece.code:
            run.font.name = CODE_FONT
        if piece.sup:
            run.font.superscript = True
        if piece.sub:
            run.font.subscript = True
        if piece.strike:
            run.font.strike = True
        if piece.underline:
            run.underline = True


def blocks_of(text: str, where: str) -> list[Block]:
    blocks, images = to_blocks(text)
    if images:
        warn(f"{where}: images are not put in the manuscript ({', '.join(images)})")
    return blocks


def add_table(doc: "Document", block: Block) -> "Paragraph":
    """Add the table and return its first paragraph (for a note to hang on)."""
    table = doc.add_table(rows=len(block.rows), cols=max(map(len, block.rows)), style="Table Grid")
    for row, cells in zip(table.rows, block.rows, strict=True):
        for cell, runs in zip(row.cells, cells, strict=False):
            par = cell.paragraphs[0]
            par.paragraph_format.first_line_indent = 0
            par.paragraph_format.line_spacing = 1.0
            add_runs(par, runs)
    # Word joins tables that touch, so follow each with an empty line
    doc.add_paragraph().paragraph_format.line_spacing = 1.0
    return table.rows[0].cells[0].paragraphs[0]


def add_block(doc: "Document", block: Block, after_para: bool) -> "Paragraph":
    """Add one block of a chapter. `after_para`: the block before it is a paragraph of the same
    blockquote (or of none), which is the only case that gets a first-line indent."""
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
    from docx.shared import Inches, Pt

    if block.kind == "table":
        return add_table(doc, block)
    p = doc.add_paragraph()
    pf = p.paragraph_format
    if block.kind == "break" or block.kind.startswith("h"):
        pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
        pf.first_line_indent = Inches(0)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if block.kind == "break":
            p.add_run("#")
        else:
            add_runs(p, block.runs, bold=True)
        return p

    depth = block.quote + block.level
    if depth:
        pf.left_indent = Inches(0.5 * depth)
    if block.kind == "code":
        pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
        pf.space_after = Pt(12)
    if block.marker:  # written out: Word's own numbering would carry on from list to list
        pf.first_line_indent = Inches(-0.3)
        pf.tab_stops.add_tab_stop(Inches(0.5 * depth))
        p.add_run(f"{block.marker}\t")
    elif not after_para or block.level or block.kind == "code":
        pf.first_line_indent = Inches(0)
    add_runs(p, block.runs)
    return p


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
        # markdown_text keeps the lines of a dedication or epigraph as typed
        parsed = blocks_of(markdown_text(page, notes), shown_name(page))
        found = find_notes(page["raw"]) if notes else []
        blocks = [b for b in parsed if b.kind != "note"]
        if kind == "epigraph" and page["by"]:
            blocks.append(Block("by", tidy([Run(f"— {page['by']}")])))
        first_par = len(doc.paragraphs)
        for j, block in enumerate(blocks):
            if block.kind == "table":
                if j == 0:
                    doc.add_paragraph().paragraph_format.page_break_before = break_first or i > 0
                add_table(doc, block)
                continue
            p = doc.add_paragraph()
            pf = p.paragraph_format
            pf.first_line_indent = Inches(0)
            if kind == "epigraph":
                pf.left_indent = pf.right_indent = Inches(1)
                if block.kind == "by":
                    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            if block.marker:
                p.add_run(f"{block.marker} ")
            runs = [Run("#")] if block.kind == "break" else block.runs
            add_runs(p, runs, bold=block.kind.startswith("h"))
            if kind and block.kind != "by":  # italics inside italics turn upright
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
    first.add_run(f"{contact[0]}\tapprox. {count(approx, 'word')}")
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
        text = ch["raw" if args.notes else "text"]
        name = ch["path"].name if ch["path"] else span(ch)
        blocks = blocks_of(text, name)
        notes = find_notes(text)
        first = next((i for i, b in enumerate(blocks) if b.kind != "note"), None)
        if first is not None and blocks[first].kind == "h1":  # the chapter title is emitted below
            del blocks[first]
        waiting: list[Note] = []  # notes go on the paragraph that follows them
        last = None
        if ch["title"] is not None:
            last = doc.add_paragraph(style="Heading 1")
            for title in to_blocks(f"# {ch['title']}")[0]:
                add_runs(last, title.runs)
        # an unnamed chapter has no heading to start the new page, so its first paragraph does
        opening = ch["title"] is None
        prev = None  # (kind, quote group) of the previous block
        for block in blocks:
            if block.kind == "note":
                waiting.append(notes[block.note])
                continue
            if opening and block.kind == "table":  # a table cannot start a page itself
                doc.add_paragraph()
                doc.paragraphs[-1].paragraph_format.page_break_before = True
                opening = False
            key = (block.kind, block.group if block.quote else 0)
            p = add_block(doc, block, after_para=prev == key)
            if opening:
                p.paragraph_format.page_break_before = True
                p.paragraph_format.space_before = Inches(2.5)  # same drop as a chapter heading
                opening = False
            prev = key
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
