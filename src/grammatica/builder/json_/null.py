"""Classes and utilities for compositions that construct a grammar to match a JSON null."""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING, cast

from grammatica.builder.json_.base import JSONComposition
from grammatica.grammar.string import String

if sys.version_info >= (3, 11):
    from typing import Self
else:
    from typing_extensions import Self

if TYPE_CHECKING:
    from typing import Any


class JSONNullLiteral(JSONComposition):
    """Composition that constructs a grammar to match a JSON null literal."""

    __slots__: tuple[str, ...] = ()

    def __init__(self) -> None:
        super().__init__()

    def attrs_dict(self) -> dict[str, Any]:
        """Return instance attributes of the composition.

        Returns:
            dict[str, Any]: Dictionary of attribute names and values.
        """
        return super().attrs_dict()

    def grammar(self) -> String:
        """Construct a grammar for the composition.

        Returns:
            Grammar: Grammar for the composition.

        Examples:
            Create a composition and construct a grammar that matches a JSON ``null`` value

            >>> from grammatica.builder.json_ import JSONNullLiteral
            >>> comp = JSONNullLiteral()
            >>> g = comp.grammar()
            >>> g
            String(value='null')
        """
        return String("null")

    def copy(self, *, memo: dict[int, Any] | None = None) -> Self:
        """Create a copy of the composition.

        Args:
            memo (dict[int, Any] | None, optional): Identity map to handle
                shared and circular references. Defaults to None.

        Returns:
            JSONNullLiteral: Copy of the composition.
        """
        memo = memo or {}
        self_id = id(self)
        if self_id not in memo:
            cls: type[Self] = type(self)
            memo[self_id] = cls()
        return cast("Self", memo[self_id])
