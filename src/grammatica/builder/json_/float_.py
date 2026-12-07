"""Classes and utilities for compositions that construct a grammar to match a JSON float."""

from __future__ import annotations

import decimal
import fractions
import math
import sys
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, cast

from grammatica.builder.json_.base import JSONComposition
from grammatica.builder.utils import (
    NumberUtil,
    coerce_to_decimal,
    digit_ranges_to_grammar,
    digits_as_int,
    strings_as_grammar,
)
from grammatica.grammar.char_range import CharRange
from grammatica.grammar.group.and_ import And, is_and_grammar
from grammatica.grammar.group.base import is_default_quantifier
from grammatica.grammar.group.or_ import Or, is_or_grammar
from grammatica.grammar.string import String

if sys.version_info >= (3, 11):
    from typing import Self
else:
    from typing_extensions import Self

if TYPE_CHECKING:
    import fractions
    from collections.abc import (
        Hashable,
        Iterable,
        Iterator,
        Sequence,
    )
    from typing import Any, Literal

    from grammatica.builder.json_.type_aliases import (
        BoundedExprGrammar,
        BoundlessExprGrammar,
        FloatFormat,
        JSONFloatGrammar,
        JSONFloatLiteralGrammar,
        NoLowerBoundExprGrammar,
        NoUpperBoundExprGrammar,
    )
    from grammatica.builder.type_aliases import (
        MultipleDigitsGrammar,
        MultipleDigitsSubexpressions,
        NumberPartGrammar,
        OneDigitGrammar,
        TwoDigitGrammar,
    )

    from grammatica.grammar.base import Grammar


def _requires_exponent_format(value: decimal.Decimal, precision: int) -> bool:
    # Assumes `precision` >= `decimal.getcontext().prec`
    _sign, digits, exp = value.as_tuple()
    # TODO: Avoid instance check and casting while pleasing linter.
    if exp in frozenset({"n", "N", "F"}):
        return False
    exp = cast("int", exp)
    digits_n: int = len(digits)
    whole_n: int = max(0, digits_n + exp)
    if whole_n > precision:
        return True
    if digits_n > precision:
        return exp + (digits_n - precision) < -precision
    return exp < -precision


def _resolve_format(
    value: decimal.Decimal,
    precision: int,
    format_: FloatFormat,
) -> FloatFormat:
    if format_ in frozenset({"decimal", "exponent"}):
        return format_
    req_exp_fmt: bool = _requires_exponent_format(value, precision)
    if format_ == "decimal":
        if req_exp_fmt:
            raise ValueError(f"decimal format unsupported for value: {value!r}")
        return "decimal"
    if format_ == "exponent":
        return "exponent"
    return "exponent" if req_exp_fmt else "decimal"


