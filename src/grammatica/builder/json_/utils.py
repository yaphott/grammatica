"""Utilities for constructing a grammar that matches a JSON value."""

from __future__ import annotations

import logging
import warnings
from enum import Enum, auto
from typing import (
    TYPE_CHECKING,
    Literal,
    TypeVar,
    overload,
)

from grammatica.builder.base import Composition
from grammatica.builder.json_.group.base import GroupJSONComposition
from grammatica.grammar.base import Grammar

if TYPE_CHECKING:
    from grammatica.builder.json_.type_aliases import (
        JSONArrayLiteralGrammar,
        JSONBooleanLiteralGrammar,
        JSONFloatLiteralGrammar,
        JSONIntegerLiteralGrammar,
        JSONNullLiteralGrammar,
        JSONObjectGrammar,
        JSONObjectKey,
        JSONStringLiteralGrammar,
        JSONValue,
    )

    from grammatica.builder.json_.boolean import JSONBooleanLiteral
    from grammatica.builder.json_.float_ import JSONFloatLiteral
    from grammatica.builder.json_.group.array_ import JSONArrayLiteral
    from grammatica.builder.json_.group.object_ import JSONObject
    from grammatica.builder.json_.group.string import JSONStringLiteral
    from grammatica.builder.json_.integer import JSONIntegerLiteral
    from grammatica.builder.json_.null import JSONNullLiteral
    from grammatica.grammar.base import G


if TYPE_CHECKING:
    _K = TypeVar("_K", bound=JSONObjectKey)
    _V = TypeVar("_V", bound=JSONValue)

logger: logging.Logger = logging.getLogger(__name__)


class _TypeKind(Enum):
    NONE = auto()
    STRING = auto()
    INTEGER = auto()
    BOOLEAN = auto()
    FLOAT = auto()
    LIST = auto()
    DICTIONARY = auto()


if TYPE_CHECKING:

    @overload
    def _coerce_to_json_composition(
        value: None,
        _type_kind: Literal[_TypeKind.NONE],
        *,
        item_ws: None = ...,
        key_ws: None = ...,
    ) -> JSONNullLiteral: ...
    @overload
    def _coerce_to_json_composition(
        value: bool,  # noqa: FBT001
        _type_kind: Literal[_TypeKind.BOOLEAN],
        *,
        item_ws: None = ...,
        key_ws: None = ...,
    ) -> JSONBooleanLiteral: ...
    @overload
    def _coerce_to_json_composition(
        value: int,
        _type_kind: Literal[_TypeKind.INTEGER],
        *,
        item_ws: None = ...,
        key_ws: None = ...,
    ) -> JSONIntegerLiteral: ...
    @overload
    def _coerce_to_json_composition(
        value: float,
        _type_kind: Literal[_TypeKind.FLOAT],
        *,
        item_ws: None = ...,
        key_ws: None = ...,
    ) -> JSONIntegerLiteral: ...
    @overload
    def _coerce_to_json_composition(
        value: str,
        _type_kind: Literal[_TypeKind.STRING],
        *,
        item_ws: None = ...,
        key_ws: None = ...,
    ) -> JSONStringLiteral: ...
    @overload
    def _coerce_to_json_composition(
        value: list[_V],
        _type_kind: Literal[_TypeKind.LIST],
        *,
        item_ws: Grammar | None = ...,
        key_ws: Grammar | None = ...,
    ) -> JSONArrayLiteral[_V]: ...
    @overload
    def _coerce_to_json_composition(
        value: dict[_K, _V],
        _type_kind: Literal[_TypeKind.DICTIONARY],
        *,
        item_ws: Grammar | None = ...,
        key_ws: Grammar | None = ...,
    ) -> JSONObject[_K, _V]: ...


def _coerce_to_json_composition(
    value: None | str | bool | int | float | list[_V] | dict[_K, _V],  # noqa: FBT001
    _type_kind: _TypeKind,
    *,
    item_ws: Grammar | None = None,
    key_ws: Grammar | None = None,
) -> (
    JSONNullLiteral
    | JSONBooleanLiteral
    | JSONIntegerLiteral
    | JSONFloatLiteral
    | JSONStringLiteral
    | JSONArrayLiteral[_V]
    | JSONObject[_K, _V]
):

    coerced: (
        JSONNullLiteral
        | JSONBooleanLiteral
        | JSONIntegerLiteral
        | JSONFloatLiteral
        | JSONStringLiteral
        | JSONArrayLiteral[_V]
        | JSONObject[_K, _V]
    )
    match value:
        case None:
            from grammatica.builder.json_.null import JSONNullLiteral

            coerced = JSONNullLiteral()
        case bool():
            from grammatica.builder.json_.boolean import JSONBooleanLiteral

            coerced = JSONBooleanLiteral(value)
        case int():
            from grammatica.builder.json_.integer import JSONIntegerLiteral

            coerced = JSONIntegerLiteral(value)
        case float():
            from grammatica.builder.json_.float_ import JSONFloatLiteral

            coerced = JSONFloatLiteral(value)
        case str():
            from grammatica.builder.json_.group.string import JSONStringLiteral

            coerced = JSONStringLiteral(value)
        case list():
            from grammatica.builder.json_.group.array_ import JSONArrayLiteral

            coerced = JSONArrayLiteral(value, item_ws=item_ws, key_ws=key_ws)
        case dict():
            from grammatica.builder.json_.group.object_ import JSONObject

            coerced = JSONObject(value, item_ws=item_ws, key_ws=key_ws)
        case _:
            raise TypeError(
                f"Expected str, bool, int, float, list, dict, or None, not {type(value).__name__!r}"
            )
    return coerced


