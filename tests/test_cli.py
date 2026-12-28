import re
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import names, run, write_book
from docx.document import Document as DocxDocument


def test_build_outputs_and_gap_placeholder(tmp_path: Path):
    write_book(tmp_path)
    run(tmp_path, "build")
    out = tmp_path / "build"
    assert {"t.md", "t.html", "t-stats.md"} <= {p.name for p in out.iterdir()}
    assert "Chapter 2" in (out / "t.md").read_text(encoding="utf-8")  # placeholder
    assert "<em>Three</em>" in (out / "t.html").read_text(encoding="utf-8")
    stats = (out / "t-stats.md").read_text(encoding="utf-8")
    assert "*not written*" in stats and "| | **Total** | **7** |" in stats


def test_a_run_of_missing_chapters_is_one_placeholder(tmp_path: Path):
    write_book(tmp_path)  # chapters 1 and 3
    (tmp_path / "chapters" / "9-nine.md").write_text("# Nine\n\nText.\n", encoding="utf-8")
    (tmp_path / "chapters" / "2-two.md").write_text("# Two\n\nText.\n", encoding="utf-8")
    run(tmp_path, "build", "md", "html", "stats")
    out = tmp_path / "build"
    md = (out / "t.md").read_text(encoding="utf-8")
    assert "# Chapters 4–8" in md and md.count("MISSING") == 1
    page = (out / "t.html").read_text(encoding="utf-8")
    assert '<a href="#ch4">Chapters 4–8</a>' in page and 'id="ch9"' in page
    assert "| 4–8 | *not written* |" in (out / "t-stats.md").read_text(encoding="utf-8")


def test_leading_gap_counts_from_chapter_one(tmp_path: Path):
    write_book(tmp_path)
    (tmp_path / "chapters" / "1-one.md").rename(tmp_path / "chapters" / "3-extra.md")
    (tmp_path / "chapters" / "3-three.md").rename(tmp_path / "chapters" / "4-three.md")
    run(tmp_path, "build", "md")
    assert "# Chapters 1–2" in (tmp_path / "build" / "t.md").read_text(encoding="utf-8")


def test_mixed_quote_warning_printed_once_per_build(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
):
    write_book(tmp_path)
    run(tmp_path, "build")
    err = capsys.readouterr().err
    assert err.count("mixes straight and curly quotes") == 1


def test_lint_fix_rewrites_and_snapshots(tmp_path: Path):
    write_book(tmp_path)
    run(tmp_path, "lint", "--fix")
    assert '"' not in (tmp_path / "chapters" / "1-one.md").read_text(encoding="utf-8")
    assert list((tmp_path / "snapshots").glob("snapshot-*.zip"))


def test_docx_scene_break_and_title(tmp_path: Path):
    from docx import Document

    write_book(tmp_path)
    (tmp_path / "chapters" / "3-three.md").write_text(
        "# *Three*\n\nBody.\n\n---\n\nMore.\n", encoding="utf-8"
    )
    run(tmp_path, "build", "docx")
    doc = Document(str(tmp_path / "build" / "t.docx"))
    texts = [p.text for p in doc.paragraphs]
    assert "#" in texts and "Three" in texts and "ONE" not in texts[:1]


def test_init_scaffolds_and_refuses_overwrite(tmp_path: Path):
    run(tmp_path, "init")
    assert (tmp_path / "ms.toml").exists()
    assert (tmp_path / "chapters" / "1-first-chapter.md").exists()
    with pytest.raises(SystemExit):
        run(tmp_path, "init")


