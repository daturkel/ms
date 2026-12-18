"""Pieces shared by the output formats."""

from collections.abc import Sequence
from pathlib import Path

from ms.chapters import Chapter, count_words, page_estimate
from ms.ui import note, ok


def report(chapters: Sequence[Chapter], out: Path):
    try:
        shown = out.relative_to(Path.cwd())
    except ValueError:
        shown = out
    words = count_words(chapters)
    ok(f"wrote {shown}")
    note(f"  {len(chapters)} chapters · {words:,} words · ~{page_estimate(words)} pages")
