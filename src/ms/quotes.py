"""Straight -> curly quote conversion, shared by the docx export and `ms lint`."""

import re

OPENERS = set("([{—–-*“‘")


# words that start with an apostrophe. Capitalised "'Round" or "'Cause" may well open a quotation
ELISIONS = r"(?:[Ee]m|[Tt]il|[Tt]is|[Tt]was|cause|round)\b|n(?=['’])"
ELISION_RE = re.compile(rf"{ELISIONS}|\d")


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


# a fenced code block; an unclosed fence runs to the end of the text
FENCE = r"^[ \t]*(?P<fence>`{3,}|~{3,})(?s:.*?)(?:^[ \t]*(?P=fence)[`~]*[ \t]*$|\Z)"
FENCE_RE = re.compile(FENCE + r"\n?", re.MULTILINE)  # with its newline, for removing

CODE_RE = re.compile(f"{FENCE}|{INLINE_CODE_RE.pattern}", re.MULTILINE)

# markup whose quotes are syntax, not typography
ATTR = r"""\s+[^\s"'=<>`/]+(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s"'=<>`]+))?"""
TITLE = r""""[^"\n]*"|'[^'\n]*'"""
SYNTAX_RE = re.compile(
    "|".join(
        (
            FENCE,
            r"<!--(?s:.*?)-->",
            r"<(?P<raw>script|style)\b(?s:.*?)</(?P=raw)>",
            INLINE_CODE_RE.pattern,
            rf"</?[A-Za-z][A-Za-z0-9-]*(?:{ATTR})*\s*/?>",  # HTML tag
            r"<[A-Za-z][A-Za-z0-9+.-]+:[^\s<>]*>",  # <https://...>
            # (destination "title") of a link or image
            rf"(?<=\])\(\s*(?:<[^<>\n]*>|(?:[^()\s]|\([^()\s]*\))*)(?:\s+(?:{TITLE}))?\s*\)",
            # [label]: destination "title"
            rf"^ {{0,3}}\[[^\]^\n]+\]:[ \t]*\S+(?:[ \t]+(?:{TITLE}|\([^()\n]*\)))?[ \t]*$",
        )
    ),
    re.MULTILINE,
)


def mask(text: str, pattern: re.Pattern[str]) -> str:
    """Overwrite each match with the letter x, keeping the length and the line breaks."""
    return pattern.sub(lambda m: re.sub(r"[^\n]", "x", m.group()), text)


COMMENT_RE = re.compile(
    rf"(?P<code>{FENCE}|{INLINE_CODE_RE.pattern})|(?P<lead>[ \t]*)<!--(?s:.*?)-->", re.MULTILINE
)


def strip_comments(text: str) -> str:
    """The text without HTML comments, except in code. Line breaks are kept, so that line numbers
    still match the file."""

    def blank(m: re.Match[str]) -> str:
        if m["code"]:
            return m.group()
        # the space before goes too, unless the words either side would run together
        lead = "" if m.string[m.end() : m.end() + 1] in ("", " ", "\t", "\n") else m["lead"]
        return lead + "\n" * m.group().count("\n")

    return COMMENT_RE.sub(blank, text)


def curl_elisions(text: str) -> str:
    """Curl just the apostrophes that start a word ('tis, '90s), which markdown's `smarty` takes
    for opening quotes. Code, HTML and link syntax are left alone."""
    out = list(text)
    for m in re.finditer(rf"(?<!\w)'(?={ELISIONS}|\d\ds?\b)", mask(text, SYNTAX_RE)):
        out[m.start()] = "’"
    return "".join(out)


def strip_fences(text: str) -> str:
    """The text without fenced code blocks."""
    return FENCE_RE.sub("", text)


def fix_quotes(text: str) -> str:
    """Curl straight quotes, leaving code, HTML and link syntax alone."""
    masked = list(mask(text, SYNTAX_RE))
    for m in SYNTAX_RE.finditer(text):
        if re.match(r"<[A-Za-z]", m.group()):  # a quote just after an opening tag opens
            masked[m.end() - 1] = "("
    out = list(curl_quotes("".join(masked)))
    for m in SYNTAX_RE.finditer(text):
        out[m.start() : m.end()] = m.group()
    return "".join(out)


def strip_code(text: str) -> str:
    """The text without fenced code blocks, and with each span of code, HTML or link syntax
    replaced by the letter x (so the words around it stay apart), for checks on prose only."""
    return SYNTAX_RE.sub("x", strip_fences(text))
