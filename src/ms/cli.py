"""Assemble a document from numbered markdown chapters.

Usage: ms <command> [options]

  ms build [OUTPUT...]   write outputs: md, html, stats, outline, notes, docx (or `all`),
                         named after the book: <name>.md, <name>.html, ...
                         With none given, builds the `outputs` list from ms.toml
                         (default: md html stats).
  ms watch [OUTPUT...]   build, then rebuild on every change and serve the HTML
                         with live reload (default output: html).
  ms lint [--fix]        report straight quotes and other problems; exits 1 if any.
                         --fix curls quotes in the chapter files (snapshots first).
  ms snapshot            zip the current project state into snapshots/
  ms clean               delete the output directory
  ms init                scaffold ms.toml and chapters/ in the current directory

Chapter files are named like 1-foo.md, 2-bar.md, 4-baz.md. Numbers may be
missing; each run of gaps becomes one placeholder chapter ("Chapters 5–8"). A chapter
may start with a `---` YAML frontmatter block; `summary:` is shown in the outline output
and nothing in it reaches the outputs. `hidden: true` leaves the file out of the book.

Short pages (a dedication, about the author) go in front/ and back/, named the same way,
with an optional `type: dedication` or `type: epigraph` (plus `by:`) in the frontmatter.
Other pages with a `# ` heading are listed in the contents.
A note to yourself is a `> [!TODO]` block (any type). It stays out of every output unless
you pass --notes, and `ms build notes` lists them all.
Source files are only ever modified by
`ms lint --fix`.

Run `ms <command>` from the book's directory (or pass --root). Options live in
ms.toml; command-line flags override it.
"""

import argparse
import sys
from importlib.metadata import version
from pathlib import Path

from ms.config import resolve
from ms.lint import cmd_lint
from ms.outputs import cmd_build
from ms.project import cmd_clean, cmd_init, cmd_snapshot
from ms.serve import cmd_watch
from ms.ui import BuildError, fail


def main():
    ap = argparse.ArgumentParser(
        prog="ms", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--version", action="version", version=f"ms {version('ms-manuscript')}")
    ap.add_argument("--root", default=".", help="project directory (default: current)")
    ap.add_argument(
        "--config", default="ms.toml", help="config file, relative to root (default: ms.toml)"
    )
    # every option below falls back to ms.toml, then to the built-in default
    ap.add_argument("--chapters", help="chapters subdirectory")
    ap.add_argument("--out", help="output directory (default: build)")
    sub = ap.add_subparsers(dest="cmd", metavar="<command>")

    outputs_help = "outputs to make: md, html, stats, outline, notes, docx, or all"

    p = sub.add_parser("build", help="write outputs (default: md html stats)")
    p.add_argument("targets", nargs="*", metavar="output", help=outputs_help)
    p.set_defaults(fn=cmd_build)
    builders = [p]

    p = sub.add_parser("watch", help="rebuild on every change and serve the HTML with live reload")
    p.add_argument("targets", nargs="*", metavar="output", help=outputs_help + " (default: html)")
    p.add_argument(
        "--interval", type=float, default=0.5, help="seconds between checks (default 0.5)"
    )
    p.add_argument(
        "--port",
        type=int,
        default=8000,
        help="preview server port (default 8000; next free one if busy)",
    )
    p.add_argument("--open", action="store_true", help="open the preview in your browser")

    builders.append(p)
    for builder in builders:
        builder.add_argument(
            "--matter",
            dest="docx_matter",
            action="store_true",
            default=None,  # fall back to ms.toml
            help="include front and back matter in the docx",
        )
        builder.add_argument(
            "--notes",
            action="store_true",
            default=None,  # fall back to ms.toml
            help="show writer's notes in html, md and docx",
        )

    p = sub.add_parser("lint", help="report straight quotes and other problems; exits 1 if any")
    p.add_argument(
        "--fix", action="store_true", help="curl quotes in the chapter files (snapshots first)"
    )
    p.set_defaults(fn=cmd_lint)

    p = sub.add_parser("snapshot", help="timestamped zip of the project source")
    p.set_defaults(fn=cmd_snapshot)

    p = sub.add_parser("clean", help="delete the output directory")
    p.set_defaults(fn=cmd_clean)

    p = sub.add_parser("init", help="scaffold ms.toml and chapters/ here")
    p.set_defaults(fn=cmd_init)

    args = ap.parse_args()
    if not args.cmd:
        ap.print_help()
        return
    root = Path(args.root).resolve()
    raw = vars(args).copy()  # CLI values only (None where not given); config is merged in resolve()
    try:
        args = resolve(raw, root)
        if args.cmd == "watch":
            cmd_watch(args, root, raw)
        else:
            status = args.fn(args, root)
            if status:
                sys.exit(status)
    except BuildError as e:
        fail(str(e))
        sys.exit(1)


if __name__ == "__main__":
    main()
