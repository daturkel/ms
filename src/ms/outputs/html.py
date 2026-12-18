"""The HTML book. The layout comes from the chosen template (chapters, scroll or book)."""

import html
import re
from argparse import Namespace
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

from ms.chapters import count_words, load, page_estimate
from ms.config import TEMPLATES, output_path, template_file
from ms.outputs.common import report
from ms.theme import THEME_BUTTON, shared, vars_css
from ms.ui import BuildError, timestamp

if TYPE_CHECKING:  # imported lazily in cmd_html to keep other commands quick to start
    from markdown import Markdown


def inline_html(md: "Markdown", text: str) -> str:
    """Render a one-line markdown string (e.g. a chapter title) as inline HTML.
    Falls back to escaped text if markdown would make a block of it (e.g. "1. Foo")."""
    md.reset()
    out = md.convert(text).strip()
    m = re.fullmatch(r"<p>(.*)</p>", out, flags=re.S)
    return m.group(1) if m else html.escape(text)


def cmd_html(args: Namespace, root: Path):
    import markdown

    chapters = load(args, root)
    template_path = template_file(args, root)
    if not template_path.exists():
        raise BuildError(
            f"template not found: {template_path} (bundled templates: {', '.join(TEMPLATES)})"
        )
    template = template_path.read_text(encoding="utf-8")

    md = markdown.Markdown(
        extensions=["extra", "sane_lists", "smarty", "toc", "footnotes"],
        # `--` and `---` are both an em dash, as in the manuscript (smarty makes `--` an en dash)
        extension_configs={"smarty": {"substitutions": {"ndash": "&mdash;"}}},
    )
    toc_items: list[str] = []
    sections: list[str] = []
    for i, ch in enumerate(chapters):
        cid = f"ch{ch['num']}"
        cls = "chapter missing" if ch["missing"] else "chapter"
        if ch["title"] is None and not ch["missing"]:
            cls += " unnamed"
        if ch["missing"]:
            body = f'<h1>{ch["label"]}</h1><p class="placeholder">Not written yet.</p>'
        else:
            md.reset()
            body = md.convert(ch["text"])
        sections.append(f'<section id="{cid}" class="{cls}" data-index="{i}">\n{body}\n</section>')
        label = inline_html(md, ch["label"])
        item_cls = ' class="missing"' if ch["missing"] else ""
        toc_items.append(f'<li{item_cls}><a href="#{cid}">{label}</a></li>')

    subs = {
        "title": html.escape(args.title),
        "author": html.escape(args.author),
        "toc": "<ol>\n" + "\n".join(toc_items) + "\n</ol>",
        "chapters": "\n".join(sections),
        "words": f"{count_words(chapters):,}",
        "pages": str(page_estimate(count_words(chapters))),
        "built": timestamp(datetime.now()),
        # the shared look, so every template (and Typora) styles the book the same way
        "vars_css": vars_css(),
        "base_css": shared("base.css"),
        "prose_css": shared("prose.css"),
        "theme_js": shared("theme.js"),
        "theme_button": THEME_BUTTON,
    }
    page = re.sub(r"\{\{(\w+)\}\}", lambda m: subs.get(m.group(1), m.group(0)), template)

    out = output_path(args, root, "html")
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    tmp.write_text(page, encoding="utf-8")
    tmp.replace(out)  # atomic, so the live-reload server never serves a half-written page
    report(chapters, out)