# TODO: Update loops to iterate longest-to-shortest using whole `String.value`.
def _dec_pos_to_floatmax(minval: decimal.Decimal, precision: int) -> Grammar:
    """Create a grammar that matches a single JSON serialized value [minval, floatmax] at the provided precision, where ``minval`` >= 1.0.

    Notes:
        - Only matches decimal formatted floats. Does not match exponent formatted floats.
        - Trailing zeros are disallowed by default.

    Todos:
        - Add support for ``allow_trailing_zeros`` keyword argument.

    Args:
        precision (int): Maximum precision of the floating point value to match.
        minval (decimal.Decimal): Minimum value to match (inclusive).

    Returns:
        Grammar: Grammar matching JSON float values [minval, floatmax].
    """
    assert minval >= 1.0

    _signed, digits, exp = minval.as_tuple()
    exp = cast("int", exp)
    digits_n: int = len(digits)

    # Extend digits and adjust exponent to available precision
    if digits_n < precision:
        n_delta: int = precision - digits_n
        digits = (*digits, *((0,) * n_delta))
        digits_n = precision
        exp -= n_delta

    minval_whole_n: int = min(0, digits_n + exp)
    minval_whole: int = digits_as_int(digits[:minval_whole_n])
    assert minval_whole_n <= precision

    subexprs: list[Grammar] = []

    frac_digits_n: int = precision - minval_whole_n
    frac_digits: tuple[int, ...] = digits[minval_whole_n : minval_whole_n + frac_digits_n]

    is_whole: bool = all(d == 0 for d in frac_digits)

    filler_subexprs: list[Grammar] = []
    filler_subexprs_n: int = 0
    if not is_whole:
        # First grammar matches [minval, floor(minval+1)) if `minval` is not a whole number,
        #   otherwise skip and second grammar will match minval to all "9"s with length of precision
        # e.g. When frac_digits == (1, 4, 1, 5, 9, 2, 6)
        #   (1, 4, 1, 5, 9, 2, 6) to (1, 4, 1, 5, 9, 2, 9)
        #   (1, 4, 1, 5, 9, 3)    to (1, 4, 1, 5, 9, 9)
        #   (1, 4, 1, 5, 9, 3, 1) to (1, 4, 1, 5, 9, 9, 9)
        #   (1, 4, 1, 5, 9)       exactly, value equals 9
        #   (1, 4, 1, 6)          to (1, 4, 1, 9)
        #   (1, 4, 1, 6, 1)       to (1, 4, 1, 9, 9)
        #   (1, 4, 1, 6, 0, 1)    to (1, 4, 1, 9, 9, 9)
        #   (1, 4, 1, 6, 0, 0, 1) to (1, 4, 1, 9, 9, 9, 9)
        #   (1, 4, 2)             to (1, 4, 9)
        #   (1, 4, 2, 1)          to (1, 4, 9, 9)
        #   (1, 4, 2, 0, 1)       to (1, 4, 9, 9, 9)
        #   (1, 4, 2, 0, 0, 1)    to (1, 4, 9, 9, 9, 9)
        #   (1, 4, 2, 0, 0, 0, 1) to (1, 4, 9, 9, 9, 9, 9)
        #   (1, 5)                to (1, 9)
        #   (1, 5, 1)             to (1, 9, 9)
        #   (1, 5, 0, 1)          to (1, 9, 9, 9)
        #   (1, 5, 0, 0, 1)       to (1, 9, 9, 9, 9)
        #   (1, 5, 0, 0, 0, 1)    to (1, 9, 9, 9, 9, 9)
        #   (1, 5, 0, 0, 0, 0, 1) to (1, 9, 9, 9, 9, 9, 9)
        #   (2,)                  to (9,)
        #   (2, 1)                to (9, 9)
        #   (2, 0, 1)             to (9, 9, 9)
        #   (2, 0, 0, 1)          to (9, 9, 9, 9)
        #   (2, 0, 0, 0, 1)       to (9, 9, 9, 9, 9)
        #   (2, 0, 0, 0, 0, 1)    to (9, 9, 9, 9, 9, 9)
        #   (2, 0, 0, 0, 0, 0, 1) to (9, 9, 9, 9, 9, 9, 9)
        #
        # e.g. When frac_digits == (8, 9, 9, 9, 9)
        #   (8, 9, 9, 9, 9) to (9, 9, 9, 9, 9)
        minval_subexpr: And[Grammar] = And(
            [
                String(f"{minval_whole}."),
                NumberUtil.unbounded_fractional_above(frac_digits, frac_digits_n),
            ]
        )
        filler_subexprs.append(minval_subexpr)
        filler_subexprs_n += 1

        # [ floor(minval+1), float("1" + ("0" * (precision - (len(str(floor(minval+1))) + 1)))) )
        # e.g. If minval == 123.456, where precision == 5
        #   [124.0, 10000.0)
        #
        # If minval == 999.456, where precision == 6
        #   [1000.0, 100000.0)
        # TODO: Consider return value when count of digits of `fmp1` then exceeds `precision` (only decimal representations).
        fmp1: decimal.Decimal = (minval + decimal.Decimal(1)) // decimal.Decimal(1)
        _fmp1_sign, fmp1_digits, fmp1_exp = fmp1.as_tuple()
        fmp1_exp = cast("int", fmp1_exp)
        fmp1_digits_n: int = len(fmp1_digits)
        fmp1_whole_n: int = fmp1_digits_n + fmp1_exp
        fmp1_whole: int = digits_as_int(fmp1_digits[:fmp1_whole_n])
        fmp1_frac_prec: int = precision - fmp1_whole_n
        filler_subexprs.append(
            And(
                [
                    NumberUtil.nonnegative_range_expr(fmp1_whole, int("9" * fmp1_whole_n)),
                    String("."),
                    NumberUtil.unbounded_fractional_above([0], fmp1_frac_prec),
                ]
            )
        )
        filler_subexprs_n += 1
    else:
        # [ minval, float("1" + ("0" * (precision - (len(str(minval)) + 1)))) )
        # e.g. If minval == 123.0
        #   [123.0, 10000.0)
        #
        # If minval == 999.0
        #   [999.0, 10000.0)
        filler_subexprs.append(
            And(
                [
                    NumberUtil.nonnegative_range_expr(minval_whole, int("9" * minval_whole_n)),
                    String("."),
                    NumberUtil.unbounded_fractional_above([0], frac_digits_n),
                ]
            )
        )
        filler_subexprs_n += 1
    subexprs.append(Or(filler_subexprs) if filler_subexprs_n > 1 else filler_subexprs[0])

    # Match [lowest int w/ minval_whole_n+1 digits, greatest int w/ minval_whole_n+1 digits]
    # e.g. If minval == 123.456, where precision == 6
    #   [10000.0, 999999.0]
    #                  [1-9] [0-9] [0-9] [0-9] "." <frac digits grammar at precision - 4>
    #            [1-9] [0-9] [0-9] [0-9] [0-9] "." <frac digits grammar at precision - 5>
    #            ...
    #            until size of whole digits reaches precision, where fractional will fallback to "0"
    #
    # If minval == 999.456, where precision == 6
    #   [1000.0, 100000.0)
    gt_minval_subexprs: list[Grammar] = []
    for whole_n in range(minval_whole_n + 1, precision + 1):
        frac_prec: int = precision - whole_n
        part_subexpr = And(
            [
                NumberUtil.nonnegative_range_expr(
                    int("1" + ("0" * (whole_n - 1))),
                    int("9" * whole_n),
                ),
                String("."),
                NumberUtil.unbounded_fractional_above(
                    [*(([0] * (frac_prec - 1)) if frac_prec > 0 else ()), 1],
                    frac_prec,
                ),
            ]
        )
        gt_minval_subexprs.append(part_subexpr)
    subexprs.append(
        Or(gt_minval_subexprs) if precision + 1 >= minval_whole_n else gt_minval_subexprs[0]
    )

    return Or(subexprs)


