"""Classes and utilities for logical AND operations."""

from __future__ import annotations

import sys
from typing import (
    TYPE_CHECKING,
    NamedTuple,
    cast,
)

from grammatica.grammar.base import G_co, RenderFullKwargs
from grammatica.grammar.group.base import (
    GroupGrammar,
    is_default_quantifier,
    is_group_grammar,
    is_optional_quantifier,
)
from grammatica.grammar.string import merge_adjacent_string_grammars

if sys.version_info >= (3, 11):
    from typing import Self, Unpack
else:
    from typing_extensions import Self, Unpack

if sys.version_info >= (3, 12):
    from typing import override
else:
    from typing_extensions import override

if TYPE_CHECKING:
    from collections.abc import (
        Hashable,
        Iterator,
        Sequence,
    )
    from typing import (
        Any,
        ClassVar,
        TypeGuard,
    )

    from grammatica.grammar.base import G, Grammar


class _UnusedAndRenderKwargs(RenderFullKwargs, total=False):
    pass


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


class And(GroupGrammar[G_co]):
    """Grouped grammar that represents a logical AND operation between grammars.

    Args:
        subexprs (Sequence[Grammar]): Grammars to group with AND logic.
        quantifier (int | tuple[int, int | None]): Minimum and maximum repetitions
            the expression must match. Defaults to (1, 1).

    Raises:
        ValueError: If the quantifier lower bound is negative.
        ValueError: If the quantifier upper bound is not positive or None (infinity).
        ValueError: If the quantifier lower bound is greater than quantifier upper bound.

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

    separator: ClassVar[str] = " "
    """Separator to use for the grammar."""

    def __init__(
        self,
        subexprs: Sequence[G_co],
        quantifier: int | tuple[int, int | None] = (1, 1),
    ) -> None:
        super().__init__(
            subexprs=subexprs,
            quantifier=quantifier,
        )

    def render(
        self,
        *,
        wrap: bool = False,
        enable_cache: bool = True,
        cache: dict[tuple[Grammar, tuple[tuple[str, Hashable], ...]], str | None]
        | None = None,
        **_kwargs: Unpack[_UnusedAndRenderKwargs],
    ) -> str | None:
        """Render the grammar as a regular expression.

        Args:
            wrap (bool, optional): If True, wrap the expression in parentheses.
                If False, do not wrap the expression in parentheses Defaults to False.
            enable_cache (bool, optional): If True, cache rendered grammar expressions
                for all grammars and their render arguments. If False, render all
                grammar expressions without caching. Defaults to True.
            cache (dict[tuple[Grammar, tuple[tuple[str, Hashable], ...]], str | None] | None, optional):
                Cache to store rendered grammar expressions for grammars and their
                render arguments. Defaults to None.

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

            Empty subexpressions renders as :py:obj:`None`

            >>> from grammatica.grammar.group import And
            >>> g = And([])
            >>> print(g.render())
            None
        """
        return super().render(wrap=wrap, enable_cache=enable_cache, cache=cache)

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

            Wrap when there are multiple subexpressions if the parent has a non-default
            quantifier (default is :py:data:`(1, 1)`)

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

            Otherwise, iterate subexpressions recursively until one of the above
            conditions is met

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
            if is_default_quantifier(self.quantifier):
                return False
            # Recursively look for the first non-default (1, 1) subexpression
            subexpr: Grammar | GroupGrammar[Grammar] = self.subexprs[0]
            while (
                is_group_grammar(subexpr)
                and is_default_quantifier(subexpr.quantifier)
                and (len(subexpr.subexprs) == 1)
            ):
                subexpr = subexpr.subexprs[0]
            return is_group_grammar(subexpr)
        return not is_default_quantifier(self.quantifier)

    @override
    def simplify(self) -> Grammar | None:
        """Simplify the grammar.

        Attempts to reduce redundancy and optimize the grammar. Simplifying grouped
        grammars is a complex operation, and requires recursively employing multiple
        strategies.

        Note:
            The resulting grammar and its parts are copies, and the original grammar
            is not modified.

        Returns:
            Grammar | None: Simplified expression, or None if resolved to empty.

        See Also:
            :meth:`grammatica.grammar.group.And.simplify_subexprs`: Low-level simplification
            of subexpressions for ``And`` grouped grammars.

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

            If all subexpressions have a ``(0, n)`` (optional) quantifier and are
            equivalent (excluding their quantifer), and the parent has either a
            :py:data:`(1, 1)` (default) or ``(0, n)`` (optional) quantifier, they can be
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

            Unwrap grouped grammars having a single subexpression and default
            quantifier (default is :py:data:`(1, 1)`)

            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import And
            >>> g = And([String("only one")])
            >>> g.simplify()
            String(value='only one')

            Grouped grammars having consecutive subexpressions that are grouped,
            have the same type, and have default quantifiers (default is :py:data:`(1, 1)`)
            are merged

            >>> from grammatica.grammar import CharRange, String
            >>> from grammatica.grammar.group import And
            >>> g = And(
            ...     [
            ...         And(
            ...             [
            ...                 CharRange([("a", "c")]),
            ...                 String("d"),
            ...             ],
            ...         ),
            ...         And(
            ...             [
            ...                 CharRange([("e", "g")]),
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

            Repeating sequences of subexpressions are grouped into a single subexpression
            with an appropriate quantifier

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

            An ``And`` grouped grammar that has a ``(0, n)`` (n>=1) quantifier
            and has subexpressions that are all grouped grammars with ``(0, m)``
            (m>=1) quantifiers can be instead use a ``(1, n)`` quantifier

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

    @staticmethod
    def simplify_subexprs(
        original_subexprs: Sequence[Grammar],
        quantifier: tuple[int, int | None],
    ) -> Grammar | None:
        """Simplify the provided subexpressions for the grouped grammar.

        Note:
            The resulting grammar and its parts are copies, and the original grammar
            is not modified.

        Args:
            original_subexprs (Sequence[Grammar]): Subexpressions to simplify.
            quantifier (tuple[int, int | None]): Quantifier for the expression.

        Returns:
            Grammar | None: Simplified expression, or None if resolved to empty.

        See Also:
            :meth:`grammatica.grammar.group.And.simplify`: High-level simplification
            of ``And`` grouped grammars.
        """
        from grammatica.grammar.group.or_ import Or

        subexprs: list[Grammar | GroupGrammar[Grammar]] = []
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

        # And that is (1, n) or optional (0, n) containing subexpressions that are
        #   all optional (0, n) and are equivalent to each other (excluding quantifier)
        #   can be simplified to a single subexpression with a quantifier
        # The upper bound of the quantifier is calculated by taking the sum of the
        #   upper bounds of the subexpressions and multiplying it by the upper bound
        #   of the outer expression
        if (
            quantifier[0] in (0, 1)
            and all(
                is_group_grammar(subexpr) and is_optional_quantifier(subexpr.quantifier)
                for subexpr in subexprs
            )
            and all(
                subexprs[i].equals(subexprs[i + 1], check_quantifier=False)
                for i in range(n - 1)
            )
        ):
            group_subexprs = cast("list[GroupGrammar[Grammar]]", subexprs)
            upper_bound = sum(
                cast("int", subexpr.quantifier[1]) for subexpr in group_subexprs
            ) * cast("int", quantifier[1])
            if isinstance(subexprs[0], And):
                return And.simplify_subexprs(
                    group_subexprs[0].subexprs,
                    (0, upper_bound),
                )
            if isinstance(subexprs[0], Or):
                return Or.simplify_subexprs(
                    group_subexprs[0].subexprs,
                    (0, upper_bound),
                )
            raise TypeError(f"Unexpected grouped grammar type: {type(subexprs[0]).__name__!r}")

        if n == 1:
            # Unwrap a single default (1, 1) subexpression
            if is_default_quantifier(quantifier):
                return subexprs[0]
            # And that is optional (0, 1) can recursively unwrap to the first simple
            #   or non-single, non-default (1, 1), and non-optional (0, 1) grouped grammar
            if (
                (quantifier == (0, 1))
                and is_group_grammar(subexprs[0])
                and (subexprs[0].quantifier in ((0, 1), (1, 1)))
            ):
                return And.simplify_subexprs(subexprs[0].subexprs, quantifier)

        merged_n = merge_adjacent_default_and_grammars(subexprs, n)
        if merged_n < n:
            return And.simplify_subexprs(subexprs, quantifier)
        merged_n = merge_adjacent_string_grammars(subexprs, n)
        if merged_n < n:
            return And.simplify_subexprs(subexprs, quantifier)
        grouped, grouped_n = group_repeating_subexprs(subexprs, n)
        if grouped_n < n:
            return And.simplify_subexprs(grouped, quantifier)

        # And that is optional (0, n) containing subexpressions that are all optional (0, n)
        #   does not need to then be optional itself
        if is_optional_quantifier(quantifier) and all(
            is_group_grammar(subexpr) and is_optional_quantifier(subexpr.quantifier)
            for subexpr in subexprs
        ):
            return And.simplify_subexprs(subexprs, (1, quantifier[1]))

        return And(subexprs, quantifier=quantifier)

    def attrs_dict(self) -> dict[str, Any]:
        """Return instance attributes of the grammar.

        Returns:
            dict[str, Any]: Dictionary of attribute names and values.
        """
        return super().attrs_dict()

    def _members(self) -> tuple[tuple[str, Hashable], ...]:
        """Return hashable instance attributes of the grammar.

        Returns:
            tuple[tuple[str, Hashable], ...]: Tuple of attribute name and value tuples.
        """
        return super()._members()

    def copy(self, *, memo: dict[int, Any] | None = None) -> Self:
        """Create a copy of the grammar.

        Args:
            memo (dict[int, Any] | None, optional): Identity map to handle
                shared and circular references. Defaults to None.

        Returns:
            And[Grammar]: Copy of the grammar.
        """
        return super().copy(memo=memo)


def is_and_grammar(value: Any | And[G]) -> TypeGuard[And[G]]:  # noqa: D103
    return isinstance(value, And)


def _iter_group_spans(n: int, size: int, offset: int) -> Iterator[tuple[int, int]]:
    """Generate all possible index ranges that would produce slices of the provided size.

    Args:
        n (int): Number of subexpressions.
        size (int): Size of the group.
        offset (int): Starting offset.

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


def merge_adjacent_default_and_grammars(
    subexprs: list[Grammar | And[G]],
    n: int,
) -> int:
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
        s = subexprs[i]
        if is_and_grammar(s) and is_default_quantifier(s.quantifier):
            if last_idx < 1:
                last_idx = i
            else:
                n -= 1
        else:
            if last_idx > 0:
                subexprs[i + 1] = And(
                    [
                        s
                        for subexpr in cast(
                            "list[And[G]]",
                            subexprs[i + 1 : last_idx + 1],
                        )
                        for s in subexpr.subexprs
                    ]
                )
                del subexprs[i + 2 : last_idx + 1]
            last_idx = -1
    if last_idx > 0:
        subexprs[0] = And(
            [
                s
                for subexpr in cast(
                    "list[And[G]]",
                    subexprs[0 : last_idx + 1],
                )
                for s in subexpr.subexprs
            ]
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
    * Improve the features used to sort so that it takes the minimal number of grammars
        when counted recursively to the lowest non-group grammar types. This function
        would likely then call itself and/or simplify. Be sure to avoid grouping repeating
        characters in a string if lower than a given threshold.

    Args:
        subexprs (list[Grammar]): Subexpressions to group.
        n (int): Length of the expression.

    Returns:
        tuple[list[Grammar], int]: Grouped subexpressions and the number of subexpressions
            after grouping.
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
                        best_subexprs = [
                            *subexprs[:start],
                            grouped_grammar,
                            *subexprs[start + (count * chunk_size) :],
                        ]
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
                    best_subexprs = [
                        *subexprs[:start],
                        grouped_grammar,
                        *subexprs[start + (count * chunk_size) :],
                    ]
                    best_n = new_n
                    best_weight = weight

    if best_weight > GroupWeight(0, 0, 0):
        assert len(best_subexprs) > 0
        assert best_n > 0
        return best_subexprs, best_n
    assert len(best_subexprs) == 0
    assert best_n == 0
    return subexprs, n
