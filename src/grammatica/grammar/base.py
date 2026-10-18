"""Base grammar classes for handling grammar expressions.

Provides abstractions for building and rendering grammar expressions.
"""

from __future__ import annotations

import sys
from abc import ABC, abstractmethod
from typing import (
    TYPE_CHECKING,
    TypedDict,
    TypeVar,
)

from grammatica.base import Component

if sys.version_info >= (3, 11):
    from typing import Self, Unpack
else:
    from typing_extensions import Self, Unpack

if TYPE_CHECKING:
    from collections.abc import Hashable
    from typing import Any, TypeGuard

    from grammatica.grammar.group.and_ import And
    from grammatica.grammar.group.or_ import Or


G = TypeVar("G", bound="Grammar")
G_co = TypeVar("G_co", bound="Grammar", covariant=True)
G2 = TypeVar("G2", bound="Grammar")


class RenderWrapKwargs(TypedDict, total=False):
    """Keyword arguments for rendering grammars that can be wrapped.

    Args:
        wrap (bool, optional): If True, wrap the expression in parentheses.
            If False, do not wrap the expression in parentheses.
    """

    wrap: bool


class RenderFullKwargs(TypedDict, total=False):
    """Keyword arguments for rendering grammars that have short and full variations.

    Args:
        full (bool, optional): If True, Render the full variation of the grammar.
            If False, render the minimal variation of the grammar.
    """

    full: bool


class RenderCacheKwargs(TypedDict, total=False):
    """Keyword arguments for rendering grammars using a cache.

    Args:
        enable_cache (bool, optional): If True, cache rendered grammar expressions
            for all grammars and their render arguments. If False, render all
            grammar expressions without caching.
        cache (dict[tuple[Grammar, tuple[tuple[str, Hashable], ...]], str | None] | None, optional):
            Cache to store rendered grammar expressions for grammars and their
            render arguments.
    """

    enable_cache: bool
    cache: dict[tuple[Grammar, tuple[tuple[str, Hashable], ...]], str | None] | None


class GrammarRenderKwargs(RenderFullKwargs, RenderWrapKwargs, RenderCacheKwargs, total=False):
    """Keyword arguments for rendering grammars.

    Args:
        full (bool, optional): If True, Render the full variation of the grammar.
            If False, render the minimal variation of the grammar.
        wrap (bool, optional): If True, wrap the expression in parentheses.
            If False, do not wrap the expression in parentheses.
        enable_cache (bool, optional): If True, cache rendered grammar expressions
            for all grammars and their render arguments. If False, render all
            grammar expressions without caching.
        cache (dict[tuple[Grammar, tuple[tuple[str, Hashable], ...]], str | None] | None, optional):
            Cache to store rendered grammar expressions for grammars and their
            render arguments.
    """


class Grammar(Component, ABC):
    """Base class for grammar expressions."""

    __slots__: tuple[str, ...] = ()

    def __init__(self) -> None:
        super().__init__()

    @abstractmethod
    def render(self, **kwargs: Unpack[GrammarRenderKwargs]) -> str | None:
        """Render the grammar as a regular expression.

        Args:
            full (bool, optional): If True, Render the full variation of the grammar.
                If False, render the minimal variation of the grammar.
            wrap (bool, optional): If True, wrap the expression in parentheses.
                If False, do not wrap the expression in parentheses.
            enable_cache (bool, optional): If True, cache rendered grammar expressions
                for all grammars and their render arguments. If False, render all
                grammar expressions without caching.
            cache (dict[tuple[Grammar, tuple[tuple[str, Hashable], ...]], str | None] | None, optional):
                Cache to store rendered grammar expressions for grammars and their
                render arguments.

        Returns:
            str | None: Rendered expression, or None if resolved to empty.
        """
        raise NotImplementedError(f"render not implemented for {type(self).__name__}")

    @abstractmethod
    def simplify(self) -> Grammar | None:
        """Simplify the grammar.

        Attempts to reduce redundancy and optimize the grammar.

        Note:
            The resulting grammar and its parts are copies, and the original grammar
            is not modified.

        Returns:
            Grammar | None: Simplified expression, or None if resolved to empty.
        """
        raise NotImplementedError(f"simplify not implemented for {type(self).__name__}")

    @abstractmethod
    def attrs_dict(self) -> dict[str, Any]:
        """Return instance attributes of the grammar.

        Returns:
            dict[str, Any]: Dictionary of attribute names and values.
        """
        return super().attrs_dict()

    @abstractmethod
    def _members(self) -> tuple[tuple[str, Hashable], ...]:
        """Return hashable instance attributes of the grammar.

        Returns:
            tuple[tuple[str, Hashable], ...]: Tuple of attribute name and value tuples.
        """
        return super()._members()

    @abstractmethod
    def copy(self, *, memo: dict[int, Any] | None = None) -> Self:
        """Create a copy of the grammar.

        Args:
            memo (dict[int, Any] | None, optional): Identity map to handle
                shared and circular references. Defaults to None.

        Returns:
            Grammar: Copy of the grammar.
        """
        raise NotImplementedError(f"copy not implemented for {type(self).__name__}")


def is_grammar(value: Grammar | Any) -> TypeGuard[Grammar]:  # noqa: D103
    return isinstance(value, Grammar)
