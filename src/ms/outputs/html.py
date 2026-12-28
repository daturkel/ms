"""The HTML book. The layout comes from the chosen template (chapters, scroll or book)."""

import html
import re
from argparse import Namespace
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

from ms.chapters import count_words, load, page_estimate
from ms.config import TEMPLATES, output_path, template_file
from ms.matter import Page, markdown_text, visible_pages
from ms.notes import Note, replace_notes
from ms.outputs.common import report
from ms.quotes import curl_elisions
from ms.theme import THEME_BUTTON, shared, vars_css
from ms.ui import BuildError, timestamp

if TYPE_CHECKING:  # imported lazily in cmd_html to keep other commands quick to start
    from markdown import Markdown


def inline_html(md: "Markdown", text: str) -> str:
    """Render a one-line markdown string (e.g. a chapter title) as inline HTML.
    Falls back to escaped text if markdown would make a block of it (e.g. "1. Foo")."""
    md.reset()
    out = md.convert(curl_elisions(text)).strip()
    m = re.fullmatch(r"<p>(.*)</p>", out, flags=re.S)
    return m.group(1) if m else html.escape(text)


HEADING_ID_RE = re.compile(r'(<h[1-6]\b[^>]*?\sid=")([^"]*)(?=")')


def unique_heading_ids(body: str, used: set[str]) -> str:
    """Suffix any heading id already in `used`, and repoint this chapter's links to it."""
    renamed: dict[str, str] = {}

    def claim(m: re.Match[str]) -> str:
        old = new = m.group(2)
        n = 0
        while new in used:
            n += 1
            new = f"{old}_{n}"
        used.add(new)
        if new != old:
            renamed.setdefault(old, new)
        return m.group(1) + new

    body = HEADING_ID_RE.sub(claim, body)
    for old, new in renamed.items():
        body = body.replace(f'href="#{old}"', f'href="#{new}"')
    return body


def note_html(note: Note) -> str:
    """A note as an aside in the text; notes.js moves it to the margin when there is room."""
    import markdown

    body = markdown.markdown(
        curl_elisions(note["body"]), extensions=["extra", "sane_lists", "smarty"]
    )
    kind = note["type"].lower()  # lower case, to be set in small capitals
    return f'<aside class="note"><span class="note-type">{kind}</span>\n{body}\n</aside>'


def convert(md: "Markdown", text: str) -> str:
    """Markdown to HTML; any notes still in the text become asides."""
    notes: list[Note] = []

    def hold(i: int, note: Note) -> str:  # a placeholder that markdown leaves alone
        notes.insert(0, note)
        return f"msnoteplaceholder{i}end"

    md.reset()
    out = md.convert(curl_elisions(replace_notes(text, hold)))
    for i, note in enumerate(notes):
        out = out.replace(f"<p>msnoteplaceholder{i}end</p>", note_html(note))
    return out


def page_section(
    md: "Markdown", page: Page, num: int, used_ids: set[str], notes: bool = False
) -> str:
    """One front or back matter page. It is classed as a chapter so every layout pages it."""
    body = unique_heading_ids(convert(md, markdown_text(page, notes)), used_ids)
    if page["type"] == "epigraph" and page["by"]:
        md.reset()
        body += f'\n<p class="by">— {inline_html(md, page["by"])}</p>'
    cls = f"chapter matter {page['type'] or 'plain'}"
    return f'<section id="{page["section"]}{num}" class="{cls}">\n{body}\n</section>'


def cmd_html(args: Namespace, root: Path):
    import markdown

    chapters = [c for c in load(args, root) if not c["hidden"]]
    template_path = template_file(args, root)
    if not template_path.exists():
        raise BuildError(
            f"template not found: {template_path} (bundled templates: {', '.join(TEMPLATES)})"
        )
    template = template_path.read_text(encoding="utf-8")

    md = markdown.Markdown(
        extensions=["extra", "sane_lists", "smarty", "toc", "footnotes"],
        # chapters are converted one at a time but share a page, so number their footnote ids
        extension_configs={"footnotes": {"UNIQUE_IDS": True}},
    )
    toc_items: list[str] = []
    sections: list[str] = []
    matter = {section: visible_pages(root, section) for section in ("front", "back")}
    used_ids = {"title", *(f"ch{ch['num']}" for ch in chapters)}  # taken by the page itself
    used_ids |= {f"{s}{n}" for s, pages in matter.items() for n in range(1, len(pages) + 1)}

    def add_pages(section: str):
        for n, page in enumerate(matter[section], 1):
            sections.append(page_section(md, page, n, used_ids, args.notes))
            if page["title"]:
                link = f'<a href="#{section}{n}">{inline_html(md, page["title"])}</a>'
                toc_items.append(f'<li class="matter">{link}</li>')

    add_pages("front")
    for i, ch in enumerate(chapters):
        cid = f"ch{ch['num']}"
        cls = "chapter missing" if ch["missing"] else "chapter"
        if ch["title"] is None and not ch["missing"]:
            cls += " unnamed"
        if ch["missing"]:
            body = f'<h1>{ch["label"]}</h1><p class="placeholder">Not written yet.</p>'
        else:
            text = ch["raw"] if args.notes else ch["text"]
            body = unique_heading_ids(convert(md, text), used_ids)
        sections.append(f'<section id="{cid}" class="{cls}" data-index="{i}">\n{body}\n</section>')
        label = inline_html(md, ch["label"])
        item_cls = ' class="missing"' if ch["missing"] else ""
        toc_items.append(f'<li{item_cls}><a href="#{cid}">{label}</a></li>')

    add_pages("back")

    words = count_words(chapters)
    # templates write the nouns themselves, so make them singular there
    if words == 1:
        template = template.replace("{{words}} words", "{{words}} word")
    if page_estimate(words) == 1:
        template = template.replace("{{pages}} pages", "{{pages}} page")

    subs = {
        "title": html.escape(args.title),
        "author": html.escape(args.author),
        "toc": '<ol class="toc">\n' + "\n".join(toc_items) + "\n</ol>",
        "chapters": "\n".join(sections),
        "words": f"{words:,}",
        "pages": str(page_estimate(words)),
        "built": timestamp(datetime.now()),
        # the shared look, so every template (and Typora) styles the book the same way
        "vars_css": vars_css(),
        "base_css": shared("base.css"),
        "prose_css": shared("prose.css"),
        "theme_js": shared("theme.js"),
        "theme_button": THEME_BUTTON,
        "notes_style": "",
        "notes_script": "",
    }
    if any('<aside class="note">' in section for section in sections):
        subs["notes_style"] = f"<style>\n{shared('notes.css')}</style>"
        subs["notes_script"] = f"<script>\n{shared('notes.js')}</script>"
    page = re.sub(r"\{\{(\w+)\}\}", lambda m: subs.get(m.group(1), m.group(0)), template)

    out = output_path(args, root, "html")
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    tmp.write_text(page, encoding="utf-8")
    tmp.replace(out)  # atomic, so the live-reload server never serves a half-written page
    report(load(args, root), out)
