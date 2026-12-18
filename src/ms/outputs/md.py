"""The whole book as one markdown file."""

from argparse import Namespace
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

from ms.chapters import Chapter, count_words, load, page_estimate
from ms.config import output_path
from ms.outputs.common import report


def title_block(args: Namespace, chapters: Sequence[Chapter]) -> str:
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [f"# {args.title}"]
    if args.author:
        lines.append(f"*{args.author}*")
    words = count_words(chapters)
    lines.append(f"{words:,} words (~{page_estimate(words)} pages) · Compiled {stamp}")
    return "\n\n".join(lines)


def build_markdown(chapters: Sequence[Chapter], header: str = "") -> str:
    parts = [header] if header else []
    for ch in chapters:
        parts.append(f"<!-- chapter {ch['num']}: {ch['path'].name} -->\n{ch['text']}")
    return "\n\n\n".join(parts) + "\n"


def cmd_md(args: Namespace, root: Path):
    chapters = load(args, root)
    out = output_path(args, root, "md")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build_markdown(chapters, title_block(args, chapters)), encoding="utf-8")
    report(chapters, out)
