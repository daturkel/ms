"""`ms lint`: report problems, optionally fix quotes."""

from argparse import Namespace
from pathlib import Path

from rich.text import Text

from ms.chapters import load
from ms.frontmatter import split_frontmatter
from ms.matter import SECTIONS, load_pages, shown_name
from ms.project import cmd_snapshot
from ms.quotes import fix_quotes
from ms.ui import console, has_warnings, note, ok, reset_warnings


def cmd_lint(args: Namespace, root: Path) -> int:
    """Report straight quotes; with --fix, convert them to curly (after a snapshot)."""
    reset_warnings()
    files = [
        (f"chapter {c['num']} ({c['path'].name})", c["path"])
        for c in load(args, root)
        if c["path"] is not None
    ]
    files += [(shown_name(p), p["path"]) for s in SECTIONS for p in load_pages(root, s)]
    problems = has_warnings()  # check_chapters already warned about anything it found
    changes: list[tuple[str, Path, str, int]] = []  # name, file, fixed text, count
    for name, path in files:
        raw = path.read_text(encoding="utf-8")
        head, body, _ = split_frontmatter(raw)  # never touch the YAML: curly quotes would break it
        fixed_body = fix_quotes(body)
        if fixed_body != body:
            n = sum(1 for a, b in zip(body, fixed_body, strict=True) if a != b)
            changes.append((name, path, head + fixed_body, n))
    if not changes:
        ok("no straight quotes found")
        return 1 if problems else 0
    for name, _, _, n in changes:
        console.print(
            Text.assemble(
                "  ",
                (name, "bold"),
                ": ",
                (str(n), "yellow"),
                " straight quote(s) to curl",
            )
        )
    if not args.fix:
        note("run `ms lint --fix` to apply; a snapshot is taken first")
        return 1
    cmd_snapshot(args, root)  # chapters are the only copy of your writing; back up first
    for _, path, fixed, _ in changes:
        path.write_text(fixed, encoding="utf-8")
    ok(f"rewrote {len(changes)} file(s)")
    return 0
