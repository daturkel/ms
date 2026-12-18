"""Optional YAML frontmatter at the top of a chapter file.

    ---
    summary: Ines finds the lighthouse key and the first locked door.
    pov: Ines
    ---
    # The Lighthouse

Only a `---` block on the very first line counts, and only if it parses as a YAML mapping, so
a chapter that opens with a scene break is left alone. Everything but the body is ignored by
every output; `ms outline` shows the `summary`.
"""

import re
from typing import Any

import yaml

FRONTMATTER_RE = re.compile(r"\A---[ \t]*\r?\n(.*?\r?\n)?---[ \t]*(?:\r?\n|\Z)", re.DOTALL)


def split_frontmatter(raw: str) -> tuple[str, str, dict[str, Any]]:
    """Split a chapter file into (frontmatter block as written, body, parsed metadata).

    The block is "" and the metadata empty when there is no frontmatter. Raises
    `yaml.YAMLError` if the block is not valid YAML."""
    m = FRONTMATTER_RE.match(raw)
    if not m:
        return "", raw, {}
    loaded = yaml.safe_load(m.group(1) or "")
    if loaded is None:
        loaded = {}
    if not isinstance(loaded, dict):  # prose between two scene breaks, not metadata
        return "", raw, {}
    return m.group(0), raw[m.end() :], {str(k): v for k, v in loaded.items()}
