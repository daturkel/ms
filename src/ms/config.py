"""ms.toml + command-line options -> one settings namespace, and output file naming."""

import argparse
import re
import tomllib
from pathlib import Path

from ms.ui import BuildError, warn

BUNDLED_TEMPLATE = Path(__file__).parent / "templates" / "default.html"


DEFAULTS = {
    "title": "Untitled",
    "author": "",
    "chapters": "chapters",
    "out": "build",
    "snapshots": "snapshots",
    "outputs": ["md", "html", "stats"],   # what a bare `ms build` produces
    "template": None,   # None = the bundled default; set a path to use your own
    "start": 1,
    "pad_to": None,
    "name": "",   # base name of every output file; default: slug of the title
    # manuscript export
    "byline": "",        # name on the title page byline; defaults to author (set for a pen name)
    "surname": "",       # page header; defaults to last word of byline
    "short_title": "",   # page header; defaults to title
    "address": [],       # list of lines (or one string)
    "email": "",
    "phone": "",
}


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "book"


def output_path(args, root: Path, ext: str, suffix: str = "") -> Path:
    """build/<name><suffix>.<ext>, where <name> is `name` from ms.toml or a slug of the title."""
    return root / args.out / f"{args.name or slug(args.title)}{suffix}.{ext}"


def template_file(args, root: Path) -> Path:
    """The project's own template if ms.toml names one, else the bundled default."""
    return root / args.template if args.template else BUNDLED_TEMPLATE


def resolve(raw: dict, root: Path) -> argparse.Namespace:
    """Merge command-line values over ms.toml over built-in defaults."""
    args = argparse.Namespace(**raw)
    cfg = {}
    cfg_path = root / args.config
    if not cfg_path.exists() and args.config == "ms.toml" and (root / "book.toml").exists():
        warn("found book.toml but no ms.toml; rename it to ms.toml (the default config name)")
    if cfg_path.exists():
        try:
            with open(cfg_path, "rb") as f:
                cfg = tomllib.load(f)
        except tomllib.TOMLDecodeError as e:
            raise BuildError(f"{cfg_path.name}: {e}")
        unknown = set(cfg) - set(DEFAULTS)
        if unknown:
            raise BuildError(f"unknown key(s) in {cfg_path.name}: {', '.join(sorted(unknown))}")
    for key, default in DEFAULTS.items():
        if getattr(args, key, None) is None:
            setattr(args, key, cfg.get(key, default))
    return args
