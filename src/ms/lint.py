"""`ms lint`: report problems, optionally fix quotes."""

from rich.text import Text

from ms.chapters import load
from ms.project import cmd_snapshot
from ms.quotes import fix_quotes
from ms.ui import console, has_warnings, note, ok, reset_warnings


def cmd_lint(args, root):
    """Report straight quotes; with --fix, convert them to curly (after a snapshot)."""
    reset_warnings()
    chapters = [c for c in load(args, root) if not c["missing"]]
    problems = has_warnings()  # check_chapters already warned about anything it found
    changes = []
    for ch in chapters:
        raw = ch["path"].read_text(encoding="utf-8")
        fixed = fix_quotes(raw)
        if fixed != raw:
            n = sum(1 for a, b in zip(raw, fixed, strict=True) if a != b)
            changes.append((ch, fixed, n))
    if not changes:
        ok("no straight quotes found")
        return 1 if problems else 0
    for ch, _, n in changes:
        console.print(
            Text.assemble(
                "  chapter ",
                (str(ch["num"]), "bold"),
                f" ({ch['path'].name}): ",
                (str(n), "yellow"),
                " straight quote(s) to curl",
            )
        )
    if not args.fix:
        note("run `ms lint --fix` to apply; a snapshot is taken first")
        return 1
    cmd_snapshot(args, root)  # chapters are the only copy of your writing; back up first
    for ch, fixed, _ in changes:
        ch["path"].write_text(fixed, encoding="utf-8")
    ok(f"rewrote {len(changes)} chapter file(s)")
    return 0
