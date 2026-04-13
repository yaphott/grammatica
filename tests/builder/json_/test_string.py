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

    sys.path.append(path.dirname(path.dirname(path.dirname(path.abspath(__file__)))))
    from tests.helpers import fmt_result

if TYPE_CHECKING:
    from typing import Any


@pytest.mark.parametrize(
    "test_case",
    [
        {
            "description": "Empty",
            "value": "",
            "ensure_ascii": False,
            "expected": String('""'),
        },
        {
            "description": "ASCII characters",
            "value": "gandalf",
            "ensure_ascii": False,
            "expected": String('"gandalf"'),
        },
        {
            "description": "Non-ASCII characters with ensure_ascii=True",
            "value": "gandalf😀",
            "ensure_ascii": True,
            "expected": String('"gandalf\\ud83d\\ude00"'),
        },
        {
            "description": "Non-ASCII characters with ensure_ascii=False",
            "value": "gandalf😀",
            "ensure_ascii": False,
            "expected": String('"gandalf😀"'),
        },
    ],
)
def test_json_string_literal_grammar(test_case: dict[str, Any]) -> None:
    component = JSONStringLiteral(test_case["value"], ensure_ascii=test_case["ensure_ascii"])
    actual = component.grammar()
    assert actual == test_case["expected"], "\n".join(
        (
            f"Description: {test_case['description']!r}",
            f"Value: {fmt_result(test_case['value'])!s}",
            f"Ensure ASCII: {fmt_result(test_case['ensure_ascii'])!s}",
            f"Expected: {fmt_result(test_case['expected'])!s}",
            f"Actual: {fmt_result(actual)!s}",
        )
    )


def test_json_string_literal_attrs_dict() -> None:
    component = JSONStringLiteral("gandalf😀", ensure_ascii=False)
    expected = {"value": "gandalf😀", "ensure_ascii": False}
    actual = component.attrs_dict()
    assert actual == expected, "\n".join(
        (
            f"Component: {fmt_result(component)!s}",
            f"Expected: {fmt_result(expected)!s}",
            f"Actual: {fmt_result(actual)!s}",
        )
    )


def test_json_string_literal_as_string() -> None:
    component = JSONStringLiteral("gandalf😀", ensure_ascii=False)
    expected = "JSONStringLiteral(value='gandalf😀', ensure_ascii=False)"
    actual = component.as_string(indent=None)
    assert actual == expected, "\n".join(
        (
            f"Component: {fmt_result(component)!s}",
            f"Expected: {fmt_result(expected)!s}",
            f"Actual: {fmt_result(actual)!s}",
        )
    )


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
                                char_ranges=[
                                    ("\x00", "\x1f"),
                                    ('"', '"'),
                                    ("\\", "\\"),
                                    ("\x7f", "\x7f"),
                                ],
                                negate=True,
                            ),
                            And(
                                subexprs=[
                                    String(value="\\"),
                                    Or(
                                        subexprs=[
                                            CharRange(
                                                char_ranges=[
                                                    ('"', '"'),
                                                    ("/", "/"),
                                                    ("\\", "\\"),
                                                    ("b", "b"),
                                                    ("f", "f"),
                                                    ("n", "n"),
                                                    ("r", "r"),
                                                    ("t", "t"),
                                                ],
                                                negate=False,
                                            ),
                                            And(
                                                subexprs=[
                                                    String(value="u"),
                                                    And(
                                                        subexprs=[
                                                            CharRange(char_ranges=[("0", "9"), ("A", "F"), ("a", "f")], negate=False)
                                                        ],
                                                        quantifier=(4, 4),
                                                    ),
                                                ],
                                                quantifier=(1, 1),
                                            ),
                                        ],
                                        quantifier=(1, 1),
                                    ),
                                ],
                                quantifier=(1, 1),
                            ),
                        ],
                        quantifier=(1, None),
                    ),
                    String(value='"'),
                ],
                quantifier=(1, 1),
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
    component = JSONString(quantifier=(1, None))
    expected = {
        "quantifier": (1, None),
        "item_ws": None,
        "key_ws": None,
    }
    actual = component.attrs_dict()
    assert actual == expected, "\n".join(
        (
            f"Component: {fmt_result(component)!s}",
            f"Expected: {fmt_result(expected)!s}",
            f"Actual: {fmt_result(actual)!s}",
        )
    )


def test_json_string_as_string() -> None:
    component = JSONString(quantifier=(0, None))
    expected = "JSONString(quantifier=(0, None), item_ws=None, key_ws=None)"
    actual = component.as_string(indent=None)
    assert actual == expected, "\n".join(
        (
            f"Component: {fmt_result(component)!s}",
            f"Expected: {fmt_result(expected)!s}",
            f"Actual: {fmt_result(actual)!s}",
        )
    )
