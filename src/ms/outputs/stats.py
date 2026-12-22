"""Per-chapter and total word/page counts."""

from argparse import Namespace
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

from ms.chapters import WORDS_PER_PAGE, Chapter, count_words, load, span, text_words
from ms.config import output_path
from ms.matter import Page, label, load_pages
from ms.outputs.common import report
from ms.ui import timestamp


def build_stats(
    args: Namespace,
    chapters: Sequence[Chapter],
    front: Sequence[Page] = (),
    back: Sequence[Page] = (),
) -> str:
    """Markdown table of per-chapter and total word and page counts."""

    def pages(words: int) -> str:
        return f"{words / WORDS_PER_PAGE:.1f}"

    rows = ["| Ch | Title | Words | Pages |", "|---:|:------|------:|------:|"]
    total = extra = 0

    def matter(pages: Sequence[Page]):
        nonlocal extra
        for page in pages:
            words = text_words(page["text"])
            extra += words
            name = label(page).replace("|", "\\|")
            if not page["title"]:
                name = f"*{name}*"  # not a title you wrote
            rows.append(f"| | {name} | {words:,} | – |")

    matter(front)
    for ch in chapters:
        if ch["missing"]:
            rows.append(f"| {span(ch)} | *not written* | – | – |")
            continue
        words = count_words([ch])
        total += words
        title = ch["label"].replace("|", "\\|")
        rows.append(f"| {ch['num']} | {title} | {words:,} | {pages(words)} |")
    matter(back)
    name = "Story total" if front or back else "Total"
    rows.append(f"| | **{name}** | **{total:,}** | **{pages(total)}** |")
    if front or back:  # no page estimate: short pages don't run at so many words each
        rows.append(f"| | **All text** | **{total + extra:,}** | |")
    stamp = timestamp(datetime.now())
    header = (
        f"# {args.title}\n\nCompiled {stamp} · pages estimated at {WORDS_PER_PAGE} words per page\n"
    )
    return header + "\n" + "\n".join(rows) + "\n"


def cmd_stats(args: Namespace, root: Path):
    chapters = load(args, root)
    out = output_path(args, root, "md", "-stats")
    out.parent.mkdir(parents=True, exist_ok=True)
    front, back = load_pages(root, "front"), load_pages(root, "back")
    out.write_text(build_stats(args, chapters, front, back), encoding="utf-8")
    report(chapters, out)
