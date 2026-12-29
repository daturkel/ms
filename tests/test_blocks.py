"""The markdown the manuscript reads, and HTML comments."""

import subprocess
import sys
from pathlib import Path

from docx import Document

from ms.outputs.blocks import to_blocks
from ms.quotes import strip_comments


def runs(text: str) -> list[tuple[str, str]]:
    """The first paragraph's runs, as (text, formats) with formats such as "bi"."""
    block = to_blocks(text)[0][0]
    return [(r.text, "b" * r.bold + "i" * r.italic) for r in block.runs]


def plain(text: str) -> str:
    return "".join(t for t, _ in runs(text))


def test_nested_emphasis():
    assert runs("***all***") == [("all", "bi")]
    assert runs("*a **nested** one*") == [("a ", "i"), ("nested", "bi"), (" one", "i")]


def test_asterisks_that_are_not_emphasis():
    assert plain(r"\*literal\*") == "*literal*"
    assert runs("5 * 3 * 2") == [("5 * 3 * 2", "")]


def test_entities():
    assert plain("Salt &amp; pepper&nbsp;mill") == "Salt & pepper\u00a0mill"


def test_quotes_see_across_emphasis_and_skip_code():
    assert plain('"*Run,*" he said -- `"raw" --x`') == '“Run,” he said – "raw" --x'


def test_ellipsis_is_converted_outside_code():
    assert plain("Wait... `...`") == "Wait… ..."


def test_links_and_lists():
    assert plain("See [the *map*](http://x.test).") == "See the map."
    blocks, _ = to_blocks("3. c\n4. d\n\n- e\n    - f")
    assert [(b.marker, b.level) for b in blocks] == [("3.", 1), ("4.", 1), ("•", 1), ("•", 2)]


def test_no_text_is_lost():
    text = "<div>loose <span>words</span></div>\n\n| a |\n|---|\n| b |\n\n```\nc\n```"
    loose, table, code = to_blocks(text)[0]
    assert "".join(r.text for r in loose.runs) == "loose words"
    assert [[[r.text for r in cell] for cell in row] for row in table.rows] == [[["a"]], [["b"]]]
    assert code.runs[0].text == "c"


def test_images_are_reported():
    assert to_blocks("![a map](map.png)")[1] == ["a map"]


def test_strip_comments():
    assert strip_comments("a <!-- x --> b") == "a b"
    assert strip_comments("a <!--x-->b") == "a b"
    assert strip_comments("end. <!-- x -->\nnext") == "end.\nnext"
    assert strip_comments("a\n<!--\ncut\n-->\nb") == "a\n\n\n\nb"
    code = "`<!-- a -->`\n\n```\n<!-- b -->\n```"
    assert strip_comments(code) == code


def test_manuscript_indents_and_tables(tmp_path: Path):
    (tmp_path / "chapters").mkdir()
    (tmp_path / "ms.toml").write_text('title = "T"\n')
    (tmp_path / "chapters" / "1-a.md").write_text(
        "# A\n\nFirst.\n\nSecond.\n\n| a |\n|---|\n| b |\n\n| c |\n|---|\n| d |\n"
    )
    subprocess.run([sys.executable, "-m", "ms", "build", "docx"], cwd=tmp_path, check=True)
    doc = Document(str(tmp_path / "build" / "t.docx"))
    indents = {p.text: p.paragraph_format.first_line_indent for p in doc.paragraphs}
    assert indents["First."] == 0
    assert indents["Second."] is None  # inherits the half inch of the Normal style
    body = [el.tag.split("}")[1] for el in doc.element.body]
    assert "tbl tbl" not in " ".join(body)
