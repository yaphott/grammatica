"""
Classes and utilities for logical AND operations.
"""

from __future__ import annotations

import sys
from typing import (
    TYPE_CHECKING,
    NamedTuple,
    cast,
)

from grammatica.grammar.base import Grammar
from grammatica.grammar.group.base import (
    G,
    GroupGrammar,
    get_group_grammar_quantifier,
    get_group_grammar_subexprs,
    is_default_group_grammar,
    is_default_single_group_grammar,
    is_group_grammar,
    is_optional_group_grammar,
)
from grammatica.grammar.string import merge_adjacent_string_grammars

if sys.version_info >= (3, 12):  # pragma: no cover
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override


if sys.version_info >= (3, 10):  # pragma: no cover
    from typing import TypeGuard
else:  # pragma: no cover
    from typing_extensions import TypeGuard

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence
    from typing import Any


class GroupWeight(NamedTuple):
    """Weight for grouping subexpressions, used to determine the best grouping strategy.

    Attributes:
        chars_saved (int): Number of characters saved by grouping.
        group_size (int): Size of the group being considered for grouping.
        repetition_count (int): Count of repetitions of the group.
    """

    chars_saved: int
    group_size: int
    repetition_count: int


class And(GroupGrammar[G]):
    """Grouped grammar that represents a logical AND operation between grammars.

    Args:
        subexprs (Sequence[Grammar]): Grammars to group with AND logic.
        quantifier (int | tuple[int, int | None]): Minimum and maximum repetitions the expression must match. Defaults to (1, 1).

    Raises:
        ValueError: Range lower bound is negative.
        ValueError: Range upper bound is not positive or None (infinity).
        ValueError: Range lower bound is greater than range upper bound.

    Examples:
        >>> from grammatica.grammar import String
        >>> from grammatica.grammar.group import And, Or
        >>> g = And(
        ...     [
        ...         Or([String("Bilbo"), String("Frodo")]),
        ...         String(" Baggins"),
        ...     ],
        ... )
        >>> print(g.as_string(indent=4))
        And(
            subexprs=[
                Or(
                    subexprs=[
                        String(value='Bilbo'),
                        String(value='Frodo')
                    ],
                    quantifier=(1, 1)
                ),
                String(value=' Baggins')
            ],
            quantifier=(1, 1)
        )
        >>> print(g.render())
        ("Bilbo" | "Frodo") " Baggins"
    """

    separator: str = " "
    """Separator to use for the grammar."""

    def __init__(
        self,
        subexprs: Sequence[G],
        quantifier: int | tuple[int, int | None] = (1, 1),
    ) -> None:
        super().__init__(
            subexprs=subexprs,
            quantifier=quantifier,
        )

    def render(self, wrap: bool = True, **kwargs: Any) -> str | None:
        """Render the grammar as a regular expression.

        Args:
            wrap (bool, optional): Wrap the expression in parentheses. Defaults to True.
            **kwargs: Keyword arguments for the current context.

        Returns:
            str | None: Rendered expression, or None if resolved to empty.

        Examples:
            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import And, Or
            >>> g = And(
            ...     [
            ...         String("Sentiment: "),
            ...         Or(
            ...             [
            ...                 String("negative"),
            ...                 String("neutral"),
            ...                 String("positive"),
            ...             ],
            ...         ),
            ...     ],
            ... )
            >>> print(g.render())
            "Sentiment: " ("negative" | "neutral" | "positive")

            Matching **zero or one times** renders a ``?`` quantifier

            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import And
            >>> g = And(
            ...     [
            ...         String("maybe"),
            ...     ],
            ...     quantifier=(0, 1),
            ... )
            >>> print(g.render())
            "maybe"?

            Matching **one or more times** renders a ``+`` quantifier

            >>> from grammatica.grammar import CharRange
            >>> from grammatica.grammar.group import And
            >>> g = And(
            ...     [
            ...         CharRange([("a", "z")]),
            ...     ],
            ...     quantifier=(1, None),
            ... )
            >>> print(g.render())
            [a-z]+

            Matching **n or more times** (n > 1) renders a ``{n,}`` quantifier

            >>> from grammatica.grammar import CharRange
            >>> from grammatica.grammar.group import And
            >>> g = And(
            ...     [
            ...         CharRange([("a", "z")]),
            ...     ],
            ...     quantifier=(3, None),
            ... )
            >>> print(g.render())
            [a-z]{3,}

            Matching **zero or more times** renders a ``*`` quantifier

            >>> from grammatica.grammar import CharRange
            >>> from grammatica.grammar.group import And
            >>> g = And(
            ...     [
            ...         CharRange([("a", "z")]),
            ...     ],
            ...     quantifier=(0, None),
            ... )
            >>> print(g.render())
            [a-z]*

            Empty subexpressions render to :py:obj:`None`

            >>> from grammatica.grammar.group import And
            >>> g = And([])
            >>> print(g.render())
            None
        """
        return super().render(wrap=wrap, **kwargs)

    def needs_wrapped(self) -> bool:
        """Check if the expression needs to be wrapped in parentheses.

        Returns:
            bool: True if the expression needs to be wrapped, False otherwise.

        Examples:
            Empty subexpressions do not require wrapping

            >>> from grammatica.grammar.group import And
            >>> g = And([])
            >>> g.needs_wrapped()
            False

            Wrap when there are multiple subexpressions if the parent has a non-default quantifier (default is :py:data:`(1, 1)`)

            >>> from grammatica.grammar import CharRange, String
            >>> from grammatica.grammar.group import And, Or
            >>> g = And(
            ...     [
            ...         String("I'll be on the "),
            ...         Or([String("red"), String("green"), String("blue")]),
            ...         String(" team."),
            ...     ],
            ...     quantifier=(1, None),
            ... )
            >>> g.needs_wrapped()
            True

            Do not wrap when there is a single subexpression that is not a grouped
            grammar (subclass of :class:`grammatica.grammar.group.GroupGrammar`)

            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import And
            >>> g = And([String("samwise")])
            >>> g.needs_wrapped()
            False

            >>> from grammatica.grammar import CharRange
            >>> from grammatica.grammar.group import And
            >>> g = And(
            ...     [
            ...         CharRange([("a", "z")]),
            ...     ],
            ...     quantifier=(1, None),
            ... )
            >>> g.needs_wrapped()
            False

            Do not wrap when there is a single grouped subexpression that is a
            grouped grammar (subclass of :class:`grammatica.grammar.group.GroupGrammar`)
            and the parent has a default quantifier (default is :py:data:`(1, 1)`)

            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import And, Or
            >>> g = And(
            ...     [
            ...         Or([String("frodo"), String("samwise")]),
            ...     ],
            ... )
            >>> g.needs_wrapped()
            False

            Otherwise, iterate subexpressions recursively until one of the above conditions is met

            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import And, Or
            >>> g = And(
            ...     [
            ...         And(
            ...             [
            ...                 String("I'll be on the "),
            ...                 Or([String("red"), String("green"), String("blue")]),
            ...                 String(" team."),
            ...             ],
            ...         ),
            ...     ],
            ...     quantifier=(1, None),
            ... )
            >>> g.needs_wrapped()
            True
        """
        n = len(self.subexprs)
        if n < 1:
            return False
        if n == 1:
            if self.quantifier == (1, 1):
                return False
            # Recursively look for the first non-default (1, 1) subexpression
            subexpr: Grammar = self.subexprs[0]
            while is_default_single_group_grammar(subexpr):
                subexpr = subexpr.subexprs[0]
            return is_group_grammar(subexpr)
        return self.quantifier != (1, 1)

    @override
    def simplify(self) -> Grammar | None:
        """Simplify the grammar.

        Attempts to reduce redundancy and optimize the grammar.
        Simplifying grouped grammars is a complex operation, and requires recursively employing multiple strategies.

        Note:
            The resulting grammar and its parts are copies, and the original grammar is not modified.

        Returns:
            Grammar | None: Simplified expression, or None if resolved to empty.

        See Also:
            :meth:`grammatica.grammar.group.And.simplify_subexprs`: Low-level simplification of subexpressions for ``And`` grouped grammars.

        Examples:
            All child subexpressions are simplified

            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import And
            >>> g = And(
            ...     [
            ...         And([String("a"), String("b")]),
            ...         And([String("c")]),
            ...     ],
            ... )
            >>> g.simplify()
            String(value='abc')

            Empty subexpressions simplify to :py:obj:`None`

            >>> from grammatica.grammar.group import And
            >>> g = And([])
            >>> g.simplify() is None
            True

            Subexpressions that simplify to :py:obj:`None` are removed

            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import And
            >>> g = And([String("hello"), String("")])
            >>> g.simplify()
            String(value='hello')

            If all subexpressions have a ``(0, n)`` (optional) quantifier and are equivalent (excluding their quantifer),
            and the parent has either a :py:data:`(1, 1)` (default) or ``(0, n)`` (optional) quantifier, they can be
            simplified to a single grouped subexpression with an updated quantifier

            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import And
            >>> g = And(
            ...     [
            ...         And([String("x")], quantifier=(0, 3)),
            ...         And([String("x")], quantifier=(0, 4)),
            ...     ],
            ...     quantifier=(1, 1),
            ... )
            >>> g.simplify()
            And(subexprs=[String(value='x')], quantifier=(0, 7))

            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import And
            >>> g = And(
            ...     [
            ...         And([String("x")], quantifier=(0, 3)),
            ...         And([String("x")], quantifier=(0, 4)),
            ...     ],
            ...     quantifier=(0, 2),
            ... )
            >>> g.simplify()
            And(subexprs=[String(value='x')], quantifier=(0, 14))

            Unwrap grouped grammars having a single subexpression and default quantifier (default is :py:data:`(1, 1)`)

            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import And
            >>> g = And([String("only one")])
            >>> g.simplify()
            String(value='only one')

            Grouped grammars having consecutive subexpressions that are grouped, have the same type, and have default
            quantifiers (default is :py:data:`(1, 1)`) are merged

            >>> from grammatica.grammar import CharRange, String
            >>> from grammatica.grammar.group import And
            >>> g = And(
            ...     [
            ...         And(
            ...             [
            ...                 CharRange([('a', 'c')]),
            ...                 String("d"),
            ...             ],
            ...         ),
            ...         And(
            ...             [
            ...                 CharRange([('e', 'g')]),
            ...                 String("h"),
            ...             ],
            ...         ),
            ...     ],
            ... )
            >>> simplified = g.simplify()
            >>> print(simplified.as_string(indent=4))
            And(
                subexprs=[
                    CharRange(
                        char_ranges=[
                            ('a', 'c')
                        ],
                        negate=False
                    ),
                    String(value='d'),
                    CharRange(
                        char_ranges=[
                            ('e', 'g')
                        ],
                        negate=False
                    ),
                    String(value='h')
                ],
                quantifier=(1, 1)
            )

            Neighboring :class:`grammatica.grammar.String` subexpressions are merged

            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import And
            >>> g = And([String("a"), String("b"), String("c")])
            >>> g.simplify()
            String(value='abc')

            Repeating sequences of subexpressions are grouped into a single subexpression with an appropriate quantifier

            >>> from grammatica.grammar import CharRange
            >>> from grammatica.grammar.group import And
            >>> g = And(
            ...     [
            ...         CharRange([("a", "z")]),
            ...         CharRange([("a", "z")]),
            ...         CharRange([("a", "z")]),
            ...     ],
            ... )
            >>> simplified = g.simplify()
            >>> print(simplified.as_string(indent=4))
            And(
                subexprs=[
                    CharRange(
                        char_ranges=[
                            ('a', 'z')
                        ],
                        negate=False
                    )
                ],
                quantifier=(3, 3)
            )

            When an ``And`` grouped grammar has a ``(0, n)`` (n>=1) quantifier, and has subexpressions that are all
            grouped grammars with ``(0, m)`` (m>=1) quantifiers, the parent can be instead use a ``(1, n)`` quantifier

            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import And
            >>> g = And(
            ...     [
            ...         And([String("ha")], quantifier=(0, 1)),
            ...         And([String("ho")], quantifier=(0, 1)),
            ...     ],
            ...     quantifier=(0, 3),
            ... )
            >>> simplified = g.simplify()
            >>> print(simplified.as_string(indent=4))
            And(
                subexprs=[
                    And(
                        subexprs=[
                            String(value='ha')
                        ],
                        quantifier=(0, 1)
                    ),
                    And(
                        subexprs=[
                            String(value='ho')
                        ],
                        quantifier=(0, 1)
                    )
                ],
                quantifier=(1, 3)
            )

            Some advanced simplification strategies are not shown in the examples above.
        """
        return super().simplify()

    @classmethod
    def simplify_subexprs(
        cls,
        original_subexprs: Sequence[Grammar],
        quantifier: tuple[int, int | None],
    ) -> Grammar | None:
        """Simplify the provided subexpressions for the grouped grammar.

        Note:
            The resulting grammar and its parts are copies, and the original grammar is not modified.

        Args:
            original_subexprs (Sequence[Grammar]): Subexpressions to simplify.
            quantifier (tuple[int, int | None]): Quantifier for the expression.

        Returns:
            Grammar | None: Simplified expression. If the expression is empty, return None.

        See Also:
            :meth:`grammatica.grammar.group.And.simplify`: High-level simplification of ``And`` grouped grammars.
        """
        subexprs: list[Grammar] = []
        n = 0
        for subexpr in original_subexprs:
            simplified = subexpr.simplify()
            if simplified is None:
                continue
            subexprs.append(simplified)
            n += 1

        # Empty expression is no-op
        if n < 1:
            return None

        # And that is (1, n) or optional (0, n) containing subexpressions that are all optional (0, n) and are equivalent to each other (excluding quantifier) can be simplified to a single subexpression with a quantifier
        # The upper bound of the quantifier is calculated by taking the sum of the upper bounds of the subexpressions and multiplying it by the upper bound of the outer expression
        if (
            quantifier[0] in (0, 1)
            and all(map(is_optional_group_grammar, subexprs))
            and all(
                subexprs[i].equals(subexprs[i + 1], check_quantifier=False)
                for i in range(n - 1)
            )
        ):
            upper_bound = sum(
                map(
                    lambda x: cast(int, get_group_grammar_quantifier(x)[1]),
                    subexprs,
                )
            ) * cast(int, quantifier[1])
            grouped_subexpr = cast(GroupGrammar[Grammar], subexprs[0])
            return grouped_subexpr.simplify_subexprs(
                get_group_grammar_subexprs(grouped_subexpr),
                (0, upper_bound),
            )

        if n == 1:
            # Unwrap a single default (1, 1) subexpression
            if quantifier == (1, 1):
                return subexprs[0]
            # And that is optional (0, 1) can recursively unwrap to the first simple or non-single, non-default (1, 1), and non-optional (0, 1) grouped grammar
            if (
                (quantifier == (0, 1))
                and is_group_grammar(subexprs[0])
                and (subexprs[0].quantifier in ((0, 1), (1, 1)))
            ):
                return cls.simplify_subexprs(subexprs[0].subexprs, quantifier)

        merged_n = merge_adjacent_default_and_grammars(subexprs, n)
        if merged_n < n:
            return cls.simplify_subexprs(subexprs, quantifier)
        merged_n = merge_adjacent_string_grammars(subexprs, n)
        if merged_n < n:
            return cls.simplify_subexprs(subexprs, quantifier)
        grouped, grouped_n = group_repeating_subexprs(subexprs, n)
        if grouped_n < n:
            return cls.simplify_subexprs(grouped, quantifier)

        # And that is optional (0, n) containing subexpressions that are all optional (0, n) does not need to then be optional itself
        if (quantifier[0] == 0) and all(map(is_optional_group_grammar, subexprs)):
            return cls.simplify_subexprs(subexprs, (1, quantifier[1]))

        return And(subexprs, quantifier=quantifier)

    def copy(self) -> And[G]:
        """Create a copy of the grammar.

        Returns:
            And[Grammar]: Copy of the grammar.
        """
        return And(
            subexprs=[subexpr.copy() for subexpr in self.subexprs],
            quantifier=self.quantifier,
        )


