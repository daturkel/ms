from pathlib import Path

import pytest
from docx import Document
from test_cli import run


def write(tmp_path: Path, **files: str):
    (tmp_path / "ms.toml").write_text('title = "T"\nauthor = "A"\n', encoding="utf-8")
    book = {
        "chapters/1-a": '# Arrival\n\nShe came "ashore".\n',
        "front/1-ded": "---\ntype: dedication\n---\nFor my mother.\n",
        "front/2-epi": "---\ntype: epigraph\nby: A. Poet\n---\nThe sea is wide.\n",
        "back/1-note": 'A "short" note.\n',
        **files,
    }
    for name, body in book.items():
        path = tmp_path / f"{name}.md"
        path.parent.mkdir(exist_ok=True)
        path.write_text(body, encoding="utf-8")


def built(tmp_path: Path, name: str) -> str:
    return (tmp_path / "build" / name).read_text(encoding="utf-8")


def in_order(text: str, *parts: str):
    positions = [text.index(part) for part in parts]
    assert positions == sorted(positions)


def test_pages_are_placed_around_the_chapters(tmp_path: Path):
    write(tmp_path)
    run(tmp_path, "build", "md", "html", "outline")
    for name in ("t.md", "t-outline.md"):
        in_order(built(tmp_path, name), "For my mother", "The sea is wide", "Arrival", "note.")
    page = built(tmp_path, "t.html")
    in_order(page, 'id="front1"', 'id="front2"', "— A. Poet", 'id="ch1"', 'id="back1"')
    assert 'href="#front1"' not in page  # not in the contents
    assert "## Dedication" in built(tmp_path, "t-outline.md")
    assert "## Back matter" in built(tmp_path, "t-outline.md")


def test_stats_give_story_and_all_text_totals(tmp_path: Path):
    write(tmp_path)
    run(tmp_path, "build", "stats")
    stats = built(tmp_path, "t-stats.md")
    assert "| | **Story total** | **3** |" in stats
    assert "| | **All text** | **13** | |" in stats


@pytest.mark.parametrize("flag", [False, True])
def test_docx_includes_pages_only_when_asked(tmp_path: Path, flag: bool):
    write(tmp_path)
    run(tmp_path, "build", "docx", *(["--matter"] if flag else []))
    doc = Document(str(tmp_path / "build" / "t.docx"))
    text = "\n".join(p.text for p in doc.paragraphs)
    assert ("For my mother." in text) is flag
    assert len(doc.sections) == (3 if flag else 1)
    if flag:
        in_order(text, "For my mother", "— A. Poet", "Arrival", "note.")
        headers = [s.header.paragraphs[0].text for s in doc.sections]
        assert headers == ["", "A / T / ", ""]


def test_lint_fixes_pages_too(tmp_path: Path):
    write(tmp_path)
    run(tmp_path, "lint", "--fix")
    assert "“short”" in (tmp_path / "back" / "1-note.md").read_text(encoding="utf-8")


def test_unknown_type_is_an_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    write(tmp_path, **{"front/1-ded": "---\ntype: dedicaton\n---\nHi.\n"})
    with pytest.raises(SystemExit):
        run(tmp_path, "build")
    assert "unknown type" in capsys.readouterr().err


def test_only_typed_pages_keep_line_breaks(tmp_path: Path):
    write(
        tmp_path,
        **{
            "front/1-ded": "---\ntype: dedication\n---\nFor one,\nand two.\n",
            "back/1-note": "Wrapped\nprose.\n",
        },
    )
    run(tmp_path, "build", "md", "html", "docx", "--matter")
    assert "For one,<br />\nand two." in built(tmp_path, "t.html")
    assert "Wrapped\nprose." in built(tmp_path, "t.html")
    assert "For one,  \nand two." in built(tmp_path, "t.md")
    doc = Document(str(tmp_path / "build" / "t.docx"))
    texts = [p.text for p in doc.paragraphs]
    assert "For one,\nand two." in texts and "Wrapped prose." in texts


def test_titled_pages_are_listed_in_the_contents(tmp_path: Path):
    write(tmp_path, **{"back/1-note": "# About the author\n\nShe writes.\n"})
    run(tmp_path, "build", "html", "stats", "outline")
    page = built(tmp_path, "t.html")
    assert '<ol class="toc">' in page  # no numbers beside the headings
    assert '<li class="matter"><a href="#back1">About the author</a></li>' in page
    assert 'href="#front1"' not in page
    assert "| | About the author |" in built(tmp_path, "t-stats.md")
    assert "## About the author" in built(tmp_path, "t-outline.md")
    run(tmp_path, "lint", "--fix")
    run(tmp_path, "lint")  # a heading on an untyped page is not a problem


def test_a_dedication_is_untitled(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    write(tmp_path, **{"front/1-ded": "---\ntype: dedication\n---\n# For\n\nYou.\n"})
    run(tmp_path, "build", "html")
    assert "a dedication is untitled" in capsys.readouterr().err
    assert 'href="#front1"' not in built(tmp_path, "t.html")


def test_init_makes_empty_matter_folders(tmp_path: Path):
    run(tmp_path, "init")
    for name in ("front", "back"):
        assert (tmp_path / name).is_dir() and not list((tmp_path / name).iterdir())
    run(tmp_path, "build")  # empty folders are fine