# TODO: Known mypy bug requiring an implementation of the function inside the type checking block - https://github.com/python/mypy/issues/19169
# if TYPE_CHECKING:


@overload
def build_json_grammar(
    value: None,
    *,
    item_ws: Grammar | None,
    key_ws: Grammar | None,
) -> JSONNullLiteralGrammar: ...
@overload
def build_json_grammar(
    value: str,
    *,
    item_ws: Grammar | None,
    key_ws: Grammar | None,
) -> JSONStringLiteralGrammar: ...
@overload
def build_json_grammar(
    value: bool,  # noqa: FBT001
    *,
    item_ws: Grammar | None,
    key_ws: Grammar | None,
) -> JSONBooleanLiteralGrammar: ...
@overload
def build_json_grammar(
    value: int,
    *,
    item_ws: Grammar | None,
    key_ws: Grammar | None,
) -> JSONIntegerLiteralGrammar: ...
@overload
def build_json_grammar(
    value: float,
    *,
    item_ws: Grammar | None,
    key_ws: Grammar | None,
) -> JSONFloatLiteralGrammar: ...
@overload
def build_json_grammar(
    value: list[JSONValue],
    *,
    item_ws: Grammar | None,
    key_ws: Grammar | None,
) -> JSONArrayLiteralGrammar: ...
@overload
def build_json_grammar(
    value: dict[JSONObjectKey, JSONValue],
    *,
    item_ws: Grammar | None,
    key_ws: Grammar | None,
) -> JSONObjectGrammar: ...
@overload
def build_json_grammar(
    value: Composition,
    *,
    item_ws: Grammar | None,
    key_ws: Grammar | None,
) -> Grammar: ...
@overload
def build_json_grammar(
    value: G,
    *,
    item_ws: Grammar | None,
    key_ws: Grammar | None,
) -> G: ...
@overload
def build_json_grammar(
    value: JSONObjectKey,
    *,
    item_ws: Grammar | None,
    key_ws: Grammar | None,
) -> JSONStringLiteralGrammar | Grammar: ...
@overload
def build_json_grammar(
    value: JSONValue,
    *,
    item_ws: Grammar | None,
    key_ws: Grammar | None,
) -> (
    JSONNullLiteralGrammar
    | JSONStringLiteralGrammar
    | JSONBooleanLiteralGrammar
    | JSONIntegerLiteralGrammar
    | JSONFloatLiteralGrammar
    | JSONArrayLiteralGrammar
    | JSONObjectGrammar
    | Grammar
): ...


def build_json_grammar(
    value: None  # noqa: FBT001
    | str
    | bool
    | int
    | float
    | list[JSONValue]
    | dict[JSONObjectKey, JSONValue]
    | Grammar
    | Composition,
    *,
    item_ws: Grammar | None,
    key_ws: Grammar | None,
) -> (
    JSONNullLiteralGrammar
    | JSONStringLiteralGrammar
    | JSONBooleanLiteralGrammar
    | JSONIntegerLiteralGrammar
    | JSONFloatLiteralGrammar
    | JSONArrayLiteralGrammar
    | JSONObjectGrammar
    | Grammar
):
    """Build a grammar matching the JSON value.

    Args:
        value(str | bool | int | float | list[JSONValue] | dict[JSONObjectKey, JSONValue] | None | Grammar | Composition):
            value, Grammar, or Composition to match.
        item_ws (Grammar | None): Whitespace grammar between items.
        key_ws (Grammar | None): Whitespace grammar between keys and values.

    Returns:
        Grammar: Grammar that matches the value (JSON-serialized).
    """
    g: (
        JSONNullLiteralGrammar
        | JSONStringLiteralGrammar
        | JSONBooleanLiteralGrammar
        | JSONIntegerLiteralGrammar
        | JSONFloatLiteralGrammar
        | JSONArrayLiteralGrammar
        | JSONObjectGrammar
        | Grammar
    )
    match value:
        case None:
            g = _coerce_to_json_composition(value, _type_kind=_TypeKind.NONE).grammar()
        case str():
            g = _coerce_to_json_composition(value, _type_kind=_TypeKind.STRING).grammar()
        case bool():
            g = _coerce_to_json_composition(value, _type_kind=_TypeKind.BOOLEAN).grammar()
        case int():
            g = _coerce_to_json_composition(value, _type_kind=_TypeKind.INTEGER).grammar()
        case float():
            g = _coerce_to_json_composition(value, _type_kind=_TypeKind.FLOAT).grammar()
        case list():
            g = _coerce_to_json_composition(
                value,
                _type_kind=_TypeKind.LIST,
                item_ws=item_ws,
                key_ws=key_ws,
            ).grammar()
        case dict():
            g = _coerce_to_json_composition(
                value,
                _type_kind=_TypeKind.DICTIONARY,
                item_ws=item_ws,
                key_ws=key_ws,
            ).grammar()
        case Grammar():
            g = value
        case GroupJSONComposition():
            # TODO: Do not set item_ws and key_ws on JSON string compositions (probably refactor JSON string classes to not be a group JSON composition).
            if value.item_ws != item_ws:
                warnings.warn(
                    f"Updating item_ws from {value.item_ws!r} to {item_ws!r}",
                    UserWarning,
                    stacklevel=1,
                )
                value.item_ws = item_ws
            if value.key_ws != key_ws:
                warnings.warn(
                    f"Updating key_ws from {value.key_ws!r} to {key_ws!r}",
                    UserWarning,
                    stacklevel=1,
                )
                value.key_ws = key_ws
            g = value.grammar()
        case Composition():
            g = value.grammar()
        case _:
            raise TypeError(
                f"Expected str, bool, int, float, list, dict, None, Grammar, or Composition, not {type(value)}"
            )
    return g
