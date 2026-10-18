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
    from collections.abc import Hashable
    from typing import Any, ClassVar

    from grammatica.builder.json_.type_aliases import JSONNullLiteralGrammar


class JSONNullLiteral(JSONComposition):
    """Composition that constructs a grammar to match a JSON null literal.

    Note:
        The constructor returns a singleton instance of ``JSONNullLiteral``.
    """

    _instance: ClassVar[Self | None] = None
    __slots__: tuple[str, ...] = ()

    def __new__(cls: type[Self]) -> Self:  # noqa: D102
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @classmethod
    def instance(cls) -> Self | None:
        """Return the singleton instance.

        Returns:
            JSONNullLiteral | None: Singleton instance, or None if not instantiated.
        """
        return cls._instance

    def __init__(self) -> None:
        super().__init__()

    def attrs_dict(self) -> dict[str, Any]:
        """Return instance attributes of the composition.

        Returns:
            dict[str, Any]: Dictionary of attribute names and values.
        """
        return super().attrs_dict()

    def _members(self) -> tuple[tuple[str, Hashable], ...]:
        """Return hashable instance attributes of the composition.

        Returns:
            tuple[tuple[str, Hashable], ...]: Tuple of attribute name and value tuples.
        """
        return super()._members()

    def grammar(self) -> JSONNullLiteralGrammar:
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
