from pathlib import Path

import markdown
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


def test_repeated_headings_get_their_own_ids(tmp_path: Path):
    body = "# Part\n\n## Night\n\n[back](#night)\n"
    write(tmp_path, body, body)
    run(tmp_path, "build", "html")
    page = (tmp_path / "build" / "t.html").read_text(encoding="utf-8")
    assert page.count('id="night"') == 1 and page.count('id="night_1"') == 1
    assert 'href="#night"' in page and 'href="#night_1"' in page


def test_shared_reference_labels_keep_their_targets(tmp_path: Path):
    body = (
        "[one][Ref], [ref][], [ref] and [![i][ref]][ref]. `[ref]` [ref](inline)\n\n"
        "[ref]: http://x.test/{}\n"
    )
    write(tmp_path, body.format("a"), body.format("b"))
    run(tmp_path, "build", "md")
    combined = (tmp_path / "build" / "t.md").read_text(encoding="utf-8")
    for n, url in ((1, "a"), (2, "b")):
        chapter = combined.split(f"<!-- chapter {n}:")[1].split("<!-- chapter")[0]
        assert "`[ref]` [ref](inline)" in chapter
        rendered = markdown.markdown(chapter)
        assert rendered.count(f'href="http://x.test/{url}"') == 4
        assert rendered.count(f'src="http://x.test/{url}"') == 1
    assert markdown.markdown(combined).count('href="http://x.test/a"') == 4
