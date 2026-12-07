from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from grammatica.grammar import (
    DerivationRule,
    Grammar,
    String,
)
from grammatica.grammar.group import And, Or

try:
    from ..helpers import fmt_result
except ImportError:
    import sys
    from os import path

    sys.path.append(path.dirname(path.dirname(path.abspath(__file__))))
    from tests.helpers import fmt_result


if TYPE_CHECKING:
    from typing import Any


def test_derivation_rule_case_insensitive_symbol() -> None:
    with pytest.warns(UserWarning, match=r"^Derivation rule symbols are case insensitive, used '[^']+' instead of '[^']+'$"):
        rule = DerivationRule("Symbol", String("value"))
    assert rule.symbol == "symbol"


def test_derivation_rule_validation_empty_symbol() -> None:
    with pytest.raises(ValueError, match=r"^Derivation rule symbol must not be empty$"):
        DerivationRule("", String("value"))


@pytest.mark.parametrize(
    "symbol",
    ["1nvalid", "-invalid", "_invalid"],
)
def test_derivation_rule_validation_invalid_symbol_prefix(symbol: str) -> None:
    with pytest.raises(
        ValueError,
        match=r"^Derivation rule symbol must start with an alphabetic character \(a-z\)$",
    ):
        DerivationRule(symbol, String("value"))


@pytest.mark.parametrize(
    "symbol",
    ["invalid_symbol", "invalid!symbol"],
)
def test_derivation_rule_validation_invalid_symbol_characters(symbol: str) -> None:
    with pytest.raises(
        ValueError,
        match=r"^Derivation rule symbol must contain only alphanumeric characters \(a-z, 0-9\), and hyphens \(-\) after the first character$",
    ):
        DerivationRule(symbol, String("value"))


@pytest.mark.parametrize(
    "test_case",
    [
        {
            "description": "Simple derivation rule",
            "grammar": DerivationRule("symbol", String("value")),
            "expected": 'symbol ::= "value"',
        },
        {
            "description": "And grammar",
            "grammar": DerivationRule("expr", And([String("a"), String("b")])),
            "expected": 'expr ::= "a" "b"',
        },
        {
            "description": "Or grammar",
            "grammar": DerivationRule("choice", Or([String("a"), String("b")])),
            "expected": 'choice ::= "a" | "b"',
        },
        {
            "description": "Symbol with multiple hyphens",
            "grammar": DerivationRule("symbol--", String("value")),
            "expected": 'symbol-- ::= "value"',
        },
        {
            "description": "Symbol with digits",
            "grammar": DerivationRule("a123", String("value")),
            "expected": 'a123 ::= "value"',
        },
        {
            "description": "Returns None when value is None",
            "grammar": DerivationRule[Grammar]("empty", None),
            "expected": None,
        },
        {
            "description": "Returns None when value renders as None",
            "grammar": DerivationRule("empty", String("")),
            "expected": None,
        },
    ],
)
def test_derivation_rule_render_full(test_case: dict[str, Any]) -> None:
    actual = test_case["grammar"].render(full=True)
    assert actual == test_case["expected"], "\n".join(
        (
            f"Description: {test_case['description']!r}",
            f"Grammar: {fmt_result(test_case['grammar'])!s}",
            f"Expected: {fmt_result(test_case['expected'])!s}",
            f"Actual: {fmt_result(actual)!s}",
        )
    )


@pytest.mark.parametrize(
    "test_case",
    [
        {
            "description": "Returns symbol",
            "grammar": DerivationRule("symbol", String("value")),
            "expected": "symbol",
        },
        {
            "description": "Returns None when value is None",
            "grammar": DerivationRule[Grammar]("empty", None),
            "expected": None,
        },
        {
            "description": "Returns None when value renders as None",
            "grammar": DerivationRule("empty", String("")),
            "expected": None,
        },
    ],
)
def test_derivation_rule_render_not_full(test_case: dict[str, Any]) -> None:
    actual = test_case["grammar"].render(full=False)
    assert actual == test_case["expected"], "\n".join(
        (
            f"Description: {test_case['description']!r}",
            f"Grammar: {fmt_result(test_case['grammar'])!s}",
            f"Expected: {fmt_result(test_case['expected'])!s}",
            f"Actual: {fmt_result(actual)!s}",
        )
    )