def is_and_grammar(g: Grammar) -> TypeGuard[And[Grammar]]:
    return isinstance(g, And)


def is_default_and_grammar(g: Grammar) -> TypeGuard[And[Grammar]]:
    return is_default_group_grammar(g) and is_and_grammar(g)


def _get_and_subexprs(g: Grammar) -> list[Grammar]:
    if not is_and_grammar(g):
        raise TypeError(f"Expected And grammar, got {type(g).__name__}")
    return g.subexprs


def _iter_group_spans(n: int, size: int, offset: int) -> Iterator[tuple[int, int]]:
    """Generate all possible index ranges that would produce slices of the provided size, starting at the provided offset.

    Args:
        n (int): Number of subexpressions.
        size (int): Size of the group.
        offset (int): Offset to start from.

    Yields:
        tuple[int, int]: Start and end indices of the group.
            The range is inclusive, meaning both start and end indices are included.
            For example, (0, 2) includes indices 0, 1, and 2.
    """
    for end in range(n - offset, size - 2, -size):
        start = end - size
        if start < 0:
            return
        yield start, end


def merge_adjacent_default_and_grammars(subexprs: list[Grammar], n: int) -> int:
    """Merge adjacent And expressions having default quantifier (1, 1) in-place.

    Args:
        subexprs (list[Grammar]): Subexpressions to merge.
        n (int): Number of subexpressions.

    Returns:
        int: Number of subexpressions after merging.
    """
    if n < 2:
        return n

    last_idx = -1
    for i in range(n - 1, -1, -1):
        if is_default_and_grammar(subexprs[i]):
            if last_idx < 1:
                last_idx = i
            else:
                n -= 1
        else:
            if last_idx > 0:
                subexprs[i + 1] = And(
                    tuple(
                        s
                        for subexpr in subexprs[i + 1 : last_idx + 1]
                        for s in _get_and_subexprs(subexpr)
                    )
                )
                del subexprs[i + 2 : last_idx + 1]
            last_idx = -1
    if last_idx > 0:
        subexprs[0] = And(
            tuple(
                s
                for subexpr in subexprs[0 : last_idx + 1]
                for s in _get_and_subexprs(subexpr)
            )
        )
        del subexprs[1 : last_idx + 1]
    return n


