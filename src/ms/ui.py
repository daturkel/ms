"""Terminal output helpers and the project's error type."""

from datetime import datetime

from rich.console import Console
from rich.text import Text

console = Console(highlight=False)


errconsole = Console(stderr=True, highlight=False)


def clock(when: datetime, seconds: bool = False) -> str:
    """12-hour time such as "6:32 PM" (or "6:32:05 PM"). Built by hand: `%p` follows the locale
    and `%-I` doesn't work everywhere."""
    suffix = "AM" if when.hour < 12 else "PM"
    hms = f"{when.hour % 12 or 12}:{when:%M}" + (f":{when:%S}" if seconds else "")
    return f"{hms} {suffix}"


def timestamp(when: datetime) -> str:
    """Date and 12-hour time, as printed in the outputs: "2026-12-18 6:32 PM"."""
    return f"{when:%Y-%m-%d} {clock(when)}"


class BuildError(Exception):
    """A fatal problem with the project (bad config, no chapters, ...)."""


# Text.assemble keeps file names and [1, 2, 3] lists from being read as rich markup.
def ok(msg: str):
    console.print(Text.assemble(("✓ ", "bold green"), msg))


def note(msg: str):
    console.print(Text(msg, style="dim"))


_seen_warnings: set[str] = set()


def has_warnings() -> bool:
    return bool(_seen_warnings)


def reset_warnings():
    _seen_warnings.clear()


def warn(msg: str):
    if msg in _seen_warnings:  # `build` loads the chapters once per output
        return
    _seen_warnings.add(msg)
    errconsole.print(Text.assemble(("warning ", "bold yellow"), msg))


def fail(msg: str):
    errconsole.print(Text.assemble(("error ", "bold red"), msg))


def count(n: int, noun: str) -> str:
    """ "1 page", "0 pages", "1,200 words"."""
    return f"{n:,} {noun}{'' if n == 1 else 's'}"
