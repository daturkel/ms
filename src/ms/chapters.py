"""Finding, loading, checking and counting the chapter files."""

import re
from argparse import Namespace
from collections.abc import Sequence
from pathlib import Path
from typing import Any, TypedDict

import yaml

from ms.frontmatter import split_frontmatter
from ms.notes import strip_notes
from ms.quotes import strip_code, strip_comments, strip_fences
from ms.ui import BuildError, warn

CHAPTER_RE = re.compile(r"^(\d+)-(.+)\.md$")


H1_RE = re.compile(r"^#\s+(.+?)\s*#*\s*$", re.MULTILINE)


# scene break: a line of three or more -, * or _ (optionally space-separated)
HR_RE = re.compile(r"^\s*([-*_])(?:\s*\1){2,}\s*$")


WORD_RE = re.compile(r"[\w'’]+")


WORDS_PER_PAGE = 250


class Chapter(TypedDict):
    """One chapter, or the placeholder for a run of missing numbers (`missing` is True, `path`
    None). `num` is the number in the filename; `last` is the end of a missing run (else `num`)."""

    num: int
    last: int
    path: Path | None
    text: str  # the body: no frontmatter or notes (their lines are left blank)
    raw: str  # the body with the writer's notes still in it
    title: str | None  # the `# Heading`; None if the chapter is deliberately unnamed
    label: str  # for navigation and tables: the title, else "Chapter N"
    summary: str | None  # `summary` from the frontmatter, if any
    meta: dict[str, Any]  # all the frontmatter
    line_offset: int  # lines in the file above `text`, to report real line numbers
    missing: bool
    hidden: bool  # `hidden: true` in the frontmatter: left out of the book and its counts


def is_hidden(meta: dict[str, Any], name: str) -> bool:
    value = meta.get("hidden", False)
    if not isinstance(value, bool):  # a quoted "false" would otherwise hide the file
        raise BuildError(f"{name}: `hidden` must be true or false, not {value!r}")
    return value


def span(ch: Chapter) -> str:
    """The chapter's number as shown to readers: "4", or "3–8" for a run of missing chapters."""
    return str(ch["num"]) if ch["num"] == ch["last"] else f"{ch['num']}–{ch['last']}"


def placeholder(first: int, last: int) -> Chapter:
    return {
        "num": first,
        "last": last,
        "path": None,
        "text": "",
        "raw": "",
        "title": None,
        "label": f"Chapter {first}" if first == last else f"Chapters {first}–{last}",
        "summary": None,
        "meta": {},
        "line_offset": 0,
        "missing": True,
        "hidden": False,
    }


def numbered_files(folder: Path, what: str = "files") -> dict[int, Path]:
    """The files named like 1-foo.md in `folder`, by number."""
    found: dict[int, Path] = {}
    for p in folder.glob("*.md"):
        m = CHAPTER_RE.match(p.name)
        if not m:
            continue
        n = int(m.group(1))
        if n in found:
            first, second = sorted([found[n].name, p.name])
            raise BuildError(f"two {what} are numbered {n}: {first} and {second}")
        found[n] = p
    return found


def load_chapters(chapters_dir: Path) -> list[Chapter]:
    """Return the chapters in number order, counting from 1 (a file numbered 0, such as a
    prologue, may come first). Each run of missing numbers becomes
    one placeholder (`missing` True), so chapters 1, 2 and 9 give 1, 2 and "3–8", then 9."""
    found = numbered_files(chapters_dir, "chapters")

    if not found:
        raise BuildError(f"no chapter files like 1-name.md in {chapters_dir}")

    chapters: list[Chapter] = []
    expected = 1
    for n in sorted(found):
        if n > expected:
            chapters.append(placeholder(expected, n - 1))
        expected = n + 1
        p = found[n]
        try:
            head, body, meta = split_frontmatter(p.read_text(encoding="utf-8"))
        except yaml.YAMLError as e:
            raise BuildError(f"{p.name}: bad frontmatter: {e}") from e
        body = strip_comments(body)
        raw = body.strip("\n")
        text = strip_notes(raw)
        h1 = H1_RE.search(strip_fences(text))  # not a `#` comment in code
        # no `# Heading` line means the chapter is deliberately unnamed
        title = h1.group(1) if h1 else None
        summary = " ".join(str(meta.get("summary") or "").split())
        chapters.append(
            {
                "num": n,
                "last": n,
                "path": p,
                "text": text,
                "raw": raw,
                "title": title,
                "label": title or f"Chapter {n}",  # for navigation and tables only
                "summary": summary or None,
                "meta": meta,
                "line_offset": head.count("\n") + len(body) - len(body.lstrip("\n")),
                "missing": False,
                "hidden": is_hidden(meta, p.name),
            }
        )
    check_chapters(chapters)
    return chapters


def load(args: Namespace, root: Path) -> list[Chapter]:
    """Load the chapters named by the resolved options."""
    return load_chapters(root / args.chapters)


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
        prose = strip_code(body)  # quotes and spacing inside code are not typography mistakes
        straight = len(re.findall(r"[\"']", prose))
        curly = len(re.findall(r"[“”‘’]", prose))
        if straight and curly:
            chapter_warn(
                ch, f"mixes straight and curly quotes ({straight} straight, {curly} curly)"
            )
        elif straight:
            straight_only.append(ch["num"])
        elif curly:
            curly_only.append(ch["num"])
        lines = ch["text"].splitlines()
        in_fence = [False] * len(lines)  # lines inside a fenced code block, fences included
        fenced = False
        for i, line in enumerate(lines):
            if line.lstrip().startswith("```"):
                fenced = not fenced
                in_fence[i] = True
            else:
                in_fence[i] = fenced
        for i in range(1, len(lines)):
            if in_fence[i] or in_fence[i - 1]:
                continue
            if HR_RE.match(lines[i]) and lines[i - 1].strip() and not HR_RE.match(lines[i - 1]):
                chapter_warn(
                    ch,
                    f"line {ch['line_offset'] + i + 1} is a scene break directly under text; "
                    "add a blank line above it or markdown will turn the previous line into a "
                    "heading",
                )
        doubles = len(re.findall(r"\S {2,}\S", prose))
        if doubles:
            chapter_warn(ch, f"{doubles} double space(s) between words")
    if straight_only and curly_only:
        warn(
            f"chapters {straight_only} use straight quotes "
            f"but chapters {curly_only} use curly quotes"
        )


def text_words(text: str) -> int:
    """Count words of prose, skipping headings and blockquote markers."""
    body = re.sub(r"^\s*>+", "", prose_lines(text), flags=re.MULTILINE)
    return len(WORD_RE.findall(body))


def count_words(chapters: Sequence[Chapter]) -> int:
    """Count words in chapter prose, leaving hidden chapters out."""
    return sum(text_words(ch["text"]) for ch in chapters if not (ch["missing"] or ch["hidden"]))


def page_estimate(words: int) -> int:
    return max(1, round(words / WORDS_PER_PAGE)) if words else 0
