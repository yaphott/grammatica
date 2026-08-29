from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from grammatica.builder.json_ import JSONString, JSONStringLiteral
from grammatica.grammar import CharRange, String
from grammatica.grammar.group import And, Or

try:
    from ...helpers import fmt_result
except ImportError:
    import sys
    from os import path

    sys.path.append(path.dirname(path.dirname(path.dirname(path.dirname(path.abspath(__file__))))))
    from tests.helpers import fmt_result

if TYPE_CHECKING:
    from typing import Any


def test_json_string_literal_copies_value() -> None:
    choices = ["frodo", "sam"]
    comp = JSONStringLiteral(choices, ensure_ascii=False)
    assert (comp.value == comp.value) and (comp.value is not choices)


@pytest.mark.parametrize(
    "test_case",
    [
        {
            "description": "Empty",
            "component": JSONStringLiteral(""),
            "expected": String('""'),
        },
        {
            "description": "Empty sequence",
            "component": JSONStringLiteral([]),
            "expected": String('""'),
        },
        {
            "description": "ASCII characters",
            "component": JSONStringLiteral("gandalf"),
            "expected": String('"gandalf"'),
        },
        {
            "description": "Non-ASCII characters with ensure_ascii=True",
            "component": JSONStringLiteral("gandalf😀"),
            "expected": String('"gandalf\\ud83d\\ude00"'),
        },
        {
            "description": "Non-ASCII characters with ensure_ascii=False",
            "component": JSONStringLiteral("gandalf😀", ensure_ascii=False),
            "expected": String('"gandalf😀"'),
        },
        {
            "description": "Single choice",
            "component": JSONStringLiteral(["gandalf"]),
            "expected": String('"gandalf"'),
        },
        {
            "description": "Multiple choices",
            "component": JSONStringLiteral(["frodo", "sam"]),
            "expected": And(
                [
                    String('"'),
                    Or([String("frodo"), String("sam")]),
                    String('"'),
                ]
            ),
        },
    ],
)
def test_json_string_literal_grammar(test_case: dict[str, Any]) -> None:
    actual = test_case["component"].grammar()
    assert actual == test_case["expected"], "\n".join(
        (
            f"Component: {fmt_result(test_case['component'])!s}",
            f"Expected: {fmt_result(test_case['expected'])!s}",
            f"Actual: {fmt_result(actual)!s}",
        )
    )


def test_json_string_literal_attrs_dict() -> None:
    comp = JSONStringLiteral("gandalf", ensure_ascii=False)
    expected = {"value": ["gandalf"], "ensure_ascii": False}
    actual = comp.attrs_dict()
    assert actual == expected
    assert actual["value"] is comp.value


def test_json_string_literal_as_string() -> None:
    comp = JSONStringLiteral("gandalf😀", ensure_ascii=False)
    expected = "JSONStringLiteral(value=['gandalf😀'], ensure_ascii=False)"
    actual = comp.as_string(indent=None)
    assert actual == expected


def test_json_string_literal_copy() -> None:
    comp = JSONStringLiteral("hello")
    copy = comp.copy()
    assert copy == comp
    assert copy is not comp
    assert copy.value is not comp.value


def test_json_string_literal_copy_memoized() -> None:
    comp = JSONStringLiteral("gandalf😀", ensure_ascii=False)
    copy = comp.copy(memo={id(comp): comp})
    assert copy is comp


@pytest.mark.parametrize(
    "test_case",
    [
        {
            "description": "Empty",
            "component": JSONString(quantifier=(0, 0)),
            "expected": String('""'),
        },
        {
            "description": "Non-empty",
            "component": JSONString(quantifier=(1, None)),
            "expected": And(
                subexprs=[
                    String(value='"'),
                    Or(
                        subexprs=[
                            CharRange(
                                [("\x00", "\x1f"), ('"', '"'), ("\\", "\\"), ("\x7f", "\x7f")],
                                negate=True,
                            ),
                            And(
                                subexprs=[
                                    String(value="\\"),
                                    Or(
                                        subexprs=[
                                            CharRange(
                                                [
                                                    ('"', '"'),
                                                    ("/", "/"),
                                                    ("\\", "\\"),
                                                    ("b", "b"),
                                                    ("f", "f"),
                                                    ("n", "n"),
                                                    ("r", "r"),
                                                    ("t", "t"),
                                                ],
                                            ),
                                            And(
                                                subexprs=[
                                                    String(value="u"),
                                                    And(
                                                        subexprs=[
                                                            CharRange([("0", "9"), ("A", "F"), ("a", "f")]),
                                                        ],
                                                        quantifier=(4, 4),
                                                    ),
                                                ],
                                            ),
                                        ],
                                    ),
                                ],
                            ),
                        ],
                        quantifier=(1, None),
                    ),
                    String(value='"'),
                ],
            ),
        },
    ],
)
def test_json_string_grammar(test_case: dict[str, Any]) -> None:
    actual = test_case["component"].grammar()
    assert actual == test_case["expected"], "\n".join(
        (
            f"Component: {fmt_result(test_case['component'])!s}",
            f"Expected: {fmt_result(test_case['expected'])!s}",
            f"Actual: {fmt_result(actual)!s}",
        )
    )


def test_json_string_attrs_dict() -> None:
    comp = JSONString(quantifier=(1, None))
    expected = {
        "quantifier": (1, None),
        "item_ws": None,
        "key_ws": None,
        "is_multiline": False,
    }
    actual = comp.attrs_dict()
    assert actual == expected
    assert (actual["item_ws"] is expected["item_ws"]) and (actual["key_ws"] is expected["key_ws"])


def test_json_string_as_string() -> None:
    comp = JSONString(quantifier=(0, None))
    expected = "JSONString(quantifier=(0, None), item_ws=None, key_ws=None, is_multiline=False)"
    actual = comp.as_string(indent=None)
    assert actual == expected, "\n".join(
        (
            f"Expected: {expected!s}",
            f"Actual: {actual!s}",
        )
    )
    expected = "\n".join(
        (
            "JSONString(",
            "    quantifier=(0, None),",
            "    item_ws=None,",
            "    key_ws=None,",
            "    is_multiline=False",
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


def test_json_string_copy() -> None:
    comp = JSONString(quantifier=(1, None))
    copy = comp.copy()
    assert copy == comp
    assert copy is not comp


def test_json_string_copy_memoized() -> None:
    comp = JSONString(quantifier=(1, None))
    copy = comp.copy(memo={id(comp): comp})
    assert copy is comp
