"""Constant values."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Final


__all__ = [
    "ALWAYS_SAFE_CHARS",
    "CHAR_ESCAPE_MAP",
    "RANGE_ESCAPE_CHARS",
    "STRING_LITERAL_ESCAPE_CHARS",
]

_DIGITS: Final[frozenset[str]] = frozenset(map(chr, b"0123456789"))
_ASCIILETTERS: Final[frozenset[str]] = frozenset(
    map(chr, b"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ")
)
_PUNCTUATION: Final[frozenset[str]] = frozenset(map(chr, b"!#$%&'()*+,-./:;<=>?@[]^_`{|}~"))
_SPACE: Final[frozenset[str]] = frozenset(map(chr, b" "))
ALWAYS_SAFE_CHARS: Final[frozenset[str]] = _DIGITS | _ASCIILETTERS | _PUNCTUATION | _SPACE
CHAR_ESCAPE_MAP: Final[dict[str, str]] = {
    "\n": "\\n",
    "\r": "\\r",
    "\t": "\\t",
}
STRING_LITERAL_ESCAPE_CHARS: Final[frozenset[str]] = frozenset(map(chr, b'"\\'))
RANGE_ESCAPE_CHARS: Final[frozenset[str]] = frozenset(map(chr, b"^-[]\\"))
