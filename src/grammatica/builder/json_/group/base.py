"""Base grouped composition and rule builder classes that build grammars to match JSON values.

Provides abstractions for building grammars to match JSON values.
"""

from __future__ import annotations

import sys
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from grammatica.builder.json_.base import JSONComposition

if sys.version_info >= (3, 11):
    from typing import Self
else:
    from typing_extensions import Self

if TYPE_CHECKING:
    from collections.abc import Hashable
    from typing import Any

    from grammatica.grammar.base import Grammar


class GroupJSONComposition(JSONComposition, ABC):
    """Base class for grouped JSON compositions.

    Args:
        quantifier (int | tuple[int, int | None]): Minimum and maximum repetitions the grammar must match.
        item_ws (Grammar | None): Whitespace grammar between items.
        key_ws (Grammar | None): Whitespace grammar between keys and values.
        multiline_item_ws (bool): If True, include leading and trailing item whitespace
            grammars. If False, exclude leading and trailing item whitespace grammars.

    Raises:
        ValueError: If the quantifier lower bound is negative.
        ValueError: If the quantifier upper bound is not positive or None (infinity).
        ValueError: If the quantifier lower bound is greater than quantifier upper bound.
    """

    __slots__: tuple[str, ...] = ("item_ws", "key_ws", "multiline_item_ws", "quantifier")

    def __init__(
        self,
        *,
        quantifier: int | tuple[int, int | None],
        item_ws: Grammar | None,
        key_ws: Grammar | None,
        multiline_item_ws: bool,
    ) -> None:
        super().__init__()

        lower: int
        upper: int | None
        if isinstance(quantifier, int):
            lower = upper = quantifier
        else:  # tuple
            lower, upper = quantifier
        if lower < 0:
            raise ValueError(f"quantifier lower bound must be non-negative: {quantifier}")
        if upper is not None:
            if upper < 0:
                raise ValueError(
                    f"quantifier upper bound must be non-negative or None (infinity): {quantifier}"
                )
            if lower > upper:
                raise ValueError(
                    f"quantifier lower bound must be <= quantifier upper bound: {quantifier}"
                )
        self.quantifier: tuple[int, int | None] = (lower, upper)
        """Minimum and maximum repetitions the grammar must match."""

        self.item_ws: Grammar | None = item_ws
        """Whitespace grammar between items."""
        self.key_ws: Grammar | None = key_ws
        """Whitespace grammar between keys and values."""
        self.multiline_item_ws: bool = multiline_item_ws
        """If True, include leading and trailing item whitespace grammars. If False,
        exclude leading and trailing item whitespace grammars."""

    @abstractmethod
    def attrs_dict(self) -> dict[str, Any]:
        """Return instance attributes of the composition.

        Returns:
            dict[str, Any]: Dictionary of attribute names and values.
        """
        return {
            "quantifier": self.quantifier,
            "item_ws": self.item_ws,
            "key_ws": self.key_ws,
            "multiline_item_ws": self.multiline_item_ws,
        } | super().attrs_dict()

    @abstractmethod
    def _members(self) -> tuple[tuple[str, Hashable], ...]:
        """Return hashable instance attributes of the composition.

        Returns:
            tuple[tuple[str, Hashable], ...]: Tuple of attribute name and value tuples.
        """
        return (
            ("quantifier", self.quantifier),
            ("item_ws", self.item_ws),
            ("key_ws", self.key_ws),
            ("multiline_item_ws", self.multiline_item_ws),
            *super()._members(),
        )

    @abstractmethod
    def grammar(self) -> Grammar:
        """Construct a grammar for the composition.

        Returns:
            Grammar: Grammar for the composition.
        """
        raise NotImplementedError(f"grammar not implemented for {type(self).__name__}")

    @abstractmethod
    def copy(self, *, memo: dict[int, Any] | None = None) -> Self:
        """Create a copy of the composition.

        Args:
            memo (dict[int, Any] | None, optional): Identity map to handle
                shared and circular references. Defaults to None.

        Returns:
            GroupJSONComposition: Copy of the composition.
        """
        raise NotImplementedError(f"copy not implemented for {type(self).__name__}")
