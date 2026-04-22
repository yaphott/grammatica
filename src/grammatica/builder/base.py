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
    from typing import Any, TypeGuard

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


def is_composition(value: Any) -> TypeGuard[Composition]:  # noqa: D103
    return isinstance(value, Composition)


class RuleBuilder(Component, ABC):
    """Base class for rule builders."""

    __slots__: tuple[str, ...] = ()

    def __init__(self) -> None:
        super().__init__()

    @abstractmethod
    def build(self, value: Any, **kwargs: Any) -> list[DerivationRule[Grammar]]:
        """Build the derivation rules for the given value.

        Args:
            value (Any): Value to build derivation rules for.
            **kwargs: Keyword arguments for the current context.

        Returns:
            list[DerivationRule[Grammar]]: Derivation rules.
        """
        raise NotImplementedError(f"build not implemented for {type(self).__name__}")

    def render(
        self,
        value: Any | Grammar | Composition,
    ) -> str:
        """Build the grammar and render it as a regular expression.

        Note:
            Returns empty :py:class:`str` if all rules render to None.

        Args:
            value (Any | Grammar | Composition): Value used to build the grammar.

        Returns:
            str: Rendered expression.
        """
        rules = self.build(value)
        rendered = ""
        for rule in rules:
            rendered_rule = rule.render(full=True, wrap=False)
            if rendered_rule is not None:
                rendered += rendered_rule + "\n"
        return rendered

    @abstractmethod
    def attrs_dict(self) -> dict[str, Any]:
        """Return instance attributes of the builder.

        Returns:
            dict[str, Any]: Dictionary of attribute names and values.
        """
        return {}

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