class BaseJSONFloat(JSONComposition, ABC):
    """Base class for compositions that construct a grammar to match a JSON float.

    Args:
        precision (int, optional): Floating point precision to match. Defaults to 16.
        format_  (Literal["decimal", "exponent", "both"], optional): Float format to match.
            Defaults to "both".
        allow_neg_zero (bool, optional): Match -0.0 (not RFC8259 compliant). Defaults to False.
        allow_inf (bool, optional): Match Infinity (not RFC8259 compliant). Defaults to False.
        allow_neg_inf (bool, optional): Match -Infinity (not RFC8259 compliant). Defaults to False.
        inf_reprs (Sequence[str], optional): Serialized Infinity representations. Defaults to ("Infinity",).
        allow_nan (bool, optional): Match NaN (not RFC8259 compliant). Defaults to False.
        nan_reprs (Sequence[str], optional): Serialized NaN representations. Defaults to ("NaN",).

    Raises:
        ValueError: If ``precision`` is not positive.
    """

    __slots__: tuple[str, ...] = (
        "allow_inf",
        "allow_nan",
        "allow_neg_inf",
        "allow_neg_zero",
        "format_",
        "inf_reprs",
        "nan_reprs",
        "precision",
    )

    def __init__(
        self,
        *,
        precision: int = 16,
        format_: FloatFormat = "both",
        allow_neg_zero: bool = False,
        allow_inf: bool = False,
        allow_neg_inf: bool = False,
        inf_reprs: Sequence[str] = ("Infinity",),
        allow_nan: bool = False,
        nan_reprs: Sequence[str] = ("NaN",),
    ) -> None:
        if precision < 1:
            raise ValueError(f"precision must be positive, not {precision}")
        self.precision: int = precision
        """Floating point precision to match."""
        self.format_: FloatFormat = format_
        """Float format to match."""
        self.allow_neg_zero: bool = allow_neg_zero
        """Match -0.0 (not RFC8259 compliant)."""
        self.allow_inf: bool = allow_inf
        """Match Infinity (not RFC8259 compliant)."""
        self.allow_neg_inf: bool = allow_neg_inf
        """Match -Infinity (not RFC8259 compliant)."""
        self.inf_reprs: list[str] = list(inf_reprs)
        """Serialized Infinity representations."""
        self.allow_nan: bool = allow_nan
        """Match NaN (not RFC8259 compliant)."""
        self.nan_reprs: list[str] = list(nan_reprs)
        """Serialized NaN representations."""

    def attrs_dict(self) -> dict[str, Any]:
        """Return instance attributes of the composition.

        Returns:
            dict[str, Any]: Dictionary of attribute names and values.
        """
        return {
            "precision": self.precision,
            "format_": self.format_,
            "allow_neg_zero": self.allow_neg_zero,
            "allow_inf": self.allow_inf,
            "allow_neg_inf": self.allow_neg_inf,
            "inf_reprs": self.inf_reprs,
            "allow_nan": self.allow_nan,
            "nan_reprs": self.nan_reprs,
        } | super().attrs_dict()

    def _members(self) -> tuple[tuple[str, Hashable], ...]:
        """Return hashable instance attributes of the composition.

        Returns:
            tuple[tuple[str, Hashable], ...]: Tuple of attribute name and value tuples.
        """
        return (
            ("precision", self.precision),
            ("format_", self.format_),
            ("allow_neg_zero", self.allow_neg_zero),
            ("allow_inf", self.allow_inf),
            ("allow_neg_inf", self.allow_neg_inf),
            ("inf_reprs", tuple(self.inf_reprs)),
            ("allow_nan", self.allow_nan),
            ("nan_reprs", tuple(self.nan_reprs)),
            *super()._members(),
        )

    # TODO: Remove and inline?
    def _inf_expr(self) -> CharRange | String | Or[CharRange | String]:
        return strings_as_grammar(self.inf_reprs)

    # TODO: Remove if leading "-" is optimized into implementation (likely).
    # def _neg_inf_expr(self) -> And[String | Or[String] | And[String]]:
    #     return And(
    #         [
    #             And([String("-")], quantifier=(0, 1)),
    #             self._inf_expr(),
    #         ]
    #     )

    # TODO: Remove and inline?
    def _nan_expr(self) -> CharRange | String | Or[CharRange | String]:
        return strings_as_grammar(self.nan_reprs)


