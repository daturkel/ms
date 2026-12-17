import pytest

from ms import quotes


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
