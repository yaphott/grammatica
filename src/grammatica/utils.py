"""General utility functions."""

from __future__ import annotations

from decimal import Decimal
from typing import (
    TYPE_CHECKING,
    Any,
    TypeVar,
)

if TYPE_CHECKING:
    from collections.abc import Hashable
    from typing import overload

    from grammatica.type_aliases import PyScalar

    from grammatica.base import Component


__all__ = [
    "coerce_to_hashable",
    "escape_char",
    "value_to_string",
]


if TYPE_CHECKING:
    _T = TypeVar("_T", bound=Any)
    _T_co = TypeVar("_T_co", bound=Any, covariant=True)

    _HashableT = TypeVar("_HashableT", bound=Hashable)
    _PyScalarT = TypeVar("_PyScalarT", bound=PyScalar)
    _ComponentT = TypeVar("_ComponentT", bound=Component)


def escape_char(char: str) -> str:
    r"""Return the Unicode escape sequence for a character.

    Args:
        char (str): Character to escape.

    Returns:
        str: Escaped character.

    Examples:
        >>> from grammatica.utils import escape_char
        >>> escape_char("a")
        ... "\x61"
        >>> escape_char("Δ")
        ... "\x394"
        >>> escape_char("😀")
        ... "\x1f600"
    """
    return f"\\x{ord(char):02X}"


def _value_is_simple(
    value: bool | int | float | str | Any | None,  # noqa: FBT001
) -> bool:
    if value is None:
        return True
    if isinstance(value, (int, float, str)):
        return True
    return False


def _pycollection_to_string(
    value: tuple[Any, ...] | list[Any] | set[Any] | frozenset[Any],
    indent: int | None,
) -> str:
    value_t = type(value)
    value_n = len(value)

    prefix: str
    suffix: str
    allow_trailing_comma: bool
    match value:
        case tuple():
            if value_t is tuple:
                prefix = "("
            else:
                prefix = value_t.__name__ + "("
            suffix = ")"
            allow_trailing_comma = value_n == 1
        case list():
            if value_t is list:
                prefix = "["
            else:
                prefix = value_t.__name__ + "["
            suffix = "]"
            allow_trailing_comma = False
        case set() | frozenset():
            if value_n < 1:
                return value_t.__name__ + "()"
            if value_t is set:
                prefix, suffix = "{", "}"
            else:
                prefix = value_t.__name__ + "({"
                suffix = "})"
            allow_trailing_comma = False
        case _:
            raise TypeError(f"Unsupported collection type: {type(value).__name__!r}")

    msg = prefix
    if (indent is None) or all(map(_value_is_simple, value)):
        # Single line
        for i, subvalue in enumerate(value):
            if i > 0:
                msg += ", "
            msg += value_to_string(subvalue, indent=None)
            if allow_trailing_comma and (i >= value_n - 1):
                msg += ","
    else:
        # Multiple lines
        for i, subvalue in enumerate(value):
            if i > 0:
                msg += ","
            msg += "\n" + (" " * indent)
            msg += value_to_string(subvalue, indent=indent).replace(
                "\n",
                "\n" + (" " * indent),
            )
            if i >= value_n - 1:
                if allow_trailing_comma:
                    msg += ","
                msg += "\n"
    msg += suffix
    return msg


def _pymapping_to_string(value: dict[Any, Any], indent: int | None) -> str:
    value_t = type(value)
    keys = tuple(value)
    keys_n = len(keys)
    if value_t is dict:
        prefix, suffix = "{", "}"
    else:
        prefix = value_t.__name__ + "({"
        suffix = "})"
    if keys_n < 1:
        return prefix + suffix
    msg = ""
    if indent is None:
        for i, k in enumerate(keys, start=1):
            msg += (
                value_to_string(k, indent=indent)
                + ": "
                + value_to_string(value[k], indent=indent)
            )
            if i < keys_n:
                msg += ", "
    else:
        indent_str = " " * indent
        msg += "\n"
        for i, k in enumerate(keys, start=1):
            msg += (
                indent_str
                + value_to_string(k, indent=indent)
                + ": "
                + value_to_string(value[k], indent=indent).replace("\n", "\n" + indent_str)
            )
            if i < keys_n:
                msg += ","
            msg += "\n"
    return prefix + msg + suffix


