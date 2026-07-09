"""General utility functions."""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from grammatica.base import Component


__all__ = [
    "escape_char",
    "value_to_string",
]


def escape_char(char: str) -> str:
    r"""Create the Unicode escape sequence for a character.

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


def _value_is_simple(value: Any) -> bool:
    """Determine if a value is simple (None, bool, int, float, or str).

    Args:
        value (Any): Value to check.

    Returns:
        bool: True if the value is simple, False otherwise.
    """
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
            raise TypeError(f"Unsupported collection: {type(value).__name__!r}")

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
    value: None  # noqa: FBT001
    | bool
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
    | Component,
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
        TypeError: If the type of the value is unsupported.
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
