"""
Base grouped composition and rule builder classes that construct a grammar
    to match JSON object types.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from grammatica.builder.json_.base import JSONComposition

if TYPE_CHECKING:
    from typing import Any

    from grammatica.grammar.base import Grammar


class GroupJSONComposition(JSONComposition, ABC):
    """Base class for grouped JSON compositions.

    Args:
        quantifier (int | tuple[int, int | None]): Minimum and maximum repetitions the grammar must match.
        item_ws (Grammar | None): Whitespace grammar between items.
        key_ws (Grammar | None): Whitespace grammar between keys and values.

    Raises:
        ValueError: Range lower bound is negative.
        ValueError: Range upper bound is not positive or None (infinity).
        ValueError: Range lower bound is greater than range upper bound.
    """

    __slots__: tuple[str, ...] = ("quantifier", "item_ws", "key_ws")

    def __init__(
        self,
        *,
        quantifier: int | tuple[int, int | None],
        item_ws: Grammar | None,
        key_ws: Grammar | None,
    ) -> None:
        lower: int
        upper: int | None
        if isinstance(quantifier, int):
            lower = upper = quantifier
        else:  # tuple
            lower, upper = quantifier
        if lower < 0:
            raise ValueError(
                f"quantifier lower bound must be non-negative: {quantifier}"
            )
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

    @abstractmethod
    def attrs_dict(self) -> dict[str, Any]:
        return {
            "quantifier": self.quantifier,
            "item_ws": self.item_ws,
            "key_ws": self.key_ws,
        } | super().attrs_dict()

    @abstractmethod
    def grammar(self) -> Grammar: ...

    @abstractmethod
    def copy(self) -> GroupJSONComposition:
        """Create a copy of the composition.

        Returns:
            GroupJSONComposition: Copy of the composition.
        """
        raise NotImplementedError(f"copy not implemented for {type(self).__name__}")
