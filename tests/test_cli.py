import re

import pytest
from conftest import names, run, write_book


def test_build_outputs_and_gap_placeholder(tmp_path):
    write_book(tmp_path)
    run(tmp_path, "build")
    out = tmp_path / "build"
    assert {"t.md", "t.html", "t-stats.md"} <= {p.name for p in out.iterdir()}
    assert "Chapter 2" in (out / "t.md").read_text(encoding="utf-8")  # placeholder
    assert "<em>Three</em>" in (out / "t.html").read_text(encoding="utf-8")
    stats = (out / "t-stats.md").read_text(encoding="utf-8")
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
    (tmp_path / "chapters" / "3-three.md").write_text(
        "# *Three*\n\nBody.\n\n---\n\nMore.\n", encoding="utf-8"
    )
    run(tmp_path, "build", "docx")
    doc = Document(tmp_path / "build" / "t.docx")
    texts = [p.text for p in doc.paragraphs]
    assert "#" in texts and "Three" in texts and "ONE" not in texts[:1]


def test_init_scaffolds_and_refuses_overwrite(tmp_path):
    run(tmp_path, "init")
    assert (tmp_path / "ms.toml").exists()
    assert (tmp_path / "chapters" / "1-first-chapter.md").exists()
    with pytest.raises(SystemExit):
        run(tmp_path, "init")


def test_bad_config_is_reported_not_traceback(tmp_path, capsys):
    write_book(tmp_path)
    (tmp_path / "ms.toml").write_text("title = \n", encoding="utf-8")
    with pytest.raises(SystemExit) as e:
        run(tmp_path, "build")
    assert e.value.code == 1
    assert "ms.toml" in capsys.readouterr().err


def test_build_default_excludes_docx(tmp_path):
    write_book(tmp_path)
    run(tmp_path, "build")
    assert names(tmp_path) == {"t.md", "t.html", "t-stats.md"}


def test_build_named_outputs_only(tmp_path):
    write_book(tmp_path)
    run(tmp_path, "build", "docx", "stats")
    assert names(tmp_path) == {"t.docx", "t-stats.md"}


def test_build_all(tmp_path):
    write_book(tmp_path)
    run(tmp_path, "build", "all")
    assert names(tmp_path) == {"t.md", "t.html", "t-stats.md", "t.docx"}


def test_outputs_from_config(tmp_path):
    write_book(tmp_path)
    (tmp_path / "ms.toml").write_text('title = "T"\noutputs = ["md"]\n', encoding="utf-8")
    run(tmp_path, "build")
    assert names(tmp_path) == {"t.md"}


def test_unknown_output_is_an_error(tmp_path, capsys):
    write_book(tmp_path)
    with pytest.raises(SystemExit) as e:
        run(tmp_path, "build", "pdf")
    assert e.value.code == 1
    assert "unknown output" in capsys.readouterr().err


def test_out_flag_and_clean(tmp_path):
    write_book(tmp_path)
    run(tmp_path, "--out", "dist", "build", "md")
    assert (tmp_path / "dist" / "t.md").exists()
    run(tmp_path, "--out", "dist", "clean")
    assert not (tmp_path / "dist").exists()


def test_lint_exit_status(tmp_path):
    write_book(tmp_path)
    with pytest.raises(SystemExit) as e:  # straight quotes present
        run(tmp_path, "lint")
    assert e.value.code == 1
    run(tmp_path, "lint", "--fix")  # fixing succeeds
    run(tmp_path, "lint")  # clean now: exits 0 (no SystemExit)


def test_no_command_prints_help(tmp_path, capsys):
    run(tmp_path)
    assert "ms build" in capsys.readouterr().out


def test_output_names_share_one_stem(tmp_path):
    write_book(tmp_path)
    (tmp_path / "ms.toml").write_text('title = "My Book: A Novel"\n', encoding="utf-8")
    run(tmp_path, "build", "all")
    assert names(tmp_path) == {
        "my-book-a-novel.md",
        "my-book-a-novel.html",
        "my-book-a-novel-stats.md",
        "my-book-a-novel.docx",
    }


