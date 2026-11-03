from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from grammatica.builder.json_ import JSONBoolean, JSONBooleanLiteral
from grammatica.grammar import String
from grammatica.grammar.group import Or

try:
    from ...helpers import fmt_result
except ImportError:
    import sys
    from os import path

    sys.path.append(path.dirname(path.dirname(path.dirname(path.dirname(path.abspath(__file__))))))
    from tests.helpers import fmt_result

if TYPE_CHECKING:
    from typing import Any


def test_boolean_literal_singleton() -> None:
    false_comp1 = JSONBooleanLiteral(False)
    false_comp2 = JSONBooleanLiteral(False)
    true_comp1 = JSONBooleanLiteral(True)
    true_comp2 = JSONBooleanLiteral(True)
    instances: list[JSONBooleanLiteral | None] = JSONBooleanLiteral.instances()
    assert len(instances) == 2
    assert not any(instance is None for instance in instances)
    assert false_comp1 is false_comp2 is instances[0]
    assert true_comp1 is true_comp2 is instances[1]


@pytest.mark.parametrize(
    "test_case",
    [
        {
            "description": "Literal true",
            "component": JSONBooleanLiteral(True),
            "expected": String("true"),
        },
        {
            "description": "Literal false",
            "component": JSONBooleanLiteral(False),
            "expected": String("false"),
        },
    ],
)
def test_json_boolean_literal_grammar(test_case: dict[str, Any]) -> None:
    actual = test_case["component"].grammar()
    assert actual == test_case["expected"], "\n".join(
        (
            f"Description: {test_case['description']!r}",
            f"Component: {fmt_result(test_case['component'])!s}",
            f"Expected: {fmt_result(test_case['expected'])!s}",
            f"Actual: {fmt_result(actual)!s}",
        )
    )


@pytest.mark.parametrize(
    "test_case",
    [
        {
            "description": "Literal true",
            "component": JSONBooleanLiteral(True),
            "expected": {"value": True},
        },
        {
            "description": "Literal false",
            "component": JSONBooleanLiteral(False),
            "expected": {"value": False},
        },
    ],
)
def test_json_boolean_literal_attrs_dict(test_case: dict[str, Any]) -> None:
    actual = test_case["component"].attrs_dict()
    assert actual == test_case["expected"], "\n".join(
        (
            f"Description: {test_case['description']!r}",
            f"Component: {fmt_result(test_case['component'])!s}",
            f"Expected: {fmt_result(test_case['expected'])!s}",
            f"Actual: {fmt_result(actual)!s}",
        )
    )


@pytest.mark.parametrize(
    "test_case",
    [
        {
            "description": "Literal true",
            "component": JSONBooleanLiteral(True),
            "expected": "JSONBooleanLiteral(value=True)",
        },
        {
            "description": "Literal false",
            "component": JSONBooleanLiteral(False),
            "expected": "JSONBooleanLiteral(value=False)",
        },
    ],
)
def test_json_boolean_literal_as_string(test_case: dict[str, Any]) -> None:
    actual = test_case["component"].as_string(indent=None)
    assert actual == test_case["expected"], "\n".join(
        (
            f"Description: {test_case['description']!r}",
            f"Component: {fmt_result(test_case['component'])!s}",
            f"Expected: {fmt_result(test_case['expected'])!s}",
            f"Actual: {fmt_result(actual)!s}",
        )
    )


def test_json_boolean_literal_copy() -> None:
    comp = JSONBooleanLiteral(True)
    copy = comp.copy()
    assert copy == comp
    assert copy is comp


def test_json_boolean_literal_copy_memoized() -> None:
    comp = JSONBooleanLiteral(True)
    copy = comp.copy(memo={id(comp): comp})
    assert copy is comp


def test_json_boolean_singleton() -> None:
    comp1 = JSONBoolean()
    comp2 = JSONBoolean()
    instance: JSONBoolean | None = JSONBoolean.instance()
    assert instance is not None
    assert comp1 is comp2 is instance


def test_json_boolean_grammar() -> None:
    comp = JSONBoolean()
    actual = comp.grammar()
    expected = Or([String("true"), String("false")])
    assert actual == expected, "\n".join(
        (
            f"Component: {fmt_result(comp)!s}",
            f"Expected: {fmt_result(expected)!s}",
            f"Actual: {fmt_result(actual)!s}",
        )
    )


def test_json_boolean_attrs_dict() -> None:
    comp = JSONBoolean()
    actual = comp.attrs_dict()
    expected: dict[str, Any] = {}
    assert actual == expected


def test_json_boolean_as_string() -> None:
    comp = JSONBoolean()
    actual = comp.as_string(indent=None)
    expected = "JSONBoolean()"
    assert actual == expected


def test_json_boolean_copy() -> None:
    comp = JSONBoolean()
    copy = comp.copy()
    assert copy == comp
    assert copy is comp


def test_json_boolean_copy_memoized() -> None:
    comp = JSONBoolean()
    copy = comp.copy(memo={id(comp): comp})
    assert copy is comp
