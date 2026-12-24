from pathlib import Path

import pytest
from docx import Document
from docx.document import Document as DocxDocument
from test_cli import run

from ms.notes import find_notes, strip_notes

NOTE = "> [!todo]\n> Secret reminder.\n"
CHAPTER = f"{NOTE}# One\n\nFirst.\n\n{NOTE}\nSecond.\n\n> [!NOTE]\n> Secret ending.\n"


def write(tmp_path: Path, chapter: str = CHAPTER):
    (tmp_path / "ms.toml").write_text('title = "T"\n', encoding="utf-8")
    (tmp_path / "chapters").mkdir()
    (tmp_path / "chapters" / "1-a.md").write_text(chapter, encoding="utf-8")


def built(tmp_path: Path, name: str) -> str:
    return (tmp_path / "build" / name).read_text(encoding="utf-8")


def docx(tmp_path: Path) -> DocxDocument:
    return Document(str(tmp_path / "build" / "t.docx"))


def test_what_counts_as_a_note():
    text = "```\n> [!TODO]\n```\n> quote\n> [!TODO]\n\n- > [!TODO]\n\n> [!A]\n> x\n> [!B] y\nz"
    assert [(n["type"], n["body"]) for n in find_notes(text)] == [("A", "x"), ("B", "y")]
    assert strip_notes(text).count("\n") == text.count("\n")


def test_notes_are_left_out_by_default(tmp_path: Path):
    write(tmp_path)
    run(tmp_path, "build", "md", "html", "stats", "outline", "docx")
    for name in ("t.md", "t.html", "t-stats.md", "t-outline.md"):
        assert "Secret" not in built(tmp_path, name)
    assert "note-modal" not in built(tmp_path, "t.html")
    assert not list(docx(tmp_path).comments)
    assert "Secret" not in "".join(p.text for p in docx(tmp_path).paragraphs)
    assert "| | **Total** | **2** |" in built(tmp_path, "t-stats.md")


def test_notes_flag_shows_them(tmp_path: Path):
    write(tmp_path)
    run(tmp_path, "build", "md", "html", "stats", "docx", "--notes")
    assert "> [!todo]" in built(tmp_path, "t.md")
    page = built(tmp_path, "t.html")
    assert page.count('<aside class="note"><span class="note-type">todo</span>') == 2
    assert "msnoteplaceholder" not in page
    assert "#note-modal" in page  # the margin styles and script come along
    assert "| | **Total** | **2** |" in built(tmp_path, "t-stats.md")
    doc = docx(tmp_path)
    assert [c.text for c in doc.comments] == [
        "TODO: Secret reminder.",
        "TODO: Secret reminder.",
        "NOTE: Secret ending.",
    ]
    assert [p.text for p in doc.paragraphs].count("One") == 1  # not repeated as a subheading


def test_build_notes_lists_them_with_line_numbers(tmp_path: Path):
    write(tmp_path, "---\nsummary: x\n---\n" + CHAPTER)
    run(tmp_path, "build", "notes")
    listing = built(tmp_path, "t-notes.md")
    assert "## 1. One (1-a.md)" in listing
    assert "- **TODO** (line 4): Secret reminder." in listing


def test_lint_warns_about_leftovers(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    write(tmp_path, "# One\n\nTODO fix this. `TODO` is fine.\n\n- > [!NOTE]\n\n" + NOTE)
    with pytest.raises(SystemExit):
        run(tmp_path, "lint")
    err = " ".join(capsys.readouterr().err.split())
    assert err.count("TODO in the text") == 1
    assert "will appear in the book" in err


def test_lint_lists_notes_without_failing(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    write(tmp_path, "---\nsummary: x\n---\n# One\n\n> [!check]\n> Secret reminder.\n\nText.\n")
    run(tmp_path, "lint")  # exits 1 if it counted the note as a problem
    assert "line 6: writer's note (CHECK)" in " ".join(capsys.readouterr().err.split())
