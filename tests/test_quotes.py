import pytest

from ms import quotes
from ms.outputs.blocks import to_blocks


@pytest.mark.parametrize(
    "raw, expected",
    [
        ('"Hello," she said.', "“Hello,” she said."),
        ('"I thought—" he began.', "“I thought—” he began."),
        ('He said—"Stop."', "He said—“Stop.”"),
        ("It's the '90s, don't 'em me.", "It’s the ’90s, don’t ’em me."),
        ("rock 'n' roll", "rock ’n’ roll"),
        ("She said, 'He said \"no\".'", "She said, ‘He said “no”.’"),
        ('> "Quoted"', "> “Quoted”"),
        ('*"italic"* and "end"', "*“italic”* and “end”"),
    ],
)
def test_curl_quotes(raw: str, expected: str):
    assert quotes.curl_quotes(raw) == expected


def test_fix_quotes_leaves_inline_code_alone():
    fixed = quotes.fix_quotes('She said "use `ms build "x"` now" and left.\n```\n"fenced"\n```')
    assert fixed == 'She said “use `ms build "x"` now” and left.\n```\n"fenced"\n```'


def test_strip_code_removes_fences_and_spans():
    text = 'Say "hi" `a  "b"`\n```\nx  "y"\n```\nend'
    assert quotes.strip_code(text) == 'Say "hi" x\nend'


def test_manuscript_typography_leaves_code_spans_alone():
    raw = 'He said "run `ms --fix "x"` now"--then left---fast.'
    text = "".join(r.text for r in to_blocks(raw)[0][0].runs)
    assert text == 'He said “run ms --fix "x" now”–then left—fast.'
