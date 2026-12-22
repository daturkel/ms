"""Pieces shared by the output formats."""

from collections.abc import Sequence
from pathlib import Path

from rich.text import Text

from ms.chapters import Chapter, count_words, page_estimate, span
from ms.ui import console, note, ok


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
    note(f"  {len(present)} chapters · {words:,} words · ~{page_estimate(words)} pages{aside}")
    if missing:
        console.print(
            Text(f"  missing chapters {', '.join(missing)} (placeholders inserted)", style="yellow")
        )
