"""Type aliases for components."""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from grammatica.base import Component

if sys.version_info >= (3, 12):
    from typing import TypeAliasType
else:
    from typing_extensions import TypeAliasType

if TYPE_CHECKING:
    from collections.abc import Hashable


__all__ = [
    "GrammaticaComposite",
    "GrammaticaObjectKey",
    "GrammaticaValue",
    "PyComposite",
    "PyScalar",
    "PyValue",
]

PyValue = TypeAliasType("PyValue", "PyScalar | PyComposite")
PyScalar = TypeAliasType("PyScalar", "bool | int | float | complex | str | bytes | None")
PyComposite = TypeAliasType(
    "PyComposite",
    "bytearray | list[PyValue] | tuple[PyValue, ...] | set[Hashable] | frozenset[Hashable] | dict[Hashable, PyValue]",
)

GrammaticaValue = TypeAliasType("GrammaticaValue", "PyValue | GrammaticaComposite | Component")
GrammaticaObjectKey = TypeAliasType("GrammaticaObjectKey", "Hashable | Component")
GrammaticaComposite = TypeAliasType(
    "GrammaticaComposite",
    (
        bytearray
        | list[GrammaticaValue]
        | tuple[GrammaticaValue, ...]
        | set[GrammaticaObjectKey]
        | frozenset[GrammaticaObjectKey]
        | dict[GrammaticaObjectKey, GrammaticaValue]
    ),
)
