"""Classes and utilities for grouped compositions that construct a grammar to match a JSON object."""

from __future__ import annotations

import copy
import sys
from collections.abc import Mapping
from typing import (
    TYPE_CHECKING,
    Generic,
    TypeVar,
    cast,
)

from grammatica.builder.json_.type_aliases import JSONObjectKey, JSONValue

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

    from grammatica.builder.json_.type_aliases import JSONObjectGrammar

    from grammatica.grammar.base import Grammar


K = TypeVar("K", bound=JSONObjectKey)
V = TypeVar("V", bound=JSONValue)


class JSONObject(GroupJSONComposition, Generic[K, V]):
    """Composition that constructs a grammar to match a JSON object with specified key-value pairs.

    Note:
        Each key and value to match is coerced to a JSON composition if it is not
        already an instance of ``Grammar`` or ``Composition``.

    Args:
        value (Mapping[JSONObjectKey, JSONValue] | Sequence[tuple[JSONObjectKey, JSONValue]]):
            Key-value pairs to match in the JSON object.
        item_ws (Grammar | None, optional): Whitespace grammar between items. Defaults to None.
        key_ws (Grammar | None, optional): Whitespace grammar between keys and values. Defaults to None.
        is_multiline (bool, optional): If True, include leading and trailing item whitespace
            grammars. If False, exclude leading and trailing item whitespace grammars.
            Defaults to False.

    Raises:
        ValueError: If the quantifier lower bound is negative.
        ValueError: If the quantifier upper bound is non-positive or None (infinity).
        ValueError: If the quantifier lower bound is greater than quantifier upper bound.
    """

    __slots__: tuple[str, ...] = ("value",)

    def __init__(
        self,
        value: Mapping[K, V] | Sequence[tuple[K, V]],
        *,
        item_ws: Grammar | None = None,
        key_ws: Grammar | None = None,
        is_multiline: bool = False,
    ) -> None:
        super().__init__(
            quantifier=(1, 1),
            item_ws=item_ws,
            key_ws=key_ws,
            is_multiline=is_multiline,
        )

        self.value: list[tuple[K, V]] = list(
            value.items() if isinstance(value, Mapping) else value
        )
        """Key-value pairs to match in the JSON object."""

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
            (
                "value",
                tuple((k, coerce_to_hashable(v)) for k, v in self.value),
            ),
            *super()._members(),
        )

    def grammar(self) -> JSONObjectGrammar:
        """Construct a grammar for the composition.

        Returns:
            Grammar: Grammar for the composition.

        Examples:
            Create a composition and construct a grammar that matches a JSON object
            with specified key-value pairs

            >>> from grammatica.builder.json_ import JSONObject
            >>> comp = JSONObject(
            ...     {
            ...         "name": "Samwise Gamgee",
            ...         "age": 38,
            ...         "is_hobbit": True,
            ...     }
            ... )
            >>> print(comp.as_string(indent=4))
            JSONObject(
                value=[
                    ('name', 'Samwise Gamgee'),
                    ('age', 38),
                    ('is_hobbit', True)
                ],
                quantifier=(1, 1),
                item_ws=None,
                key_ws=None,
                is_multiline=False
            )
            >>> g = comp.grammar()
            >>> print(g.as_string(indent=4))
            And(
                subexprs=[
                    String(value='{'),
                    String(value='"name"'),
                    String(value=':'),
                    String(value='"Samwise Gamgee"'),
                    String(value=','),
                    String(value='"age"'),
                    String(value=':'),
                    String(value='38'),
                    String(value=','),
                    String(value='"is_hobbit"'),
                    String(value=':'),
                    String(value='true'),
                    String(value='}')
                ],
                quantifier=(1, 1)
            )
        """
        if len(self.value) < 1:
            return String("{}")
        grammars: list[Grammar] = []
        grammars.append(String("{"))
        for i, (key, value) in enumerate(self.value):
            if i < 1:
                if self.is_multiline and (self.item_ws is not None):
                    grammars.append(self.item_ws)
            else:
                grammars.append(String(","))
                if self.item_ws is not None:
                    grammars.append(self.item_ws)
            key_grammar = build_json_grammar(
                key,
                item_ws=self.item_ws,
                key_ws=self.key_ws,
            )
            grammars.append(key_grammar)
            grammars.append(String(":"))
            if self.key_ws is not None:
                grammars.append(self.key_ws)
            value_grammar = build_json_grammar(
                value,
                item_ws=self.item_ws,
                key_ws=self.key_ws,
            )
            grammars.append(value_grammar)
        if self.is_multiline and (self.item_ws is not None):
            grammars.append(self.item_ws)
        grammars.append(String("}"))
        return And(grammars)

    def copy(self, *, memo: dict[int, Any] | None = None) -> Self:
        """Create a copy of the composition.

        Args:
            memo (dict[int, Any] | None, optional): Identity map to handle
                shared and circular references. Defaults to None.

        Returns:
            JSONObject: Copy of the composition.
        """
        memo = memo or {}
        self_id = id(self)
        if self_id not in memo:
            cls: type[Self] = type(self)
            value: list[tuple[K, V]] = [
                (
                    copy.deepcopy(k, memo=memo),
                    copy.deepcopy(v, memo=memo),
                )
                for k, v in self.value
            ]
            memo[self_id] = cls(
                value=value,
                item_ws=self.item_ws.copy(memo=memo) if self.item_ws is not None else None,
                key_ws=self.key_ws.copy(memo=memo) if self.key_ws is not None else None,
                is_multiline=self.is_multiline,
            )
        return cast("Self", memo[self_id])
