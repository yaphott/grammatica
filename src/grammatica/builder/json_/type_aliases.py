"""Type aliases for compositions that construct a grammar to match a JSON null."""

from __future__ import annotations

import sys

from grammatica.builder.base import Composition
from grammatica.grammar.base import Grammar

if sys.version_info >= (3, 12):
    from typing import TypeAliasType
else:
    from typing_extensions import TypeAliasType


__all__ = [
    "JSONArrayLike",
    "JSONItemLike",
    "JSONObjectLike",
    "JSONPrimitive",
]


JSONPrimitive = TypeAliasType(
    "JSONPrimitive",
    str | int | float | bool | None,
)
JSONObjectLike = TypeAliasType(
    "JSONObjectLike",
    dict["JSONItemLike", "JSONItemLike"],
)
JSONArrayLike = TypeAliasType(
    "JSONArrayLike",
    list["JSONItemLike"],
)
JSONItemLike = TypeAliasType(
    "JSONItemLike",
    JSONObjectLike | JSONArrayLike | JSONPrimitive | Grammar | Composition,
)
