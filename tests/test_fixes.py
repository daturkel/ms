from pathlib import Path

import pytest
from test_cli import run

from ms.quotes import fix_quotes


def write(tmp_path: Path, *bodies: str, toml: str = ""):
    (tmp_path / "chapters").mkdir()
    for n, body in enumerate(bodies, 1):
        (tmp_path / "chapters" / f"{n}-c.md").write_text(body, encoding="utf-8")
    (tmp_path / "ms.toml").write_text('title = "T"\n' + toml, encoding="utf-8")


@pytest.mark.parametrize(
    "markup",
    [
        "<span class=\"x\" data-a='y'>",
        '<div\n  class="x">',
        '<!-- a "comment" -->',
        '<style>p::after { content: "x"; }</style>',
        '[a](u "tip")',
        "![a](pic.png 'tip')",
        '[a]: http://x.test "tip"',
        '```\nsay("hi")\n```',
        '~~~\nsay("hi")\n~~~',
        '`say("hi")`',
    ],
)
def test_fix_quotes_leaves_syntax_alone(markup: str):
    assert fix_quotes(f'"Hi."\n\n{markup}\n') == f"“Hi.”\n\n{markup}\n"


def test_fix_quotes_still_curls_around_markup():
    assert fix_quotes('"<em>Hi</em>," [a "b"](u)') == "“<em>Hi</em>,” [a “b”](u)"


def test_fix_quotes_opens_after_an_opening_tag():
    assert fix_quotes("<p>\"Hi,\" <em>'no'</em></p>") == "<p>“Hi,” <em>‘no’</em></p>"


def test_heading_in_code_is_not_the_title(tmp_path: Path):
    write(tmp_path, "```\n# a comment\n```\n\nText.\n")
    run(tmp_path, "build", "stats")
    assert "| Chapter 1 |" in (tmp_path / "build" / "t-stats.md").read_text(encoding="utf-8")


def test_footnotes_stay_with_their_chapter(tmp_path: Path):
    body = "Text.[^1] And `[^1]`.\n\n[^1]: Note.\n"
    write(tmp_path, body, body)
    run(tmp_path, "build", "md", "html")
    md = (tmp_path / "build" / "t.md").read_text(encoding="utf-8")
    assert "[^ch1-1]: Note." in md and "[^ch2-1]: Note." in md and "`[^1]`" in md
    page = (tmp_path / "build" / "t.html").read_text(encoding="utf-8")
    ids = [part.split('"')[0] for part in page.split('id="fn')[1:]]
    assert len(ids) == 4 and len(set(ids)) == 4


@pytest.mark.parametrize("out", [".", "..", "chapters", "chapters/x", "snapshots", ".git"])
def test_clean_refuses_to_delete_sources(tmp_path: Path, out: str, monkeypatch: pytest.MonkeyPatch):
    deleted: list[Path] = []
    monkeypatch.setattr("shutil.rmtree", deleted.append)  # nothing is really deleted here
    write(tmp_path, "Text.\n", toml=f'out = "{out}"\n')
    with pytest.raises(SystemExit):
        run(tmp_path, "clean")
    assert not deleted
