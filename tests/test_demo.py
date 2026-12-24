"""The Pages demo (demo/) is built with ms itself, so it has to keep building cleanly."""

import re
from pathlib import Path

import pytest
from conftest import run

DEMO = Path(__file__).resolve().parent.parent / "demo"


def test_demo_builds_and_lints_cleanly(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    out = tmp_path / "build"
    run(DEMO, "--out", str(out), "build", "html", "md", "stats", "outline")
    assert capsys.readouterr().err == ""  # no warnings
    run(DEMO, "lint")  # exits 1 on any problem
    err = " ".join(capsys.readouterr().err.split())
    assert re.findall(r": line \d+: writer's note \((\w+)\)", err) == [
        "NOTE",
        "TODO",
    ]  # its two examples
    assert err.count("warning ") == 2  # and nothing else
    assert {p.name for p in out.iterdir()} == {
        "index.html",
        "index.md",
        "index-stats.md",
        "index-outline.md",
    }
    outline = (out / "index-outline.md").read_text(encoding="utf-8")
    entries = outline.split("\n## ")[1:]
    assert all(not e.rsplit("\n\n", 1)[-1].startswith("*") for e in entries)  # all written


def test_outline_example_in_the_demo_matches_the_real_outline(tmp_path: Path):
    run(DEMO, "--out", str(tmp_path), "build", "outline")
    outline = (tmp_path / "index-outline.md").read_text(encoding="utf-8")
    chapter = (DEMO / "chapters" / "4-building-and-previewing.md").read_text(encoding="utf-8")
    blocks = [b.split("\n```")[0] for b in chapter.split("```markdown\n")[1:]]
    example = next(b for b in blocks if b.startswith("## 1. "))
    assert example.strip() in outline  # update the example in chapter 4 if the outline changes
