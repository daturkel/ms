"""The chapters in order, with title, file and summary."""

import re
from argparse import Namespace
from collections.abc import Sequence
from pathlib import Path

from ms.chapters import Chapter, count_words, load, prose_lines, span
from ms.config import output_path
from ms.outputs.common import report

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


def outline_entry(ch: Chapter) -> str:
    """One chapter as a heading, its file and word count, and its summary."""
    if ch["path"] is None:
        return f"## {span(ch)}. *not written*"
    words = count_words([ch])
    heading = ch["title"] or "(untitled)"
    if ch["summary"]:
        summary = ch["summary"]
    elif fallback := first_sentence(ch["text"]):
        summary = f"*{fallback}*"  # not written by you: the chapter's opening sentence
    else:
        summary = "(no summary)"
    return f"## {span(ch)}. {heading}\n\n`{ch['path'].name}` · {words:,} words\n\n{summary}"


def build_outline(args: Namespace, chapters: Sequence[Chapter]) -> str:
    parts = [f"# {args.title}: outline", *(outline_entry(ch) for ch in chapters)]
    return "\n\n".join(parts) + "\n"


def cmd_outline(args: Namespace, root: Path):
    chapters = load(args, root)
    out = output_path(args, root, "md", "-outline")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build_outline(args, chapters), encoding="utf-8")
    report(chapters, out)
