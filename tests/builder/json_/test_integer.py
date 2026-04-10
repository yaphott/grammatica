from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from grammatica.builder.json_ import JSONInteger, JSONIntegerLiteral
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
            "description": "Large negative",
            "component": JSONIntegerLiteral(-1234567890),
            "expected": String("-1234567890"),
        },
        {
            "description": "Negative",
            "component": JSONIntegerLiteral(-42),
            "expected": String("-42"),
        },
        {
            "description": "Zero",
            "component": JSONIntegerLiteral(0),
            "expected": String("0"),
        },
        {
            "description": "Positive",
            "component": JSONIntegerLiteral(42),
            "expected": String("42"),
        },
        {
            "description": "Large positive",
            "component": JSONIntegerLiteral(1234567890),
            "expected": String("1234567890"),
        },
    ],
)
def test_json_integer_literal_grammar(test_case: dict[str, Any]) -> None:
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
            "description": "Negative integer literal",
            "component": JSONIntegerLiteral(-42),
            "expected": {"value": -42},
        },
        {
            "description": "Zero literal",
            "component": JSONIntegerLiteral(0),
            "expected": {"value": 0},
        },
        {
            "description": "Positive integer literal",
            "component": JSONIntegerLiteral(42),
            "expected": {"value": 42},
        },
    ],
)
def test_json_integer_literal_attrs_dict(test_case: dict[str, Any]) -> None:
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
            "description": "Negative integer literal",
            "component": JSONIntegerLiteral(-42),
            "expected": "JSONIntegerLiteral(value=-42)",
        },
        {
            "description": "Zero literal",
            "component": JSONIntegerLiteral(0),
            "expected": "JSONIntegerLiteral(value=0)",
        },
        {
            "description": "Positive integer literal",
            "component": JSONIntegerLiteral(42),
            "expected": "JSONIntegerLiteral(value=42)",
        },
    ],
)
def test_json_integer_literal_as_string(test_case: dict[str, Any]) -> None:
    actual = test_case["component"].as_string(indent=None)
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
            "description": "Single negative integer: [-1, -1]",
            "component": JSONInteger(minval=-1, maxval=-1),
            "expected": And([String("-"), String("1")]),
        },
        {
            "description": "Single zero integer: [0, 0]",
            "component": JSONInteger(minval=0, maxval=0),
            "expected": String("0"),
        },
        {
            "description": "Single positive integer: [1, 1]",
            "component": JSONInteger(minval=1, maxval=1),
            "expected": String("1"),
        },
        {
            "description": "Negative one to one: [-1, 1]",
            "component": JSONInteger(minval=-1, maxval=1),
            "expected": Or(
                [
                    And(
                        [
                            And([String("-")], quantifier=(0, 1)),
                            String("1"),
                        ]
                    ),
                    String("0"),
                ]
            ),
        },
        {
            "description": "Boundless: (-infinity, infinity)",
            "component": JSONInteger(minval=None, maxval=None),
            "expected": Or(
                [
                    And(
                        [
                            And([String("-")], quantifier=(0, 1)),
                            CharRange([("1", "9")]),
                            And([CharRange([("0", "9")])], quantifier=(0, None)),
                        ]
                    ),
                    String("0"),
                ]
            ),
        },
        {
            "description": "Unbounded max from negative: [-10, infinity)",
            "component": JSONInteger(minval=-10, maxval=None),
            "expected": Or(
                [
                    And(
                        [
                            String("-"),
                            Or(
                                [
                                    And(
                                        [
                                            CharRange([("1", "9")]),
                                            And([CharRange([("0", "9")])], quantifier=(2, None)),
                                        ]
                                    ),
                                    And([String("9"), CharRange([("0", "9")])]),
                                    And(
                                        [
                                            CharRange([("2", "8")]),
                                            CharRange([("0", "9")]),
                                        ]
                                    ),
                                    And([String("1"), CharRange([("0", "9")])]),
                                ],
                            ),
                        ],
                    ),
                    String("0"),
                    And(
                        [
                            CharRange([("1", "9")]),
                            And([CharRange([("0", "9")])], quantifier=(0, None)),
                        ]
                    ),
                ],
            ),
        },
        {
            "description": "Unbounded max from negative: [-5, infinity)",
            "component": JSONInteger(minval=-5, maxval=None),
            "expected": Or(
                [
                    And(
                        [
                            String("-"),
                            Or(
                                [
                                    And(
                                        [
                                            CharRange([("1", "9")]),
                                            And([CharRange([("0", "9")])], quantifier=(1, None)),
                                        ]
                                    ),
                                    CharRange([("5", "9")]),
                                ]
                            ),
                        ]
                    ),
                    String("0"),
                    And(
                        [
                            CharRange([("1", "9")]),
                            And([CharRange([("0", "9")])], quantifier=(0, None)),
                        ]
                    ),
                ]
            ),
        },
        {
            "description": "Unbounded max from negative one: [-1, infinity)",
            "component": JSONInteger(minval=-1, maxval=None),
            "expected": Or(
                [
                    String(value="-1"),
                    String(value="0"),
                    And(
                        [
                            CharRange([("1", "9")]),
                            And([CharRange([("0", "9")])], quantifier=(0, None)),
                        ],
                    ),
                ],
            ),
        },
        {
            "description": "Unbounded max from zero: [0, infinity)",
            "component": JSONInteger(minval=0, maxval=None),
            "expected": Or(
                [
                    String("0"),
                    And(
                        [
                            CharRange([("1", "9")]),
                            And([CharRange([("0", "9")])], quantifier=(0, None)),
                        ]
                    ),
                ]
            ),
        },
        {
            "description": "Unbounded max from one: [1, infinity)",
            "component": JSONInteger(minval=1, maxval=None),
            "expected": And(
                [
                    CharRange([("1", "9")]),
                    And([CharRange([("0", "9")])], quantifier=(0, None)),
                ]
            ),
        },
        {
            "description": "Unbounded max from positive (where 1 < min < 10): [5, infinity)",
            "component": JSONInteger(minval=5, maxval=None),
            "expected": Or(
                [
                    CharRange([("5", "9")]),
                    And(
                        [
                            CharRange([("1", "9")]),
                            And([CharRange([("0", "9")])], quantifier=(1, None)),
                        ]
                    ),
                ]
            ),
        },
        {
            "description": "Unbounded max from positive (where min >= 10): [10, infinity)",
            "component": JSONInteger(minval=10, maxval=None),
            "expected": Or(
                [
                    And([String("1"), CharRange([("0", "9")])]),
                    And([CharRange([("2", "8")]), CharRange([("0", "9")])]),
                    And([String("9"), CharRange([("0", "9")])]),
                    And(
                        [
                            CharRange([("1", "9")]),
                            And([CharRange([("0", "9")])], quantifier=(2, None)),
                        ]
                    ),
                ],
            ),
        },
        {
            "description": "Unbounded max from positive (where min > 9): [10, infinity)",
            "component": JSONInteger(minval=10, maxval=None),
            "expected": Or(
                [
                    And([String("1"), CharRange([("0", "9")])]),
                    And([CharRange([("2", "8")]), CharRange([("0", "9")])]),
                    And([String("9"), CharRange([("0", "9")])]),
                    And(
                        [
                            CharRange([("1", "9")]),
                            And([CharRange([("0", "9")])], quantifier=(2, None)),
                        ]
                    ),
                ],
            ),
        },
        {
            "description": "Unbounded min to negative (where max < 0): (-infinity, -10]",
            "component": JSONInteger(minval=None, maxval=-10),
            "expected": And(
                [
                    String("-"),
                    Or(
                        [
                            And(
                                [
                                    CharRange([("1", "9")]),
                                    And([CharRange([("0", "9")])], quantifier=(2, None)),
                                ]
                            ),
                            And([String("9"), CharRange([("0", "9")])]),
                            And([CharRange([("2", "8")]), CharRange([("0", "9")])]),
                            And([String("1"), CharRange([("0", "9")])]),
                        ],
                    ),
                ],
            ),
        },
        {
            "description": "Unbounded min to negative (where max < 0): (-infinity, -5]",
            "component": JSONInteger(minval=None, maxval=-5),
            "expected": And(
                [
                    String("-"),
                    Or(
                        [
                            And(
                                [
                                    CharRange([("1", "9")]),
                                    And([CharRange([("0", "9")])], quantifier=(1, None)),
                                ]
                            ),
                            CharRange([("5", "9")]),
                        ]
                    ),
                ]
            ),
        },
        {
            "description": "Unbounded min to zero: (-infinity, 0]",
            "component": JSONInteger(minval=None, maxval=0),
            "expected": Or(
                [
                    And(
                        [
                            String("-"),
                            CharRange([("1", "9")]),
                            And([CharRange([("0", "9")])], quantifier=(0, None)),
                        ]
                    ),
                    String("0"),
                ]
            ),
        },
        {
            "description": "Unbounded min to positive (where max > 0): (-infinity, 5]",
            "component": JSONInteger(minval=None, maxval=5),
            "expected": Or(
                [
                    And(
                        [
                            String("-"),
                            CharRange([("1", "9")]),
                            And([CharRange([("0", "9")])], quantifier=(0, None)),
                        ]
                    ),
                    CharRange([("0", "5")]),
                ]
            ),
        },
        {
            "description": "Unbounded min to positive (where max > 0): (-infinity, 10]",
            "component": JSONInteger(minval=None, maxval=10),
            "expected": Or(
                [
                    And(
                        [
                            String("-"),
                            CharRange([("1", "9")]),
                            And([CharRange([("0", "9")])], quantifier=(0, None)),
                        ]
                    ),
                    CharRange([("0", "9")]),
                    String("10"),
                ],
            ),
        },
        {
            "description": "Bounded negative singe-digit: [-5, -1]",
            "component": JSONInteger(minval=-5, maxval=-1),
            "expected": And([String("-"), CharRange([("1", "5")])]),
        },
        {
            "description": "Bounded negative full two-digit block: [-99, -10]",
            "component": JSONInteger(minval=-99, maxval=-10),
            "expected": And([String("-"), CharRange([("1", "9")]), CharRange([("0", "9")])]),
        },
        {
            "description": "Bounded positive singe-digit: [1, 5]",
            "component": JSONInteger(minval=1, maxval=5),
            "expected": CharRange([("1", "5")]),
        },
        {
            "description": "Bounded spanning zero: [-5, 5]",
            "component": JSONInteger(minval=-5, maxval=5),
            "expected": Or(
                [
                    And([String("-"), CharRange([("1", "5")])]),
                    CharRange([("0", "5")]),
                ]
            ),
        },
        {
            "description": "Bounded spanning zero: [-100, 0]",
            "component": JSONInteger(minval=-100, maxval=0),
            "expected": Or(
                [
                    And(
                        [
                            String("-"),
                            Or(
                                [
                                    String("100"),
                                    And([CharRange([("1", "9")]), CharRange([("0", "9")])]),
                                    CharRange([("1", "9")]),
                                ]
                            ),
                        ]
                    ),
                    String("0"),
                ]
            ),
        },
        {
            "description": "Bounded spanning zero: [-100, 5]",
            "component": JSONInteger(minval=-100, maxval=5),
            "expected": Or(
                [
                    And(
                        [
                            String("-"),
                            Or(
                                [
                                    String("100"),
                                    And([CharRange([("1", "9")]), CharRange([("0", "9")])]),
                                    CharRange([("1", "9")]),
                                ]
                            ),
                        ]
                    ),
                    CharRange([("0", "5")]),
                ]
            ),
        },
        {
            "description": "Bounded spanning zero: [-5, 100]",
            "component": JSONInteger(minval=-5, maxval=100),
            "expected": Or(
                [
                    And([String("-"), CharRange([("1", "5")])]),
                    CharRange([("0", "9")]),
                    And([CharRange([("1", "9")]), CharRange([("0", "9")])]),
                    String("100"),
                ]
            ),
        },
        {
            "description": "Bounded spanning zero: [0, 100]",
            "component": JSONInteger(minval=0, maxval=100),
            "expected": Or(
                [
                    CharRange([("0", "9")]),
                    And(
                        [
                            CharRange([("1", "9")]),
                            CharRange([("0", "9")]),
                        ]
                    ),
                    String("100"),
                ]
            ),
        },
        {
            "description": "Bounded negative (where min == max): [-42, -42]",
            "component": JSONInteger(minval=-42, maxval=-42),
            "expected": And([String("-"), String("42")]),
        },
        {
            "description": "Bounded negative (where min != max): [-42, -5]",
            "component": JSONInteger(minval=-42, maxval=-5),
            "expected": And(
                [
                    String("-"),
                    Or(
                        [
                            And([String("4"), CharRange([("0", "2")])]),
                            And(
                                [
                                    CharRange([("2", "3")]),
                                    CharRange([("0", "9")]),
                                ]
                            ),
                            And([String("1"), CharRange([("0", "9")])]),
                            CharRange([("5", "9")]),
                        ],
                    ),
                ],
            ),
        },
        {
            "description": "Bounded zero (where min == max): [0, 0]",
            "component": JSONInteger(minval=0, maxval=0),
            "expected": String("0"),
        },
        {
            "description": "Bounded positive (where min == max): [42, 42]",
            "component": JSONInteger(minval=42, maxval=42),
            "expected": String("42"),
        },
        {
            "description": "Bounded positive (where min != max): [5, 42]",
            "component": JSONInteger(minval=5, maxval=42),
            "expected": Or(
                [
                    CharRange([("5", "9")]),
                    And([String("1"), CharRange([("0", "9")])]),
                    And([CharRange([("2", "3")]), CharRange([("0", "9")])]),
                    And([String("4"), CharRange([("0", "2")])]),
                ]
            ),
        },
        {
            "description": "Bounded non-negative from zero (where min == 0, max > 0, and min != max): [0, 100]",
            "component": JSONInteger(minval=0, maxval=100),
            "expected": Or(
                [
                    CharRange([("0", "9")]),
                    And([CharRange([("1", "9")]), CharRange([("0", "9")])]),
                    String("100"),
                ],
            ),
        },
        {
            "description": "Bounded positive (where min > 0, max > 0, and min != max): [1, 100]",
            "component": JSONInteger(minval=1, maxval=100),
            "expected": Or(
                [
                    CharRange([("1", "9")]),
                    And([CharRange([("1", "9")]), CharRange([("0", "9")])]),
                    String("100"),
                ],
            ),
        },
        {
            "description": "Bounded range covering entire 4-digit block: [1000, 9999]",
            "component": JSONInteger(minval=1000, maxval=9999),
            "expected": And(
                [
                    CharRange([("1", "9")]),
                    And([CharRange([("0", "9")])], quantifier=(3, 3)),
                ]
            ),
        },
        {
            "description": "Bounded range where first digits match: [123, 129]",
            "component": JSONInteger(minval=123, maxval=129),
            "expected": And([String("1"), String("2"), CharRange([("3", "9")])]),
        },
        {
            "description": "Bounded range with adjacent first digits (no middle): [10, 29]",
            "component": JSONInteger(minval=10, maxval=29),
            "expected": Or(
                [
                    And([String("1"), CharRange([("0", "9")])]),
                    And([String("2"), CharRange([("0", "9")])]),
                ]
            ),
        },
        {
            "description": "Bounded range with gap in first digits (middle block length > 1): [100, 399]",
            "component": JSONInteger(minval=100, maxval=399),
            "expected": Or(
                [
                    And(
                        [
                            String("1"),
                            Or(
                                [
                                    And([String("0"), CharRange([("0", "9")])]),
                                    And(
                                        [
                                            CharRange([("1", "8")]),
                                            CharRange([("0", "9")]),
                                        ]
                                    ),
                                    And([String("9"), CharRange([("0", "9")])]),
                                ]
                            ),
                        ]
                    ),
                    And([String("2"), And([CharRange([("0", "9")])], quantifier=(2, 2))]),
                    And(
                        [
                            String("3"),
                            Or(
                                [
                                    And([String("0"), CharRange([("0", "9")])]),
                                    And(
                                        [
                                            CharRange([("1", "8")]),
                                            CharRange([("0", "9")]),
                                        ]
                                    ),
                                    And([String("9"), CharRange([("0", "9")])]),
                                ]
                            ),
                        ]
                    ),
                ]
            ),
        },
    ],
)
def test_json_integer_grammar(test_case: dict[str, Any]) -> None:
    actual = test_case["component"].grammar()
    assert actual == test_case["expected"], "\n".join(
        (
            f"Description: {test_case['description']!r}",
            f"Component: {fmt_result(test_case['component'])!s}",
            f"Expected: {fmt_result(test_case['expected'])!s}",
            f"Actual: {fmt_result(actual)!s}",
        )
    )


def test_json_integer_invalid_range() -> None:
    with pytest.raises(ValueError, match="Invalid range"):
        JSONInteger(minval=10, maxval=5)


def test_json_integer_attrs_dict() -> None:
    comp = JSONInteger(minval=0, maxval=None)
    expected = {"minval": 0, "maxval": None}
    actual = comp.attrs_dict()
    assert actual == expected, "\n".join(
        (
            f"Component: {fmt_result(comp)!s}",
            f"Expected: {fmt_result(expected)!s}",
            f"Actual: {fmt_result(actual)!s}",
        )
    )


def test_json_integer_as_string() -> None:
    comp = JSONInteger(minval=0, maxval=None)
    expected = "JSONInteger(minval=0, maxval=None)"
    actual = comp.as_string(indent=None)
    assert actual == expected, "\n".join(
        (
            f"Component: {fmt_result(comp)!s}",
            f"Expected: {fmt_result(expected)!s}",
            f"Actual: {fmt_result(actual)!s}",
        )
    )
