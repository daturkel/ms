"""The whole book as one markdown file."""

from argparse import Namespace
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

from ms.chapters import Chapter, count_words, load, page_estimate
from ms.config import output_path
from ms.outputs.common import report


def placeholder_md(ch: Chapter) -> str:
    return (
        f"<!-- chapter {ch['num']}: MISSING -->\n"
        f"# Chapter {ch['num']}\n\n"
        f"*[Chapter {ch['num']} not written yet]*"
    )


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
        path = ch["path"]
        if ch["missing"] or path is None:
            parts.append(placeholder_md(ch))
        else:
            parts.append(f"<!-- chapter {ch['num']}: {path.name} -->\n{ch['text']}")
    return "\n\n\n".join(parts) + "\n"


def cmd_md(args: Namespace, root: Path):
    chapters = load(args, root)
    out = output_path(args, root, "md")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build_markdown(chapters, title_block(args, chapters)), encoding="utf-8")
    report(chapters, out)
