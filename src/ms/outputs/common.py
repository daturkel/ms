"""Pieces shared by the output formats."""

from collections.abc import Sequence
from pathlib import Path

from rich.text import Text

from ms.chapters import Chapter, count_words, page_estimate, span
from ms.ui import console, note, ok


def report(chapters: Sequence[Chapter], out: Path):
    present = [c["num"] for c in chapters if not c["missing"]]
    missing = [span(c) for c in chapters if c["missing"]]
    try:
        shown = out.relative_to(Path.cwd())
    except ValueError:
        shown = out
    words = count_words(chapters)
    ok(f"wrote {shown}")
    note(f"  {len(present)} chapters · {words:,} words · ~{page_estimate(words)} pages")
    if missing:
        console.print(
            Text(f"  missing chapters {', '.join(missing)} (placeholders inserted)", style="yellow")
        )
