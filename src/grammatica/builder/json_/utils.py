"""Utilities for constructing a grammar that matches a JSON value."""

from __future__ import annotations

import logging
import warnings
from typing import (
    TYPE_CHECKING,
    TypeVar,
    overload,
)

from grammatica.builder.json_.type_aliases import JSONItemLike, JSONKeyLike

import grammatica.builder.json_
import grammatica.builder.json_.group
from grammatica.builder.base import Composition
from grammatica.grammar.base import Grammar

K = TypeVar("K", bound=JSONKeyLike)
V = TypeVar("V", bound=JSONItemLike)


logger: logging.Logger = logging.getLogger(__name__)


if TYPE_CHECKING:

    @overload
    def _coerce_to_json_composition(
        value: None, *, item_ws: Grammar | None, key_ws: Grammar | None
    ) -> grammatica.builder.json_.JSONNullLiteral: ...

    @overload
    def _coerce_to_json_composition(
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
    def _coerce_to_json_composition(
        value: str, *, item_ws: Grammar | None, key_ws: Grammar | None
    ) -> grammatica.builder.json_.JSONStringLiteral: ...

    @overload
    def _coerce_to_json_composition(
        value: list[V], *, item_ws: Grammar | None, key_ws: Grammar | None
    ) -> grammatica.builder.json_.JSONArrayLiteral[V]: ...

    @overload
    def _coerce_to_json_composition(
        value: dict[K, V], *, item_ws: Grammar | None, key_ws: Grammar | None
    ) -> grammatica.builder.json_.JSONObject[K, V]: ...


def _coerce_to_json_composition(
    value: str | bool | int | float | list[V] | dict[K, V] | None,  # noqa: FBT001
    *,
    item_ws: Grammar | None,
    key_ws: Grammar | None,
) -> (
    grammatica.builder.json_.JSONNullLiteral
    | grammatica.builder.json_.JSONBooleanLiteral
    | grammatica.builder.json_.JSONIntegerLiteral
    | grammatica.builder.json_.JSONFloatLiteral
    | grammatica.builder.json_.JSONStringLiteral
    | grammatica.builder.json_.JSONArrayLiteral[V]
    | grammatica.builder.json_.JSONObject[K, V]
):
    coerced: (
        grammatica.builder.json_.JSONNullLiteral
        | grammatica.builder.json_.JSONBooleanLiteral
        | grammatica.builder.json_.JSONIntegerLiteral
        | grammatica.builder.json_.JSONFloatLiteral
        | grammatica.builder.json_.JSONStringLiteral
        | grammatica.builder.json_.JSONArrayLiteral[V]
        | grammatica.builder.json_.JSONObject[K, V]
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
                f"Expected str, bool, int, float, list, dict, or None, not {type(value)}"
            )
    return coerced


def build_json_grammar(
    value: str | bool | int | float | list[V] | dict[K, V] | None | Grammar | Composition,  # noqa: FBT001
    *,
    item_ws: Grammar | None,
    key_ws: Grammar | None,
) -> Grammar:
    """Build a grammar matching the JSON value.

    Args:
        value(str | bool | int | float | list[JSONItemLike] | dict[JSONKeyLike, JSONItemLike] | None | Grammar | Composition):
            value, Grammar, or Composition to match.
        item_ws (Grammar | None): Whitespace grammar between items.
        key_ws (Grammar | None): Whitespace grammar between keys and values.

    Returns:
        Grammar: Grammar that matches the value (JSON-serialized), Grammar, or Composition.
    """
    match value:
        case Grammar():
            g = value.copy()
        case grammatica.builder.json_.group.GroupJSONComposition():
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
                | grammatica.builder.json_.JSONArrayLiteral[V]
                | grammatica.builder.json_.JSONObject[K, V]
            ) = _coerce_to_json_composition(value, item_ws=item_ws, key_ws=key_ws)
            g = coerced.grammar()
        case _:
            raise TypeError(
                f"Expected str, bool, int, float, list, dict, None, Grammar, or Composition, not {type(value)}"
            )
    return g
