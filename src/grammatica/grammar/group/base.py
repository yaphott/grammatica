"""Base grammar classes for handling grouped grammar expressions.

Provides abstractions for building and rendering grouped grammar expressions.
"""

from __future__ import annotations

import sys
from abc import ABC, abstractmethod
from typing import (
    TYPE_CHECKING,
    Generic,
    TypedDict,
    cast,
)

from grammatica.grammar.base import (
    G_co,
    Grammar,
    RenderFullKwargs,
)

if sys.version_info >= (3, 11):
    from typing import Self, Unpack
else:
    from typing_extensions import Self, Unpack

if TYPE_CHECKING:
    from collections.abc import Hashable, Sequence
    from typing import (
        Any,
        ClassVar,
        Literal,
        TypeGuard,
    )

    from grammatica.grammar.base import G


class _UnusedGroupGrammarRenderKwargs(RenderFullKwargs, total=False):
    pass


class _UnusedGroupGrammarEqualsKwargs(TypedDict, total=True):
    pass


class GroupGrammar(Grammar, ABC, Generic[G_co]):
    """Base class for grouped grammar expressions.

    Args:
        subexprs (Sequence[Grammar]): Group of grammars.
        quantifier (int | tuple[int, int | None]): Minimum and maximum repetitions
            the expression must match.

    Raises:
        ValueError: If the quantifier lower bound is negative.
        ValueError: If the quantifier upper bound is not positive or None (infinity).
        ValueError: If the quantifier lower bound is greater than quantifier upper bound.
    """

    __slots__: tuple[str, ...] = ("quantifier", "separator", "subexprs")

    separator: ClassVar[str]
    """Separator to use for the grammar."""

    def __init__(
        self,
        *,
        subexprs: Sequence[G_co],
        quantifier: int | tuple[int, int | None],
    ) -> None:
        super().__init__()

        self.subexprs: list[G_co] = list(subexprs)
        """Group of grammars."""

        lower: int
        upper: int | None
        if isinstance(quantifier, int):
            lower = upper = quantifier
        else:  # tuple
            lower, upper = quantifier
        if lower < 0:
            raise ValueError(f"quantifier lower bound must be non-negative: {quantifier}")
        if upper is not None:
            if upper < 1:
                raise ValueError(
                    f"quantifier upper bound must be positive or None (infinity): {quantifier}"
                )
            if lower > upper:
                raise ValueError(
                    f"quantifier lower bound must be <= quantifier upper bound: {quantifier}"
                )
        self.quantifier: tuple[int, int | None] = (lower, upper)
        """Minimum and maximum repetitions the expression must match."""

    def render(
        self,
        *,
        wrap: bool = False,
        enable_cache: bool = True,
        cache: dict[tuple[Grammar, tuple[tuple[str, Hashable], ...]], str | None]
        | None = None,
        **_kwargs: Unpack[_UnusedGroupGrammarRenderKwargs],
    ) -> str | None:
        """Render the grammar as a regular expression.

        Args:
            wrap (bool, optional): If True, wrap the expression in parentheses.
                If False, do not wrap the expression in parentheses Defaults to False.
            enable_cache (bool, optional): If True, cache rendered grammar expressions
                for all grammars and their render arguments. If False, render all
                grammar expressions without caching. Defaults to True.
            cache (dict[tuple[Grammar, tuple[tuple[str, Hashable], ...]], str | None] | None, optional):
                Cache to store rendered grammar expressions for grammars and their
                render arguments. Defaults to None.

        Returns:
            str | None: Rendered expression, or None if resolved to empty.
        """
        key: tuple[Grammar, tuple[tuple[str, Hashable], ...]] | None
        if enable_cache:
            if cache is None:
                cache = {}
            key = (self, (("wrap", wrap),))
            if key in cache:
                return cache[key]
        else:
            key = None
        rendered: str | None
        if len(self.subexprs) < 1:
            rendered = None
        else:
            rendered_quantifier = self.render_quantifier()
            expr = ""
            found = False
            for subexpr in self.subexprs:
                rendered = subexpr.render(wrap=True, full=False)
                if rendered is not None:
                    if found:
                        expr += self.separator
                    expr += rendered
                    found = True
            if not found:
                rendered = None
            else:
                if self.needs_wrapped() and (wrap or rendered_quantifier):
                    expr = "(" + expr + ")"
                if rendered_quantifier:
                    expr += rendered_quantifier
                rendered = expr
        if enable_cache:
            cache = cast(
                "dict[tuple[Grammar, tuple[tuple[str, Hashable], ...]], str | None]",
                cache,
            )
            key = cast("tuple[Grammar, tuple[tuple[str, Hashable], ...]]", key)
            cache[key] = rendered
        return rendered

    def render_quantifier(self) -> str:
        """Render the quantifier.

        Returns:
            str: Rendered quantifier, or empty if has default quantifier (1, 1).
        """
        lower, upper = self.quantifier
        if lower == upper == 1:
            return ""
        if lower == 0:
            if upper is None:
                return "*"
            if upper == 1:
                return "?"
            # NOTE: Not supported by llama.cpp
            # return "{," + str(upper) + "}"
        if upper is None:
            if lower == 1:
                return "+"
            return "{" + str(lower) + ",}"
        if lower == upper:
            return "{" + str(lower) + "}"
        return "{" + str(lower) + "," + str(upper) + "}"

    def simplify(self) -> Grammar | None:
        """Simplify the grammar.

        Attempts to reduce redundancy and optimize the grammar. Simplifying grouped
        grammars is a complex operation, and requires recursively employing multiple
        strategies.

        Note:
            The resulting grammar and its parts are copies, and the original grammar
            is not modified.

        Returns:
            Grammar | None: Simplified expression, or None if resolved to empty.
        """
        return self.simplify_subexprs(self.subexprs, self.quantifier)

    @staticmethod
    @abstractmethod
    def simplify_subexprs(
        original_subexprs: Sequence[Grammar | GroupGrammar[Grammar]],
        quantifier: tuple[int, int | None],
    ) -> Grammar | None:
        """Simplify the provided subexpressions for the grouped grammar.

        Simplifying grouped grammars is a complex operation, and requires recursively
        employing multiple strategies.

        Note:
            The resulting grammar and its parts are copies, and the original grammar
            is not modified.

        Args:
            original_subexprs (Sequence[Grammar | GroupGrammar[Grammar]]): Subexpressions to simplify.
            quantifier (tuple[int, int | None]): Quantifier for the expression.

        Returns:
            Grammar | None: Simplified expression, or None if resolved to empty.
        """
        raise NotImplementedError("simplify_subexprs not implemented")

    @abstractmethod
    def needs_wrapped(self) -> bool:
        """Check if the expression needs to be wrapped in parentheses.

        Returns:
            bool: True if the expression needs to be wrapped, False otherwise.
        """
        raise NotImplementedError(f"needs_wrapped not implemented for {type(self).__name__}")

    # TODO: Add `elementwise` parameter to allow comparing without concern over order.
    def equals(
        self,
        other: object,
        *,
        check_quantifier: bool = True,
        **_kwargs: Unpack[_UnusedGroupGrammarEqualsKwargs],
    ) -> bool:
        """Check equality with another value.

        Args:
            other (object): Value to compare against.
            check_quantifier (bool, optional): Include the quantifier in the comparison.
                Defaults to True.

        Returns:
            bool: True if the values are equal, False otherwise.
        """
        if self is other:
            return True
        if not isinstance(other, type(self)):
            return False
        attrs: dict[str, Any] = self.attrs_dict()
        other_attrs: dict[str, Any] = other.attrs_dict()
        if not check_quantifier:
            return {k: attrs[k] for k in sorted(attrs) if (k != "quantifier")} == {
                k: other_attrs[k] for k in sorted(other_attrs) if (k != "quantifier")
            }
        return {k: attrs[k] for k in sorted(attrs)} == {
            k: other_attrs[k] for k in sorted(other_attrs)
        }

    @abstractmethod
    def attrs_dict(self) -> dict[str, Any]:
        """Return instance attributes of the grammar.

        Returns:
            dict[str, Any]: Dictionary of attribute names and values.
        """
        return {
            "subexprs": self.subexprs,
            "quantifier": self.quantifier,
        } | super().attrs_dict()

    @abstractmethod
    def _members(self) -> tuple[tuple[str, Hashable], ...]:
        """Return hashable instance attributes of the grammar.

        Returns:
            tuple[tuple[str, Hashable], ...]: Tuple of attribute name and value tuples.
        """
        return (
            ("subexprs", tuple(self.subexprs)),
            ("quantifier", self.quantifier),
            *super()._members(),
        )

    def copy(self, *, memo: dict[int, Any] | None = None) -> Self:
        """Create a copy of the grammar.

        Args:
            memo (dict[int, Any] | None, optional): Identity map to handle
                shared and circular references. Defaults to None.

        Returns:
            GroupGrammar[Grammar]: Copy of the grammar.
        """
        memo = memo or {}
        self_id = id(self)
        if self_id not in memo:
            cls: type[Self] = type(self)
            subexprs: list[G_co] = [subexpr.copy(memo=memo) for subexpr in self.subexprs]
            memo[self_id] = cls(subexprs=subexprs, quantifier=self.quantifier)
        return cast("Self", memo[self_id])


def is_group_grammar(  # noqa: D103
    grammar: GroupGrammar[G] | Any,
) -> TypeGuard[GroupGrammar[G]]:
    return isinstance(grammar, GroupGrammar)


def is_default_quantifier(  # noqa: D103
    quantifier: tuple[Literal[1], Literal[1]] | tuple[int, int | None],
) -> TypeGuard[tuple[Literal[1], Literal[1]]]:
    return quantifier == (1, 1)


def is_optional_quantifier(  # noqa: D103
    quantifier: tuple[Literal[0], int | None] | tuple[int, int | None],
) -> TypeGuard[tuple[Literal[0], int | None]]:
    return quantifier[0] == 0
