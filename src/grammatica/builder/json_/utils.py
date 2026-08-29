"""Utilities for constructing a grammar that matches a JSON value."""

from __future__ import annotations

import logging
import warnings
from typing import (
    TYPE_CHECKING,
    TypeVar,
    overload,
)

import grammatica.builder.json_
from grammatica.builder.base import Composition
from grammatica.builder.json_.group.base import GroupJSONComposition
from grammatica.grammar.base import Grammar

if TYPE_CHECKING:
    from grammatica.builder.json_.type_aliases import JSONObjectKey, JSONValue


if TYPE_CHECKING:
    _K = TypeVar("_K", bound=JSONObjectKey)
    _V = TypeVar("_V", bound=JSONValue)

logger: logging.Logger = logging.getLogger(__name__)


if TYPE_CHECKING:

    @overload
    def coerce_to_json_composition(
        value: None,
        *,
        item_ws: Grammar | None,
        key_ws: Grammar | None,
    ) -> grammatica.builder.json_.JSONNullLiteral: ...

    @overload
    def coerce_to_json_composition(
        value: bool | int | float,  # noqa: FBT001
        *,
        item_ws: Grammar | None,
        key_ws: Grammar | None,
    ) -> (
        grammatica.builder.json_.JSONBooleanLiteral
        | grammatica.builder.json_.JSONIntegerLiteral
        | grammatica.builder.json_.JSONFloatLiteral
    ): ...

    @overload
    def coerce_to_json_composition(
        value: str,
        *,
        item_ws: Grammar | None,
        key_ws: Grammar | None,
    ) -> grammatica.builder.json_.JSONStringLiteral: ...

    @overload
    def coerce_to_json_composition(
        value: list[_V],
        *,
        item_ws: Grammar | None,
        key_ws: Grammar | None,
    ) -> grammatica.builder.json_.JSONArrayLiteral[_V]: ...

    @overload
    def coerce_to_json_composition(
        value: dict[_K, _V],
        *,
        item_ws: Grammar | None,
        key_ws: Grammar | None,
    ) -> grammatica.builder.json_.JSONObject[_K, _V]: ...


def coerce_to_json_composition(
    value: str | bool | int | float | list[_V] | dict[_K, _V] | None,  # noqa: FBT001
    *,
    item_ws: Grammar | None,
    key_ws: Grammar | None,
) -> (
    grammatica.builder.json_.JSONNullLiteral
    | grammatica.builder.json_.JSONBooleanLiteral
    | grammatica.builder.json_.JSONIntegerLiteral
    | grammatica.builder.json_.JSONFloatLiteral
    | grammatica.builder.json_.JSONStringLiteral
    | grammatica.builder.json_.JSONArrayLiteral[_V]
    | grammatica.builder.json_.JSONObject[_K, _V]
):
    coerced: (
        grammatica.builder.json_.JSONNullLiteral
        | grammatica.builder.json_.JSONBooleanLiteral
        | grammatica.builder.json_.JSONIntegerLiteral
        | grammatica.builder.json_.JSONFloatLiteral
        | grammatica.builder.json_.JSONStringLiteral
        | grammatica.builder.json_.JSONArrayLiteral[_V]
        | grammatica.builder.json_.JSONObject[_K, _V]
    )
    match value:
        case None:
            coerced = grammatica.builder.json_.JSONNullLiteral()
        case bool():
            coerced = grammatica.builder.json_.JSONBooleanLiteral(value)
        case int():
            coerced = grammatica.builder.json_.JSONIntegerLiteral(value)
        case float():
            coerced = grammatica.builder.json_.JSONFloatLiteral(value)
        case str():
            coerced = grammatica.builder.json_.JSONStringLiteral(value)
        case list():
            coerced = grammatica.builder.json_.JSONArrayLiteral(
                value, item_ws=item_ws, key_ws=key_ws
            )
        case dict():
            coerced = grammatica.builder.json_.JSONObject(
                value, item_ws=item_ws, key_ws=key_ws
            )
        case _:
            raise TypeError(
                f"Expected str, bool, int, float, list, dict, or None, not {type(value).__name__!r}"
            )
    return coerced


def build_json_grammar(
    value: str | bool | int | float | list[_V] | dict[_K, _V] | None | Grammar | Composition,  # noqa: FBT001
    *,
    item_ws: Grammar | None,
    key_ws: Grammar | None,
) -> Grammar:
    """Build a grammar matching the JSON value.

    Args:
        value(str | bool | int | float | list[JSONValue] | dict[JSONObjectKey, JSONValue] | None | Grammar | Composition):
            value, Grammar, or Composition to match.
        item_ws (Grammar | None): Whitespace grammar between items.
        key_ws (Grammar | None): Whitespace grammar between keys and values.

    Returns:
        Grammar: Grammar that matches the value (JSON-serialized).
    """
    g: Grammar
    match value:
        case Grammar():
            g = value
        case GroupJSONComposition():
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
        case str() | int() | float() | list() | dict() | None:
            coerced: (
                grammatica.builder.json_.JSONNullLiteral
                | grammatica.builder.json_.JSONBooleanLiteral
                | grammatica.builder.json_.JSONIntegerLiteral
                | grammatica.builder.json_.JSONFloatLiteral
                | grammatica.builder.json_.JSONStringLiteral
                | grammatica.builder.json_.JSONArrayLiteral[_V]
                | grammatica.builder.json_.JSONObject[_K, _V]
            ) = coerce_to_json_composition(value, item_ws=item_ws, key_ws=key_ws)
            g = coerced.grammar()
        case _:
            raise TypeError(
                f"Expected str, bool, int, float, list, dict, None, Grammar, or Composition, not {type(value)}"
            )
    return g