def value_to_string(
    value: bool  # noqa: FBT001
    | int
    | float
    | Decimal
    | bytes
    | bytearray
    | str
    | set[Any]
    | frozenset[Any]
    | tuple[Any, ...]
    | list[Any]
    | dict[Any, Any]
    | Component
    | None,
    indent: int | None,
) -> str:
    """Create a string representation of a value.

    Args:
        value (bool | int | float | Decimal | bytes | bytearray | str | set[Any] | frozenset[Any] | tuple[Any, ...] | list[Any] | dict[Any, Any] | Component | None):
            Value to represent as a string.
        indent (int | None): Indentation level, or None for no indentation.

    Returns:
        str: String representation of the value.

    Raises:
        TypeError: If the type of ``value`` is unsupported.
    """
    from grammatica.base import Component

    result: str
    match value:
        case None:
            result = "None"
        case bool():
            result = "True" if value else "False"
        case int() | float():
            result = str(value)
        case Decimal():
            result = repr(value)
        case bytes() | bytearray() | str():
            result = repr(value)
        case tuple() | list() | set() | frozenset():
            result = _pycollection_to_string(value, indent=indent)
        case dict():
            result = _pymapping_to_string(value, indent=indent)
        case Component():
            result = value.as_string(indent=indent)
        case _:
            raise TypeError(f"Unsupported type: {type(value).__name__!r}")
    return result


if TYPE_CHECKING:

    @overload
    def coerce_to_hashable(value: bytearray) -> tuple[type[bytearray], bytes]: ...
    @overload
    def coerce_to_hashable(value: _PyScalarT) -> _PyScalarT: ...
    @overload
    def coerce_to_hashable(
        value: list[_T_co],
    ) -> tuple[type[list[_T_co]], tuple[Hashable, ...]]: ...
    @overload
    def coerce_to_hashable(
        value: tuple[_T, ...],
    ) -> tuple[type[tuple[_T, ...]], tuple[Hashable, ...]]: ...
    @overload
    def coerce_to_hashable(
        value: set[_HashableT],
    ) -> tuple[type[set[_HashableT]], frozenset[_HashableT]]: ...
    @overload
    def coerce_to_hashable(value: frozenset[_HashableT]) -> frozenset[_HashableT]: ...
    @overload
    def coerce_to_hashable(
        value: dict[_HashableT, _T],
    ) -> tuple[type[dict[_HashableT, _T]], tuple[tuple[_HashableT, Hashable], ...]]: ...
    @overload
    def coerce_to_hashable(value: _ComponentT) -> _ComponentT: ...
    # Fallback
    @overload
    def coerce_to_hashable(
        value: (  # noqa: FBT001
            bool
            | int
            | float
            | complex
            | str
            | bytes
            | bytearray
            | list[_T_co]
            | tuple[_T, ...]
            | set[_HashableT]
            | frozenset[_HashableT]
            | dict[_HashableT, _T]
            | Component
            | None
        ),
    ) -> Hashable: ...


def coerce_to_hashable(
    value: (  # noqa: FBT001
        bool
        | int
        | float
        | complex
        | str
        | bytes
        | bytearray
        | list[_T_co]
        | tuple[_T, ...]
        | set[_HashableT]
        | frozenset[_HashableT]
        | dict[_HashableT, _T]
        | Component
        | None
    ),
) -> Hashable:
    """Coerce a value to be hashable.

    Args:
        value (bool | int | float | complex | str | bytes | bytearray | list[Any] | tuple[Any, ...] | set[Hashable] | frozenset[Hashable] | dict[Hashable, Any] | Component | None):
            Value to coerce.

    Returns:
        Hashable: Value coerced to hashable.

    Raises:
        ValueError: If the type of ``value`` is unsupported.
    """
    from grammatica.base import Component

    coerced: (
        bool
        | int
        | float
        | complex
        | str
        | bytes
        | tuple[type[bytearray], bytes]
        | tuple[type[list[_T_co]], tuple[Hashable, ...]]
        | tuple[type[tuple[_T, ...]], tuple[Hashable, ...]]
        | tuple[type[set[_HashableT]], frozenset[_HashableT]]
        | frozenset[_HashableT]
        | tuple[type[dict[_HashableT, _T]], tuple[tuple[_HashableT, Hashable], ...]]
        | Component
        | None
    )
    match value:
        case None | bool() | int() | float() | complex() | str() | bytes():
            coerced = value
        case bytearray():
            coerced = (type(value), bytes(value))
        case list():
            coerced = (
                type(value),
                tuple(map(coerce_to_hashable, value)),
            )
        case tuple():
            coerced = (
                type(value),
                tuple(map(coerce_to_hashable, value)),
            )
        case set():
            coerced = (type(value), frozenset(value))
        case frozenset():
            coerced = value
        case dict():
            coerced = (
                type(value),
                tuple((k, coerce_to_hashable(v)) for k, v in value.items()),
            )
        case Component():
            coerced = value
        case _:
            raise TypeError(f"Unsupported type: {type(value).__name__!r}")
    return coerced
