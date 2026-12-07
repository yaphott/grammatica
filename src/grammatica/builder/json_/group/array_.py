"""Classes and utilities for grouped compositions that construct a grammar to match a JSON array."""

from __future__ import annotations

import copy
import sys
from typing import (
    TYPE_CHECKING,
    Generic,
    TypeVar,
)

from grammatica.builder.json_.type_aliases import JSONValue

from grammatica.builder.json_.group.base import GroupJSONComposition
from grammatica.builder.json_.utils import build_json_grammar
from grammatica.grammar.group.and_ import And
from grammatica.grammar.string import String
from grammatica.utils import coerce_to_hashable

if sys.version_info >= (3, 11):
    from typing import Self
else:
    from typing_extensions import Self

if TYPE_CHECKING:
    from collections.abc import Hashable, Sequence
    from typing import Any

    from grammatica.builder.json_.type_aliases import (
        JSONArrayGrammar,
        JSONArrayLiteralGrammar,
    )

    from grammatica.grammar.base import Grammar


V = TypeVar("V", bound=JSONValue)


class JSONArray(GroupJSONComposition, Generic[V]):
    """Composition that constructs a grammar to match a JSON array.

    Values in the JSON array will conform to the grammar provided.

    Note:
        The value to match is coerced to a JSON composition if it is not already
        an instance of ``Grammar`` or ``Composition``.

    Args:
        value (JSONValue): Value to match for each item in the JSON array.
        quantifier (int | tuple[int, int | None]): Minimum and maximum number of
            items in the array.
        item_ws (Grammar | None, optional): Whitespace grammar between items.
            Defaults to None.
        key_ws (Grammar | None, optional): Whitespace grammar between keys and values.
            Defaults to None.
        is_multiline (bool, optional): If True, include leading and trailing item whitespace
            grammars. If False, exclude leading and trailing item whitespace grammars.
            Defaults to False.

    Raises:
        ValueError: If the quantifier lower bound is negative.
        ValueError: If the quantifier upper bound is non-positive or None (infinity).
        ValueError: If the quantifier lower bound is greater than quantifier upper bound.

    See Also:
        :class:`grammatica.builder.json_.JSONArrayLiteral`: JSON array composition
        that constructs a grammar to match a JSON array with a fixed length.
    """

    __slots__: tuple[str, ...] = ("value",)

    def __init__(
        self,
        value: V,
        *,
        quantifier: int | tuple[int, int | None] = (0, None),
        item_ws: Grammar | None = None,
        key_ws: Grammar | None = None,
        is_multiline: bool = False,
    ) -> None:
        super().__init__(
            quantifier=quantifier,
            item_ws=item_ws,
            key_ws=key_ws,
            is_multiline=is_multiline,
        )

        self.value: V = value
        """Grammar or value to match for each item in the JSON array."""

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
        return (
            ("value", coerce_to_hashable(self.value)),
            *super()._members(),
        )

    def grammar(self) -> JSONArrayGrammar:
        """Construct a grammar for the composition.

        Returns:
            Grammar: Grammar for the composition.

        Examples:
            Create a composition and construct a grammar that matches a JSON array
            containing two to five alphanumeric strings

            >>> from grammatica.builder.json_ import JSONArray
            >>> from grammatica.grammar import CharRange
            >>> alphanum = CharRange([("0", "9"), ("A", "Z"), ("a", "z")])
            >>> comp = JSONArray(alphanum, quantifier=(2, 5))
            >>> print(comp.as_string(indent=4))
            JSONArray(
                value=CharRange(
                    char_ranges=[
                        ('0', '9'),
                        ('A', 'Z'),
                        ('a', 'z')
                    ],
                    negate=False
                ),
                quantifier=(2, 5),
                item_ws=None,
                key_ws=None,
                is_multiline=False
            )
            >>> g = comp.grammar()
            >>> print(g.as_string(indent=4))
            And(
                subexprs=[
                    String(value='['),
                    And(
                        subexprs=[
                            CharRange(
                                char_ranges=[
                                    ('0', '9'),
                                    ('A', 'Z'),
                                    ('a', 'z')
                                ],
                                negate=False
                            )
                        ],
                        quantifier=(1, 1)
                    ),
                    And(
                        subexprs=[
                            String(value=','),
                            CharRange(
                                char_ranges=[
                                    ('0', '9'),
                                    ('A', 'Z'),
                                    ('a', 'z')
                                ],
                                negate=False
                            )
                        ],
                        quantifier=(1, 4)
                    ),
                    String(value=']')
                ],
                quantifier=(1, 1)
            )
        """
        # If the range is (0, 0), return an empty array
        if self.quantifier[1] == 0:
            return String("[]")

        # Matches 1 or more values
        value_grammar = build_json_grammar(
            self.value,
            item_ws=self.item_ws,
            key_ws=self.key_ws,
        )
        grammars: list[Grammar] = []

        initial_subexprs: list[Grammar] = []
        if self.is_multiline and (self.item_ws is not None):
            initial_subexprs.append(self.item_ws)
        initial_subexprs.append(value_grammar)
        initial_grammar = And(initial_subexprs)
        grammars.append(initial_grammar)

        if (self.quantifier[1] is None) or (self.quantifier[1] > 1):
            repeat_subexprs: list[Grammar] = []
            repeat_subexprs.append(String(","))
            if self.item_ws is not None:
                repeat_subexprs.append(self.item_ws)
            repeat_subexprs.append(value_grammar)
            repeat_quantifier = (
                self.quantifier[0] - 1 if self.quantifier[0] > 0 else 0,
                (self.quantifier[1] - 1 if self.quantifier[1] is not None else None),
            )
            repeat_grammar = And(repeat_subexprs, quantifier=repeat_quantifier)
            grammars.append(repeat_grammar)
        if self.is_multiline and (self.item_ws is not None):
            grammars.append(self.item_ws)

        if self.quantifier[0] == 0:
            # Wrap if optional
            return And([String("["), And(grammars, quantifier=(0, 1)), String("]")])
        return And([String("["), *grammars, String("]")])

    def copy(self, *, memo: dict[int, Self | Any] | None = None) -> Self:
        """Create a copy of the composition.

        Args:
            memo (dict[int, Any] | None, optional): Identity map to handle
                shared and circular references. Defaults to None.

        Returns:
            JSONArray: Copy of the composition.
        """
        memo = memo or {}
        self_id = id(self)
        if self_id not in memo:
            cls: type[Self] = type(self)
            value: V = copy.deepcopy(self.value, memo=memo)
            memo[self_id] = cls(
                value=value,
                quantifier=self.quantifier,
                item_ws=self.item_ws.copy(memo=memo) if self.item_ws is not None else None,
                key_ws=self.key_ws.copy(memo=memo) if self.key_ws is not None else None,
                is_multiline=self.is_multiline,
            )
        return memo[self_id]


