"""Type aliases for compositions and rule builders that construct a grammar to match a JSON value."""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

if sys.version_info >= (3, 12):
    from typing import TypeAliasType
else:
    from typing_extensions import TypeAliasType

if TYPE_CHECKING:
    from grammatica.builder.base import Composition
    from grammatica.grammar.base import Grammar


__all__ = [
    "JSONArrayLike",
    "JSONItemLike",
    "JSONKeyLike",
    "JSONObjectLike",
    "JSONPrimitive",
]


JSONItemLike = TypeAliasType(
    "JSONItemLike",
    "JSONObjectLike | JSONArrayLike | JSONPrimitive | Grammar | Composition",
)
JSONPrimitive = TypeAliasType(
    "JSONPrimitive",
    str | bool | int | float | None,
)
JSONKeyLike = TypeAliasType("JSONKeyLike", "str | Grammar | Composition")
JSONObjectLike = TypeAliasType("JSONObjectLike", dict[JSONKeyLike, JSONItemLike])
JSONArrayLike = TypeAliasType("JSONArrayLike", list[JSONItemLike])
