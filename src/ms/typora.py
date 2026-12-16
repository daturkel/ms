"""`ms typora`: generate Typora themes from the same styling the HTML templates use."""

from pathlib import Path

from ms.config import slug
from ms.theme import typora_css
from ms.ui import BuildError, note, ok

DEFAULT_DIR = Path.home() / "Library" / "Application Support" / "abnerworks.Typora" / "themes"


def cmd_typora(args, root):
    """Write <name>.css and <name>-dark.css, where Typora looks for themes."""
    dest = Path(args.to).expanduser() if args.to else DEFAULT_DIR
    if not dest.is_dir():
        raise BuildError(f"Typora's theme folder not found at {dest}; pass --to DIR")
    name = args.name or slug(args.title)
    for mode, file in (("light", f"{name}.css"), ("dark", f"{name}-dark.css")):
        (dest / file).write_text(typora_css(mode), encoding="utf-8")
        ok(f"wrote {dest / file}")
    note("restart Typora (or switch themes and back), then pick the theme from the Themes menu")
