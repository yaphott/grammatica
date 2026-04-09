"""Utility functions for JSON compositions and building grammars to match JSON values."""

from __future__ import annotations

import logging
import sys
from typing import (
    TYPE_CHECKING,
    TypeVar,
    overload,
)

from grammatica.builder.base import Composition
from grammatica.builder.json_.type_aliases import JSONItemLike, JSONPrimitive
from grammatica.grammar.base import Grammar

if sys.version_info >= (3, 11):
    from typing import assert_never
else:
    from typing_extensions import assert_never

if TYPE_CHECKING:
    from grammatica.builder.json_ import JSONBooleanLiteral
    from grammatica.builder.json_.float_ import JSONFloatLiteral
    from grammatica.builder.json_.group.array_ import JSONArrayLiteral
    from grammatica.builder.json_.group.object_ import JSONObject
    from grammatica.builder.json_.group.string import JSONStringLiteral
    from grammatica.builder.json_.integer import JSONIntegerLiteral
    from grammatica.builder.json_.null import JSONNullLiteral
    from grammatica.builder.json_.type_aliases import JSONPrimitive


T = TypeVar("T", bound=JSONItemLike)
U = TypeVar("U", bound=JSONItemLike)
V = TypeVar("V", bound=JSONItemLike)


logger: logging.Logger = logging.getLogger(__name__)


@overload
def _coerce_to_json_composition(
    value: None, *, item_ws: Grammar | None, key_ws: Grammar | None
) -> JSONNullLiteral: ...


@overload
def _coerce_to_json_composition(
    value: bool | int | float,  # noqa: FBT001
    *,
    item_ws: Grammar | None,
    key_ws: Grammar | None,
) -> JSONBooleanLiteral | JSONIntegerLiteral | JSONFloatLiteral: ...


@overload
def _coerce_to_json_composition(
    value: str, *, item_ws: Grammar | None, key_ws: Grammar | None
) -> JSONStringLiteral: ...


@overload
def _coerce_to_json_composition(
    value: list[T], *, item_ws: Grammar | None, key_ws: Grammar | None
) -> JSONArrayLiteral[T]: ...


@overload
def _coerce_to_json_composition(
    value: dict[U, V], *, item_ws: Grammar | None, key_ws: Grammar | None
) -> JSONObject[U, V]: ...


def _coerce_to_json_composition(
    value: None | bool | int | float | str | list[T] | dict[U, V],  # noqa: FBT001
    *,
    item_ws: Grammar | None,
    key_ws: Grammar | None,
) -> (
    JSONNullLiteral
    | JSONBooleanLiteral
    | JSONIntegerLiteral
    | JSONFloatLiteral
    | JSONStringLiteral
    | JSONArrayLiteral[T]
    | JSONObject[U, V]
):
    coerced: (
        JSONNullLiteral
        | JSONBooleanLiteral
        | JSONIntegerLiteral
        | JSONFloatLiteral
        | JSONStringLiteral
        | JSONArrayLiteral[T]
        | JSONObject[U, V]
    )
    match value:
        case None:
            from grammatica.builder.json_.null import JSONNullLiteral

            coerced = JSONNullLiteral()
        case bool():
            from grammatica.builder.json_ import JSONBooleanLiteral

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

            coerced = JSONArrayLiteral(
                value,
                item_ws=item_ws,
                key_ws=key_ws,
            )
        case dict():
            from grammatica.builder.json_.group.object_ import JSONObject

            coerced = JSONObject(list(value.items()), item_ws=item_ws, key_ws=key_ws)
        case _:
            assert_never(value)
    return coerced


def build_json_grammar(
    value: Grammar | Composition | JSONPrimitive | list[T] | dict[U, V],
    *,
    item_ws: Grammar | None,
    key_ws: Grammar | None,
) -> Grammar:
    """Build a grammar matching the JSON value.

    Args:
        value(Grammar | Composition | JSONPrimitive | list[JSONItemLike] | dict[JSONItemLike, JSONItemLike]):
            JSON object, Grammar, or Composition to match.
        item_ws (Grammar | None): Whitespace grammar between items.
        key_ws (Grammar | None): Whitespace grammar between keys and values.

    Returns:
        Grammar: Grammar for the value.
    """
    from grammatica.builder.json_.group.base import GroupJSONComposition

    if isinstance(value, Grammar):
        g = value.copy()
    elif isinstance(value, GroupJSONComposition):
        if value.item_ws != item_ws:
            logger.warning("Updating item_ws: %r -> %r", value.item_ws, item_ws)
            value.item_ws = item_ws
        if value.key_ws != key_ws:
            logger.warning("Updating key_ws: %r -> %r", value.key_ws, key_ws)
            value.key_ws = key_ws
        g = value.grammar()
    elif isinstance(value, Composition):
        g = value.grammar()
    else:
        coerced: (
            JSONNullLiteral
            | JSONBooleanLiteral
            | JSONIntegerLiteral
            | JSONFloatLiteral
            | JSONStringLiteral
            | JSONArrayLiteral[T]
            | JSONObject[U, V]
        ) = _coerce_to_json_composition(value, item_ws=item_ws, key_ws=key_ws)
        g = coerced.grammar()
    return g
