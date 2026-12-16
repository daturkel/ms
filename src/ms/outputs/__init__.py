"""The output formats, and `ms build`."""

from ms.outputs.docx import cmd_docx
from ms.outputs.html import cmd_html
from ms.outputs.md import cmd_md
from ms.outputs.stats import cmd_stats
from ms.ui import BuildError

OUTPUTS = {"md": cmd_md, "html": cmd_html, "stats": cmd_stats, "docx": cmd_docx}


def pick_outputs(requested, configured) -> list[str]:
    """Validate output names; `all` means every output. Order follows OUTPUTS."""
    names = list(requested or configured)
    if "all" in names:
        return list(OUTPUTS)
    unknown = [n for n in names if n not in OUTPUTS]
    if unknown:
        raise BuildError(f"unknown output(s) {unknown}; choose from {[*OUTPUTS, 'all']}")
    return [n for n in OUTPUTS if n in names]


def build_outputs(args, root, names) -> None:
    for name in names:
        OUTPUTS[name](args, root)


def cmd_build(args, root):
    build_outputs(args, root, pick_outputs(args.targets, args.outputs))
