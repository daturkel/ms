"""Pieces shared by the output formats."""

from collections.abc import Sequence
from pathlib import Path

from rich.text import Text

from ms.chapters import Chapter, count_words, page_estimate, span
from ms.ui import console, count, note, ok

_last_details: list[str] = []


def reset_report():
    """Forget the last details line, so the next `report` prints it."""
    _last_details.clear()


def report(chapters: Sequence[Chapter], out: Path):
    present = [c["num"] for c in chapters if not (c["missing"] or c["hidden"])]
    hidden = sum(c["hidden"] for c in chapters)
    missing = [span(c) for c in chapters if c["missing"]]
    try:
        shown = out.relative_to(Path.cwd())
    except ValueError:
        shown = out
    words = count_words(chapters)
    ok(f"wrote {shown}")
    aside = f" · {hidden} hidden" if hidden else ""
    pages = count(page_estimate(words), "page")
    details = [f"  {count(len(present), 'chapter')} · {count(words, 'word')} · ~{pages}{aside}"]
    if missing:
        details.append(f"  missing chapters {', '.join(missing)} (placeholders inserted)")
    if details == _last_details:  # a build with several outputs would repeat these every time
        return
    _last_details[:] = details
    note(details[0])
    if missing:
        console.print(Text(details[1], style="yellow"))
