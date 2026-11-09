"""Base composition and rule builder classes for building grammars.

Provides abstractions for building grammars.
"""

from __future__ import annotations

import sys
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from grammatica.base import Component

if sys.version_info >= (3, 11):
    from typing import Self
else:
    from typing_extensions import Self

if TYPE_CHECKING:
    from collections.abc import Hashable, Iterator
    from typing import Any

    from grammatica.grammar.base import Grammar
    from grammatica.grammar.derivation_rule import DerivationRule


class Composition(Component, ABC):
    """Base class for compositions that build grammars."""

    __slots__: tuple[str, ...] = ()

    def __init__(self) -> None:
        super().__init__()

    @abstractmethod
    def grammar(self) -> Grammar:
        """Construct a grammar for the composition.

        Returns:
            Grammar: Grammar for the composition.
        """
        raise NotImplementedError(f"grammar not implemented for {type(self).__name__}")

    @abstractmethod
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

    @abstractmethod
    def copy(self, *, memo: dict[int, Any] | None = None) -> Self:
        """Create a copy of the composition.

        Args:
            memo (dict[int, Any] | None, optional): Identity map to handle
                shared and circular references. Defaults to None.

        Returns:
            Composition: Copy of the composition.
        """
        raise NotImplementedError(f"copy not implemented for {type(self).__name__}")


class RuleBuilder(Component, ABC):
    """Base class for rule builders."""

    __slots__: tuple[str, ...] = ()

    def __init__(self) -> None:
        super().__init__()

    @abstractmethod
    def iter_build(self, value: Any) -> Iterator[DerivationRule[Grammar]]:
        """Generate the derivation rules for the provided value.

        Args:
            value (Any): Value used to build the grammar.

        Yields:
            DerivationRule[Grammar]: Required derivation rules.
        """
        raise NotImplementedError(f"build not implemented for {type(self).__name__}")

    @abstractmethod
    def build(self, value: Any) -> list[DerivationRule[Grammar]]:
        """Build the derivation rules for the provided value.

        Args:
            value (Any): Value used to build the grammar.

        Returns:
            list[DerivationRule[Grammar]]: Required derivation rules.
        """
        return list(self.iter_build(value=value))

    def render(self, value: Any) -> str | None:
        """Build the grammar and render it as a regular expression.

        Args:
            value (Any): Value used to build and render the grammar.

        Returns:
            str | None: Rendered expression, or None if resolved to empty.
        """
        rendered: str | None = None
        cache: dict[tuple[Grammar, tuple[tuple[str, Hashable], ...]], str | None] = {}
        for rule in self.iter_build(value):
            expr = rule.render(
                full=True,
                wrap=False,
                enable_cache=True,
                cache=cache,
            )
            if expr is None:
                continue
            if rendered is None:
                rendered = expr
            else:
                rendered += "\n" + expr
        return rendered

    @abstractmethod
    def attrs_dict(self) -> dict[str, Any]:
        """Return instance attributes of the builder.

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
        """Create a copy of the builder.

        Args:
            memo (dict[int, Any] | None, optional): Identity map to handle
                shared and circular references. Defaults to None.

        Returns:
            RuleBuilder: Copy of the builder.
        """
        raise NotImplementedError(f"copy not implemented for {type(self).__name__}")
