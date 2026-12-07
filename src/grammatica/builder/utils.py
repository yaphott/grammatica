"""Utility functions for building grammars."""

from __future__ import annotations

import decimal
import fractions
from typing import TYPE_CHECKING

from grammatica.grammar.char_range import CharRange
from grammatica.grammar.group.and_ import And, is_and_grammar
from grammatica.grammar.group.base import is_default_quantifier
from grammatica.grammar.group.or_ import Or, is_or_grammar
from grammatica.grammar.string import String, is_string_grammar

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from grammatica.builder.json_.type_aliases import BoundedExprGrammar
    from grammatica.builder.type_aliases import (
        MultipleDigitsGrammar,
        MultipleDigitsSubexpressions,
        NumberPartGrammar,
        OneDigitGrammar,
        TwoDigitGrammar,
    )

    from grammatica.grammar.base import Grammar


__all__: tuple[str, ...] = (
    "NumberUtil",
    "coerce_to_decimal",
    "digit_ranges_to_grammar",
    "digits_as_int",
    "strings_as_grammar",
)


def coerce_to_decimal(
    value: decimal.Decimal | fractions.Fraction | float | str,
) -> decimal.Decimal:
    """Coerce a float-like value to Decimal.

    Args:
        value (decimal.Decimal | fractions.Fraction | float | str): Value to coerce.

    Returns:
        decimal.Decimal: Value coerced to Decimal.

    Raises:
        ValueError: If the value is NaN or Infinity (not valid JSON).
        ValueError: If the string value cannot be parsed as Decimal.
        TypeError: If the type of the value is unsupported.
    """
    coerced: decimal.Decimal
    if isinstance(value, decimal.Decimal):
        coerced = value
    elif isinstance(value, fractions.Fraction):
        coerced = decimal.Decimal(value.numerator) / decimal.Decimal(value.denominator)
    elif isinstance(value, float):
        coerced = decimal.Decimal(str(value))
    elif isinstance(value, str):
        try:
            coerced = decimal.Decimal(value)
        except decimal.InvalidOperation as err:
            raise ValueError(f"Invalid string for Decimal conversion: {value!r}") from err
    else:
        raise TypeError(f"Unsupported type: {type(value).__name__}")
    return coerced


def strings_as_grammar(values: Sequence[str]) -> CharRange | String | Or[CharRange | String]:
    """Construct a grammar to match one of the provided strings.

    Note:
        Produces the simplified form of the grammar.

    Args:
        values (Sequence[str]): Values to match.

    Returns:
        CharRange | String | Or[CharRange | String]: Grammar for the values.

    Raises:
        ValueError: If ``values`` is empty.
        ValueError: If any value in ``values`` is empty.
    """
    multi_chars: list[str] = []
    multi_chars_n: int = 0
    single_chars: str = ""
    single_chars_n: int = 0
    if len(values) < 1:
        raise ValueError("values must not be empty")
    for v in values:
        v_n: int = len(v)
        if v_n < 1:
            raise ValueError("values must not contain empty strings")
        if v_n < 2:
            single_chars += v
            single_chars_n += 1
        else:
            multi_chars.append(v)
            multi_chars_n += 1
    if (multi_chars_n > 0) and (single_chars_n > 0):
        return Or([CharRange.from_chars(single_chars), *map(String, multi_chars)])
    if multi_chars_n > 0:
        if multi_chars_n < 2:
            return String(multi_chars[0])
        return Or(tuple(map(String, multi_chars)))
    return CharRange.from_chars(single_chars)


def digits_as_int(digits: Sequence[int]) -> int:
    """Produce an integer from individual digits.

    Args:
        digits (Sequence[int]): Digits of the integer.

    Returns:
        int: Resulting integer.

    Raises:
        ValueError: If ``digits`` is empty.
    """
    n: int = len(digits)
    if n < 1:
        raise ValueError("digits must not be empty")
    d: int = 0
    for i in range(n):
        d += digits[(n - 1) - i] * (10**i)
    return d


