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
    "JSONComposite",
    "JSONObjectKey",
    "JSONScalar",
    "JSONValue",
]

JSONValue = TypeAliasType("JSONValue", "JSONScalar | JSONComposite")
JSONScalar = TypeAliasType(
    "JSONScalar",
    "str | bool | int | float | None | Grammar | Composition",
)
JSONObjectKey = TypeAliasType("JSONObjectKey", "str | Grammar | Composition")
JSONComposite = TypeAliasType(
    "JSONComposite",
    "list[JSONValue] | dict[JSONObjectKey, JSONValue]",
)
