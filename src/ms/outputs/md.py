"""The whole book as one markdown file."""

from datetime import datetime

from ms.chapters import count_words, load, page_estimate
from ms.config import output_path
from ms.outputs.common import report


def placeholder_md(ch):
    return (
        f"<!-- chapter {ch['num']}: MISSING -->\n"
        f"# Chapter {ch['num']}\n\n"
        f"*[Chapter {ch['num']} not written yet]*"
    )


def title_block(args, chapters) -> str:
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [f"# {args.title}"]
    if args.author:
        lines.append(f"*{args.author}*")
    words = count_words(chapters)
    lines.append(f"{words:,} words (~{page_estimate(words)} pages) · Compiled {stamp}")
    return "\n\n".join(lines)


def build_markdown(chapters, header=""):
    parts = [header] if header else []
    for ch in chapters:
        if ch["missing"]:
            parts.append(placeholder_md(ch))
        else:
            parts.append(f"<!-- chapter {ch['num']}: {ch['path'].name} -->\n{ch['text']}")
    return "\n\n\n".join(parts) + "\n"


def cmd_md(args, root):
    chapters = load(args, root)
    out = output_path(args, root, "md")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build_markdown(chapters, title_block(args, chapters)), encoding="utf-8")
    report(chapters, out)
