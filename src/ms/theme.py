"""The shared look: tokens, palettes, and the CSS/JS fragments used by every HTML template.
(scripts/build_extras.py builds the Typora themes in extras/ from the same pieces.)"""

from pathlib import Path

SHARED = Path(__file__).parent / "templates" / "shared"

TOKENS = {
    "font": '"Iowan Old Style", "Palatino Linotype", "URW Palladio L", P052, serif',
    "size": "19px",
    "lh": "1.65",
    "measure": "38rem",
    "indent": "1.5em",
}

# bg/fg/muted/accent/rule: the page. panel: sidebars and the surround behind book pages.
# active/hover: selected and hovered list items. md-char: Typora's markdown punctuation.
PALETTES = {
    "light": {
        "bg": "#faf8f4",
        "fg": "#222",
        "muted": "#888",
        "accent": "#7a3e1d",
        "rule": "#ddd6c8",
        "panel": "#f1ede4",
        "active": "#e4ded0",
        "hover": "rgba(0, 0, 0, 0.06)",
        "md-char": "#b5ada0",
    },
    "dark": {
        "bg": "#1b1a18",
        "fg": "#e6e1d6",
        "muted": "#8a857a",
        "accent": "#d89a6a",
        "rule": "#38352f",
        "panel": "#151412",
        "active": "#2c2a26",
        "hover": "rgba(255, 255, 255, 0.08)",
        "md-char": "#6b665c",
    },
}

THEME_BUTTON = (
    '<button class="tool" id="toggle-theme" title="Toggle light/dark"'
    ' aria-label="Toggle light/dark">'
    '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true">'
    '<circle cx="8" cy="8" r="6.2" fill="none" stroke="currentColor" stroke-width="1.5"/>'
    '<path d="M8 1.8a6.2 6.2 0 0 0 0 12.4z" fill="currentColor"/></svg></button>'
)


def shared(name: str) -> str:
    return (SHARED / name).read_text(encoding="utf-8")


def _decls(values: dict[str, str], indent: str = "  ") -> str:
    return "\n".join(f"{indent}--{k}: {v};" for k, v in values.items())


def vars_css() -> str:
    """:root variables for the HTML build: light by default, dark via the OS or the toggle."""
    dark = _decls(PALETTES["dark"], "    ")
    return (
        f":root {{\n{_decls(TOKENS)}\n{_decls(PALETTES['light'])}\n}}\n"
        f"@media (prefers-color-scheme: dark) {{\n"
        f'  :root:not([data-theme="light"]) {{\n{dark}\n    color-scheme: dark;\n  }}\n}}\n'
        f':root[data-theme="dark"] {{\n{_decls(PALETTES["dark"])}\n  color-scheme: dark;\n}}\n'
        f':root[data-theme="light"] {{ color-scheme: light; }}\n'
    )
