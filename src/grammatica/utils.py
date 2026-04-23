"""General utility functions."""

from __future__ import annotations

import sys
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

if sys.version_info >= (3, 12):
    from typing import TypeAliasType
else:
    from typing_extensions import TypeAliasType

if TYPE_CHECKING:
    from grammatica.base import Component


__all__ = [
    "escape_char",
    "value_to_string",
]

PyValue = TypeAliasType("PyValue", "PyPrimitive | PyCollection | PyMapping")
PyPrimitive = TypeAliasType(
    "PyPrimitive",
    None | bool | int | float | bytes | bytearray | str,
)
PyCollection = TypeAliasType(
    "PyCollection",
    tuple[PyValue, ...] | list[PyValue] | set[PyValue] | frozenset[PyValue],
)
PyMapping = TypeAliasType("PyMapping", Mapping[PyValue, PyValue])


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


def _collection_to_string(
    value: PyCollection,
    indent: int | None,
) -> str:
    value_n = len(value)

    prefix: str
    suffix: str
    allow_trailing_comma: bool
    match value:
        case tuple():
            if value_n < 1:
                return "()"
            prefix, suffix = "(", ")"
            allow_trailing_comma = len(value) == 1
        case list():
            if value_n < 1:
                return "[]"
            prefix, suffix = "[", "]"
            allow_trailing_comma = False
        case set():
            if value_n < 1:
                return "set()"
            prefix, suffix = "{", "}"
            allow_trailing_comma = False
        case frozenset():
            if value_n < 1:
                return "frozenset()"
            prefix, suffix = "frozenset({", "})"
            allow_trailing_comma = False
        case _:
            raise TypeError(f"Unsupported value type: {type(value).__name__!r}")

    msg = prefix
    if (indent is None) or all(map(_value_is_simple, value)):
        # Render as a single line
        for i, subvalue in enumerate(value):
            if i > 0:
                msg += ", "
            msg += value_to_string(subvalue, indent=None)
            if allow_trailing_comma and (i >= value_n - 1):
                msg += ","
    else:
        # Render as multiple lines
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


def _mapping_to_string(value: PyMapping, indent: int | None) -> str:
    msg = "{"
    for j, k in enumerate(tuple(value)):
        subkey, subvalue = k, value[k]
        if indent is None:
            if j > 0:
                msg += ", "
        else:
            if j > 0:
                msg += ","
            msg += "\n" + (" " * indent)
        msg += value_to_string(subkey, indent=indent) + ": "
        if indent is None:
            msg += value_to_string(subvalue, indent=indent)
        else:
            msg += value_to_string(subvalue, indent=indent).replace(
                "\n",
                "\n" + (" " * indent),
            )
            if j == len(value) - 1:
                msg += "\n"
    msg += "}"
    return msg


def value_to_string(value: PyValue | Component, indent: int | None) -> str:
    """Create a string representation of a value.

    Args:
        value (PyValue | Component): Value to represent as a string.
        indent (int | None): Indentation level, or None for no indentation.

    Returns:
        str: String representation of the value.

    Raises:
        ValueError: If the value type is unsupported.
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
        case bytes() | bytearray() | str():
            result = repr(value)
        case tuple() | list() | set() | frozenset():
            result = _collection_to_string(value, indent=indent)
        case Mapping():
            result = _mapping_to_string(value, indent=indent)
        case Component():
            result = value.as_string(indent=indent)
        case _:
            raise TypeError(f"Unsupported value type: {type(value).__name__!r}")
    return result
