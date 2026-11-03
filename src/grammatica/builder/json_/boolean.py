"""Classes and utilities for compositions that construct a grammar to match a JSON boolean."""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING, cast

from grammatica.builder.json_.base import JSONComposition
from grammatica.grammar.group.or_ import Or
from grammatica.grammar.string import String

if sys.version_info >= (3, 11):
    from typing import Self
else:
    from typing_extensions import Self

if TYPE_CHECKING:
    from collections.abc import Hashable
    from typing import Any, ClassVar

    from grammatica.builder.json_.type_aliases import (
        JSONBooleanGrammar,
        JSONBooleanLiteralGrammar,
    )


class JSONBoolean(JSONComposition):
    """Composition that constructs a grammar to match a JSON boolean value (``true`` or ``false``).

    See Also:
        :class:`grammatica.builder.json_.JSONBooleanLiteral`: JSON boolean composition
        that constructs a grammar to match a specific boolean value.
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
            JSONBoolean | None: Singleton instance, or None if not instantiated.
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

    def grammar(self) -> JSONBooleanGrammar:
        """Construct a grammar for the composition.

        Returns:
            Grammar: Grammar for the composition.

        Examples:
            Create a composition and construct a grammar that matches a JSON boolean
            value (``true`` or ``false``)

            >>> from grammatica.builder.json_ import JSONBoolean
            >>> comp = JSONBoolean()
            >>> g = comp.grammar()
            >>> g
            Or(subexprs=[String(value='true'), String(value='false')], quantifier=(1, 1))
        """
        return Or([String("true"), String("false")])

    def copy(self, *, memo: dict[int, Any] | None = None) -> Self:
        """Create a copy of the composition.

        Args:
            memo (dict[int, Any] | None, optional): Identity map to handle
                shared and circular references. Defaults to None.

        Returns:
            JSONBoolean: Copy of the composition.
        """
        memo = memo or {}
        self_id = id(self)
        if self_id not in memo:
            cls: type[Self] = type(self)
            memo[self_id] = cls()
        return cast("Self", memo[self_id])


class JSONBooleanLiteral(JSONComposition):
    """Composition that constructs a grammar to match a JSON boolean literal.

    The resulting grammar will match either the JSON boolean value ``true`` or ``false``,
    depending on the specified value.

    Args:
        value (bool): Boolean value to match.

    See Also:
        :class:`grammatica.builder.json_.JSONBoolean`: JSON boolean composition
        that constructs a grammar to match any boolean value.
    """

    _instances: ClassVar[list[Self | None]] = [None, None]
    __slots__: tuple[str, ...] = ("value",)

    def __new__(cls: type[Self], value: bool) -> Self:  # noqa: D102, FBT001
        idx: int = int(value)
        if cls._instances[idx] is None:
            cls._instances[idx] = super().__new__(cls)
        return cast("Self", cls._instances[idx])

    @classmethod
    def instances(cls) -> list[Self | None]:
        """Return the singleton instance.

        Returns:
            list[JSONBooleanLiteral | None]: List of singleton instances or None
                if not instantiated.

        Examples:
            Singleton instances are set to :py:obj:`None` until they are instantiated

            >>> from grammatica.builder.json_ import JSONBooleanLiteral
            >>> instances = JSONBooleanLiteral.instances()
            >>> instances[0] is instances[1] is None  # doctest: +SKIP
            True

            Once instantiated, the singleton instances persist and are reused for
            both :py:obj:`False` and :py:obj:`True` values

            >>> from grammatica.builder.json_ import JSONBooleanLiteral
            >>> comp_false = JSONBooleanLiteral(False)
            >>> instances = JSONBooleanLiteral.instances()
            >>> instances[0] is comp_false
            True
            >>> instances[1] is None  # doctest: +SKIP
            True
            >>> comp_true = JSONBooleanLiteral(True)
            >>> instances = JSONBooleanLiteral.instances()
            >>> instances[0] is comp_false
            True
            >>> instances[1] is comp_true
            True
        """
        return cls._instances.copy()

    def __init__(self, value: bool) -> None:  # noqa: FBT001
        super().__init__()

        self.value: bool = value
        """Boolean value to match."""

    def attrs_dict(self) -> dict[str, Any]:
        """Return instance attributes of the composition.

        Returns:
            dict[str, Any]: Dictionary of attribute names and values.
        """
        return {"value": self.value} | super().attrs_dict()

    def _members(self) -> tuple[tuple[str, Hashable], ...]:
        """Return hashable instance attributes of the composition.

        Returns:
            tuple[tuple[str, Hashable], ...]: Tuple of attribute name and value tuples.
        """
        return (("value", self.value), *super()._members())

    def grammar(self) -> JSONBooleanLiteralGrammar:
        """Construct a grammar for the composition.

        Returns:
            Grammar: Grammar for the composition.

        Examples:
            Create a composition and construct a grammar that matches the JSON
            boolean value ``false``

            >>> from grammatica.builder.json_ import JSONBooleanLiteral
            >>> comp = JSONBooleanLiteral(False)
            >>> g = comp.grammar()
            >>> g
            String(value='false')

            Create a composition and construct a grammar that matches the JSON
            boolean value ``true``

            >>> from grammatica.builder.json_ import JSONBooleanLiteral
            >>> comp = JSONBooleanLiteral(True)
            >>> g = comp.grammar()
            >>> g
            String(value='true')
        """
        return String("true" if self.value else "false")

    def copy(self, *, memo: dict[int, Any] | None = None) -> Self:
        """Create a copy of the composition.

        Args:
            memo (dict[int, Any] | None, optional): Identity map to handle
                shared and circular references. Defaults to None.

        Returns:
            JSONBooleanLiteral: Copy of the composition.
        """
        memo = memo or {}
        self_id = id(self)
        if self_id not in memo:
            cls: type[Self] = type(self)
            memo[self_id] = cls(value=self.value)
        return cast("Self", memo[self_id])
