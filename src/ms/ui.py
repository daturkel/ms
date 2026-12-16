"""Terminal output helpers and the project's error type."""

from rich.console import Console
from rich.text import Text

console = Console(highlight=False)


errconsole = Console(stderr=True, highlight=False)


class BuildError(Exception):
    """A fatal problem with the project (bad config, no chapters, ...)."""


# Text.assemble keeps file names and [1, 2, 3] lists from being read as rich markup.
def ok(msg: str) -> None:
    console.print(Text.assemble(("✓ ", "bold green"), msg))


def note(msg: str) -> None:
    console.print(Text(msg, style="dim"))


_seen_warnings: set[str] = set()


def has_warnings() -> bool:
    return bool(_seen_warnings)


def reset_warnings() -> None:
    _seen_warnings.clear()


def warn(msg: str) -> None:
    if msg in _seen_warnings:   # `build` loads the chapters once per output
        return
    _seen_warnings.add(msg)
    errconsole.print(Text.assemble(("warning ", "bold yellow"), msg))


def fail(msg: str) -> None:
    errconsole.print(Text.assemble(("error ", "bold red"), msg))
