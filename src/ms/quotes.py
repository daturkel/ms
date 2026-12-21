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


INLINE_CODE_RE = re.compile(r"`[^`\n]+`")


def curl_outside_code(line: str) -> str:
    """curl_quotes, except inside `inline code`. Code spans are masked with letters so the
    quotes around them still see the right context, then put back untouched."""
    spans = [m.span() for m in INLINE_CODE_RE.finditer(line)]
    if not spans:
        return curl_quotes(line)
    masked = list(line)
    for a, b in spans:
        masked[a:b] = "x" * (b - a)
    out = list(curl_quotes("".join(masked)))
    for a, b in spans:
        out[a:b] = line[a:b]
    return "".join(out)


def smarten(s: str) -> str:
    """Straight quotes -> curly, `---` -> em dash, `--` -> en dash (as in the HTML output),
    leaving `inline code` spans untouched."""
    parts = INLINE_CODE_RE.split(s)  # prose between the code spans
    spans = INLINE_CODE_RE.findall(s)
    dashed = [p.replace("---", "—").replace("--", "–") for p in parts]
    joined = dashed[0] + "".join(span + rest for span, rest in zip(spans, dashed[1:], strict=True))
    return curl_outside_code(joined)


def fix_quotes(text: str) -> str:
    """Curl straight quotes line by line, leaving code (fenced blocks and `inline spans`) alone."""
    out, in_fence = [], False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        out.append(line if in_fence else curl_outside_code(line))
    return "\n".join(out)


def strip_code(text: str) -> str:
    """The text without fenced code blocks, and with each `inline code` span replaced by the
    letter x (so the words around it stay apart), for checks on prose only."""
    out, in_fence = [], False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        elif not in_fence:
            out.append(INLINE_CODE_RE.sub("x", line))
    return "\n".join(out)
