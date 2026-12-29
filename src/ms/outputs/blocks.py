"""Markdown as a flat list of formatted blocks, for outputs that are not HTML.

python-markdown does the parsing, as it does for the HTML book, and this module reads the HTML it
produces, so the two agree on what a chapter's markdown means."""

import re
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from html.parser import HTMLParser

from ms.notes import replace_notes
from ms.quotes import curl_quotes

NOTE_RE = re.compile(r"msnoteplaceholder(\d+)end")
SPACE_RE = re.compile(r"[ \t\r\n\f]+")  # not \s, which would also collapse non-breaking spaces

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "wbr"}
# tags that end the paragraph around them
BLOCK = set(
    "address article aside blockquote caption dd details div dl dt figcaption figure footer "
    "h1 h2 h3 h4 h5 h6 header hr li main nav ol p pre section summary table tbody td tfoot th "
    "thead tr ul".split()
)
STYLES = {
    "em": "italic",
    "i": "italic",
    "cite": "italic",
    "strong": "bold",
    "b": "bold",
    "code": "code",
    "kbd": "code",
    "sup": "sup",
    "sub": "sub",
    "del": "strike",
    "s": "strike",
    "u": "underline",
    "ins": "underline",
}


@dataclass(frozen=True)
class Run:
    text: str
    italic: bool = False
    bold: bool = False
    code: bool = False
    sup: bool = False
    sub: bool = False
    strike: bool = False
    underline: bool = False


@dataclass
class Block:
    """`kind` is 'para', 'h1'..'h6', 'break' (scene break), 'code', 'table' or 'note'."""

    kind: str
    runs: list[Run] = field(default_factory=list)
    quote: int = 0  # how many blockquotes it is inside
    group: int = 0  # which blockquote, list item or definition it belongs to
    level: int = 0  # list or definition nesting
    marker: str = ""  # "•" or "3." on the first paragraph of a list item
    rows: list[list[list[Run]]] = field(default_factory=list)  # a table's cells
    note: int = 0


class Element:
    def __init__(self, tag: str, attrs: dict[str, str]):
        self.tag = tag
        self.attrs = attrs
        self.children: list[Element | str] = []

    def classes(self) -> list[str]:
        return self.attrs.get("class", "").split()


class TreeBuilder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Element("root", {})
        self.open = [self.root]

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]):
        element = Element(tag, {k: v or "" for k, v in attrs})
        self.open[-1].children.append(element)
        if tag not in VOID:
            self.open.append(element)

    def handle_endtag(self, tag: str):
        for i in range(len(self.open) - 1, 0, -1):  # a stray end tag is ignored
            if self.open[i].tag == tag:
                del self.open[i:]
                return

    def handle_data(self, data: str):
        self.open[-1].children.append(data)