def digit_ranges_to_grammar(
    starts: Iterable[int],
    ends: Iterable[int],
) -> String | CharRange | And[CharRange | String]:
    """Create a grammar that positionally matches each digit between ``starts`` and ``ends``.

    Note:
        ``starts`` and ``ends`` must have equal size.

    Args:
        starts (Iterable[int]): Start range digits.
        ends (Iterable[int]): End range digits.

    Returns:
        String | CharRange | And[CharRange | String]: Grammar matching between
            each digit in the provided ranges (inclusive).

    Raises:
        ValueError: If ``starts`` or ``ends`` are empty.
    """
    subexprs: list[CharRange | String] = []
    subexprs_n: int = 0
    static: str = ""
    static_n: int = 0
    for start, end in zip(starts, ends):
        if start > end:
            raise ValueError("ends must be greater than or equal to starts")
        if start == end:
            static += str(start)
            static_n += 1
            continue
        if static_n > 0:
            subexprs.append(String(static))
            subexprs_n += 1
            static = ""
            static_n = 0
        subexprs.append(CharRange([(str(start), str(end))]))
        subexprs_n += 1
    if static_n > 0:
        subexprs.append(String(static))
        subexprs_n += 1
        static = ""
        static_n = 0
    if subexprs_n < 1:
        raise ValueError("starts and ends must have the same size")
    if subexprs_n < 2:
        return subexprs[0]
    # TODO: Produce a simplified grammar (do NOT use expensive `simplify()` operations).
    #   Combine consecutive [0-9] character ranges.
    return And(subexprs)


