"""The output formats, and `ms build`."""

from argparse import Namespace
from collections.abc import Callable, Iterable
from pathlib import Path

from ms.outputs.common import reset_report
from ms.outputs.docx import cmd_docx
from ms.outputs.html import cmd_html
from ms.outputs.md import cmd_md
from ms.outputs.notes import cmd_notes
from ms.outputs.outline import cmd_outline
from ms.outputs.stats import cmd_stats
from ms.ui import BuildError

OUTPUTS: dict[str, Callable[[Namespace, Path], None]] = {
    "md": cmd_md,
    "html": cmd_html,
    "stats": cmd_stats,
    "outline": cmd_outline,
    "notes": cmd_notes,
    "docx": cmd_docx,
}


def pick_outputs(requested: Iterable[str] | None, configured: Iterable[str]) -> list[str]:
    """Validate output names; `all` means every output. Order follows OUTPUTS."""
    names = list(requested or configured)
    if "all" in names:
        return list(OUTPUTS)
    unknown = [n for n in names if n not in OUTPUTS]
    if unknown:
        raise BuildError(f"unknown output(s) {unknown}; choose from {[*OUTPUTS, 'all']}")
    return [n for n in OUTPUTS if n in names]


def build_outputs(args: Namespace, root: Path, names: Iterable[str]):
    reset_report()
    for name in names:
        OUTPUTS[name](args, root)


def cmd_build(args: Namespace, root: Path):
    build_outputs(args, root, pick_outputs(args.targets, args.outputs))
