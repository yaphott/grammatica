"""
Utility functions for building grammars.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from grammatica.grammar.char_range import CharRange
from grammatica.grammar.group.and_ import And, is_default_and_grammar
from grammatica.grammar.group.or_ import Or, is_default_or_grammar
from grammatica.grammar.string import String

if TYPE_CHECKING:
    from grammatica.grammar.base import Grammar


class NumberUtil:
    """Utility for constructing grammars to match numbers."""

    @staticmethod
    def digits_expr(k: int) -> CharRange | And[CharRange | And[CharRange]]:
        """Construct a grammar that matches exactly k digits (for k > 0).

        Note:
            The resulting grammar will not match leading zeros, but it will match "0" when k=1.

        Args:
            k (int): Number of digits to match.

        Returns:
            CharRange | And[CharRange | And[CharRange]]: Grammar that matches exactly k digits.
        """
        assert k > 0
        if k == 1:
            # [0-9]
            return CharRange([("0", "9")])
        if k == 2:
            # 10..99
            return And([CharRange([("1", "9")]), CharRange([("0", "9")])])
        # 100..999, 1000..9999, etc.
        return And(
            [
                CharRange([("1", "9")]),
                And([CharRange([("0", "9")])], quantifier=(k - 1, k - 1)),
            ],
        )

    @staticmethod
    def unbounded_positive_expr() -> And[CharRange | And[CharRange]]:
        """Construct a grammar that matches all positive integers [1, infinity).

        Returns:
            And[CharRange | And[CharRange]]: Grammar that matches all positive integers.
        """
        return And(
            [
                CharRange([("1", "9")]),
                And([CharRange([("0", "9")])], quantifier=(0, None)),
            ],
        )

    @classmethod
    def unbounded_above_expr(
        cls,
        minval: int,
        reverse: bool = False,
    ) -> Grammar:
        """Construct a grammar that matches positive integers [minval, infinity).

        Note:
            The resulting grammar will not match leading zeros.

        Args:
            minval (int): Lower bound of the range (must be > 0).
            reverse (bool, optional): Whether to reverse the order of subexpressions. Defaults to False.

        Returns:
            Grammar: Grammar that matches all non-negative integers >= minval.
        """
        assert minval > 0
        if minval == 1:
            return cls.unbounded_positive_expr()
        subexprs: list[Grammar] = []
        # 1. Match numbers from minval to 10^len_min - 1 (same digit length as minval)
        smin = str(minval)
        len_min = len(smin)
        block_hi = (10**len_min) - 1
        block_subexpr = cls.same_quantifier_expr(smin, str(block_hi))
        if is_default_or_grammar(block_subexpr):
            subexprs.extend(block_subexpr.subexprs)
        else:
            subexprs.append(block_subexpr)
        # 2. Match all numbers with len_min + 1 or more digits: [10^len_min, infinity)
        unbounded_subexpr = And(
            [
                CharRange([("1", "9")]),
                And([CharRange([("0", "9")])], quantifier=(len_min, None)),
            ],
        )
        subexprs.append(unbounded_subexpr)
        return Or(subexprs[::-1]) if reverse else Or(subexprs)

    @classmethod
    def same_quantifier_expr(
        cls,
        lo_str: str,
        hi_str: str,
    ) -> Grammar:
        """Construct a grammar that matches all integers (no leading zeros) between lo_str and hi_str (inclusive).

        Args:
            lo_str (str): Lower bound (inclusive) as a decimal string.
            hi_str (str): Upper bound (inclusive) as a decimal string.

        Returns:
            Grammar: Grammar that matches all integers between lo_str and hi_str.

        Raises:
            ValueError: lo_str and hi_str have different lengths.
            ValueError: lo_str is greater than hi_str.
        """
        len_lo_str = len(lo_str)
        len_hi_str = len(hi_str)
        if len_lo_str != len_hi_str:
            raise ValueError(
                f"lo_str and hi_str must have the same length: {len_lo_str} != {len_hi_str}"
            )
        if lo_str > hi_str:
            raise ValueError(
                f"lo_str must be less than or equal to hi_str: {lo_str} > {hi_str}"
            )

        # Single value
        if lo_str == hi_str:
            return String(lo_str)

        # Single-digit
        if len_lo_str == 1:
            return CharRange([(lo_str, hi_str)])

        subexprs: list[Grammar] = []

        # Compare first digits
        first_lo, first_hi = lo_str[0], hi_str[0]
        rest_lo, rest_hi = lo_str[1:], hi_str[1:]
        if first_lo == first_hi:
            subexprs.append(String(first_lo))
            rest_subexpr = cls.same_quantifier_expr(rest_lo, rest_hi)
            if is_default_and_grammar(rest_subexpr):
                subexprs.extend(rest_subexpr.subexprs)
            else:
                subexprs.append(rest_subexpr)
            return And(subexprs)

        # 1. From first_lo + [rest_lo.."9"*length]
        len_rest_lo = len(rest_lo)
        rest_lo_subexpr: Grammar = cls.same_quantifier_expr(rest_lo, "9" * len_rest_lo)
        if is_default_and_grammar(rest_lo_subexpr):
            subexprs.append(And([String(first_lo)] + rest_lo_subexpr.subexprs))
        else:
            subexprs.append(And([String(first_lo), rest_lo_subexpr]))

        # 2. Middle digits if there's a gap of >= 2
        lo_digit = int(first_lo)
        hi_digit = int(first_hi)
        if hi_digit >= lo_digit + 2:
            if len_rest_lo == 1:
                subexprs.append(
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
                subexprs.append(
                    And(
                        [
                            digit_subexpr,
                            And(
                                [CharRange([("0", "9")])],
                                quantifier=(len_rest_lo, len_rest_lo),
                            ),
                        ],
                    )
                )

        # 3. From first_hi + ["0"*length..rest_hi]
        rest_hi_subexpr = cls.same_quantifier_expr("0" * len_rest_lo, rest_hi)
        if is_default_and_grammar(rest_hi_subexpr):
            subexprs.append(And([String(first_hi)] + rest_hi_subexpr.subexprs))
        else:
            subexprs.append(And([String(first_hi), rest_hi_subexpr]))

        return Or(subexprs)

    @classmethod
    def nonnegative_range_expr(
        cls,
        minval: int,
        maxval: int,
        reverse: bool = False,
    ) -> Grammar:
        """Construct a grammar that matches all integers [minval, maxval] with no leading zeros (for 0 <= minval <= maxval).

        Notes:
            - Assumes 0 <= minval <= maxval.
            - Does not match leading zeros, but will match zero itself when minval is 0.

        Args:
            minval (int): Lower bound of the range (inclusive).
            maxval (int): Upper bound of the range (inclusive).
            reverse (bool, optional): Whether to reverse the order of subexpressions. Defaults to False.

        Returns:
            Grammar: Expression that matches all integers in the range.
        """
        assert 0 <= minval <= maxval

        if minval == maxval:
            return String(str(minval))

        subexprs: list[Grammar] = []
        n = 0
        smin, smax = str(minval), str(maxval)
        len_min, len_max = len(smin), len(smax)
        for length in range(len_min, len_max + 1):
            block_lo = (10 ** (length - 1)) if length > 1 else 0
            block_hi = ((10**length) - 1) if length > 1 else 9
            this_lo = max(block_lo, minval)
            this_hi = min(block_hi, maxval)
            assert this_lo <= this_hi
            if (this_lo == block_lo) and (this_hi == block_hi):
                # Covers entire block of length
                subexprs.append(cls.digits_expr(length))
                n += 1
            else:
                # Covers partial block of length
                part_subexpr = cls.same_quantifier_expr(str(this_lo), str(this_hi))
                if is_default_or_grammar(part_subexpr):
                    subexprs.extend(part_subexpr.subexprs)
                    n += len(part_subexpr.subexprs)
                else:
                    subexprs.append(part_subexpr)
                    n += 1
        if n < 2:
            return subexprs[0]
        return Or(subexprs[::-1]) if reverse else Or(subexprs)
