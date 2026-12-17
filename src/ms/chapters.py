"""Finding, loading, checking and counting the chapter files."""

import re
from argparse import Namespace
from collections.abc import Sequence
from pathlib import Path
from typing import TypedDict

from ms.ui import BuildError, warn

CHAPTER_RE = re.compile(r"^(\d+)-(.+)\.md$")


H1_RE = re.compile(r"^#\s+(.+?)\s*#*\s*$", re.MULTILINE)


# scene break: a line of three or more -, * or _ (optionally space-separated)
HR_RE = re.compile(r"^\s*([-*_])(?:\s*\1){2,}\s*$")


WORD_RE = re.compile(r"[\w'’]+")


WORDS_PER_PAGE = 250


class Chapter(TypedDict):
    """One chapter, or the placeholder for a missing number (`missing` is True, `path` None)."""

    num: int
    path: Path | None
    text: str
    title: str | None  # the `# Heading`; None if the chapter is deliberately unnamed
    label: str  # for navigation and tables: the title, else "Chapter N"
    missing: bool


def load_chapters(chapters_dir: Path, start: int, pad_to: int | None) -> list[Chapter]:
    """Return a list of dicts, one per chapter number from `start` to the max,
    including placeholders for missing numbers."""
    found: dict[int, Chapter] = {}
    for p in sorted(chapters_dir.glob("*.md")):
        m = CHAPTER_RE.match(p.name)
        if not m:
            continue
        n = int(m.group(1))
        if n in found:
            first = found[n]["path"]
            raise BuildError(
                f"chapter {n} appears twice: {first.name if first else '?'} and {p.name}"
            )
        text = p.read_text(encoding="utf-8")
        h1 = H1_RE.search(text)
        # no `# Heading` line means the chapter is deliberately unnamed
        title = h1.group(1) if h1 else None
        found[n] = {
            "num": n,
            "path": p,
            "text": text.strip("\n"),
            "title": title,
            "label": title or f"Chapter {n}",  # for navigation and tables, never the book text
            "missing": False,
        }

    if not found and not pad_to:
        raise BuildError(f"no chapter files like 1-name.md in {chapters_dir}")

    last = max(max(found, default=0), pad_to or 0)
    chapters: list[Chapter] = []
    for n in range(start, last + 1):
        chapters.append(
            found.get(n)
            or {
                "num": n,
                "path": None,
                "text": "",
                "title": None,
                "label": f"Chapter {n}",
                "missing": True,
            }
        )
    check_chapters(chapters)
    return chapters


def load(args: Namespace, root: Path) -> list[Chapter]:
    """Load the chapters named by the resolved options."""
    return load_chapters(root / args.chapters, args.start, args.pad_to)


def prose_lines(text: str) -> str:
    """Chapter text without heading lines."""
    return "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))


def check_chapters(chapters: Sequence[Chapter]):
    """Print non-fatal warnings about the manuscript to stderr."""

    def chapter_warn(ch: Chapter, msg: str):
        name = ch["path"].name if ch["path"] else "missing"
        warn(f"chapter {ch['num']} ({name}): {msg}")

    straight_only: list[int] = []
    curly_only: list[int] = []
    for ch in chapters:
        if ch["missing"]:
            continue
        text = ch["text"]
        body = prose_lines(text)
        if not WORD_RE.search(body):
            chapter_warn(ch, "has no text beyond its heading")
        straight = len(re.findall(r"[\"']", body))
        curly = len(re.findall(r"[“”‘’]", body))
        if straight and curly:
            chapter_warn(
                ch, f"mixes straight and curly quotes ({straight} straight, {curly} curly)"
            )
        elif straight:
            straight_only.append(ch["num"])
        elif curly:
            curly_only.append(ch["num"])
        lines = ch["text"].splitlines()
        for i in range(1, len(lines)):
            if HR_RE.match(lines[i]) and lines[i - 1].strip() and not HR_RE.match(lines[i - 1]):
                chapter_warn(
                    ch,
                    f"line {i + 1} is a scene break directly under text; add a blank line above it "
                    "or markdown will turn the previous line into a heading",
                )
        doubles = len(re.findall(r"\S {2,}\S", body))
        if doubles:
            chapter_warn(ch, f"{doubles} double space(s) between words")
    if straight_only and curly_only:
        warn(
            f"chapters {straight_only} use straight quotes "
            f"but chapters {curly_only} use curly quotes"
        )


def count_words(chapters: Sequence[Chapter]) -> int:
    """Count words in chapter prose, skipping headings and blockquote markers."""
    total = 0
    for ch in chapters:
        if ch["missing"]:
            continue
        body = prose_lines(ch["text"])
        body = re.sub(r"^\s*>+", "", body, flags=re.MULTILINE)
        total += len(WORD_RE.findall(body))
    return total


def page_estimate(words: int) -> int:
    return max(1, round(words / WORDS_PER_PAGE)) if words else 0
