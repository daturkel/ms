"""The whole book as one markdown file."""

import re
from argparse import Namespace
from collections import Counter
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

from ms.chapters import Chapter, count_words, load, page_estimate, span
from ms.config import output_path
from ms.matter import Page, markdown_text, shown_name, visible_pages
from ms.outputs.common import report
from ms.quotes import CODE_RE, mask
from ms.ui import count, timestamp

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
    lines.append(
        f"{count(words, 'word')} (~{count(page_estimate(words), 'page')}) · Compiled {stamp}"
    )
    return "\n\n".join(lines)


def build_markdown(
    chapters: Sequence[Chapter],
    header: str = "",
    front: Sequence[Page] = (),
    back: Sequence[Page] = (),
    notes: bool = False,
) -> str:
    texts = [page["text"] for page in (*front, *back)] + [ch["text"] for ch in chapters]
    # in one file, a label used by two files would point both at the same note
    uses = Counter(label for text in texts for label in footnote_labels(text))
    shared = {label for label, n in uses.items() if n > 1}
    defined = Counter(label for text in texts for label in reference_labels(text))
    shared_refs = {label for label, n in defined.items() if n > 1}

    def distinct(text: str, prefix: str) -> str:
        own = shared_refs & reference_labels(text)
        return rename_references(rename_footnotes(text, shared, prefix), own, prefix)

    def matter(pages: Sequence[Page]) -> list[str]:
        out = []
        for n, page in enumerate(pages, 1):
            text = distinct(markdown_text(page, notes), f"{page['section']}{n}-")
            if page["type"] == "epigraph" and page["by"]:
                text += f"\n\n— {page['by']}"
            out.append(f"<!-- {shown_name(page)} -->\n{text}")
        return out

    parts = [header] if header else []
    parts += matter(front)
    for ch in chapters:
        path = ch["path"]
        if ch["missing"] or path is None:
            parts.append(placeholder_md(ch))
        else:
            text = distinct(ch["raw" if notes else "text"], f"ch{ch['num']}-")
            parts.append(f"<!-- chapter {ch['num']}: {path.name} -->\n{text}")
    parts += matter(back)
    return "\n\n\n".join(parts) + "\n"


def cmd_md(args: Namespace, root: Path):
    every = load(args, root)
    chapters = [c for c in every if not c["hidden"]]
    front, back = visible_pages(root, "front"), visible_pages(root, "back")
    out = output_path(args, root, "md")
    out.parent.mkdir(parents=True, exist_ok=True)
    book = build_markdown(chapters, title_block(args, chapters), front, back, args.notes)
    out.write_text(book, encoding="utf-8")
    report(every, out)