class Walker:
    def __init__(self):
        self.blocks: list[Block] = []
        self.runs: list[Run] = []  # the paragraph being collected
        self.images: list[str] = []
        self.groups = 0

    def flush(self, ctx: Block, kind: str = "para"):
        runs = tidy(self.runs)
        self.runs = []
        if runs:
            self.blocks.append(replace(ctx, kind=kind, runs=runs))
            ctx.marker = ""  # only the first paragraph of a list item has one

    def new_group(self, ctx: Block, **changes: int | str) -> Block:
        self.groups += 1
        return replace(ctx, group=self.groups, **changes)

    def walk(self, element: Element, ctx: Block, style: Run):
        for child in element.children:
            if isinstance(child, str):
                note = NOTE_RE.fullmatch(child.strip())
                if note:
                    self.flush(ctx)
                    self.blocks.append(Block("note", note=int(note.group(1))))
                else:
                    self.runs.append(replace(style, text=SPACE_RE.sub(" ", child)))
            else:
                self.element(child, ctx, style)

    def element(self, el: Element, ctx: Block, style: Run):
        tag = el.tag
        if tag in ("script", "style") or "footnote-backref" in el.classes():
            return
        if tag == "br":
            self.runs.append(replace(style, text="\n"))
        elif tag == "img":
            alt = el.attrs.get("alt") or el.attrs.get("src", "")
            self.images.append(alt)
            self.runs.append(replace(style, text=f"[image: {alt}]"))
        elif tag not in BLOCK:  # inline: a link, say, or emphasis
            if tag in STYLES:
                style = replace(style, **{STYLES[tag]: True})
            self.walk(el, ctx, style)
        else:
            self.flush(ctx)
            self.block(el, ctx, style)

    def block(self, el: Element, ctx: Block, style: Run):
        tag = el.tag
        if tag == "hr":
            self.blocks.append(Block("break"))
        elif tag == "pre":
            code = "".join(text_of(el)).rstrip("\n")
            self.blocks.append(replace(ctx, kind="code", runs=[Run(code, code=True)]))
        elif tag == "table":
            rows = [self.cells(tr, style) for tr in find(el, "tr")]
            self.blocks.append(replace(ctx, kind="table", rows=rows))
        elif tag in ("ul", "ol"):
            self.items(el, ctx, style)
        elif tag == "div" and "footnote" in el.classes():  # without the rule above the list
            self.blocks.append(Block("break"))
            for child in find(el, "ol"):
                self.items(child, ctx, style)
        else:
            if tag == "blockquote":
                ctx = self.new_group(ctx, quote=ctx.quote + 1)
            elif tag == "dd":
                ctx = self.new_group(ctx, level=ctx.level + 1)
            elif tag == "dt":
                style = replace(style, bold=True)
            self.walk(el, ctx, style)
            self.flush(ctx, tag if re.fullmatch(r"h[1-6]", tag) else "para")

    def items(self, el: Element, ctx: Block, style: Run):
        number = int(el.attrs.get("start") or 1)
        for li in el.children:
            if isinstance(li, Element) and li.tag == "li":
                marker = f"{number}." if el.tag == "ol" else "•"
                inner = self.new_group(ctx, level=ctx.level + 1, marker=marker)
                self.walk(li, inner, style)
                self.flush(inner)
                number += 1

    def cells(self, tr: Element, style: Run) -> list[list[Run]]:
        cells = []
        for cell in tr.children:
            if isinstance(cell, Element) and cell.tag in ("td", "th"):
                self.walk(cell, Block("para"), replace(style, bold=cell.tag == "th"))
                cells.append(tidy(self.runs))
                self.runs = []
        return cells


def find(el: Element, tag: str) -> Iterator[Element]:
    for child in el.children:
        if isinstance(child, Element):
            if child.tag == tag:
                yield child
            else:
                yield from find(child, tag)


def text_of(el: Element) -> Iterator[str]:
    for child in el.children:
        if isinstance(child, str):
            yield child
        else:
            yield from text_of(child)


def dashes(text: str) -> str:
    return text.replace("---", "—").replace("--", "–").replace("...", "…")


def tidy(runs: list[Run]) -> list[Run]:
    """Typography and whitespace for one paragraph. Quotes are curled over the whole of it, so
    that one next to *emphasis* still sees what is on both sides; code is left alone."""
    merged: list[Run] = []
    for run in runs:
        if merged and replace(merged[-1], text="") == replace(run, text=""):
            merged[-1] = replace(run, text=merged[-1].text + run.text)
        else:
            merged.append(run)
    merged = [r if r.code else replace(r, text=dashes(r.text)) for r in merged]

    curled = curl_quotes("".join("x" * len(r.text) if r.code else r.text for r in merged))
    out: list[Run] = []
    at, space = 0, True  # space: drop any at the start of the paragraph or of a line
    for run in merged:
        text = run.text if run.code else curled[at : at + len(run.text)]
        at += len(run.text)
        if not run.code:
            text = re.sub(r" {2,}", " ", re.sub(r" *\n *", "\n", text))
            if space:
                text = text.lstrip(" ")
        if text:
            space = text.endswith((" ", "\n"))
            out.append(replace(run, text=text))
    while out and not out[-1].text.rstrip(" \n\u00a0"):
        out.pop()
    if out:
        out[-1] = replace(out[-1], text=out[-1].text.rstrip(" \n\u00a0"))
    return out


def to_blocks(text: str) -> tuple[list[Block], list[str]]:
    """The blocks of some markdown, and the images it uses. Each writer's note still in the text
    is a 'note' block holding its index in `find_notes(text)`."""
    import markdown

    marked = replace_notes(text, lambda i, _: f"msnoteplaceholder{i}end")
    builder = TreeBuilder()
    builder.feed(markdown.markdown(marked, extensions=["extra", "sane_lists"]))
    builder.close()
    walker = Walker()
    root = Block("para")
    walker.walk(builder.root, root, Run(""))
    walker.flush(root)
    return walker.blocks, walker.images
