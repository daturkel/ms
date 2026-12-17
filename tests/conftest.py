import sys
from pathlib import Path

import pytest

from ms import cli, ui


@pytest.fixture(autouse=True)
def _fresh_warnings():
    ui.reset_warnings()


def write_book(tmp_path: Path):
    ch = tmp_path / "chapters"
    ch.mkdir()
    (ch / "1-one.md").write_text('# One\n\n"Straight" and “curly”. Two words.\n', encoding="utf-8")
    (ch / "3-three.md").write_text("# *Three*\n\nBody here.\n", encoding="utf-8")
    (tmp_path / "ms.toml").write_text('title = "T"\nauthor = "A Writer"\n', encoding="utf-8")


def run(tmp_path: Path, *argv: str):
    """Run the CLI against a project directory."""
    old = sys.argv
    sys.argv = ["ms", "--root", str(tmp_path), *argv]
    try:
        cli.main()
    finally:
        sys.argv = old


def names(tmp_path: Path) -> set[str]:
    return {p.name for p in (tmp_path / "build").iterdir()}
