"""Smoke test for a built package: does the installed wheel or sdist actually work?

Run in isolation against what `uv build` produced, as the release workflow does:

    uv run --isolated --no-project --with dist/*.whl tests/smoke_test.py
    uv run --isolated --no-project --with dist/*.tar.gz tests/smoke_test.py
"""

import sys
import tempfile
from importlib.metadata import version
from pathlib import Path

TEMPLATES = ("chapters", "scroll", "book")


def run(root: Path, *argv: str) -> None:
    from ms import cli

    old = sys.argv
    sys.argv = ["ms", "--root", str(root), *argv]
    try:
        cli.main()
    finally:
        sys.argv = old


def main() -> int:
    assert version("ms-manuscript"), "package metadata is missing"
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        run(root, "init")
        (root / "chapters" / "2-two.md").write_text(
            '---\nsummary: Second.\n---\n# Two\n\n> [!TODO]\n> Check this.\n\n"Hello," she said.\n',
            encoding="utf-8",
        )
        for template in TEMPLATES:  # the templates are package data: make sure they shipped
            (root / "ms.toml").write_text(
                f'title = "Smoke Test"\ntemplate = "{template}"\n', encoding="utf-8"
            )
            run(root, "build", "all")
            page = (root / "build" / "smoke-test.html").read_text(encoding="utf-8")
            assert "Smoke Test" in page and "<h1" in page, f"{template} template did not render"
        built = {p.name for p in (root / "build").iterdir()}
        expected = {
            "smoke-test.md",
            "smoke-test.html",
            "smoke-test-stats.md",
            "smoke-test-outline.md",
            "smoke-test.docx",
            "smoke-test-notes.md",
        }
        assert built == expected, f"unexpected outputs: {sorted(built)}"
        assert "Second." in (root / "build" / "smoke-test-outline.md").read_text(encoding="utf-8")
        run(root, "build", "html", "--notes")  # the notes styles and script are package data too
        assert "note-modal" in (root / "build" / "smoke-test.html").read_text(encoding="utf-8")
    print(f"smoke test passed (ms-manuscript {version('ms-manuscript')})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
