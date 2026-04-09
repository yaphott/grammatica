"""Classes and utilities for compositions that construct a grammar to match a JSON integer."""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING, cast

from grammatica.builder.json_.base import JSONComposition
from grammatica.builder.utils import NumberUtil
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
    from typing import Any

    from grammatica.builder.utils import (
        MultipleDigitsGrammar,
        MultipleDigitsSubexpressions,
        NumberPartGrammar,
        OneDigitGrammar,
        TwoDigitGrammar,
    )
    from grammatica.grammar.base import Grammar


class JSONInteger(JSONComposition):
    """Composition that constructs a grammar to match a JSON integer.

    Args:
        minval (int | None): Minimum value to match (inclusive), or None if unbounded.
        maxval (int | None): Maximum value to match (inclusive), or None if unbounded.

    Raises:
        ValueError: Minimum value is greater than maximum value.
    """

    __slots__: tuple[str, ...] = ("maxval", "minval")

    def __init__(
        self,
        minval: int | None = None,
        maxval: int | None = None,
    ) -> None:
        super().__init__()

        if (minval is not None) and (maxval is not None) and (minval > maxval):
            raise ValueError(f"Invalid range: {minval!r} > {maxval!r}")
        self.minval: int | None = minval
        """Minimum value to match (inclusive), or None if unbounded."""
        self.maxval: int | None = maxval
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

    def grammar(self) -> Grammar:
        """Construct a grammar for the composition.

        Returns:
            Grammar: Grammar for the composition.

        Examples:
            Create a composition and construct a grammar that matches a JSON integer
                value ``-5 <= x <= 5``

            >>> from grammatica.builder.json_ import JSONInteger
            >>> comp = JSONInteger(minval=-5, maxval=5)
            >>> g = comp.grammar()
            >>> print(g.as_string(indent=4))
            Or(
                subexprs=[
                    And(
                        subexprs=[
                            String(value='-'),
                            CharRange(
                                char_ranges=[
                                    ('1', '5')
                                ],
                                negate=False
                            )
                        ],
                        quantifier=(1, 1)
                    ),
                    CharRange(
                        char_ranges=[
                            ('0', '5')
                        ],
                        negate=False
                    )
                ],
                quantifier=(1, 1)
            )
        """
        if (self.minval is None) and (self.maxval is None):
            # Boundless:
            #   (-infinity, infinity)
            digits_subexpr = NumberUtil.unbounded_above_expr(1)
            nonzero_subexpr: And[Grammar]
            if is_default_and_grammar(digits_subexpr):
                nonzero_subexpr = And(
                    [
                        And([String("-")], quantifier=(0, 1)),
                    ]
                    + digits_subexpr.subexprs,
                )
            else:
                nonzero_subexpr = And(
                    [
                        And([String("-")], quantifier=(0, 1)),
                        digits_subexpr,
                    ]
                )
            return Or(
                [
                    # Non-zero: (-infinity, -1] U [1, infinity)
                    nonzero_subexpr,
                    # Zero: [0, 0]
                    String("0"),
                ]
            )
        elif self.maxval is None:
            self.minval = cast(int, self.minval)
            if self.minval < 0:
                # Lower bound is negative and no upper bound:
                #   [minval, infinity) where minval < 0
                abs_lo = abs(self.minval)
                return Or(
                    [
                        # Negative: (-infinity, minval] where minval < 0
                        And(
                            [
                                String("-"),
                                NumberUtil.unbounded_above_expr(abs_lo, reverse=True),
                            ]
                        ),
                        # Zero: [0, 0]
                        String("0"),
                        # Positive: [1, infinity)
                        NumberUtil.unbounded_above_expr(1),
                    ]
                )
            if self.minval == 0:
                # Lower bound is zero and no upper bound:
                #   [0, infinity)
                return Or([String("0"), NumberUtil.unbounded_above_expr(1)])
            if self.minval == 1:
                # Lower bound is one and no upper bound:
                #   [1, infinity)
                return NumberUtil.unbounded_above_expr(1)
            # Lower bound is greater than one and no upper bound:
            #   [minval, infinity) where minval > 1
            return NumberUtil.unbounded_above_expr(self.minval)
        elif self.minval is None:
            if self.maxval < 0:
                # No lower bound and upper bound is negative:
                #   (-infinity, maxval] where maxval < 0
                abs_hi = abs(self.maxval)
                return And(
                    [
                        String("-"),
                        NumberUtil.unbounded_above_expr(abs_hi, reverse=True),
                    ],
                )
                # return NumberUtil.unbounded_below_expr(-abs_hi, reverse=True)
            if self.maxval == 0:
                # No lower bound and upper bound is zero:
                #   (-infinity, 0]
                neg_digits_subexpr = NumberUtil.unbounded_above_expr(1)
                neg_subexpr: And[Grammar]
                if is_default_and_grammar(neg_digits_subexpr):
                    neg_subexpr = And([String("-")] + neg_digits_subexpr.subexprs)
                else:
                    neg_subexpr = And([String("-"), neg_digits_subexpr])
                return Or([neg_subexpr, String("0")])
            # No lower bound and upper bound is positive:
            #   (-infinity, maxval] where maxval > 0
            subexprs: list[Grammar] = []
            neg_digits_subexpr = NumberUtil.unbounded_above_expr(1)
            neg_subexpr: And[Grammar]
            if is_default_and_grammar(neg_digits_subexpr):
                neg_subexpr = And([String("-")] + neg_digits_subexpr.subexprs)
            else:
                neg_subexpr = And([String("-"), neg_digits_subexpr])
            subexprs.append(neg_subexpr)
            nonneg_subexpr = NumberUtil.nonnegative_range_expr(0, self.maxval)
            if is_default_or_grammar(nonneg_subexpr):
                subexprs.extend(nonneg_subexpr.subexprs)
            else:
                subexprs.append(nonneg_subexpr)
            return Or(subexprs)

        if self.maxval < 0:
            # Lower and upper bounds are negative:
            #   [minval, maxval] where minval < 0 and maxval < 0
            subexprs: list[Grammar] = [String("-")]
            abs_lo = abs(self.maxval)
            abs_hi = abs(self.minval)
            range_subexpr = NumberUtil.nonnegative_range_expr(
                abs_lo,
                abs_hi,
                reverse=True,
            )
            if is_default_and_grammar(range_subexpr):
                subexprs.extend(range_subexpr.subexprs)
            else:
                subexprs.append(range_subexpr)
            return And(subexprs)

        if self.minval < 0 <= self.maxval:
            # Lower bound is negative and upper bound is non-negative:
            #   [minval, maxval] where minval < 0 <= maxval
            subexprs: list[Grammar] = []
            subexprs_n = 0
            abs_neg_lo = 1
            abs_neg_hi = abs(self.minval)
            if abs_neg_hi >= abs_neg_lo:
                range_subexpr = NumberUtil.nonnegative_range_expr(
                    abs_neg_lo,
                    abs_neg_hi,
                    reverse=True,
                )
                # NOTE: Never needs to unnest `And` grammars here in the official implementation.
                neg_subexpr: Grammar
                if is_default_and_grammar(range_subexpr):
                    neg_subexpr = And([String("-")] + range_subexpr.subexprs)
                else:
                    neg_subexpr = And([String("-"), range_subexpr])
                subexprs.append(neg_subexpr)
                subexprs_n += 1
            incl_zero = self.minval <= 0 <= self.maxval
            if self.maxval > 0:
                nonneg_subexpr = NumberUtil.nonnegative_range_expr(
                    0 if incl_zero else 1,
                    self.maxval,
                )
                if is_default_or_grammar(nonneg_subexpr):
                    subexprs.extend(nonneg_subexpr.subexprs)
                    subexprs_n += len(nonneg_subexpr.subexprs)
                else:
                    subexprs.append(nonneg_subexpr)
                    subexprs_n += 1
            elif incl_zero:
                subexprs.append(String("0"))
                subexprs_n += 1
            return Or(subexprs) if subexprs_n > 1 else subexprs[0]

        # Lower amd upper bounds are non-negative:
        #   [minval, maxval] where 0 <= minval <= maxval
        return NumberUtil.nonnegative_range_expr(self.minval, self.maxval)

    def copy(self, *, memo: dict[int, Any] | None = None) -> Self:
        """Create a copy of the composition.

        Args:
            memo (dict[int, Any] | None, optional): Identity map to handle
                shared and circular references. Defaults to None.

        Returns:
            JSONInteger: Copy of the composition.
        """
        memo = memo or {}
        self_id = id(self)
        if self_id not in memo:
            cls: type[Self] = type(self)
            memo[self_id] = cls(minval=self.minval, maxval=self.maxval)
        return cast("Self", memo[self_id])