class JSONArrayLiteral(GroupJSONComposition, Generic[V]):
    """Composition that constructs a grammar to match a JSON array.

    Each value in the JSON array will conform to the corresponding grammar provided.

    Note:
        Each value to match is coerced to a JSON composition if it is not already
        an instance of ``Grammar`` or ``Composition``.

    Args:
        values (Sequence[JSONValue]): Value to match for each item in the JSON array.
        item_ws (Grammar | None, optional): Whitespace grammar between items. Defaults to None.
        key_ws (Grammar | None, optional): Whitespace grammar between keys and values. Defaults to None.
        is_multiline (bool, optional): If True, include leading and trailing item whitespace
            grammars. If False, exclude leading and trailing item whitespace grammars.
            Defaults to False.

    Raises:
        ValueError: If the quantifier lower bound is negative.
        ValueError: If the quantifier upper bound is non-positive or None (infinity).
        ValueError: If the quantifier lower bound is greater than quantifier upper bound.

    See Also:
        :class:`grammatica.builder.json_.JSONArray`: JSON array composition that
        constructs a grammar to match a JSON array with a variable length.
    """

    __slots__: tuple[str, ...] = ("values",)

    def __init__(
        self,
        values: Sequence[V],
        *,
        item_ws: Grammar | None = None,
        key_ws: Grammar | None = None,
        is_multiline: bool = True,
    ) -> None:
        super().__init__(
            quantifier=(1, 1),
            item_ws=item_ws,
            key_ws=key_ws,
            is_multiline=is_multiline,
        )

        self.values: list[V] = list(values)
        """Value to match for each item in the JSON array."""

    def attrs_dict(self) -> dict[str, Any]:
        """Return instance attributes of the composition.

        Returns:
            dict[str, Any]: Dictionary of attribute names and values.
        """
        return {"values": self.values} | super().attrs_dict()

    def _members(self) -> tuple[tuple[str, Hashable], ...]:
        """Return hashable instance attributes of the composition.

        Returns:
            tuple[tuple[str, Hashable], ...]: Tuple of attribute name and value tuples.
        """
        return (
            ("values", tuple(map(coerce_to_hashable, self.values))),
            *super()._members(),
        )

    def grammar(self) -> JSONArrayLiteralGrammar:
        """Construct a grammar for the composition.

        Returns:
            Grammar: Grammar for the composition.

        Examples:
            Create a composition and construct a grammar that matches a JSON array
            containing three string literals

            >>> from grammatica.builder.json_ import JSONArrayLiteral
            >>> comp = JSONArrayLiteral(["apple", "banana", "cherry"])
            >>> print(comp.as_string(indent=4))
            JSONArrayLiteral(
                values=['apple', 'banana', 'cherry'],
                quantifier=(1, 1),
                item_ws=None,
                key_ws=None,
                is_multiline=True
            )
            >>> g = comp.grammar()
            >>> print(g.as_string(indent=4))
            And(
                subexprs=[
                    String(value='['),
                    String(value='"apple"'),
                    String(value=','),
                    String(value='"banana"'),
                    String(value=','),
                    String(value='"cherry"'),
                    String(value=']')
                ],
                quantifier=(1, 1)
            )
        """
        if self.quantifier[1] == 0:
            return String("[]")
        grammars: list[Grammar] = []
        grammars.append(String("["))
        for i, value in enumerate(self.values):
            if i < 1:
                if self.is_multiline and (self.item_ws is not None):
                    grammars.append(self.item_ws)
            else:
                grammars.append(String(","))
                if self.item_ws is not None:
                    grammars.append(self.item_ws)
            value_grammar = build_json_grammar(
                value,
                item_ws=self.item_ws,
                key_ws=self.key_ws,
            )
            grammars.append(value_grammar)
        if self.is_multiline and (self.item_ws is not None):
            grammars.append(self.item_ws)
        grammars.append(String("]"))
        return And(grammars)

    def copy(self, *, memo: dict[int, Self | Any] | None = None) -> Self:
        """Create a copy of the composition.

        Args:
            memo (dict[int, Any] | None, optional): Identity map to handle
                shared and circular references. Defaults to None.

        Returns:
            JSONArrayLiteral: Copy of the composition.
        """
        memo = memo or {}
        self_id = id(self)
        if self_id not in memo:
            cls: type[Self] = type(self)
            values: list[V] = copy.deepcopy(self.values, memo=memo)
            memo[self_id] = cls(
                values=values,
                item_ws=self.item_ws.copy(memo=memo) if self.item_ws is not None else None,
                key_ws=self.key_ws.copy(memo=memo) if self.key_ws is not None else None,
                is_multiline=self.is_multiline,
            )
        return memo[self_id]
