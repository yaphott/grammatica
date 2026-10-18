"""Constant values."""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Final


__all__ = [
    "BASE_RESERVED_SYMBOLS",
    "ROOT_SYMBOL",
]


ROOT_SYMBOL: Final[str] = "root"
BASE_RESERVED_SYMBOLS: Final[frozenset[str]] = frozenset({
    ROOT_SYMBOL,
})
