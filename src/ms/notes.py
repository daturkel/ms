"""Writer's notes: GitHub-style alerts that stay out of the book.

    > [!TODO]
    > Is the storm before or after the funeral?

A note starts at the left margin and runs while the lines start with `>`. The type is only a
label. Notes inside fenced code are just code, and notes nested in a list or another quote are
not recognised (`ms lint` warns)."""

import re
from collections.abc import Callable
from typing import TypedDict

from ms.quotes import FENCE_RE

START_RE = re.compile(r"^>[ \t]?\[!([A-Za-z][\w-]*)\][ \t]*(.*)$")
NESTED_RE = re.compile(r"^[ \t]*(?:(?:[-*+]|\d+\.)[ \t]+)?(?:>[ \t]*)+\[![A-Za-z][\w-]*\]")


class Note(TypedDict):
    type: str  # upper case
    body: str  # markdown, without the `>` markers
    start: int  # index of the first line in the text
    end: int  # index after the last line


def find_notes(text: str) -> list[Note]:
    lines = text.split("\n")
    in_code: set[int] = set()
    for m in FENCE_RE.finditer(text):
        first = text.count("\n", 0, m.start())
        in_code.update(range(first, first + m.group().rstrip("\n").count("\n") + 1))

    notes: list[Note] = []
    i, quoted = 0, False  # quoted: the line above belongs to an ordinary blockquote
    while i < len(lines):
        m = None if i in in_code or quoted else START_RE.match(lines[i])
        if not m:
            quoted = i not in in_code and lines[i].startswith(">")
            i += 1
            continue
        body = [m.group(2)]
        end = i + 1
        while end < len(lines) and lines[end].startswith(">") and not START_RE.match(lines[end]):
            body.append(re.sub(r"^>[ \t]?", "", lines[end]))
            end += 1
        notes.append(
            {"type": m.group(1).upper(), "body": "\n".join(body).strip(), "start": i, "end": end}
        )
        i = end
    return notes


def replace_notes(text: str, replacement: Callable[[int, Note], str]) -> str:
    """Swap each note for `replacement(index, note)`, on a paragraph of its own."""
    lines = text.split("\n")
    for i, note in reversed(list(enumerate(find_notes(text)))):
        lines[note["start"] : note["end"]] = ["", replacement(i, note), ""]
    return "\n".join(lines)


def strip_notes(text: str) -> str:
    """The text with each note's lines left blank, so line numbers don't move."""
    lines = text.split("\n")
    for note in find_notes(text):
        lines[note["start"] : note["end"]] = [""] * (note["end"] - note["start"])
    return "\n".join(lines)