class JSONIntegerLiteral(JSONComposition):
    """Composition that constructs a grammar to match a JSON integer literal.

    Args:
        value (int): Integer value to match.
    """

    __slots__: tuple[str, ...] = ("value",)

    def __init__(self, value: int) -> None:
        super().__init__()

        self.value: int = value
        """Integer value to match."""

    def attrs_dict(self) -> dict[str, Any]:
        """Return instance attributes of the composition.

        Returns:
            dict[str, Any]: Dictionary of attribute names and values.
        """
        return {"value": self.value} | super().attrs_dict()

    def grammar(self) -> String:
        """Construct a grammar for the composition.

        Returns:
            Grammar: Grammar for the composition.

        Examples:
            Create a composition and construct a grammar that matches the JSON integer
                value ``42``

            >>> from grammatica.builder.json_ import JSONIntegerLiteral
            >>> comp = JSONIntegerLiteral(value=42)
            >>> g = comp.grammar()
            >>> g
            String(value='42')
        """
        return String(str(self.value))

    def copy(self, *, memo: dict[int, Any] | None = None) -> Self:
        """Create a copy of the composition.

        Args:
            memo (dict[int, Any] | None, optional): Identity map to handle
                shared and circular references. Defaults to None.

        Returns:
            JSONIntegerLiteral: Copy of the composition.
        """
        memo = memo or {}
        self_id = id(self)
        if self_id not in memo:
            cls: type[Self] = type(self)
            memo[self_id] = cls(value=self.value)
        return cast("Self", memo[self_id])