def test_bad_config_is_reported_not_traceback(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    write_book(tmp_path)
    (tmp_path / "ms.toml").write_text("title = \n", encoding="utf-8")
    with pytest.raises(SystemExit) as e:
        run(tmp_path, "build")
    assert e.value.code == 1
    assert "ms.toml" in capsys.readouterr().err


def test_build_default_excludes_docx(tmp_path: Path):
    write_book(tmp_path)
    run(tmp_path, "build")
    assert names(tmp_path) == {"t.md", "t.html", "t-stats.md"}


def test_build_named_outputs_only(tmp_path: Path):
    write_book(tmp_path)
    run(tmp_path, "build", "docx", "stats")
    assert names(tmp_path) == {"t.docx", "t-stats.md"}


def test_build_all(tmp_path: Path):
    write_book(tmp_path)
    run(tmp_path, "build", "all")
    assert names(tmp_path) == {
        "t.md",
        "t.html",
        "t-stats.md",
        "t-outline.md",
        "t-notes.md",
        "t.docx",
    }


def test_outputs_from_config(tmp_path: Path):
    write_book(tmp_path)
    (tmp_path / "ms.toml").write_text('title = "T"\noutputs = ["md"]\n', encoding="utf-8")
    run(tmp_path, "build")
    assert names(tmp_path) == {"t.md"}


def test_unknown_output_is_an_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    write_book(tmp_path)
    with pytest.raises(SystemExit) as e:
        run(tmp_path, "build", "pdf")
    assert e.value.code == 1
    assert "unknown output" in capsys.readouterr().err


def test_out_flag_and_clean(tmp_path: Path):
    write_book(tmp_path)
    run(tmp_path, "--out", "dist", "build", "md")
    assert (tmp_path / "dist" / "t.md").exists()
    run(tmp_path, "--out", "dist", "clean")
    assert not (tmp_path / "dist").exists()


def test_lint_exit_status(tmp_path: Path):
    write_book(tmp_path)
    with pytest.raises(SystemExit) as e:  # straight quotes present
        run(tmp_path, "lint")
    assert e.value.code == 1
    run(tmp_path, "lint", "--fix")  # fixing succeeds
    run(tmp_path, "lint")  # clean now: exits 0 (no SystemExit)


def test_no_command_prints_help(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    run(tmp_path)
    assert "ms build" in capsys.readouterr().out


def test_output_names_share_one_stem(tmp_path: Path):
    write_book(tmp_path)
    (tmp_path / "ms.toml").write_text('title = "My Book: A Novel"\n', encoding="utf-8")
    run(tmp_path, "build", "all")
    assert names(tmp_path) == {
        "my-book-a-novel.md",
        "my-book-a-novel.html",
        "my-book-a-novel-stats.md",
        "my-book-a-novel-outline.md",
        "my-book-a-novel-notes.md",
        "my-book-a-novel.docx",
    }


def test_name_key_overrides_slug(tmp_path: Path):
    write_book(tmp_path)
    (tmp_path / "ms.toml").write_text('title = "T"\nname = "author_my-book"\n', encoding="utf-8")
    run(tmp_path, "build", "md", "docx")
    assert names(tmp_path) == {"author_my-book.md", "author_my-book.docx"}


@pytest.mark.parametrize("template", ["chapters", "scroll", "book"])
def test_bundled_templates_build_cleanly(tmp_path: Path, template: str):
    write_book(tmp_path)
    (tmp_path / "ms.toml").write_text(f'title = "T"\ntemplate = "{template}"\n', encoding="utf-8")
    run(tmp_path, "build", "html")
    page = (tmp_path / "build" / "t.html").read_text(encoding="utf-8")
    assert not re.search(r"\{\{\w+\}\}", page)  # every placeholder was filled
    assert ":is(section.chapter, #write)" in page  # shared prose CSS
    assert "--indent:" in page and 'data-theme="dark"' in page  # shared palette variables
    assert 'id="toggle-theme"' in page and 'id="ch1"' in page and 'id="title"' in page


def test_custom_template_path(tmp_path: Path):
    write_book(tmp_path)
    (tmp_path / "mine.html").write_text("<h1>{{title}}</h1>{{chapters}}", encoding="utf-8")
    (tmp_path / "ms.toml").write_text('title = "T"\ntemplate = "mine.html"\n', encoding="utf-8")
    run(tmp_path, "build", "html")
    page = (tmp_path / "build" / "t.html").read_text(encoding="utf-8")
    assert page.startswith("<h1>T</h1>") and 'id="ch3"' in page


def test_unknown_template_error_names_the_bundled_ones(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
):
    write_book(tmp_path)
    (tmp_path / "ms.toml").write_text('title = "T"\ntemplate = "nope.html"\n', encoding="utf-8")
    with pytest.raises(SystemExit):
        run(tmp_path, "build", "html")
    err = " ".join(capsys.readouterr().err.split())  # rich wraps long lines
    assert "template not found" in err and "chapters, scroll, book" in err


def heading_texts(doc: DocxDocument) -> list[str]:
    return [p.text for p in doc.paragraphs if p.style is not None and p.style.name == "Heading 1"]


def test_unnamed_chapter_is_first_class(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    from docx import Document

    write_book(tmp_path)  # chapters 1 and 3 have headings
    (tmp_path / "chapters" / "2-whatever-slug.md").write_text(
        "Just text, no heading.\n\nSecond paragraph.\n", encoding="utf-8"
    )
    run(tmp_path, "build", "all")
    err = " ".join(capsys.readouterr().err.split())
    assert "Title" not in err and "from the filename" not in err  # not treated as a mistake

    page = (tmp_path / "build" / "t.html").read_text(encoding="utf-8")
    found = re.search(r'<section id="ch2".*?</section>', page, re.S)
    assert found
    section = found.group(0)
    assert "unnamed" in section and "<h1" not in section and "whatever" not in page.lower()
    assert re.search(r'<a href="#ch2">Chapter 2</a>', page)  # navigation label, not the filename

    assert "| 2 | Chapter 2 |" in (tmp_path / "build" / "t-stats.md").read_text(encoding="utf-8")

    doc = Document(str(tmp_path / "build" / "t.docx"))
    assert heading_texts(doc) == ["One", "Three"]
    first = next(p for p in doc.paragraphs if p.text.startswith("Just text"))
    assert first.paragraph_format.page_break_before  # starts its own page without a heading
    assert first.paragraph_format.space_before.inches == 2.5


def test_number_only_heading_is_just_a_heading(tmp_path: Path):
    from docx import Document

    write_book(tmp_path)
    (tmp_path / "chapters" / "2-two.md").write_text("# 2\n\nBody.\n", encoding="utf-8")
    run(tmp_path, "build", "html", "docx")
    page = (tmp_path / "build" / "t.html").read_text(encoding="utf-8")
    assert re.search(r"<h1[^>]*>2</h1>", page) and '<a href="#ch2">2</a>' in page
    doc = Document(str(tmp_path / "build" / "t.docx"))
    assert "2" in heading_texts(doc)


def test_version_flag(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    with pytest.raises(SystemExit) as exc:
        run(tmp_path, "--version")
    assert exc.value.code == 0
    assert capsys.readouterr().out.startswith("ms ")


def write_frontmatter_book(tmp_path: Path):
    write_book(tmp_path)
    (tmp_path / "chapters" / "2-two.md").write_text(
        '---\nsummary: "She finds the key."\npov: Ines\n# a yaml comment, not a title\n---\n'
        "# Two\n\nBody of two.\n",
        encoding="utf-8",
    )


def test_frontmatter_stays_out_of_every_output(tmp_path: Path):
    write_frontmatter_book(tmp_path)
    run(tmp_path, "build", "all")
    out = tmp_path / "build"
    for name in ("t.md", "t.html", "t-stats.md"):
        text = (out / name).read_text(encoding="utf-8")
        assert "finds the key" not in text and "pov" not in text and "yaml comment" not in text
    assert "| 2 | Two |" in (out / "t-stats.md").read_text(encoding="utf-8")


def test_leading_scene_break_is_not_frontmatter(tmp_path: Path):
    write_book(tmp_path)
    (tmp_path / "chapters" / "2-two.md").write_text(
        "---\n\nHe left at dawn.\n\n---\n\nLater.\n", encoding="utf-8"
    )
    run(tmp_path, "build", "md")
    assert "He left at dawn." in (tmp_path / "build" / "t.md").read_text(encoding="utf-8")


def test_bad_frontmatter_is_reported(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    write_book(tmp_path)
    (tmp_path / "chapters" / "2-two.md").write_text("---\nsummary: [oops\n---\nText.\n")
    with pytest.raises(SystemExit):
        run(tmp_path, "build", "md")
    assert "2-two.md: bad frontmatter" in capsys.readouterr().err


def test_lint_fix_leaves_frontmatter_alone(tmp_path: Path):
    write_frontmatter_book(tmp_path)
    path = tmp_path / "chapters" / "2-two.md"
    path.write_text(path.read_text(encoding="utf-8") + '\n"Quoted," she said.\n', encoding="utf-8")
    run(tmp_path, "lint", "--fix")
    fixed = path.read_text(encoding="utf-8")
    assert fixed.startswith('---\nsummary: "She finds the key."\n')
    assert "“Quoted,” she said." in fixed


def test_outline_output(tmp_path: Path):
    write_frontmatter_book(tmp_path)
    (tmp_path / "chapters" / "4-four.md").write_text(
        "* * *\n\nIt was late. Very late.\n", encoding="utf-8"
    )
    (tmp_path / "chapters" / "9-nine.md").write_text("# Nine\n\nText.\n", encoding="utf-8")
    before = {p.name: p.read_bytes() for p in (tmp_path / "chapters").iterdir()}
    run(tmp_path, "build", "outline")
    out = tmp_path / "build"
    assert {p.name for p in out.iterdir()} == {"t-outline.md"}
    text = (out / "t-outline.md").read_text(encoding="utf-8")
    assert text.startswith("# T\n\n*Generated by `ms build outline`. Do not edit")
    assert "\n\n## 1. One\n" in text and "<!--" not in text  # visible text, not a comment
    assert "Italic summaries" not in text
    assert text.index("1-one.md") < text.index("2-two.md") < text.index("3-three.md")
    assert "She finds the key." in text  # frontmatter summary
    assert "*It was late.*" in text and "Very late" not in text  # opening-sentence fallback
    assert "## 4. (untitled)" in text and "## 5–8. *not written*" in text
    assert before == {p.name: p.read_bytes() for p in (tmp_path / "chapters").iterdir()}


def test_outline_is_not_built_by_default(tmp_path: Path):
    write_book(tmp_path)
    run(tmp_path, "build")
    assert "t-outline.md" not in names(tmp_path)
    (tmp_path / "ms.toml").write_text('title = "T"\noutputs = ["outline"]\n', encoding="utf-8")
    run(tmp_path, "build")
    assert "t-outline.md" in names(tmp_path)


def test_duplicate_numbers_are_an_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    write_book(tmp_path)
    (tmp_path / "chapters" / "3-again.md").write_text("# Again\n\nText.\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        run(tmp_path, "build", "md")
    assert "two chapters are numbered 3" in capsys.readouterr().err


def test_zero_padded_numbers_parse(tmp_path: Path):
    write_book(tmp_path)  # 1-one.md, 3-three.md
    ch = tmp_path / "chapters"
    (ch / "1-one.md").rename(ch / "001-one.md")
    (ch / "3-three.md").rename(ch / "03-three.md")
    run(tmp_path, "build", "md")
    md = (tmp_path / "build" / "t.md").read_text(encoding="utf-8")
    assert "chapter 1: 001-one.md" in md and "chapter 3: 03-three.md" in md
    assert "# Chapter 2" in md  # placeholder for the gap, so 001 and 03 were read as 1 and 3


def test_zero_padded_duplicate_is_an_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    write_book(tmp_path)
    (tmp_path / "chapters" / "01-again.md").write_text("# Again\n\nText.\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        run(tmp_path, "build", "md")
    assert "two chapters are numbered 1" in capsys.readouterr().err


def test_code_is_not_a_typography_mistake(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    write_book(tmp_path)
    (tmp_path / "chapters" / "2-two.md").write_text(
        '# Two\n\nIt’s “curly” prose.\n\n```toml\ntitle = "T"  # two  spaces\n```\n\nUse `"x"`.\n',
        encoding="utf-8",
    )
    (tmp_path / "chapters" / "1-one.md").write_text("# One\n\nCurly “only”.\n", encoding="utf-8")
    (tmp_path / "chapters" / "3-three.md").write_text(
        "# Three\n\nCurly “only”.\n", encoding="utf-8"
    )
    run(tmp_path, "lint")  # exits 1 if anything is found
    assert capsys.readouterr().err == ""


def test_outputs_print_twelve_hour_build_times(tmp_path: Path):
    write_book(tmp_path)
    run(tmp_path, "build")
    stamp = re.compile(r"Compiled \d{4}-\d\d-\d\d (?:1[0-2]|[1-9]):\d\d [AP]M")
    for name in ("t.md", "t-stats.md", "t.html"):
        assert stamp.search((tmp_path / "build" / name).read_text(encoding="utf-8")), name


def test_underscore_emphasis_and_dashes_agree_between_html_and_docx(tmp_path: Path):
    from docx import Document

    write_book(tmp_path)
    (tmp_path / "chapters" / "2-two.md").write_text(
        "# Two\n\nAn _underscore_ and *star* italic, __strong__ and **bold**, "
        "a snake_case_name, a--dash and a---long one.\n",
        encoding="utf-8",
    )
    run(tmp_path, "build", "html", "docx")
    doc = Document(str(tmp_path / "build" / "t.docx"))
    para = next(p for p in doc.paragraphs if p.text.startswith("An underscore"))
    assert para.text == (
        "An underscore and star italic, strong and bold, a snake_case_name, a–dash and a—long one."
    )
    assert [(r.text, r.italic, r.bold) for r in para.runs if r.italic or r.bold] == [
        ("underscore", True, None),
        ("star", True, None),
        ("strong", None, True),
        ("bold", None, True),
    ]
    page = (tmp_path / "build" / "t.html").read_text(encoding="utf-8")
    assert "a–dash and a—long one" in page or "a&ndash;dash and a&mdash;long one" in page


def test_stats_heading_is_just_the_title(tmp_path: Path):
    write_book(tmp_path)
    run(tmp_path, "build", "stats")
    text = (tmp_path / "build" / "t-stats.md").read_text(encoding="utf-8")
    assert text.startswith("# T\n\nCompiled ")


def test_a_file_numbered_zero_comes_before_chapter_one(tmp_path: Path):
    write_book(tmp_path)
    (tmp_path / "chapters" / "0-p.md").write_text("# Prologue\n\nBefore.\n", encoding="utf-8")
    run(tmp_path, "build", "stats")
    stats = (tmp_path / "build" / "t-stats.md").read_text(encoding="utf-8")
    assert stats.index("| 0 | Prologue |") < stats.index("| 1 | One |")
    assert "| 2 | *not written*" in stats  # gaps are still counted from 1


def test_counts_of_one_are_singular(tmp_path: Path):
    (tmp_path / "chapters").mkdir()
    (tmp_path / "ms.toml").write_text('title = "T"\n')
    (tmp_path / "chapters" / "1-a.md").write_text("# A\n\nWord.\n")
    run = subprocess.run(
        [sys.executable, "-m", "ms", "build", "all"],
        cwd=tmp_path,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "1 chapter · 1 word · ~1 page" in run.stdout + run.stderr
    built = "".join(
        (tmp_path / "build" / f).read_text() for f in ("t.md", "t.html", "t-outline.md")
    )
    assert not re.search(r"\b1 (words|pages|chapters)\b", built.replace("&middot;", "·"))
