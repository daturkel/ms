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


def test_lint_fix_still_fails_on_other_problems(tmp_path: Path):
    write(tmp_path, '# A\n\n"Hello," she said.  Double space.\n')
    with pytest.raises(SystemExit) as exc:
        run(tmp_path, "lint", "--fix")
    assert exc.value.code == 1
    assert "“Hello,”" in (tmp_path / "chapters" / "1-c.md").read_text(encoding="utf-8")


def test_tilde_fence_does_not_warn_about_scene_break(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
):
    write(tmp_path, "# A\n\n~~~\nfoo\n---\nbar\n~~~\n")
    run(tmp_path, "lint")
    assert "scene break" not in capsys.readouterr().err


@pytest.mark.parametrize(
    "toml",
    [
        'outputs = "html"\n',
        'notes = "false"\n',
        "title = 123\n",
        "address = [123]\n",
    ],
)
def test_config_rejects_wrong_types(tmp_path: Path, toml: str):
    write(tmp_path, "# A\n\nText.\n", toml=toml)
    with pytest.raises(SystemExit):
        run(tmp_path, "build", "stats")


def test_config_accepts_string_or_list_address(tmp_path: Path):
    write(tmp_path, "# A\n\nText.\n", toml='address = "123 Main St"\n')
    run(tmp_path, "build", "stats")


def test_snapshot_skips_nested_out_and_snapshots(tmp_path: Path):
    import zipfile

    write(
        tmp_path,
        "# A\n\nText.\n",
        toml='out = "dist/book"\nsnapshots = "backups/ms"\n',
    )
    (tmp_path / "dist" / "book").mkdir(parents=True)
    (tmp_path / "dist" / "book" / "t.html").write_text("built", encoding="utf-8")
    (tmp_path / "dist" / "keep.txt").write_text("keep", encoding="utf-8")
    run(tmp_path, "snapshot")
    zips = list((tmp_path / "backups" / "ms").glob("snapshot-*.zip"))
    assert len(zips) == 1
    with zipfile.ZipFile(zips[0]) as z:
        names = set(z.namelist())
    assert "dist/book/t.html" not in names
    assert "dist/keep.txt" in names
    assert "chapters/1-c.md" in names
