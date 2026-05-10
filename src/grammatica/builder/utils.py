"""Utility functions for building grammars."""

from __future__ import annotations

import sys

from grammatica.grammar.char_range import CharRange
from grammatica.grammar.group.and_ import And, is_and_grammar
from grammatica.grammar.group.base import is_default_quantifier
from grammatica.grammar.group.or_ import Or, is_or_grammar
from grammatica.grammar.string import String, is_string_grammar

if sys.version_info >= (3, 12):
    from typing import TypeAliasType
else:
    from typing_extensions import TypeAliasType


OneDigitGrammar = TypeAliasType("OneDigitGrammar", CharRange)
TwoDigitGrammar = TypeAliasType("TwoDigitGrammar", And[CharRange])
MultipleDigitsSubexpressions = TypeAliasType(
    "MultipleDigitsSubexpressions",
    CharRange | And[CharRange],
)
MultipleDigitsGrammar = TypeAliasType(
    "MultipleDigitsGrammar",
    And[MultipleDigitsSubexpressions],
)
NumberPartGrammar = TypeAliasType(
    "NumberPartGrammar",
    "String | CharRange | And[NumberPartGrammar] | Or[NumberPartGrammar]",
)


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
        """Construct a grammar that matches positive integers [minval, infinity).

        Note:
            The resulting grammar will not match leading zeros.

        Args:
            minval (int): Lower bound of the range (must be > 1).
            reverse (bool, optional): Reverse the order of subexpressions. Defaults to False.

        Returns:
            Or[String | CharRange | And[NumberPartGrammar] | Or[NumberPartGrammar] | MultipleDigitGrammar]:
                Grammar that matches all non-negative integers >= minval.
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
        """Construct a grammar that matches all integers (no leading zeros) between lo_str and hi_str (inclusive).

        Args:
            lo_str (str): Lower bound (inclusive) as a decimal string.
            hi_str (str): Upper bound (inclusive) as a decimal string.

        Returns:
            String | CharRange | And[NumberPartGrammar] | Or[NumberPartGrammar]: Grammar that matches all integers
                between lo_str and hi_str.

        Raises:
            ValueError: If lo_str and hi_str have different lengths.
            ValueError: If lo_str is greater than hi_str.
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
                    And[NumberPartGrammar](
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
        """Construct a grammar that matches all integers [minval, maxval] with no leading zeros (for 0 <= minval <= maxval).

        Notes:
            - Assumes 0 <= minval <= maxval.
            - Does not match leading zeros, but will match zero itself when minval is 0.

        Args:
            minval (int): Lower bound of the range (inclusive).
            maxval (int): Upper bound of the range (inclusive).
            reverse (bool, optional): Reverse the order of subexpressions. Defaults to False.

        Returns:
            String | OneDigitGrammar | TwoDigitGrammar | MultipleDigitGrammar | NumberPartGrammar | Or[OneDigitGrammar | TwoDigitGrammar | MultipleDigitGrammar | NumberPartGrammar]:
                Expression that matches all integers in the range.
        """
        assert 0 <= minval <= maxval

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
                part_subexpr = NumberUtil.same_quantifier_expr(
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