class NumberUtil:
    """Utility for constructing grammars to match numbers."""

    @staticmethod
    def unbounded_positive_digits() -> And[CharRange | And[CharRange]]:
        """Construct a grammar that matches all positive integers [1, infinity).

        Returns:
            And[CharRange | And[CharRange]]: Grammar that matches all positive integers.
        """
        return And(
            [
                CharRange([("1", "9")]),
                And([CharRange([("0", "9")])], quantifier=(0, None)),
            ]
        )

    @staticmethod
    def unbounded_negative_digits() -> And[String | CharRange | And[CharRange]]:
        """Construct a grammar that matches all negative integers (-infinity, -1].

        Returns:
            And[String | CharRange | And[CharRange]]: Grammar that matches all negative integers.
        """
        return And(
            [
                String("-"),
                CharRange([("1", "9")]),
                And([CharRange([("0", "9")])], quantifier=(0, None)),
            ]
        )

    @staticmethod
    def unbounded_above_expr(
        minval: int,
        *,
        reverse: bool = False,
    ) -> Or[
        String
        | CharRange
        | And[NumberPartGrammar]
        | Or[NumberPartGrammar]
        | MultipleDigitsGrammar
    ]:
        """Construct a grammar that matches positive integers ``[minval, infinity)``.

        Note:
            The resulting grammar will not match leading zeros.

        Args:
            minval (int): Lower bound of the range (must be greater than 1).
            reverse (bool, optional): Reverse the order of subexpressions. Defaults to False.

        Returns:
            Or[Grammar]: Grammar that matches positive integers greater than or equal to ``minval``.
        """
        assert minval > 1

        subexprs: list[
            String
            | CharRange
            | And[NumberPartGrammar]
            | Or[NumberPartGrammar]
            | MultipleDigitsGrammar
        ] = []

        # 1. Match numbers from minval to 10^minval_str_n - 1 (same digit length as minval)
        minval_str = str(minval)
        minval_str_n = len(minval_str)
        block_hi = (10**minval_str_n) - 1
        block_subexpr: String | CharRange | And[NumberPartGrammar] | Or[NumberPartGrammar] = (
            NumberUtil.same_quantifier_expr(
                minval_str,
                str(block_hi),
            )
        )
        if is_or_grammar(block_subexpr) and is_default_quantifier(block_subexpr.quantifier):
            subexprs.extend(block_subexpr.subexprs)
        else:
            subexprs.append(block_subexpr)

        # 2. Match all numbers with minval_str_n + 1 or more digits: [10^minval_str_n, infinity)
        unbounded_subexpr: MultipleDigitsGrammar = And(
            [
                CharRange([("1", "9")]),
                And([CharRange([("0", "9")])], quantifier=(minval_str_n, None)),
            ],
        )
        subexprs.append(unbounded_subexpr)

        return Or(subexprs[::-1]) if reverse else Or(subexprs)

    @staticmethod
    def same_quantifier_expr(
        lo_str: str,
        hi_str: str,
    ) -> String | CharRange | And[NumberPartGrammar] | Or[NumberPartGrammar]:
        """Construct a grammar that matches all integers ``[low_str, hi_str]`` (no leading zeros).

        Args:
            lo_str (str): Lower bound (inclusive) as a decimal string.
            hi_str (str): Upper bound (inclusive) as a decimal string.

        Returns:
            String | CharRange | And[Grammar] | Or[Grammar]: Grammar that matches
                all integers greater than or equal to ``lo_str`` and less than or
                equal to ``hi_str``.

        Raises:
            ValueError: If ``lo_str`` and ``hi_str`` have different lengths.
            ValueError: If ``lo_str`` is greater than ``hi_str``.
        """
        lo_str_n = len(lo_str)
        hi_str_n = len(hi_str)
        if lo_str_n != hi_str_n:
            raise ValueError(
                f"lo_str and hi_str must have the same length: {lo_str_n} != {hi_str_n}"
            )
        if lo_str > hi_str:
            raise ValueError(
                f"lo_str must be less than or equal to hi_str: {lo_str} > {hi_str}"
            )

        # Single value
        if lo_str == hi_str:
            return String(lo_str)

        # Single-digit
        if lo_str_n == 1:
            return CharRange([(lo_str, hi_str)])

        # Compare first digits
        first_lo_str, first_hi_str = lo_str[0], hi_str[0]
        rest_lo_str, rest_hi_str = lo_str[1:], hi_str[1:]
        if first_lo_str == first_hi_str:
            rest_subexpr: (
                String | CharRange | And[NumberPartGrammar] | Or[NumberPartGrammar]
            ) = NumberUtil.same_quantifier_expr(
                rest_lo_str,
                rest_hi_str,
            )
            if is_string_grammar(rest_subexpr):
                return String(first_lo_str + rest_subexpr.value)
            if is_and_grammar(rest_subexpr) and is_default_quantifier(rest_subexpr.quantifier):
                return And([String(first_lo_str), *rest_subexpr.subexprs])
            return And([String(first_lo_str), rest_subexpr])

        or_subexprs: list[
            String | CharRange | And[NumberPartGrammar] | Or[NumberPartGrammar]
        ] = []

        # 1. From first_lo + [rest_lo.."9"*length]
        rest_lo_n = len(rest_lo_str)
        rest_lo_subexpr: (
            String | CharRange | And[NumberPartGrammar] | Or[NumberPartGrammar]
        ) = NumberUtil.same_quantifier_expr(
            rest_lo_str,
            "9" * rest_lo_n,
        )
        if is_string_grammar(rest_lo_subexpr):
            rest_lo_subexpr.value = first_lo_str + rest_lo_subexpr.value
            or_subexprs.append(rest_lo_subexpr)
        elif is_and_grammar(rest_lo_subexpr) and is_default_quantifier(
            rest_lo_subexpr.quantifier
        ):
            or_subexprs.append(And([String(first_lo_str), *rest_lo_subexpr.subexprs]))
        else:
            or_subexprs.append(And([String(first_lo_str), rest_lo_subexpr]))

        # 2. Middle digits if there's a gap of >= 2
        lo_digit = int(first_lo_str)
        hi_digit = int(first_hi_str)
        if hi_digit >= lo_digit + 2:
            if rest_lo_n == 1:
                or_subexprs.append(
                    And(
                        [
                            CharRange([(str(lo_digit + 1), str(hi_digit - 1))]),
                            CharRange([("0", "9")]),
                        ],
                    )
                )
            else:
                lo_digit += 1
                hi_digit -= 1
                digit_subexpr: String | CharRange
                if lo_digit == hi_digit:
                    digit_subexpr = String(str(lo_digit))
                else:
                    digit_subexpr = CharRange([(str(lo_digit), str(hi_digit))])
                or_subexprs.append(
                    And(
                        [
                            digit_subexpr,
                            And(
                                [CharRange([("0", "9")])],
                                quantifier=(rest_lo_n, rest_lo_n),
                            ),
                        ],
                    )
                )

        # 3. From first_hi + ["0"*length..rest_hi]
        rest_hi_subexpr: (
            String | CharRange | And[NumberPartGrammar] | Or[NumberPartGrammar]
        ) = NumberUtil.same_quantifier_expr("0" * rest_lo_n, rest_hi_str)
        if is_string_grammar(rest_hi_subexpr):
            or_subexprs.append(String(first_hi_str + rest_hi_subexpr.value))
        elif is_and_grammar(rest_hi_subexpr) and is_default_quantifier(
            rest_hi_subexpr.quantifier
        ):
            or_subexprs.append(And([String(first_hi_str), *rest_hi_subexpr.subexprs]))
        else:
            or_subexprs.append(And([String(first_hi_str), rest_hi_subexpr]))

        return Or(or_subexprs)

    @staticmethod
    def nonnegative_range_expr(
        minval: int,
        maxval: int,
        *,
        reverse: bool = False,
    ) -> (
        String
        | OneDigitGrammar
        | TwoDigitGrammar
        | MultipleDigitsGrammar
        | NumberPartGrammar
        | Or[OneDigitGrammar | TwoDigitGrammar | MultipleDigitsGrammar | NumberPartGrammar]
    ):
        """Construct a grammar that matches all integers ``[minval, maxval]`` with no leading zeros for 0 <= ``minval`` <= ``maxval``.

        Notes:
            - Assumes 0 <= ``minval`` <= ``maxval``.
            - Does not match leading zeros, but will match zero itself when ``minval`` equals 0.

        Args:
            minval (int): Lower bound of the range (inclusive).
            maxval (int): Upper bound of the range (inclusive).
            reverse (bool, optional): Reverse the order of subexpressions. Defaults to False.

        Returns:
            Grammar: Expression that matches all integers in the range.
        """
        # assert 0 <= minval <= maxval
        if minval == maxval:
            return String(str(minval))

        subexprs: list[
            OneDigitGrammar | TwoDigitGrammar | MultipleDigitsGrammar | NumberPartGrammar
        ] = []
        n = 0
        minval_str, maxval_str = str(minval), str(maxval)
        minval_str_n, maxval_str_n = len(minval_str), len(maxval_str)
        for length in range(minval_str_n, maxval_str_n + 1):
            block_lo = (10 ** (length - 1)) if length > 1 else 0
            block_hi = ((10**length) - 1) if length > 1 else 9
            this_lo = max(block_lo, minval)
            this_hi = min(block_hi, maxval)
            assert this_lo <= this_hi
            if (this_lo == block_lo) and (this_hi == block_hi):
                # Covers entire block of length
                if length == 1:
                    # [0-9]
                    one_digit_subexpr: OneDigitGrammar = CharRange([("0", "9")])
                    subexprs.append(one_digit_subexpr)
                elif length == 2:
                    # 10..99
                    two_digit_subexpr: TwoDigitGrammar = And(
                        [
                            CharRange([("1", "9")]),
                            CharRange([("0", "9")]),
                        ]
                    )
                    subexprs.append(two_digit_subexpr)
                else:  # >= 3
                    # 100..999, 1000..9999, etc.
                    fixed_q = length - 1
                    multiple_digit_subexpr: MultipleDigitsGrammar = And(
                        [
                            CharRange([("1", "9")]),
                            And(
                                [
                                    CharRange([("0", "9")]),
                                ],
                                quantifier=(fixed_q, fixed_q),
                            ),
                        ],
                    )
                    subexprs.append(multiple_digit_subexpr)
                n += 1
            else:
                # Covers partial block of length
                part_subexpr: NumberPartGrammar = NumberUtil.same_quantifier_expr(
                    str(this_lo),
                    str(this_hi),
                )
                if is_or_grammar(part_subexpr) and is_default_quantifier(
                    part_subexpr.quantifier
                ):
                    subexprs.extend(part_subexpr.subexprs)
                    n += len(part_subexpr.subexprs)
                else:
                    subexprs.append(part_subexpr)
                    n += 1
        if n < 2:
            return subexprs[0]
        return Or(subexprs[::-1]) if reverse else Or(subexprs)

    @staticmethod
    def bounded_expr(minval: int, maxval: int) -> BoundedExprGrammar:
        if (minval == -1) and (maxval == 1):
            # Negative one to one
            #   [-1, 1]
            neg_one_to_one_subexpr: Or[And[And[String] | String] | String] = Or(
                [
                    # [-1, -1] U [1, 1]
                    And(
                        [
                            And([String("-")], quantifier=(0, 1)),
                            String("1"),
                        ]
                    ),
                    # Zero: [0, 0]
                    String("0"),
                ]
            )
            return neg_one_to_one_subexpr

        if maxval < 0:
            # Lower and upper bounds are negative:
            #   [minval, maxval] where minval < 0 and maxval < 0
            neg_to_neg_subexprs: list[
                String
                | MultipleDigitsSubexpressions
                | OneDigitGrammar
                | TwoDigitGrammar
                | MultipleDigitsGrammar
                | NumberPartGrammar
                | Or[
                    OneDigitGrammar
                    | TwoDigitGrammar
                    | MultipleDigitsGrammar
                    | NumberPartGrammar
                ]
            ] = [String("-")]
            abs_lo = abs(maxval)
            abs_hi = abs(minval)
            neg_range_subexpr_ltz: (
                String
                | OneDigitGrammar
                | TwoDigitGrammar
                | MultipleDigitsGrammar
                | NumberPartGrammar
                | Or[
                    OneDigitGrammar
                    | TwoDigitGrammar
                    | MultipleDigitsGrammar
                    | NumberPartGrammar
                ]
            ) = NumberUtil.nonnegative_range_expr(
                abs_lo,
                abs_hi,
                reverse=True,
            )
            if is_and_grammar(neg_range_subexpr_ltz) and is_default_quantifier(
                neg_range_subexpr_ltz.quantifier
            ):
                neg_to_neg_subexprs.extend(neg_range_subexpr_ltz.subexprs)
            else:
                neg_to_neg_subexprs.append(neg_range_subexpr_ltz)
            return And(neg_to_neg_subexprs)

        if minval < 0 <= maxval:
            # Lower bound is negative and upper bound is non-negative:
            #   [minval, maxval] where minval < 0 <= maxval
            neg_to_zero_or_pos_subexprs: list[
                And[
                    String
                    | MultipleDigitsSubexpressions
                    | OneDigitGrammar
                    | TwoDigitGrammar
                    | MultipleDigitsGrammar
                    | NumberPartGrammar
                    | Or[
                        OneDigitGrammar
                        | TwoDigitGrammar
                        | MultipleDigitsGrammar
                        | NumberPartGrammar
                    ]
                ]
                | String
                | MultipleDigitsSubexpressions
                | OneDigitGrammar
                | TwoDigitGrammar
                | MultipleDigitsGrammar
                | NumberPartGrammar
                | Or[
                    OneDigitGrammar
                    | TwoDigitGrammar
                    | MultipleDigitsGrammar
                    | NumberPartGrammar
                ]
            ] = []
            subexprs_n = 0

            abs_neg_lo = 1
            abs_neg_hi = abs(minval)
            if abs_neg_hi >= abs_neg_lo:
                neg_range_subexpr: (
                    String
                    | OneDigitGrammar
                    | TwoDigitGrammar
                    | MultipleDigitsGrammar
                    | NumberPartGrammar
                    | Or[
                        OneDigitGrammar
                        | TwoDigitGrammar
                        | MultipleDigitsGrammar
                        | NumberPartGrammar
                    ]
                ) = NumberUtil.nonnegative_range_expr(
                    abs_neg_lo,
                    abs_neg_hi,
                    reverse=True,
                )
                neg_subexpr: And[
                    String
                    | MultipleDigitsSubexpressions
                    | OneDigitGrammar
                    | TwoDigitGrammar
                    | MultipleDigitsGrammar
                    | NumberPartGrammar
                    | Or[
                        OneDigitGrammar
                        | TwoDigitGrammar
                        | MultipleDigitsGrammar
                        | NumberPartGrammar
                    ]
                ]
                if is_and_grammar(neg_range_subexpr) and is_default_quantifier(
                    neg_range_subexpr.quantifier
                ):
                    neg_subexpr = And([String("-"), *neg_range_subexpr.subexprs])
                else:
                    neg_subexpr = And([String("-"), neg_range_subexpr])
                neg_to_zero_or_pos_subexprs.append(neg_subexpr)
                subexprs_n += 1

            incl_zero = minval <= 0 <= maxval
            if maxval > 0:
                nonneg_range_subexpr: (
                    String
                    | OneDigitGrammar
                    | TwoDigitGrammar
                    | MultipleDigitsGrammar
                    | NumberPartGrammar
                    | Or[
                        OneDigitGrammar
                        | TwoDigitGrammar
                        | MultipleDigitsGrammar
                        | NumberPartGrammar
                    ]
                ) = NumberUtil.nonnegative_range_expr(
                    0 if incl_zero else 1,
                    maxval,
                )
                if is_or_grammar(nonneg_range_subexpr) and is_default_quantifier(
                    nonneg_range_subexpr.quantifier
                ):
                    neg_to_zero_or_pos_subexprs.extend(nonneg_range_subexpr.subexprs)
                    subexprs_n += len(nonneg_range_subexpr.subexprs)
                else:
                    neg_to_zero_or_pos_subexprs.append(nonneg_range_subexpr)
                    subexprs_n += 1
            elif incl_zero:
                neg_to_zero_or_pos_subexprs.append(String("0"))
                subexprs_n += 1

            return (
                Or(neg_to_zero_or_pos_subexprs)
                if subexprs_n > 1
                else neg_to_zero_or_pos_subexprs[0]
            )

        # Lower amd upper bounds are non-negative:
        #   [minval, maxval] where 0 <= minval <= maxval
        pos_to_pos_subexpr: (
            String
            | OneDigitGrammar
            | TwoDigitGrammar
            | MultipleDigitsGrammar
            | NumberPartGrammar
            | Or[OneDigitGrammar | TwoDigitGrammar | MultipleDigitsGrammar | NumberPartGrammar]
        ) = NumberUtil.nonnegative_range_expr(minval, maxval)
        return pos_to_pos_subexpr

    @staticmethod
    def unbounded_fractional_above(
        digits: Sequence[int],
        precision: int,
    ) -> (
        String
        | Or[
            String
            | CharRange
            | And[CharRange | String | And[CharRange | String | And[CharRange]]]
        ]
    ):
        """Construct a grammar that matches all fractional digits ``[digits, floatmax]`` with no trailing zeros for each digit 0 <= ``digit``.

        Notes:
            - Assumes each digit 0 <= ``digit``.
            - Does not match trailing zeros, but will match zero itself when a leading or infixed digit equals 0.

        Args:
            digits (Sequence[int]): Lower bound of the fractional digits (inclusive).
            precision (int): Reverse the order of subexpressions.

        Returns:
            String | Or[String | CharRange | And[CharRange | String | And[CharRange | String | And[CharRange]]]]:
                Expression that matches all fractional values equal to and greater than ``digits``.
        """
        n: int = len(digits)

        # No-op (no precision)
        if precision < 1:
            return String("0")

        # Extend fractional digits to available precision
        if n < precision:
            digits = (*digits, *((0,) * (precision - n)))
            n = precision

        subexprs: list[
            String
            | CharRange
            | And[CharRange | String | And[CharRange | String | And[CharRange]]]
        ] = []

        # Match fractional digits without +1 offset
        if digits[-1] < 1:
            subexprs.append(
                And(
                    [
                        digit_ranges_to_grammar(digits[:-1], digits[:-1]),
                        And([CharRange([("1", "9")])], quantifier=(0, 1)),
                    ]
                )
            )
        else:
            subexprs.append(digit_ranges_to_grammar(digits, [*digits[:-1], 9]))

        for idx in range(n - 2, -1, -1):
            # Exact match digits ending in 9
            if digits[idx] == 9:
                subexprs.append(String(str(digits_as_int(digits[: idx + 1]))))
                continue
            # Match [value+1, 9] one digit to the left of idx (digits_n - (digit_idx + 1))
            # TODO: Avoid unnecessary instantiation of additional `And` grouped grammars below.
            p1_subexpr: String | CharRange | And[CharRange | String] = digit_ranges_to_grammar(
                [*digits[:idx], digits[idx] + 1],
                [*digits[:idx], 9],
            )
            rem: int = n - (idx + 1)
            if rem < 1:
                subexprs.append(p1_subexpr)
                continue
            rem_subexprs: list[CharRange | And[CharRange]] = []
            if rem > 1:
                rem_subexprs.append(And([CharRange([("0", "9")])], quantifier=(0, rem - 1)))
            rem_subexprs.append(CharRange([("1", "9")]))
            subexprs.append(
                And(
                    [
                        *(
                            p1_subexpr.subexprs
                            if is_and_grammar(p1_subexpr)
                            and is_default_quantifier(p1_subexpr.quantifier)
                            else [p1_subexpr]
                        ),
                        And(rem_subexprs, quantifier=(0, 1)),
                    ],
                )
            )
        return Or(subexprs)