class JSONFloat(BaseJSONFloat):
    """Composition that constructs a grammar to match a JSON float.

    Args:
        minval (float | decimal.Decimal | fractions.Fraction | None, optional):
            Minimum value to match (inclusive), or None if unbounded. Defaults to None.
        maxval (float | decimal.Decimal | fractions.Fraction | None, optional):
            Maximum value to match (inclusive), or None if unbounded. Defaults to None.
        precision (int, optional): Floating point precision to match. Defaults to 16.
        format_  (Literal["decimal", "exponent", "both"], optional): Float format to match.
            Defaults to "both".
        allow_neg_zero (bool, optional): Match -0.0 (not RFC8259 compliant). Defaults to False.
        allow_inf (bool, optional): Match Infinity (not RFC8259 compliant). Defaults to False.
        allow_neg_inf (bool, optional): Match -Infinity (not RFC8259 compliant). Defaults to False.
        inf_reprs (Sequence[str], optional): Serialized Infinity representations. Defaults to ("Infinity",).
        allow_nan (bool, optional): Match NaN (not RFC8259 compliant). Defaults to False.
        nan_reprs (Sequence[str], optional): Serialized NaN representations. Defaults to ("NaN",).

    Raises:
        ValueError: If ``minval`` is greater than ``maxval``.
        ValueError: If ``precision`` is not positive.
    """

    __slots__: tuple[str, ...] = (
        "maxval",
        "minval",
    )

    def __init__(
        self,
        minval: float | decimal.Decimal | fractions.Fraction | None = None,
        maxval: float | decimal.Decimal | fractions.Fraction | None = None,
        *,
        precision: int = 16,
        format_: FloatFormat = "both",
        allow_neg_zero: bool = False,
        allow_inf: bool = False,
        allow_neg_inf: bool = False,
        inf_reprs: Sequence[str] = ("Infinity",),
        allow_nan: bool = False,
        nan_reprs: Sequence[str] = ("NaN",),
    ) -> None:
        super().__init__(
            precision=precision,
            format_=format_,
            allow_neg_zero=allow_neg_zero,
            allow_inf=allow_inf,
            allow_neg_inf=allow_neg_inf,
            inf_reprs=inf_reprs,
            allow_nan=allow_nan,
            nan_reprs=nan_reprs,
        )

        coerced_minval: decimal.Decimal | None = None
        if minval is not None:
            coerced_minval = coerce_to_decimal(minval)
        coerced_maxval: decimal.Decimal | None = None
        if maxval is not None:
            coerced_maxval = coerce_to_decimal(maxval)
        if (coerced_minval is not None) and (coerced_maxval is not None):
            raise ValueError(f"Invalid range: {minval!r} > {maxval!r}")
        self.minval: decimal.Decimal | None = coerced_minval
        """Minimum value to match (inclusive), or None if unbounded."""
        self.maxval: decimal.Decimal | None = coerced_maxval
        """Maximum value to match (inclusive), or None if unbounded."""

    def attrs_dict(self) -> dict[str, Any]:
        """Return instance attributes of the composition.

        Returns:
            dict[str, Any]: Dictionary of attribute names and values.
        """
        return {
            "minval": self.minval,
            "maxval": self.maxval,
        } | super().attrs_dict()

    def _members(self) -> tuple[tuple[str, Hashable], ...]:
        """Return hashable instance attributes of the composition.

        Returns:
            tuple[tuple[str, Hashable], ...]: Tuple of attribute name and value tuples.
        """
        return (
            ("minval", self.minval),
            ("maxval", self.maxval),
            *super()._members(),
        )

    def _gt_zero_to_lt_one(self) -> And[String | Or[Grammar]]:
        # (0.0, 1.0)
        return And(
            [
                String("0."),
                Or(
                    [
                        NumberUtil.same_quantifier_expr("1", str((10 * i) - 1))
                        for i in range(self.precision, -1)
                    ]
                ),
            ]
        )

    def _gt_zero_to_floatmax(self) -> Or[Grammar]:
        # (0.0, floatmax]
        return Or(
            [
                self._gt_zero_to_lt_one(),
                String("1.0"),
                self._gt_pos_to_floatmax(decimal.Decimal(1.0)),
            ]
        )

    def _gt_zero_to_lt_one_subexprs(self) -> list[Grammar]:
        # [0.99999999999999, 0.00000000000001] U ... U [0.9, 0.1]
        frac_parts: list[Grammar] = []
        max_frac_n: int = self.precision
        for frac_n in range(1, max_frac_n + 1):
            #   [0.99999999999999, 0.00000000000001]
            min_frac_v: int = 10 ** (frac_n - 1)
            frac_subexpr = NumberUtil.same_quantifier_expr(
                str(min_frac_v),
                str(frac_n),
            )
            frac_parts.append(frac_subexpr)
        return [String("0."), Or(frac_parts)]

    # TODO: Consider moving as a common method to both `JSONInteger` and `JSONFloat`.
    def grammar(self) -> Grammar:  # JSONFloatGrammar:
        """Construct a grammar for the composition.

        Returns:
            Grammar: Grammar for the composition.
        """
        # if self.minval is self.maxval is None:
        #     return self._boundless_expr()
        # if self.minval is None:
        #     self.maxval = cast("decimal.Decimal", self.maxval)
        #     return self._no_lower_bound_expr(self.maxval)
        # if self.maxval is None:
        #     return self._no_upper_bound_expr(self.minval)
        # return self._bounded_expr(self.minval, self.maxval)
        return String("stub")

    def copy(self, *, memo: dict[int, Self | Any] | None = None) -> Self:
        """Create a copy of the composition.

        Args:
            memo (dict[int, Any] | None, optional): Identity map to handle
                shared and circular references. Defaults to None.

        Returns:
            JSONFloat: Copy of the composition.
        """
        memo = memo or {}
        self_id = id(self)
        if self_id not in memo:
            cls: type[Self] = type(self)
            memo[self_id] = cls(minval=self.minval, maxval=self.maxval)
        return memo[self_id]