@pytest.mark.parametrize(
    "test_case",
    [
        {
            "description": "Do not wrap Or with multiple subexpressions when wrap=False",
            "grammar": DerivationRule("choice", Or([String("a"), String("b")])),
            "wrap": False,
            "expected": 'choice ::= "a" | "b"',
        },
        {
            "description": "Wrap Or with multiple subexpressions when wrap=True",
            "grammar": DerivationRule("choice", Or([String("a"), String("b")])),
            "wrap": True,
            "expected": 'choice ::= ("a" | "b")',
        },
        {
            "description": "Do not wrap Or with single subexpression when wrap=False",
            "grammar": DerivationRule("choice", Or([String("a")])),
            "wrap": False,
            "expected": 'choice ::= "a"',
        },
        {
            "description": "Do not wrap Or with single subexpression when wrap=True",
            "grammar": DerivationRule("choice", Or([String("a")])),
            "wrap": True,
            "expected": 'choice ::= "a"',
        },
        {
            "description": "Do not wrap And when wrap=False",
            "grammar": DerivationRule("choice", And([String("a"), String("b")])),
            "wrap": False,
            "expected": 'choice ::= "a" "b"',
        },
        {
            "description": "Do not wrap And when wrap=True",
            "grammar": DerivationRule("choice", And([String("a"), String("b")])),
            "wrap": True,
            "expected": 'choice ::= "a" "b"',
        },
    ],
)
def test_derivation_rule_render_wrap(test_case: dict[str, Any]) -> None:
    actual = test_case["grammar"].render(full=True, wrap=test_case["wrap"])
    assert actual == test_case["expected"], "\n".join(
        (
            f"Description: {test_case['description']!r}",
            f"Grammar: {fmt_result(test_case['grammar'])!s}",
            f"Expected: {fmt_result(test_case['expected'])!s}",
            f"Actual: {fmt_result(actual)!s}",
        )
    )


@pytest.mark.parametrize(
    "test_case",
    [
        {
            "description": "Simplifies value",
            "grammar": DerivationRule("merged", And([String("a"), String("b")])),
            "expected": DerivationRule("merged", String("ab")),
        },
        {
            "description": "value that simplifies to None returns None",
            "grammar": DerivationRule("empty", String("")),
            "expected": None,
        },
        {
            "description": "value is None",
            "grammar": DerivationRule[Grammar]("empty", None),
            "expected": None,
        },
    ],
)
def test_derivation_rule_simplify(test_case: dict[str, Any]) -> None:
    actual = test_case["grammar"].simplify()
    assert (actual == test_case["expected"]) and ((test_case["expected"] is not actual) or (test_case["expected"] is actual is None)), (
        "\n".join(
            (
                f"Description: {test_case['description']!r}",
                f"Grammar: {fmt_result(test_case['grammar'])!s}",
                f"Expected: {fmt_result(test_case['expected'])!s}",
                f"Actual: {fmt_result(actual)!s}",
            )
        )
    )


def test_derivation_rule_attrs_dict() -> None:
    symbol = "test-symbol"
    grammar = String("test_value")
    rule = DerivationRule(symbol, grammar)
    actual = rule.attrs_dict()
    expected = {
        "symbol": symbol,
        "value": grammar,
    }
    assert actual == expected
    assert actual["value"] is grammar


@pytest.mark.parametrize(
    ("grammar", "indent", "expected"),
    [
        (
            DerivationRule("bool", Or([String("true"), String("false")])),
            None,
            "DerivationRule(symbol='bool', value=Or(subexprs=[String(value='true'), String(value='false')], quantifier=(1, 1)))",
        ),
        (
            DerivationRule("bool", Or([String("true"), String("false")])),
            2,
            "DerivationRule(\n  symbol='bool',\n  value=Or(\n    subexprs=[\n      String(value='true'),\n      String(value='false')\n    ],\n    quantifier=(1, 1)\n  )\n)",
        ),
    ],
)
def test_derivation_rule_as_string(grammar: DerivationRule[Grammar], indent: int | None, expected: str) -> None:
    assert grammar.as_string(indent=indent) == expected
