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
    from collections.abc import Hashable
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
        ValueError: If the minimum value is greater than maximum value.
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

    @staticmethod
    def _boundless_expr() -> Or[And[And[String] | CharRange | And[CharRange]] | String]:
        # Boundless:
        #   (-infinity, infinity)
        return Or(
            [
                # Non-zero: (-infinity, -1] U [1, infinity)
                And(
                    [
                        And([String("-")], quantifier=(0, 1)),
                        CharRange([("1", "9")]),
                        And([CharRange([("0", "9")])], quantifier=(0, None)),
                    ],
                ),
                # Zero: [0, 0]
                String("0"),
            ]
        )

    @staticmethod
    def _no_lower_bound_expr(
        maxval: int,
    ) -> (
        And[
            String
            | Or[
                String
                | CharRange
                | And[NumberPartGrammar]
                | Or[NumberPartGrammar]
                | MultipleDigitsGrammar
            ]
        ]
        | And[String | CharRange | And[CharRange]]
        | Or[And[String | CharRange | And[CharRange]] | String]
        | Or[
            And[String | CharRange | And[CharRange]]
            | String
            | OneDigitGrammar
            | TwoDigitGrammar
            | MultipleDigitsGrammar
            | NumberPartGrammar
            | Or[OneDigitGrammar | TwoDigitGrammar | MultipleDigitsGrammar | NumberPartGrammar]
        ]
    ):
        if maxval < -1:
            # No lower bound and upper bound is negative:
            #   (-infinity, maxval] where maxval < 1
            abs_hi = abs(maxval)
            neg_inf_to_neg_two_subexpr: And[
                String
                | Or[
                    String
                    | CharRange
                    | And[NumberPartGrammar]
                    | Or[NumberPartGrammar]
                    | MultipleDigitsGrammar
                ]
            ] = And(
                [
                    String("-"),
                    NumberUtil.unbounded_above_expr(abs_hi, reverse=True),
                ],
            )
            return neg_inf_to_neg_two_subexpr

        if maxval == -1:
            # No lower bound and upper bound is negative one:
            #   (-infinity, -1]
            neg_inf_to_neg_one_subexpr: And[String | CharRange | And[CharRange]] = (
                NumberUtil.unbounded_negative_digits()
            )
            return neg_inf_to_neg_one_subexpr

        if maxval == 0:
            # No lower bound and upper bound is zero:
            #   (-infinity, 0]
            neg_inf_to_zero_subexpr: Or[And[String | CharRange | And[CharRange]] | String] = (
                Or(
                    [
                        NumberUtil.unbounded_negative_digits(),
                        String("0"),
                    ],
                )
            )
            return neg_inf_to_zero_subexpr

        # No lower bound and upper bound is positive:
        #   (-infinity, maxval] where maxval > 0
        one_to_inf_subexprs: list[
            And[String | CharRange | And[CharRange]]
            | String
            | OneDigitGrammar
            | TwoDigitGrammar
            | MultipleDigitsGrammar
            | NumberPartGrammar
            | Or[OneDigitGrammar | TwoDigitGrammar | MultipleDigitsGrammar | NumberPartGrammar]
        ] = [
            NumberUtil.unbounded_negative_digits(),
        ]
        nonneg_subexpr: (
            String
            | OneDigitGrammar
            | TwoDigitGrammar
            | MultipleDigitsGrammar
            | NumberPartGrammar
            | Or[OneDigitGrammar | TwoDigitGrammar | MultipleDigitsGrammar | NumberPartGrammar]
        ) = NumberUtil.nonnegative_range_expr(0, maxval)
        if is_or_grammar(nonneg_subexpr) and is_default_quantifier(nonneg_subexpr.quantifier):
            one_to_inf_subexprs.extend(nonneg_subexpr.subexprs)
        else:
            one_to_inf_subexprs.append(nonneg_subexpr)
        return Or(one_to_inf_subexprs)

    @staticmethod
    def _no_upper_bound_expr(
        minval: int,
    ) -> (
        Or[
            And[
                String
                | Or[
                    String
                    | CharRange
                    | And[NumberPartGrammar]
                    | Or[NumberPartGrammar]
                    | MultipleDigitsGrammar
                ]
            ]
            | String
            | And[CharRange | And[CharRange]]
        ]
        | Or[String | And[CharRange | And[CharRange]]]
        | And[CharRange | And[CharRange]]
        | Or[
            String
            | CharRange
            | And[NumberPartGrammar]
            | Or[NumberPartGrammar]
            | MultipleDigitsGrammar
        ]
    ):
        if minval < -1:
            # Lower bound is negative and no upper bound:
            #   [minval, infinity) where minval < -1
            abs_lo = abs(minval)
            lt_two_to_inf_subexpr: Or[
                And[
                    String
                    | Or[
                        String
                        | CharRange
                        | And[NumberPartGrammar]
                        | Or[NumberPartGrammar]
                        | MultipleDigitsGrammar
                    ]
                ]
                | String
                | And[CharRange | And[CharRange]]
            ] = Or(
                [
                    # Negative: (-infinity, minval] where minval < -1
                    And(
                        [
                            String("-"),
                            NumberUtil.unbounded_above_expr(abs_lo, reverse=True),
                        ]
                    ),
                    # Zero: [0, 0]
                    String("0"),
                    # Positive: [1, infinity)
                    NumberUtil.unbounded_positive_digits(),
                ]
            )
            return lt_two_to_inf_subexpr

        if minval == -1:
            # Lower bound is negative one and no upper bound:
            #   [minval, infinity) where minval < -1
            neg_one_to_inf_subexpr: Or[String | And[CharRange | And[CharRange]]] = Or(
                [
                    # Negative one: [-1, -1]
                    String("-1"),
                    # Zero: [0, 0]
                    String("0"),
                    # Positive: [1, infinity)
                    NumberUtil.unbounded_positive_digits(),
                ]
            )
            return neg_one_to_inf_subexpr

        if minval == 0:
            # Lower bound is zero and no upper bound:
            #   [0, infinity)
            zero_to_inf_subexpr: Or[String | And[CharRange | And[CharRange]]] = Or(
                [
                    # Zero: [0, 0]
                    String("0"),
                    # Positive: [1, infinity)
                    NumberUtil.unbounded_positive_digits(),
                ],
            )
            return zero_to_inf_subexpr

        if minval == 1:
            # Lower bound is one and no upper bound:
            #   [1, infinity)
            one_to_inf_subexpr: And[CharRange | And[CharRange]] = (
                NumberUtil.unbounded_positive_digits()
            )
            return one_to_inf_subexpr

        # Lower bound is greater than one and no upper bound:
        #   [minval, infinity) where minval > 1
        gt_one_to_inf_subexpr: Or[
            String
            | CharRange
            | And[NumberPartGrammar]
            | Or[NumberPartGrammar]
            | MultipleDigitsGrammar
        ] = NumberUtil.unbounded_above_expr(minval)
        return gt_one_to_inf_subexpr

    @staticmethod
    def _bounded_expr(
        minval: int, maxval: int
    ) -> (
        Or[And[And[String] | String] | String]
        | And[
            String
            | MultipleDigitsSubexpressions
            | OneDigitGrammar
            | TwoDigitGrammar
            | MultipleDigitsGrammar
            | NumberPartGrammar
            | Or[OneDigitGrammar | TwoDigitGrammar | MultipleDigitsGrammar | NumberPartGrammar]
        ]
        | Or[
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
            | Or[OneDigitGrammar | TwoDigitGrammar | MultipleDigitsGrammar | NumberPartGrammar]
        ]
        | String
        | OneDigitGrammar
        | TwoDigitGrammar
        | MultipleDigitsGrammar
        | NumberPartGrammar
        | Or[OneDigitGrammar | TwoDigitGrammar | MultipleDigitsGrammar | NumberPartGrammar]
    ):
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
                abs_lo,
                abs_hi,
                reverse=True,
            )
            if is_and_grammar(neg_range_subexpr) and is_default_quantifier(
                neg_range_subexpr.quantifier
            ):
                neg_to_neg_subexprs.extend(neg_range_subexpr.subexprs)
            else:
                neg_to_neg_subexprs.append(neg_range_subexpr)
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
        if self.minval is self.maxval is None:
            return self._boundless_expr()
        if self.minval is None:
            self.maxval = cast("int", self.maxval)
            return self._no_lower_bound_expr(self.maxval)
        if self.maxval is None:
            return self._no_upper_bound_expr(self.minval)
        return self._bounded_expr(self.minval, self.maxval)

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

    def _members(self) -> tuple[tuple[str, Hashable], ...]:
        """Return hashable instance attributes of the composition.

        Returns:
            tuple[tuple[str, Hashable], ...]: Tuple of attribute name and value tuples.
        """
        return (("value", self.value), *super()._members())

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