class JSONFloatLiteral(BaseJSONFloat):
    """Composition that constructs a grammar to match a JSON float literal.

    Args:
        value (float | decimal.Decimal | fractions.Fraction): Float value to match.
        precision (int, optional): Floating point precision to match. Defaults to 16.
        format_  (Literal["decimal", "exponent", "both"], optional): Float format to match.
            Defaults to "both".
        allow_neg_zero (bool, optional): Match -0.0 (not RFC8259 compliant). Defaults to False.
        allow_inf (bool, optional): Match Infinity (not RFC8259 compliant). Defaults to False.
        allow_neg_inf (bool, optional): Match -Infinity (not RFC8259 compliant). Defaults to False.
        inf_reprs (Sequence[str], optional): Serialized Infinity representations. Defaults to ("Infinity",).
        allow_nan (bool, optional): Match NaN (not RFC8259 compliant). Defaults to False.
        nan_reprs (Sequence[str], optional): Serialized NaN representations. Defaults to ("NaN",).
    """

    __slots__: tuple[str, ...] = ("value",)

    def __init__(
        self,
        value: float | decimal.Decimal | fractions.Fraction,
        *,
        precision: int = 16,
        format_: FloatFormat = "both",
        allow_neg_zero: bool = False,
        allow_inf: bool = False,
        allow_neg_inf: bool = False,
        inf_reprs: Sequence[str] = ("Infinity",),
        allow_nan: bool = False,
        nan_reprs: Sequence[str] = ("NaN",),
    ) -> None:
        super().__init__(
            precision=precision,
            format_=format_,
            allow_neg_zero=allow_neg_zero,
            allow_inf=allow_inf,
            allow_neg_inf=allow_neg_inf,
            inf_reprs=inf_reprs,
            allow_nan=allow_nan,
            nan_reprs=nan_reprs,
        )

        self.value: decimal.Decimal = coerce_to_decimal(value)
        """Float value to match."""

    def attrs_dict(self) -> dict[str, Any]:
        """Return instance attributes of the composition.

        Returns:
            dict[str, Any]: Dictionary of attribute names and values.
        """
        return {"value": self.value} | super().attrs_dict()

    def _members(self) -> tuple[tuple[str, Hashable], ...]:
        """Return hashable instance attributes of the composition.

        Returns:
            tuple[tuple[str, Hashable], ...]: Tuple of attribute name and value tuples.
        """
        return (("value", self.value), *super()._members())

    def grammar(self) -> Grammar:  # JSONFloatLiteralGrammar:
        """Construct a grammar for the composition.

        Returns:
            Grammar: Grammar for the composition.

        Raise:
            If ``value`` equals Infinity and ``allow_inf`` is not :py:obj:`True`.
            If ``value`` equals -Infinity and ``allow_neg_inf`` is not :py:obj:`True`.
            If ``value`` equals NaN and ``allow_nan`` is not :py:obj:`True`.

        Examples:
            Create a composition and construct a grammar that matches the JSON integer
                value ``42``

            >>> from grammatica.builder.json_ import JSONFloatLiteral
            >>> comp = JSONFloatLiteral(value=42)
            >>> g = comp.grammar()
            >>> g
            String(value='42.0')
        """
        sign: int
        digits: tuple[int, ...]
        exp: int | Literal["n", "N", "F"]
        sign, digits, exp = self.value.as_tuple()
        digits_n: int = len(digits)

        if (digits_n == 0) and (exp == "n"):
            if not self.allow_nan:
                raise ValueError("value must not equal NaN")
            return String("NaN")

        if (digits_n == 1) and (digits[0] == 0):
            if exp == "F":
                if sign < 1:
                    if not self.allow_inf:
                        raise ValueError("value must not equal Infinity")
                    return String("Infinity")
                if not self.allow_neg_inf:
                    raise ValueError("value must not equal -Infinity")
                return String("-Infinity")
            if exp == -1:
                if sign < 1:
                    return String("0.0")
                if not self.allow_neg_zero:
                    raise ValueError("value must not equal -0.0")
                return String("-0.0")

        format_: FloatFormat = _resolve_format(self.value, self.precision, self.format_)
        # return String(str(self.value))
        return String("stub")

    def copy(self, *, memo: dict[int, Self | Any] | None = None) -> Self:
        """Create a copy of the composition.

        Args:
            memo (dict[int, Any] | None, optional): Identity map to handle
                shared and circular references. Defaults to None.

        Returns:
            JSONFloatLiteral: Copy of the composition.
        """
        memo = memo or {}
        self_id = id(self)
        if self_id not in memo:
            cls: type[Self] = type(self)
            memo[self_id] = cls(value=self.value)
        return memo[self_id]
