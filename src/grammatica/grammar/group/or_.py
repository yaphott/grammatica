"""Classes and utilities for logical OR operations."""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING, cast

from grammatica.grammar.base import G, RenderFullKwargs
from grammatica.grammar.group.base import (
    GroupGrammar,
    is_default_quantifier,
    is_group_grammar,
    is_optional_quantifier,
)

if sys.version_info >= (3, 11):
    from typing import Self, Unpack
else:
    from typing_extensions import Self, Unpack

if sys.version_info >= (3, 12):
    from typing import override
else:
    from typing_extensions import override

if TYPE_CHECKING:
    from collections.abc import Sequence
    from typing import (
        Any,
        ClassVar,
        TypeGuard,
    )

    from grammatica.grammar.base import G2, Grammar
    from grammatica.grammar.group.and_ import And


class _UnusedOrRenderKwargs(RenderFullKwargs, total=False):
    pass


class Or(GroupGrammar[G]):
    """Grouped grammar that represents a logical OR operation between grammars.

    Args:
        subexprs (Sequence[Grammar]): Grammars to group with OR logic.
        quantifier (int | tuple[int, int | None]): Minimum and maximum repetitions
            the expression must match. Defaults to (1, 1).

    Raises:
        ValueError: Range lower bound is negative.
        ValueError: Range upper bound is not positive or None (infinity).
        ValueError: Range lower bound is greater than range upper bound.

    Examples:
        >>> from grammatica.grammar import String
        >>> from grammatica.grammar.group import Or
        >>> g = Or([String("yes"), String("no")])
        >>> g
        Or(subexprs=[String(value='yes'), String(value='no')], quantifier=(1, 1))
    """

    separator: ClassVar[str] = " | "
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

    def render(
        self,
        *,
        wrap: bool = True,
        **kwargs: Unpack[_UnusedOrRenderKwargs],
    ) -> str | None:
        """Render the grammar as a regular expression.

        Args:
            wrap (bool, optional): Wrap the expression in parentheses.
                Defaults to True.

        Returns:
            str | None: Rendered expression, or None if resolved to empty.

        Examples:
            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import Or
            >>> g = Or([String("yes"), String("no")])
            >>> print(g.render())
            ("yes" | "no")

            Matching **zero or one times** renders a ``?`` quantifier

            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import Or
            >>> g = Or([String("maybe"), String("perhaps")], quantifier=(0, 1))
            >>> print(g.render())
            ("maybe" | "perhaps")?

            Matching **one or more times** renders a ``+`` quantifier

            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import Or
            >>> g = Or([String("ha"), String("ho")], quantifier=(1, None))
            >>> print(g.render())
            ("ha" | "ho")+

            Matching **n or more times** (n > 1) renders a ``{n,}`` quantifier

            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import Or
            >>> g = Or([String("ha"), String("ho")], quantifier=(3, None))
            >>> print(g.render())
            ("ha" | "ho"){3,}

            Matching **zero or more times** renders a ``*`` quantifier

            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import Or
            >>> g = Or([String("ha"), String("ho")], quantifier=(0, None))
            >>> print(g.render())
            ("ha" | "ho")*

            Empty subexpressions render to :py:obj:`None`

            >>> from grammatica.grammar.group import Or
            >>> g = Or([])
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

            >>> from grammatica.grammar.group import Or
            >>> g = Or([])
            >>> g.needs_wrapped()
            False

            Wrap when there are multiple subexpressions, no matter their quantifiers

            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import Or
            >>> g = Or([String("yes"), String("no")])
            >>> g.needs_wrapped()
            True

            Do not wrap when there is a single subexpression that is not a grouped
            grammar (subclass of :class:`grammatica.grammar.group.GroupGrammar`)

            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import Or
            >>> g = Or([String("samwise")])
            >>> g.needs_wrapped()
            False

            >>> from grammatica.grammar import CharRange
            >>> from grammatica.grammar.group import Or
            >>> g = Or(
            ...     [
            ...         CharRange([("a", "z")]),
            ...     ],
            ...     quantifier=(1, None),
            ... )
            >>> g.needs_wrapped()
            False

            Do not wrap when there is a single grouped subexpression that is a grouped
            grammar (subclass of :class:`grammatica.grammar.group.GroupGrammar`)
            and the parent has a default quantifier (default is :py:data:`(1, 1)`)

            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import And, Or
            >>> two_digit_num = And(
            ...     [
            ...         CharRange([("1", "9")]),
            ...         CharRange([("0", "9")]),
            ...     ],
            ... )
            >>> g = Or([two_digit_num])
            >>> g.needs_wrapped()
            False

            Otherwise, iterate subexpressions recursively until one of the above
            conditions is met

            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import And, Or
            >>> g = Or(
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
        return True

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
            :meth:`grammatica.grammar.group.Or.simplify_subexprs`: Low-level simplification
            of subexpressions for ``Or`` grouped grammars.

        Examples:
            All child subexpressions are simplified

            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import Or
            >>> g = Or(
            ...     [
            ...         And([String("a"), String("b")]),
            ...         And([String("c")]),
            ...     ],
            ... )
            >>> g.simplify()
            Or(subexprs=[String(value='ab'), String(value='c')], quantifier=(1, 1))

            Duplicate subexpressions are removed

            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import Or
            >>> g = Or(
            ...     [
            ...         String("frodo"),
            ...         String("sam"),
            ...         String("sam"),
            ...     ],
            ... )
            >>> g.simplify()
            Or(subexprs=[String(value='frodo'), String(value='sam')], quantifier=(1, 1))

            Empty subexpressions simplify to :py:obj:`None`

            >>> from grammatica.grammar.group import Or
            >>> g = Or([])
            >>> g.simplify() is None
            True

            Subexpressions that simplify to :py:obj:`None` are removed

            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import Or
            >>> g = Or([String("hello"), String("")])
            >>> g.simplify()
            String(value='hello')

            Unwrap grouped grammars having a single subexpression and default
            quantifier (default is :py:data:`(1, 1)`)

            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import Or
            >>> g = Or([String("only one")])
            >>> g.simplify()
            String(value='only one')

            Any grouped grammar that has a single subexpression is equivalent to an
            ``And`` grammar having the same subexpression

            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import Or
            >>> g = Or([String("only one")], quantifier=(0, 1))
            >>> g.simplify()
            And(subexprs=[String(value='only one')], quantifier=(0, 1))

            Grouped grammars with consecutive subexpressions that are grouped, have
            the same type, and have default quantifiers (default is :py:data:`(1, 1)`)
            are merged

            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import Or
            >>> g = Or(
            ...     [
            ...         Or([String("frodo")]),
            ...         Or([String("sam")]),
            ...     ],
            ... )
            >>> g.simplify()
            Or(subexprs=[String(value='frodo'), String(value='sam')], quantifier=(1, 1))

            When an ``Or`` grouped grammar that is optional (``(0, n)``) containing
            subexpressions that are all optional (``(0, n)``) does not need to
            then be optional itself

            >>> from grammatica.grammar import String
            >>> from grammatica.grammar.group import And, Or
            >>> g = Or(
            ...     [
            ...         And([String("frodo")], quantifier=(0, 1)),
            ...         And([String("sam")], quantifier=(0, 1)),
            ...     ],
            ...     quantifier=(0, 1),
            ... )
            >>> simplified = g.simplify()
            >>> print(simplified.as_string(indent=4))
            Or(
                subexprs=[
                    And(
                        subexprs=[
                            String(value='frodo')
                        ],
                        quantifier=(0, 1)
                    ),
                    And(
                        subexprs=[
                            String(value='sam')
                        ],
                        quantifier=(0, 1)
                    )
                ],
                quantifier=(1, 1)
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
            Grammar | None: Simplified expression. If the expression is empty, return None.

        See Also:
            :meth:`grammatica.grammar.group.Or.simplify`: High-level simplification
            of ``Or`` grouped grammars.
        """
        from grammatica.grammar.group.and_ import And

        subexprs: list[Grammar | GroupGrammar[Grammar]] = []
        n = 0
        for subexpr in original_subexprs:
            simplified = subexpr.simplify()
            if simplified is None:
                continue
            if simplified in subexprs:
                continue
            subexprs.append(simplified)
            n += 1

        # Empty expression is no-op
        if n < 1:
            return None

        if n == 1:
            # Unwrap a single default (1, 1) subexpression
            if is_default_quantifier(quantifier):
                return subexprs[0]
            # Or that is optional (0, 1) can recursively unwrap to the first simple or
            #   non-single, non-default (1, 1), and non-optional (0, 1) grouped grammar
            if (
                (quantifier == (0, 1))
                and is_group_grammar(subexprs[0])
                and (subexprs[0].quantifier in ((0, 1), (1, 1)))
            ):
                return And.simplify_subexprs(subexprs[0].subexprs, quantifier)
            # Or with a single subexpression is the same as And with a single subexpression
            return And.simplify_subexprs(subexprs, quantifier)

        merged_n = merge_adjacent_default_or_grammars(subexprs, n)
        if merged_n < n:
            return Or.simplify_subexprs(subexprs, quantifier)

        # Or that is optional (0, n) containing subexpressions that are all optional (0, n)
        #   does not need to then be optional itself
        if is_optional_quantifier(quantifier) and all(
            is_group_grammar(subexpr) and is_optional_quantifier(subexpr.quantifier)
            for subexpr in subexprs
        ):
            return Or.simplify_subexprs(subexprs, (1, quantifier[1]))

        return Or(subexprs, quantifier=quantifier)

    def copy(self, *, memo: dict[int, Any] | None = None) -> Self:
        """Create a copy of the grammar.

        Args:
            memo (dict[int, Any] | None, optional): Identity map to handle
                shared and circular references. Defaults to None.

        Returns:
            Or[Grammar]: Copy of the grammar.
        """
        return super().copy(memo=memo)

    def __or__(
        self: Self,
        other: Grammar | Or[G2],
    ) -> Or[G | Self | Grammar | G2 | Or[G2]]:
        subexprs: list[G | Self | Grammar | G2 | Or[G2]] = []
        if is_default_quantifier(self.quantifier):
            for s in self.subexprs:
                if s in subexprs:
                    continue
                subexprs.append(s)
        else:
            subexprs.append(self)
        if is_or_grammar(other) and is_default_quantifier(other.quantifier):
            for s in other.subexprs:
                if s in subexprs:
                    continue
                subexprs.append(s)
        elif other not in subexprs:
            subexprs.append(other)
        return Or(subexprs)

    def __and__(
        self: Self,
        other: Grammar | And[G2],
    ) -> And[Self | Grammar | G2 | And[G2]]:
        from grammatica.grammar.group.and_ import And, is_and_grammar

        subexprs: list[Self | Grammar | G2 | And[G2]] = [self]
        if is_and_grammar(other) and is_default_quantifier(other.quantifier):
            s: G2
            for s in other.subexprs:
                if s in subexprs:
                    continue
                subexprs.append(s)
        elif other not in subexprs:
            subexprs.append(other)
        return And(subexprs)

    def __add__(self: Self, other: Grammar) -> Self:
        raise NotImplementedError

    def __iadd__(self: Self, other: Grammar) -> Self:
        raise NotImplementedError

    def __sub__(self: Self, other: Grammar) -> Self:
        raise NotImplementedError

    def __isub__(self: Self, other: Grammar) -> Self:
        raise NotImplementedError


def is_or_grammar(grammar: Grammar | Or[G]) -> TypeGuard[Or[G]]:
    return isinstance(grammar, Or)


def merge_adjacent_default_or_grammars(
    subexprs: list[Grammar | Or[G]],
    n: int,
) -> int:
    """Merge adjacent Or expressions having default quantifier (1, 1) in-place.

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
        if is_or_grammar(s) and is_default_quantifier(s.quantifier):
            if last_idx < 1:
                last_idx = i
            else:
                n -= 1
        else:
            if last_idx > 0:
                subexprs[i + 1] = Or(
                    [
                        s
                        for subexpr in cast(
                            "list[Or[G]]",
                            subexprs[i + 1 : last_idx + 1],
                        )
                        for s in subexpr.subexprs
                    ]
                )
                del subexprs[i + 2 : last_idx + 1]
            last_idx = -1
    if last_idx > 0:
        subexprs[0] = Or(
            [
                s
                for subexpr in cast(
                    "list[Or[G]]",
                    subexprs[0 : last_idx + 1],
                )
                for s in subexpr.subexprs
            ]
        )
        del subexprs[1 : last_idx + 1]
    return n
