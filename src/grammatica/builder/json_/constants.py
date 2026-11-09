"""Constant values."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Final


__all__ = [
    "CHAR_ENCODE_MAP",
    "ITEM_WS_SYMBOL",
    "JSON_RESERVED_SYMBOLS",
    "KEY_WS_SYMBOL",
    "PRINTABLE_CHARS",
]


PRINTABLE_CHARS: Final[frozenset[str]] = frozenset(map(chr, range(32, 127)))
CHAR_ENCODE_MAP: Final[dict[str, str]] = {
    "\\": "\\\\",
    '"': '\\"',
    "\b": "\\b",
    "\f": "\\f",
    "\n": "\\n",
    "\r": "\\r",
    "\t": "\\t",
} | {chr(i): f"\\u{i:04x}" for i in range(0x20)}

ITEM_WS_SYMBOL: Final[str] = "item-ws"
KEY_WS_SYMBOL: Final[str] = "key-ws"
JSON_RESERVED_SYMBOLS: Final[frozenset[str]] = frozenset({ITEM_WS_SYMBOL, KEY_WS_SYMBOL})
