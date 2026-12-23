from pathlib import Path

import markdown

from ms import chapters
from ms.chapters import Chapter
from ms.outputs import docx as docx_out
from ms.outputs import html as html_out


def test_parse_blocks_scene_breaks_and_quotes():
    text = "# T\n\nOne\nwrapped.\n\n> q1\n>\n> q2\n\n***\n\nAfter."
    kinds = [(k, t) for k, t, _ in docx_out.parse_blocks(text)]
    assert kinds == [
        ("h1", "T"),
        ("para", "One wrapped."),
        ("quote", "q1"),
        ("quote", "q2"),
        ("break", ""),
        ("para", "After."),
    ]
    groups = [g for k, _, g in docx_out.parse_blocks(text) if k == "quote"]
    assert groups[0] == groups[1]  # one blockquote, two paragraphs


def make_chapter(num: int, text: str) -> Chapter:
    label = f"Chapter {num}"
    return {
        "num": num,
        "last": num,
        "path": Path(f"{num}-x.md"),
        "text": text,
        "raw": text,
        "title": label,
        "label": label,
        "summary": None,
        "meta": {},
        "line_offset": 0,
        "missing": False,
        "hidden": False,
    }


def test_count_words_skips_headings_and_quote_markers():
    ch = make_chapter(1, "# Title Words\n\nOne two three.\n\n> four five\n")
    assert chapters.count_words([ch]) == 5


def test_page_estimate():
    assert chapters.page_estimate(0) == 0
    assert chapters.page_estimate(10) == 1
    assert chapters.page_estimate(1000) == 4


def test_inline_html_markdown_and_block_fallback():
    md = markdown.Markdown(extensions=["extra", "smarty"])
    assert html_out.inline_html(md, "The *Italic* Story") == "The <em>Italic</em> Story"
    assert "<ol>" not in html_out.inline_html(md, "1. Foo")


def test_clock_is_twelve_hour_without_a_leading_zero():
    from datetime import datetime

    from ms.ui import clock, timestamp

    assert clock(datetime(2026, 12, 18, 18, 32)) == "6:32 PM"
    assert clock(datetime(2026, 12, 18, 9, 5)) == "9:05 AM"
    assert clock(datetime(2026, 12, 18, 0, 7)) == "12:07 AM"
    assert clock(datetime(2026, 12, 18, 12, 0)) == "12:00 PM"
    assert clock(datetime(2026, 12, 18, 18, 32, 5), seconds=True) == "6:32:05 PM"
    assert timestamp(datetime(2026, 12, 18, 18, 32)) == "2026-12-18 6:32 PM"
