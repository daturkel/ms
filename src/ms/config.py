"""ms.toml + command-line options -> one settings namespace, and output file naming."""

import argparse
import re
import tomllib
from pathlib import Path
from typing import Any

from ms.ui import BuildError

TEMPLATES_DIR = Path(__file__).parent / "templates"
TEMPLATES = ("chapters", "scroll", "book")  # bundled; anything else is a path


DEFAULTS: dict[str, Any] = {
    "title": "Untitled",
    "author": "",
    "chapters": "chapters",
    "out": "build",
    "snapshots": "snapshots",
    "outputs": ["md", "html", "stats"],  # what a bare `ms build` produces
    "template": "chapters",  # chapters | scroll | book, or a path to your own HTML template
    "name": "",  # base name of every output file; default: slug of the title
    # manuscript export
    "byline": "",  # name on the title page byline; defaults to author (set for a pen name)
    "surname": "",  # page header; defaults to last word of byline
    "short_title": "",  # page header; defaults to title
    "docx_matter": False,  # put front and back matter in the manuscript
    "notes": False,  # show writer's notes in html, md and docx
    "address": [],  # list of lines (or one string)
    "email": "",
    "phone": "",
}


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "untitled"


def output_path(args: argparse.Namespace, root: Path, ext: str, suffix: str = "") -> Path:
    """build/<name><suffix>.<ext>, where <name> is `name` from ms.toml or a slug of the title."""
    return root / args.out / f"{args.name or slug(args.title)}{suffix}.{ext}"


def template_file(args: argparse.Namespace, root: Path) -> Path:
    """A bundled template by name, otherwise a path relative to the project."""
    if args.template in TEMPLATES:
        return TEMPLATES_DIR / f"{args.template}.html"
    return root / args.template


def resolve(raw: dict[str, Any], root: Path) -> argparse.Namespace:
    """Merge command-line values over ms.toml over built-in defaults."""
    args = argparse.Namespace(**raw)
    cfg: dict[str, Any] = {}
    cfg_path = root / args.config
    if cfg_path.exists():
        try:
            with open(cfg_path, "rb") as f:
                cfg = tomllib.load(f)
        except tomllib.TOMLDecodeError as e:
            raise BuildError(f"{cfg_path.name}: {e}") from e
        unknown = set(cfg) - set(DEFAULTS)
        if unknown:
            raise BuildError(f"unknown key(s) in {cfg_path.name}: {', '.join(sorted(unknown))}")
    for key, default in DEFAULTS.items():
        if getattr(args, key, None) is None:
            setattr(args, key, cfg.get(key, default))
    return args
