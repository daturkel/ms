"""The whole book as one markdown file."""

import re
from argparse import Namespace
from collections import Counter
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

from ms.chapters import Chapter, count_words, load, page_estimate, span
from ms.config import output_path
from ms.outputs.common import report
from ms.quotes import FENCE, INLINE_CODE_RE, mask
from ms.ui import timestamp

CODE_RE = re.compile(f"{FENCE}|{INLINE_CODE_RE.pattern}", re.MULTILINE)
FOOTNOTE_RE = re.compile(r"\[\^([^\]\s]+)\]")


def footnote_labels(text: str) -> set[str]:
    return set(FOOTNOTE_RE.findall(mask(text, CODE_RE)))


def rename_footnotes(text: str, labels: set[str], prefix: str) -> str:
    """Put `prefix` in front of these footnote labels, leaving code alone."""
    matches = [m for m in FOOTNOTE_RE.finditer(mask(text, CODE_RE)) if m.group(1) in labels]
    for m in reversed(matches):  # from the end, so earlier positions stay valid
        text = text[: m.start(1)] + prefix + text[m.start(1) :]
    return text


DEFINITION_RE = re.compile(r"^ {0,3}\[([^\]^\n][^\]\n]*)\]:", re.MULTILINE)
# [text], [text][label] or [text][]; `after` tells a shortcut from an inline link or definition
REFERENCE_RE = re.compile(
    r"\[(?P<text>(?:[^\[\]]|\[[^\[\]]*\])*)\]"
    r"(?:[ \n]?\[(?P<label>[^\[\]]*)\])?(?=(?P<after>[(:]?))"
)


def normalize(label: str) -> str:
    """Reference labels match regardless of case and spacing."""
    return " ".join(label.split()).lower()


def reference_labels(text: str) -> set[str]:
    """The reference-link labels this text defines."""
    return {normalize(label) for label in DEFINITION_RE.findall(mask(text, CODE_RE))}


def rename_references(text: str, labels: set[str], prefix: str) -> str:
    """Put `prefix` in front of these reference labels, in definitions and in the links that
    use them. What the reader sees is unchanged."""
    masked = mask(text, CODE_RE)
    edits: list[tuple[int, int, str]] = []  # start, end, replacement

    def scan(start: int, end: int):
        for m in REFERENCE_RE.finditer(masked, start, end):
            scan(*m.span("text"))  # e.g. an image inside a link
            label = m.group("label")
            name = label or m.group("text")
            if normalize(name) not in labels:
                continue
            new = prefix + text[m.start("label" if label else "text") :][: len(name)]
            line_start = masked[: m.start()].rsplit("\n", 1)[-1]
            if label is not None:  # [text][label] or [text][]
                edits.append((*m.span("label"), new))
            elif m.group("after") == ":" and re.fullmatch(" {0,3}", line_start):  # definition
                edits.append((*m.span("text"), new))
            elif m.group("after") != "(":  # [label] on its own
                edits.append((m.end(), m.end(), f"[{new}]"))

    scan(0, len(masked))
    for start, end, new in sorted(edits, reverse=True):
        text = text[:start] + new + text[end:]
    return text


def placeholder_md(ch: Chapter) -> str:
    return (
        f"<!-- chapter {span(ch)}: MISSING -->\n"
        f"# {ch['label']}\n\n"
        f"*[{ch['label']} not written yet]*"
    )


def title_block(args: Namespace, chapters: Sequence[Chapter]) -> str:
    stamp = timestamp(datetime.now())
    lines = [f"# {args.title}"]
    if args.author:
        lines.append(f"*{args.author}*")
    words = count_words(chapters)
    lines.append(f"{words:,} words (~{page_estimate(words)} pages) · Compiled {stamp}")
    return "\n\n".join(lines)


def build_markdown(chapters: Sequence[Chapter], header: str = "") -> str:
    parts = [header] if header else []
    # in one file, a label used by two chapters would point both at the same note
    uses = Counter(label for ch in chapters for label in footnote_labels(ch["text"]))
    shared = {label for label, n in uses.items() if n > 1}
    defined = Counter(label for ch in chapters for label in reference_labels(ch["text"]))
    shared_refs = {label for label, n in defined.items() if n > 1}
    for ch in chapters:
        path = ch["path"]
        if ch["missing"] or path is None:
            parts.append(placeholder_md(ch))
        else:
            text = rename_footnotes(ch["text"], shared, f"ch{ch['num']}-")
            own = shared_refs & reference_labels(ch["text"])
            text = rename_references(text, own, f"ch{ch['num']}-")
            parts.append(f"<!-- chapter {ch['num']}: {path.name} -->\n{text}")
    return "\n\n\n".join(parts) + "\n"


def cmd_md(args: Namespace, root: Path):
    chapters = load(args, root)
    out = output_path(args, root, "md")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build_markdown(chapters, title_block(args, chapters)), encoding="utf-8")
    report(chapters, out)
