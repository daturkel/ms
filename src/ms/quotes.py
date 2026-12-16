"""Straight -> curly quote conversion, shared by the docx export and `ms lint`."""

import re

OPENERS = set("([{—–-*“‘")


ELISION_RE = re.compile(r"(?:em|til|tis|twas|cause|round)\b|n(?=['’])|\d")


def curl_quotes(s: str) -> str:
    """Convert straight quotes to curly, deciding direction from context.

    A quote opens when it follows the start of text, whitespace or an opening
    bracket/dash/asterisk AND is followed by a non-space; otherwise it closes.
    So `"I thought—"` closes, while `—"Hello` opens. An apostrophe inside a word
    (don't) or before a known elision ('em, 'til, '90s) is always ’."""
    out = []
    for i, ch in enumerate(s):
        if ch not in "\"'":
            out.append(ch)
            continue
        prev = s[i - 1] if i else ""
        nxt = s[i + 1] if i + 1 < len(s) else ""
        opening = (
            (not prev or prev.isspace() or prev in OPENERS) and bool(nxt) and not nxt.isspace()
        )
        if ch == '"':
            out.append("“" if opening else "”")
        elif prev.isalnum():
            out.append("’")
        elif opening and not ELISION_RE.match(s[i + 1 :]):
            out.append("‘")
        else:
            out.append("’")
    return "".join(out)


def smarten(s: str) -> str:
    """Straight quotes -> curly, -- -> em dash."""
    return curl_quotes(s.replace("--", "—"))


def fix_quotes(text: str) -> str:
    """Curl straight quotes line by line, leaving fenced code blocks alone."""
    out, in_fence = [], False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        out.append(line if in_fence else curl_quotes(line))
    return "\n".join(out)
