"""`ms outline`: the chapters in order, with title, file and summary. Read-only."""

import re
from argparse import Namespace
from pathlib import Path

from rich.text import Text

from ms.chapters import Chapter, count_words, load, prose_lines, span
from ms.ui import console

SENTENCE_RE = re.compile(r"(.+?[.!?…][\"'”’)\]]*)(?=\s|$)")
MAX_FALLBACK = 160


def first_sentence(text: str) -> str:
    """The first sentence of the first paragraph of prose; "" if there isn't any."""
    for para in re.split(r"\n\s*\n", prose_lines(text)):
        flat = " ".join(re.sub(r"^\s*>+", "", para, flags=re.MULTILINE).split())
        if not flat or not re.search(r"\w", flat):  # blank, or a scene break like `* * *`
            continue
        m = SENTENCE_RE.match(flat)
        sentence = m.group(1) if m else flat
        if len(sentence) > MAX_FALLBACK:
            sentence = sentence[: MAX_FALLBACK - 1].rstrip() + "…"
        return sentence
    return ""


def outline_entry(ch: Chapter) -> Text:
    """One chapter as a title line and an indented summary line; a gap is a single line."""
    if ch["path"] is None:
        return Text.assemble((f"{span(ch):>3}  ", "bold"), (f"{ch['label']} · not written", "dim"))
    words = count_words([ch])
    head = Text.assemble(
        (f"{span(ch):>3}  ", "bold"),
        (ch["title"], "bold") if ch["title"] else ("(untitled)", "dim"),
        (f"  {ch['path'].name} · {words:,} words", "dim"),
    )
    if ch["summary"]:
        summary = Text(ch["summary"])
    elif fallback := first_sentence(ch["text"]):
        summary = Text(fallback, style="dim italic")  # not written by you: the opening sentence
    else:
        summary = Text("(no summary)", style="dim")
    return Text.assemble(head, "\n     ", summary)


def cmd_outline(args: Namespace, root: Path):
    chapters = load(args, root)
    for ch in chapters:
        console.print(outline_entry(ch))
    if any(ch["summary"] is None and not ch["missing"] for ch in chapters):
        console.print(
            Text(
                "\nItalic summaries are opening sentences; add `summary:` frontmatter to a chapter "
                "to set one.",
                style="dim",
            )
        )
