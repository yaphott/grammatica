from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from grammatica.builder.utils import (
    NumberUtil,
    digit_ranges_to_grammar,
    digits_as_int,
    strings_as_grammar,
)
from grammatica.grammar import CharRange, String
from grammatica.grammar.group import And, Or

try:
    from ..helpers import fmt_result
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
            "description": "Single value having length > 1",
            "values": ["sam"],
            "expected": String("sam"),
        },
        {
            "description": "Single value having length < 2",
            "values": ["a"],
            "expected": CharRange([("a", "a")]),
        },
        {
            "description": "Multiple values having length > 1",
            "values": ["sam", "frodo"],
            "expected": Or([String("sam"), String("frodo")]),
        },
        {
            "description": "Multiple values having length < 2",
            "values": ["a", "b"],
            "expected": CharRange([("a", "b")]),
        },
        {
            "description": "Multiple values with mix of length > 1 and length < 2",
            "values": ["sam", "a", "frodo", "b"],
            "expected": Or([CharRange([("a", "b")]), String("sam"), String("frodo")]),
        },
    ],
)
def test_strings_as_grammar(test_case: dict[str, Any]) -> None:
    actual = strings_as_grammar(test_case["values"])
    assert actual == test_case["expected"], "\n".join(
        (
            f"Description: {test_case['description']!r}",
            f"Values: {fmt_result(test_case['values'])!s}",
            f"Expected: {fmt_result(test_case['expected'])!s}",
            f"Actual: {fmt_result(actual)!s}",
        )
    )


def test_strings_as_grammar_empty_values() -> None:
    with pytest.raises(ValueError, match=r"^values must not be empty$"):
        strings_as_grammar([])


def test_strings_as_grammar_empty_string() -> None:
    with pytest.raises(ValueError, match=r"^values must not contain empty strings$"):
        strings_as_grammar(["sam", "", "frodo"])


@pytest.mark.parametrize(
    "test_case",
    [
        {
            "description": "Single zero digit",
            "digits": [0],
            "expected": 0,
        },
        {
            "description": "Single non-zero digit",
            "digits": [4],
            "expected": 4,
        },
        {
            "description": "Multiple digits",
            "digits": [1, 2, 3],
            "expected": 123,
        },
        {
            "description": "Leading zero digit",
            "digits": [0, 1, 2, 3],
            "expected": 123,
        },
    ],
)
def test_digits_as_int(test_case: dict[str, Any]) -> None:
    actual = digits_as_int(test_case["digits"])
    assert actual == test_case["expected"], "\n".join(
        (
            f"Description: {test_case['description']!r}",
            f"Digits: {fmt_result(test_case['digits'])!s}",
            f"Expected: {fmt_result(test_case['expected'])!s}",
            f"Actual: {fmt_result(actual)!s}",
        )
    )


@pytest.mark.parametrize(
    "test_case",
    [
        {
            "description": "Single digit",
            "starts": [0],
            "ends": [9],
            "expected": CharRange([("0", "9")]),
        },
        {
            "description": "Leading zeros",
            "starts": [0, 0],
            "ends": [9, 5],
            "expected": And([CharRange([("0", "9")]), CharRange([("0", "5")])]),
        },
        {
            "description": "Same digit",
            "starts": [5, 0],
            "ends": [5, 9],
            "expected": And([String("5"), CharRange([("0", "9")])]),
        },
    ],
)
def test_digit_ranges_to_grammar(test_case: dict[str, Any]) -> None:
    actual = digit_ranges_to_grammar(test_case["starts"], test_case["ends"])
    assert actual == test_case["expected"], "\n".join(
        (
            f"Description: {test_case['description']!r}",
            f"Starts: {fmt_result(test_case['starts'])!s}",
            f"Ends: {fmt_result(test_case['ends'])!s}",
            f"Expected: {fmt_result(test_case['expected'])!s}",
            f"Actual: {fmt_result(actual)!s}",
        )
    )


def test_digit_ranges_to_grammar_ends_before_starts() -> None:
    with pytest.raises(ValueError, match=r"^ends must be greater than or equal to starts$"):
        digit_ranges_to_grammar([1], [0])


def test_digit_ranges_to_grammar_empty() -> None:
    with pytest.raises(ValueError, match=r"^starts and ends must have the same size$"):
        digit_ranges_to_grammar([0], [])

    with pytest.raises(ValueError, match=r"^starts and ends must have the same size$"):
        digit_ranges_to_grammar([], [9])


class TestNumberUtil:
    @pytest.mark.parametrize(
        "test_case",
        [
            {
                "description": "Non-positive precision",
                "digits": [9, 9],
                "precision": 0,
                "expected": String("0"),
            },
            {
                "description": "Digits size greater than precision",
                "digits": [0, 0, 0, 1],
                "precision": 3,
                "expected": Or(
                    [
                        And(
                            [
                                String("000"),
                                CharRange([("1", "9")]),
                            ],
                        ),
                        And(
                            [
                                String("00"),
                                CharRange([("1", "9")]),
                                And([CharRange([("1", "9")])], quantifier=(0, 1)),
                            ],
                        ),
                        And(
                            [
                                String("0"),
                                CharRange([("1", "9")]),
                                And(
                                    [
                                        And([CharRange([("0", "9")])], quantifier=(0, 1)),
                                        CharRange([("1", "9")]),
                                    ],
                                    quantifier=(0, 1),
                                ),
                            ],
                        ),
                        And(
                            [
                                CharRange([("1", "9")]),
                                And(
                                    [
                                        And([CharRange([("0", "9")])], quantifier=(0, 2)),
                                        CharRange([("1", "9")]),
                                    ],
                                    quantifier=(0, 1),
                                ),
                            ],
                        ),
                    ],
                ),
            },
            {
                "description": "Digits size less than precision",
                "digits": [0, 1],
                "precision": 3,
                "expected": Or(
                    [
                        And([String("01"), And([CharRange([("1", "9")])], quantifier=(0, 1))]),
                        And(
                            [
                                String("0"),
                                CharRange([("2", "9")]),
                                And([CharRange([("1", "9")])], quantifier=(0, 1)),
                            ],
                        ),
                        And(
                            [
                                CharRange([("1", "9")]),
                                And(
                                    [
                                        And([CharRange([("0", "9")])], quantifier=(0, 1)),
                                        CharRange([("1", "9")]),
                                    ],
                                    quantifier=(0, 1),
                                ),
                            ],
                        ),
                    ],
                ),
            },
        ],
    )
    def test_unbounded_fractional_above(self, test_case: dict[str, Any]) -> None:
        actual = NumberUtil.unbounded_fractional_above(
            test_case["digits"], test_case["precision"]
        )
        assert actual == test_case["expected"], "\n".join(
            (
                f"Description: {test_case['description']!r}",
                f"Digits: {fmt_result(test_case['digits'])!s}",
                f"Precision: {fmt_result(test_case['precision'])!s}",
                f"Expected: {fmt_result(test_case['expected'])!s}",
                f"Actual: {fmt_result(actual)!s}",
            )
        )
