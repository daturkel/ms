"""extras/ is generated and committed; it must match what the templates would produce now."""

import importlib.util
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "build_extras.py"


def load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("build_extras", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_extras_are_up_to_date():
    for path, content in load_script().build().items():
        assert path.exists(), f"{path.relative_to(ROOT)} missing; run scripts/build_extras.py"
        stale = path.read_text(encoding="utf-8") != content
        assert not stale, f"{path.relative_to(ROOT)} is stale; run scripts/build_extras.py"


def test_typora_themes_have_the_palette_and_shared_prose_rules():
    built = {p.name: c for p, c in load_script().build().items()}
    assert "--bg: #faf8f4" in built["ms.css"] and "--bg: #1b1a18" in built["ms-dark.css"]
    for css in built.values():
        assert "#write" in css and "--side-bar-bg-color" in css
        assert ":is(section.chapter, #write)" in css


def test_typora_alert_rules_match_the_div_typora_renders():
    # Typora renders an alert as <div class="md-alert ...">, not as a blockquote
    for css in load_script().build().values():
        assert "#write .md-alert {" in css
        assert "blockquote.md-alert" not in css
