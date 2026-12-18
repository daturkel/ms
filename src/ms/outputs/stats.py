"""Per-chapter and total word/page counts."""

from argparse import Namespace
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

from ms.chapters import WORDS_PER_PAGE, Chapter, count_words, load, span
from ms.config import output_path
from ms.outputs.common import report
from ms.ui import timestamp


def build_stats(args: Namespace, chapters: Sequence[Chapter]) -> str:
    """Markdown table of per-chapter and total word and page counts."""

    def pages(words: int) -> str:
        return f"{words / WORDS_PER_PAGE:.1f}"

    rows = ["| Ch | Title | Words | Pages |", "|---:|:------|------:|------:|"]
    total = 0
    for ch in chapters:
        if ch["missing"]:
            rows.append(f"| {span(ch)} | *not written* | – | – |")
            continue
        words = count_words([ch])
        total += words
        title = ch["label"].replace("|", "\\|")
        rows.append(f"| {ch['num']} | {title} | {words:,} | {pages(words)} |")
    rows.append(f"| | **Total** | **{total:,}** | **{pages(total)}** |")
    stamp = timestamp(datetime.now())
    header = (
        f"# {args.title}: stats\n\n"
        f"Compiled {stamp} · pages estimated at {WORDS_PER_PAGE} words per page\n"
    )
    return header + "\n" + "\n".join(rows) + "\n"


def cmd_stats(args: Namespace, root: Path):
    chapters = load(args, root)
    out = output_path(args, root, "md", "-stats")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build_stats(args, chapters), encoding="utf-8")
    report(chapters, out)