def test_name_key_overrides_slug(tmp_path):
    write_book(tmp_path)
    (tmp_path / "ms.toml").write_text(
        'title = "T"\nname = "author_my-book"\n', encoding="utf-8"
    )
    run(tmp_path, "build", "md", "docx")
    assert names(tmp_path) == {"author_my-book.md", "author_my-book.docx"}


@pytest.mark.parametrize("template", ["chapters", "scroll", "book"])
def test_bundled_templates_build_cleanly(tmp_path, template):
    write_book(tmp_path)
    (tmp_path / "ms.toml").write_text(f'title = "T"\ntemplate = "{template}"\n', encoding="utf-8")
    run(tmp_path, "build", "html")
    page = (tmp_path / "build" / "t.html").read_text(encoding="utf-8")
    assert not re.search(r"\{\{\w+\}\}", page)  # every placeholder was filled
    assert ":is(section.chapter, #write)" in page  # shared prose CSS
    assert "--indent:" in page and 'data-theme="dark"' in page  # shared palette variables
    assert 'id="toggle-theme"' in page and 'id="ch1"' in page and 'id="title"' in page


def test_custom_template_path(tmp_path):
    write_book(tmp_path)
    (tmp_path / "mine.html").write_text("<h1>{{title}}</h1>{{chapters}}", encoding="utf-8")
    (tmp_path / "ms.toml").write_text('title = "T"\ntemplate = "mine.html"\n', encoding="utf-8")
    run(tmp_path, "build", "html")
    page = (tmp_path / "build" / "t.html").read_text(encoding="utf-8")
    assert page.startswith("<h1>T</h1>") and 'id="ch3"' in page


def test_unknown_template_error_names_the_bundled_ones(tmp_path, capsys):
    write_book(tmp_path)
    (tmp_path / "ms.toml").write_text('title = "T"\ntemplate = "nope.html"\n', encoding="utf-8")
    with pytest.raises(SystemExit):
        run(tmp_path, "build", "html")
    err = " ".join(capsys.readouterr().err.split())  # rich wraps long lines
    assert "template not found" in err and "chapters, scroll, book" in err


def test_typora_writes_light_and_dark_themes(tmp_path):
    write_book(tmp_path)
    dest = tmp_path / "themes"
    dest.mkdir()
    run(tmp_path, "typora", "--to", str(dest))
    light = (dest / "t.css").read_text(encoding="utf-8")
    dark = (dest / "t-dark.css").read_text(encoding="utf-8")
    assert "--bg: #faf8f4" in light and "--bg: #1b1a18" in dark
    for css in (light, dark):
        assert (
            "#write" in css
            and "--side-bar-bg-color" in css
            and ":is(section.chapter, #write)" in css
        )


def test_typora_missing_folder_is_an_error(tmp_path, capsys):
    write_book(tmp_path)
    with pytest.raises(SystemExit):
        run(tmp_path, "typora", "--to", str(tmp_path / "nowhere"))
    assert "theme folder not found" in capsys.readouterr().err


def heading_texts(doc):
    return [p.text for p in doc.paragraphs if p.style is not None and p.style.name == "Heading 1"]


def test_unnamed_chapter_is_first_class(tmp_path, capsys):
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

    doc = Document(tmp_path / "build" / "t.docx")
    assert heading_texts(doc) == ["One", "Three"]
    first = next(p for p in doc.paragraphs if p.text.startswith("Just text"))
    assert first.paragraph_format.page_break_before  # starts its own page without a heading
    assert first.paragraph_format.space_before.inches == 2.5


def test_number_only_heading_is_just_a_heading(tmp_path):
    from docx import Document

    write_book(tmp_path)
    (tmp_path / "chapters" / "2-two.md").write_text("# 2\n\nBody.\n", encoding="utf-8")
    run(tmp_path, "build", "html", "docx")
    page = (tmp_path / "build" / "t.html").read_text(encoding="utf-8")
    assert re.search(r"<h1[^>]*>2</h1>", page) and '<a href="#ch2">2</a>' in page
    doc = Document(tmp_path / "build" / "t.docx")
    assert "2" in heading_texts(doc)
