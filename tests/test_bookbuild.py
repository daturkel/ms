import argparse
import sys

import pytest

from bookbuild import cli


@pytest.fixture(autouse=True)
def _fresh_warnings():
    cli.reset_warnings()


@pytest.mark.parametrize("raw, expected", [
    ('"Hello," she said.', "“Hello,” she said."),
    ('"I thought—" he began.', "“I thought—” he began."),
    ('He said—"Stop."', "He said—“Stop.”"),
    ("It's the '90s, don't 'em me.", "It’s the ’90s, don’t ’em me."),
    ("rock 'n' roll", "rock ’n’ roll"),
    ("She said, 'He said \"no\".'", "She said, ‘He said “no”.’"),
    ('> "Quoted"', "> “Quoted”"),
    ('*"italic"* and "end"', "*“italic”* and “end”"),
])
def test_curl_quotes(raw, expected):
    assert cli.curl_quotes(raw) == expected


def test_parse_blocks_scene_breaks_and_quotes():
    text = "# T\n\nOne\nwrapped.\n\n> q1\n>\n> q2\n\n***\n\nAfter."
    kinds = [(k, t) for k, t, _ in cli.parse_blocks(text)]
    assert kinds == [("h1", "T"), ("para", "One wrapped."), ("quote", "q1"),
                     ("quote", "q2"), ("break", ""), ("para", "After.")]
    groups = [g for k, _, g in cli.parse_blocks(text) if k == "quote"]
    assert groups[0] == groups[1]          # one blockquote, two paragraphs


def make_chapter(num, text, name="x"):
    return {"num": num, "path": None, "text": text, "title": f"Chapter {num}", "missing": False}


def test_count_words_skips_headings_and_quote_markers():
    ch = make_chapter(1, "# Title Words\n\nOne two three.\n\n> four five\n")
    assert cli.count_words([ch]) == 5


def test_page_estimate():
    assert cli.page_estimate(0) == 0
    assert cli.page_estimate(10) == 1
    assert cli.page_estimate(1000) == 4


def test_inline_html_markdown_and_block_fallback():
    import markdown
    md = markdown.Markdown(extensions=["extra", "smarty"])
    assert cli.inline_html(md, "The *Italic* Story") == "The <em>Italic</em> Story"
    assert "<ol>" not in cli.inline_html(md, "1. Foo")


def write_book(tmp_path):
    ch = tmp_path / "chapters"
    ch.mkdir()
    (ch / "1-one.md").write_text('# One\n\n"Straight" and “curly”. Two words.\n', encoding="utf-8")
    (ch / "3-three.md").write_text("# *Three*\n\nBody here.\n", encoding="utf-8")
    (tmp_path / "book.toml").write_text('title = "T"\nauthor = "A Writer"\n', encoding="utf-8")


def run(tmp_path, *argv):
    old = sys.argv
    sys.argv = ["book", "--root", str(tmp_path), *argv]
    try:
        cli.main()
    finally:
        sys.argv = old


def test_build_outputs_and_gap_placeholder(tmp_path):
    write_book(tmp_path)
    run(tmp_path, "build")
    out = tmp_path / "build"
    assert {"master.md", "book.html", "stats.md"} <= {p.name for p in out.iterdir()}
    assert "Chapter 2" in (out / "master.md").read_text(encoding="utf-8")   # placeholder
    assert "<em>Three</em>" in (out / "book.html").read_text(encoding="utf-8")
    stats = (out / "stats.md").read_text(encoding="utf-8")
    assert "*not written*" in stats and "| | **Total** | **7** |" in stats


def test_mixed_quote_warning_printed_once_per_build(tmp_path, capsys):
    write_book(tmp_path)
    run(tmp_path, "build")
    err = capsys.readouterr().err
    assert err.count("mixes straight and curly quotes") == 1


def test_lint_fix_rewrites_and_snapshots(tmp_path):
    write_book(tmp_path)
    run(tmp_path, "lint", "--fix")
    assert '"' not in (tmp_path / "chapters" / "1-one.md").read_text(encoding="utf-8")
    assert list((tmp_path / "snapshots").glob("snapshot-*.zip"))


def test_docx_scene_break_and_title(tmp_path):
    from docx import Document
    write_book(tmp_path)
    (tmp_path / "chapters" / "3-three.md").write_text("# *Three*\n\nBody.\n\n---\n\nMore.\n", encoding="utf-8")
    run(tmp_path, "docx")
    doc = Document(tmp_path / "build" / "manuscript.docx")
    texts = [p.text for p in doc.paragraphs]
    assert "#" in texts and "Three" in texts and "ONE" not in texts[:1]


def test_init_scaffolds_and_refuses_overwrite(tmp_path):
    run(tmp_path, "init")
    assert (tmp_path / "book.toml").exists()
    assert (tmp_path / "chapters" / "1-first-chapter.md").exists()
    with pytest.raises(SystemExit):
        run(tmp_path, "init")


def test_bad_config_is_reported_not_traceback(tmp_path, capsys):
    write_book(tmp_path)
    (tmp_path / "book.toml").write_text("title = \n", encoding="utf-8")
    with pytest.raises(SystemExit) as e:
        run(tmp_path, "build")
    assert e.value.code == 1
    assert "book.toml" in capsys.readouterr().err
