from __future__ import annotations

from typing import TYPE_CHECKING

from grammatica.builder.json_ import JSONNullLiteral
from grammatica.grammar import String

try:
    from ...helpers import fmt_result
except ImportError:
    import sys
    from os import path

    sys.path.append(path.dirname(path.dirname(path.dirname(path.dirname(path.abspath(__file__))))))
    from tests.helpers import fmt_result


if TYPE_CHECKING:
    from typing import Any


def test_json_null_literal_singleton() -> None:
    assert JSONNullLiteral() is JSONNullLiteral()


def test_json_null_literal_grammar() -> None:
    component = JSONNullLiteral()
    expected = String("null")
    actual = component.grammar()
    assert actual == expected, "\n".join(
        (
            f"Component: {fmt_result(component)!s}",
            f"Expected: {fmt_result(expected)!s}",
            f"Actual: {fmt_result(actual)!s}",
        )
    )


def test_json_null_literal_attrs_dict() -> None:
    component = JSONNullLiteral()
    expected: dict[str, Any] = {}
    actual = component.attrs_dict()
    assert actual == expected, "\n".join(
        (
            f"Component: {fmt_result(component)!s}",
            f"Expected: {fmt_result(expected)!s}",
            f"Actual: {fmt_result(actual)!s}",
        )
    )


def test_json_null_literal_as_string() -> None:
    component = JSONNullLiteral()
    expected = "JSONNullLiteral()"
    actual = repr(component)
    assert actual == expected, "\n".join(
        (
            f"Component: {fmt_result(component)!s}",
            f"Expected: {fmt_result(expected)!s}",
            f"Actual: {fmt_result(actual)!s}",
        )
    )
