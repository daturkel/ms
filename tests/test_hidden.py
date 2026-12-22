from pathlib import Path

import pytest
from docx import Document
from test_cli import run

HIDE = "---\nhidden: true\n---\n"


def write(tmp_path: Path, **files: str):
    (tmp_path / "ms.toml").write_text('title = "T"\n', encoding="utf-8")
    for name, body in files.items():
        path = tmp_path / f"{name}.md"
        path.parent.mkdir(exist_ok=True)
        path.write_text(body, encoding="utf-8")


def built(tmp_path: Path, name: str) -> str:
    return (tmp_path / "build" / name).read_text(encoding="utf-8")


def test_hidden_files_are_left_out_of_the_book(tmp_path: Path):
    write(
        tmp_path,
        **{
            "chapters/1-a": "# One\n\nShown.\n",
            "chapters/2-b": HIDE + "# Two\n\nSecret chapter.\n",
            "chapters/3-c": "Also shown.\n",
            "front/1-d": HIDE + "Secret page.\n",
        },
    )
    run(tmp_path, "build", "all", "--matter")
    docx = "\n".join(p.text for p in Document(str(tmp_path / "build" / "t.docx")).paragraphs)
    for text in (built(tmp_path, "t.md"), built(tmp_path, "t.html"), docx):
        assert "Secret" not in text and "not written" not in text
    assert "Chapter 3" in built(tmp_path, "t.html")  # numbers are kept
    stats = built(tmp_path, "t-stats.md")
    assert "| 2 | Two (hidden) | 2 | – |" in stats
    assert "| | **Total** | **3** |" in stats
    assert "## 2. Two (hidden)" in built(tmp_path, "t-outline.md")
    assert "## Front matter (hidden)" in built(tmp_path, "t-outline.md")


def test_every_chapter_hidden_still_builds(tmp_path: Path):
    write(tmp_path, **{"chapters/1-a": HIDE + "Text.\n", "front/1-d": "Page.\n"})
    run(tmp_path, "build", "all", "--matter")


def test_hidden_must_be_true_or_false(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    write(tmp_path, **{"chapters/1-a": '---\nhidden: "false"\n---\nText.\n'})
    with pytest.raises(SystemExit):
        run(tmp_path, "build")
    assert "must be true or false" in capsys.readouterr().err