def group_repeating_subexprs(
    subexprs: list[Grammar],
    n: int,
) -> tuple[list[Grammar], int]:
    """Group repeating sequences of subexpressions into a single subexpression.

    Todo:

    * Split up strings into smaller strings when performing grouping (`.explode()`).
    * Improve the features used to sort so that it takes the minimal number of grammars when counted recursively to the lowest non-group grammar types.
      This function would likely then call itself and/or simplify. Be sure to avoid grouping repeating characters in a string if lower than a given threshold.

    Args:
        subexprs (list[Grammar]): Subexpressions to group.
        n (int): Length of the expression.

    Returns:
        tuple[list[Grammar], int]: Grouped subexpressions and the number of subexpressions after grouping.
    """
    best_subexprs = []
    best_n = 0
    best_weight = GroupWeight(0, 0, 0)
    max_chunk_size = n // 2
    for chunk_size in range(max_chunk_size, 0, -1):
        max_offset_a = n - (chunk_size * 2)
        max_offset_b = chunk_size - (1 + (n % chunk_size))
        max_offset = max(max_offset_a, max_offset_b)
        for offset in range(max_offset + 1):
            count = 0
            cmp_slice = []
            start = 0  # Prevent unbounded warning
            for start, end in _iter_group_spans(n, chunk_size, offset):
                assert end - start == chunk_size
                # Record initial slice to compare against
                if count == 0:
                    cmp_slice = subexprs[start:end]
                    count += 1
                    continue

                # Record additional matching slice
                if cmp_slice == subexprs[start:end]:
                    count += 1
                    continue

                # Yield variation of subexpressions where repeating slices are grouped inside a grammar
                if count > 1:
                    new_n = n - (count * chunk_size) + 1
                    weight = GroupWeight(n - new_n, chunk_size, count)
                    if weight > best_weight:
                        grouped_grammar = And(
                            subexprs[start : start + chunk_size],
                            quantifier=(count, count),
                        )
                        best_subexprs = (
                            subexprs[:start]
                            + [grouped_grammar]
                            + subexprs[start + (count * chunk_size) :]
                        )
                        best_n = new_n
                        best_weight = weight

                # Reset comparison slice
                cmp_slice = subexprs[start:end]
                count = 1

            if count > 1:
                new_n = n - (count * chunk_size) + 1
                weight = GroupWeight(n - new_n, chunk_size, count)
                if weight > best_weight:
                    grouped_grammar = And(
                        subexprs[start : start + chunk_size],
                        quantifier=(count, count),
                    )
                    best_subexprs = (
                        subexprs[:start]
                        + [grouped_grammar]
                        + subexprs[start + (count * chunk_size) :]
                    )
                    best_n = new_n
                    best_weight = weight

    if best_weight > GroupWeight(0, 0, 0):
        assert len(best_subexprs) > 0
        assert best_n > 0
        return best_subexprs, best_n
    assert len(best_subexprs) == 0
    assert best_n == 0
    return subexprs, n
