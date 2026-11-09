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
    comp1 = JSONNullLiteral()
    comp2 = JSONNullLiteral()
    instance: JSONNullLiteral | None = JSONNullLiteral.instance()
    assert instance is not None
    assert comp1 is comp2 is instance is not None


def test_json_null_literal_grammar() -> None:
    comp = JSONNullLiteral()
    expected = String("null")
    actual = comp.grammar()
    assert actual == expected, "\n".join(
        (
            f"Component: {fmt_result(comp)!s}",
            f"Expected: {fmt_result(expected)!s}",
            f"Actual: {fmt_result(actual)!s}",
        )
    )


def test_json_null_literal_attrs_dict() -> None:
    comp = JSONNullLiteral()
    expected: dict[str, Any] = {}
    actual = comp.attrs_dict()
    assert actual == expected


def test_json_null_literal_as_string() -> None:
    comp = JSONNullLiteral()
    expected = "JSONNullLiteral()"
    actual = comp.as_string()
    assert actual == expected


def test_json_null_literal_copy() -> None:
    comp = JSONNullLiteral()
    copy = comp.copy()
    assert copy == comp
    assert copy is comp


def test_json_null_literal_copy_memoized() -> None:
    comp = JSONNullLiteral()
    copy = comp.copy(memo={id(comp): comp})
    assert copy is comp
