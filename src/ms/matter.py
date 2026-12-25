"""Front and back matter: short pages, such as a dedication or a note about the author.

They live in front/ and back/, named like chapter files (1-dedication.md); the number only
orders the files within a folder. They are not chapters: no number, and their words are not part
of the story's count. A page with no `type` and a `# ` heading is titled, and is listed in the
contents."""

import re
from pathlib import Path
from typing import Any, TypedDict

import yaml

from ms.chapters import H1_RE, WORD_RE, is_hidden, numbered_files
from ms.frontmatter import split_frontmatter
from ms.notes import strip_notes
from ms.quotes import strip_comments, strip_fences
from ms.ui import BuildError, warn

SECTIONS = ("front", "back")  # folder names
TYPES = ("dedication", "epigraph")


class Page(TypedDict):
    section: str  # "front" or "back"
    path: Path
    text: str  # the body: no frontmatter or notes (their lines are left blank)
    raw: str  # the body with the writer's notes still in it
    type: str | None  # one of TYPES; None is shown centred, as written
    title: str | None  # the `# Heading` of an untyped page; typed pages are untitled
    by: str | None  # who an epigraph is from
    summary: str | None
    meta: dict[str, Any]
    line_offset: int
    hidden: bool


def label(page: Page) -> str:
    """What to call the page in the stats and outline."""
    if page["type"]:
        return page["type"].title()
    return page["title"] or f"{page['section'].title()} matter"


def shown_name(page: Page) -> str:
    return f"{page['section']}/{page['path'].name}"


def markdown_text(page: Page, notes: bool = False) -> str:
    """The page as markdown. A dedication or epigraph keeps its line breaks as typed (its lines
    get markdown's two trailing spaces); an untyped page joins wrapped lines, as usual."""
    text = page["raw"] if notes else page["text"]
    if page["type"] is None:
        return text
    return re.sub(r"(?<=\S)[ \t]*\n(?=[ \t>]*\S)", "  \n", text)


def visible_pages(root: Path, section: str) -> list[Page]:
    """The pages that go in the book."""
    return [page for page in load_pages(root, section) if not page["hidden"]]


def load_pages(root: Path, section: str) -> list[Page]:
    """The pages in front/ or back/, in order; none if the folder does not exist."""
    pages: list[Page] = []
    for _, path in sorted(numbered_files(root / section).items()):
        where = f"{section}/{path.name}"
        try:
            head, body, meta = split_frontmatter(path.read_text(encoding="utf-8"))
        except yaml.YAMLError as e:
            raise BuildError(f"{where}: bad frontmatter: {e}") from e
        kind = meta.get("type")
        if kind is not None and kind not in TYPES:
            raise BuildError(f"{where}: unknown type {kind!r}; use {' or '.join(TYPES)}")
        body = strip_comments(body)
        raw = body.strip("\n")
        text = strip_notes(raw)
        if not WORD_RE.search(text):
            warn(f"{where}: has no text")
        h1 = H1_RE.search(strip_fences(text))
        if h1 and kind:
            warn(f"{where}: has a `# ` heading; a {kind} is untitled")
        if meta.get("by") and kind != "epigraph":
            warn(f"{where}: `by` is only used with `type: epigraph`")
        pages.append(
            {
                "section": section,
                "path": path,
                "text": text,
                "raw": raw,
                "type": kind,
                "title": h1.group(1) if h1 and not kind else None,
                "by": " ".join(str(meta.get("by") or "").split()) or None,
                "summary": " ".join(str(meta.get("summary") or "").split()) or None,
                "meta": meta,
                "line_offset": head.count("\n") + len(body) - len(body.lstrip("\n")),
                "hidden": is_hidden(meta, where),
            }
        )
    return pages
