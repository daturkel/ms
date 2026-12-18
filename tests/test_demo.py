"""The Pages demo (demo/) is built with ms itself, so it has to keep building cleanly."""

from pathlib import Path

import pytest
from conftest import run

DEMO = Path(__file__).resolve().parent.parent / "demo"


def test_demo_builds_and_lints_cleanly(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    out = tmp_path / "build"
    run(DEMO, "--out", str(out), "build", "html", "md", "stats", "outline")
    run(DEMO, "lint")  # exits 1 on any problem
    assert capsys.readouterr().err == ""  # no warnings either
    assert {p.name for p in out.iterdir()} == {
        "index.html",
        "index.md",
        "index-stats.md",
        "index-outline.md",
    }
    outline = (out / "index-outline.md").read_text(encoding="utf-8")
    assert "Italic summaries" not in outline  # every chapter has a written summary
