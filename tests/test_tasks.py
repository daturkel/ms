import importlib.util
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parent.parent


def load_tasks() -> ModuleType:
    spec = importlib.util.spec_from_file_location("ms_tasks", ROOT / "tasks.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_release_changelog_first_release_adds_links(tmp_path: Path):
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text("# Changelog\n\n## [Unreleased]\n\n### Added\n\n- A thing.\n")
    load_tasks().release_changelog("0.1.0", changelog)
    text = changelog.read_text()
    assert "## [Unreleased]\n\n## [0.1.0] - " in text and "- A thing." in text
    assert "[Unreleased]: https://github.com/daturkel/ms/compare/0.1.0...HEAD" in text
    assert "[0.1.0]: https://github.com/daturkel/ms/releases/tag/0.1.0" in text


def test_release_changelog_later_release_updates_links(tmp_path: Path):
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text(
        "## [Unreleased]\n\n- New.\n\n## [0.1.0] - 2026-01-01\n\n- Old.\n\n"
        "[Unreleased]: https://github.com/daturkel/ms/compare/0.1.0...HEAD\n"
        "[0.1.0]: https://github.com/daturkel/ms/releases/tag/0.1.0\n"
    )
    load_tasks().release_changelog("0.2.0", changelog)
    text = changelog.read_text()
    assert "[Unreleased]: https://github.com/daturkel/ms/compare/0.2.0...HEAD" in text
    assert "[0.2.0]: https://github.com/daturkel/ms/compare/0.1.0...0.2.0" in text
    assert text.count("[0.1.0]: ") == 1


def test_version_helpers():
    tasks = load_tasks()
    assert tasks.version_args("minor") == "--bump minor"
    assert tasks.version_args("1.2.3") == "1.2.3"
    assert tasks.new_version("ms-manuscript 0.1.0 => 0.2.0\n") == "0.2.0"
