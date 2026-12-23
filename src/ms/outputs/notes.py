"""Every writer's note in the book, as a to-do list."""

from argparse import Namespace
from pathlib import Path

from ms.chapters import Chapter, load
from ms.config import output_path
from ms.matter import Page, load_pages, shown_name
from ms.notes import find_notes
from ms.outputs.common import report


def entries(raw: str, line_offset: int) -> list[str]:
    out = []
    for note in find_notes(raw):
        line = line_offset + note["start"] + 1
        body = note["body"].replace("\n", "\n  ")
        out.append(f"- **{note['type']}** (line {line}): {body}")
    return out


def build_notes(args: Namespace, root: Path) -> str:
    """Notes grouped by file, in book order. Hidden files are included."""
    chapters = load(args, root)
    files: list[tuple[str, Chapter | Page]] = []
    files += [(shown_name(p), p) for p in load_pages(root, "front")]
    files += [(f"{c['num']}. {c['label']} ({c['path'].name})", c) for c in chapters if c["path"]]
    files += [(shown_name(p), p) for p in load_pages(root, "back")]

    parts = [f"# {args.title}: notes"]
    for name, item in files:
        if found := entries(item["raw"], item["line_offset"]):
            hidden = " (hidden)" if item["hidden"] else ""
            parts.append(f"## {name}{hidden}\n\n" + "\n".join(found))
    if len(parts) == 1:
        parts.append("No notes.")
    return "\n\n".join(parts) + "\n"


def cmd_notes(args: Namespace, root: Path):
    out = output_path(args, root, "md", "-notes")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build_notes(args, root), encoding="utf-8")
    report(load(args, root), out)
