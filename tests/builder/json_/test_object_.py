from __future__ import annotations

from typing import Any

import pytest

from grammatica.builder.json_ import JSONObject
from grammatica.grammar import String
from grammatica.grammar.group import And

try:
    from ...helpers import fmt_result
except ImportError:
    import sys
    from os import path

    sys.path.append(path.dirname(path.dirname(path.dirname(path.dirname(path.abspath(__file__))))))
    from tests.helpers import fmt_result


def test_json_object_shallow_copies_value() -> None:
    g = String("gandalf")

    value = [("name", g)]
    comp = JSONObject(value)
    assert (comp.value == value) and (comp.value is not value)
    assert comp.value[0][1] is g

    value = {"name": g}
    comp = JSONObject(value)
    assert comp.value == list(map(tuple, value.items()))
    assert comp.value[0][1] is g


@pytest.mark.parametrize(
    "test_case",
    [
        {
            "description": "Empty dict",
            "component": JSONObject[Any, Any]({}),
            "expected": String("{}"),
        },
        {
            "description": "Empty sequence",
            "component": JSONObject[Any, Any]([]),
            "expected": String("{}"),
        },
        {
            "description": "Multiple keys without whitespace",
            "component": JSONObject[str, int]({"a": 0}),
            "expected": And([String("{"), String('"a"'), String(":"), String("0"), String("}")]),
        },
        {
            "description": "Multiple keys with whitespace",
            "component": JSONObject[str, int]({"a": 0}, key_ws=String(" ")),
            "expected": And([String("{"), String('"a"'), String(":"), String(" "), String("0"), String("}")]),
        },
        {
            "description": "Multiple keys without whitespace",
            "component": JSONObject[str, int]({"a": 0, "b": 1, "c": 2}),
            "expected": And(
                [
                    String("{"),
                    *[String('"a"'), String(":"), String("0")],
                    String(","),
                    *[String('"b"'), String(":"), String("1")],
                    String(","),
                    *[String('"c"'), String(":"), String("2")],
                    String("}"),
                ]
            ),
        },
        {
            "description": "Multiple keys with single-line item whitespace",
            "component": JSONObject[str, int](
                {"a": 0, "b": 1, "c": 2},
                item_ws=And([String(" ")], quantifier=(0, 1)),
            ),
            "expected": And(
                [
                    String("{"),
                    *[String('"a"'), String(":"), String("0")],
                    String(","),
                    And([String(" ")], quantifier=(0, 1)),
                    *[String('"b"'), String(":"), String("1")],
                    String(","),
                    And([String(" ")], quantifier=(0, 1)),
                    *[String('"c"'), String(":"), String("2")],
                    String("}"),
                ]
            ),
        },
        {
            "description": "Multiple keys with multi-line item whitespace",
            "component": JSONObject[str, int](
                {"a": 0, "b": 1, "c": 2},
                item_ws=String("\n  "),
                key_ws=String(" "),
                is_multiline=True,
            ),
            "expected": And(
                [
                    String("{"),
                    String("\n  "),
                    *[String('"a"'), String(":"), String(" "), String("0")],
                    String(","),
                    String("\n  "),
                    *[String('"b"'), String(":"), String(" "), String("1")],
                    String(","),
                    String("\n  "),
                    *[String('"c"'), String(":"), String(" "), String("2")],
                    String("\n  "),
                    String("}"),
                ]
            ),
        },
    ],
)
def test_json_object_grammar(test_case: dict[str, Any]) -> None:
    actual = test_case["component"].grammar()
    assert actual == test_case["expected"], "\n".join(
        (
            f"Component: {fmt_result(test_case['component'])!s}",
            f"Expected: {fmt_result(test_case['expected'])!s}",
            f"Actual: {fmt_result(actual)!s}",
        )
    )


def test_json_object_attrs_dict() -> None:
    zero_grammar = String("0")
    item_ws = String("\n  ")
    key_ws = String(" ")
    comp = JSONObject[str, String | int](
        {"a": zero_grammar, "b": 1},
        item_ws=item_ws,
        key_ws=key_ws,
        is_multiline=True,
    )
    expected: dict[str, Any] = {
        "value": [("a", zero_grammar), ("b", 1)],
        "quantifier": (1, 1),
        "item_ws": item_ws,
        "key_ws": key_ws,
        "is_multiline": True,
    }
    actual = comp.attrs_dict()
    assert actual == expected
    assert actual["value"] == expected["value"]
    assert actual["value"][0][1] is actual["value"][0][1]
    assert actual["item_ws"] is expected["item_ws"]
    assert actual["key_ws"] is expected["key_ws"]


def test_json_object_as_string() -> None:
    item_ws = String("\n  ")
    key_ws = String(" ")
    comp = JSONObject(
        {"a": 0},
        item_ws=item_ws,
        key_ws=key_ws,
        is_multiline=True,
    )
    expected = "".join(
        (
            "JSONObject(",
            "value=[('a', 0)], ",
            "quantifier=(1, 1), ",
            "item_ws=String(value='\\n  '), ",
            "key_ws=String(value=' '), ",
            "is_multiline=True",
            ")",
        )
    )
    actual = comp.as_string(indent=None)
    assert actual == expected, "\n".join(
        (
            f"Expected: {expected!s}",
            f"Actual: {actual!s}",
        )
    )
    expected = "\n".join(
        (
            "JSONObject(",
            "    value=[",
            "        ('a', 0)",
            "    ],",
            "    quantifier=(1, 1),",
            "    item_ws=String(value='\\n  '),",
            "    key_ws=String(value=' '),",
            "    is_multiline=True",
            ")",
        )
    )
    actual = comp.as_string(indent=4)
    assert actual == expected, "\n".join(
        (
            f"Expected: {expected!s}",
            f"Actual: {actual!s}",
        )
    )


def test_json_object_copy() -> None:
    item_ws = String("\n  ")
    key_ws = String(" ")
    comp = JSONObject[str | String, int | String](
        [("a", 0), (String("'b'"), String("1"))],
        item_ws=item_ws,
        key_ws=key_ws,
        is_multiline=True,
    )
    copy = comp.copy()
    assert copy == comp
    assert copy is not comp
    assert len(copy.value) == len(comp.value)
    for (cp_k, cp_v), (k, v) in zip(copy.value, comp.value):
        assert cp_k == k
        if isinstance(k, str):
            assert cp_k is k
        else:
            assert cp_k is not k
        assert cp_v == v
        if isinstance(v, int):
            assert cp_v is v
        else:
            assert cp_v is not v
    assert copy.item_ws is not comp.item_ws
    assert copy.key_ws is not key_ws


def test_json_object_copy_memoized() -> None:
    item_ws = String("\n  ")
    key_ws = String(" ")
    comp = JSONObject[str | String, int | String](
        [("a", 0), (String("'b'"), String("1"))],
        item_ws=item_ws,
        key_ws=key_ws,
        is_multiline=True,
    )
    copy = comp.copy(memo={id(comp): comp})
    assert copy is comp
