"""Project housekeeping: init, snapshot, clean."""

import shutil
import zipfile
from argparse import Namespace
from datetime import datetime
from pathlib import Path

from ms.config import TEMPLATES
from ms.matter import SECTIONS
from ms.ui import BuildError, count, note, ok


def cmd_clean(args: Namespace, root: Path):
    out = root / args.out
    target = out.resolve()
    sources = [(root / p).resolve() for p in (args.chapters, *SECTIONS, args.snapshots, ".git")]
    keep = [root.resolve(), (root / args.config).resolve(), *sources]
    if args.template not in TEMPLATES:
        keep.append((root / args.template).resolve())
    # `out` is deleted whole, so it must not hold, or sit inside, anything you wrote
    if any(k.is_relative_to(target) for k in keep) or any(
        target.is_relative_to(s) for s in sources
    ):
        raise BuildError(f'not deleting out = "{args.out}": it overlaps your project files')
    if out.is_dir():
        shutil.rmtree(out)
        ok(f"removed {args.out}/")
    else:
        note(f"nothing to clean ({args.out}/ does not exist)")


INIT_TOML = """# ms settings. Command-line flags override these. See `ms --help`.

title  = "{title}"
author = ""

# chapters  = "chapters"     # directory containing 1-foo.md, 2-bar.md, ...
# template  = "chapters"    # chapters | scroll | book, or a path to your own template
# out       = "build"        # output directory
# name      = ""             # base name of the output files; default: slug of the title
# outputs   = ["md", "html", "stats"]   # what a bare `ms build` makes (also: outline, docx)
# snapshots = "snapshots"    # snapshot zips go here
# docx_matter = false        # put front/ and back/ pages in the manuscript
# notes       = false        # show your `> [!TODO]` notes in html, md and docx

# Manuscript (.docx) title page and running header:
# address     = ["123 Main St", "City, ST 12345"]
# email       = "you@example.com"
# phone       = "555-555-5555"
# byline      = "Pen Name"     # defaults to author
# surname     = ""             # page header; defaults to last word of byline/author
# short_title = ""             # page header; defaults to title
"""


def cmd_init(args: Namespace, root: Path):
    """Scaffold ms.toml and chapters/ in the project directory."""
    toml_path = root / args.config
    if toml_path.exists():
        raise BuildError(f"{toml_path.name} already exists in {root}")
    title = root.name.replace("-", " ").replace("_", " ").title().replace('"', '\\"')
    toml_path.write_text(INIT_TOML.format(title=title), encoding="utf-8")
    chapters = root / args.chapters
    chapters.mkdir(exist_ok=True)
    first = chapters / "1-first-chapter.md"
    if not first.exists():
        first.write_text("# First chapter\n\n", encoding="utf-8")
    for section in SECTIONS:  # left empty: a placeholder page would end up in the book
        (root / section).mkdir(exist_ok=True)
    ok(f"created {toml_path.name} and {args.chapters}/1-first-chapter.md")
    note("front/ and back/ are for pages like a dedication or about the author (optional)")
    note("next: write something, then run `ms build` (or `ms watch`)")


def cmd_snapshot(args: Namespace, root: Path):
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    snap_dir = root / args.snapshots
    snap_dir.mkdir(parents=True, exist_ok=True)
    out = snap_dir / f"snapshot-{stamp}.zip"
    skip_dirs = [(root / d).resolve() for d in (args.out, args.snapshots, ".git", "__pycache__")]
    files = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(root.rglob("*")):
            if p.is_dir() or any(p.resolve().is_relative_to(d) for d in skip_dirs):
                continue
            rel = p.relative_to(root)
            z.write(p, rel.as_posix())
            files += 1
    ok(f"snapshot {out.relative_to(root)} ({count(files, 'file')})")
