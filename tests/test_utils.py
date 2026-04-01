import pytest

from grammatica.utils import escape_char


@pytest.mark.parametrize(
    ("char", "expected"),
    [
        ("a", "\\x61"),
        ("A", "\\x41"),
        ("0", "\\x30"),
        ("\n", "\\x0A"),
        ("€", "\\x20AC"),
        ("😀", "\\x1F600"),
    ],
)
def test_escape_char(char: str, expected: str) -> None:
    assert escape_char(char) == expected
