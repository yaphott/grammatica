"""Classes and utilities for derivation rules."""

from __future__ import annotations

import logging
import sys
import warnings
from typing import (
    TYPE_CHECKING,
    Generic,
    TypedDict,
    cast,
)

from grammatica.grammar.base import G, Grammar
from grammatica.utils import value_to_string

if sys.version_info >= (3, 11):
    from typing import Self, Unpack
else:
    from typing_extensions import Self, Unpack

if sys.version_info >= (3, 12):
    from typing import override
else:
    from typing_extensions import override

if TYPE_CHECKING:
    from collections.abc import Hashable
    from typing import Any


logger: logging.Logger = logging.getLogger(__name__)


class _UnusedDerivationRuleRenderKwargs(TypedDict, total=False):
    pass


class DerivationRule(Grammar, Generic[G]):
    """Derivation rule that expands to an expression (grammar).

    Non-terminal symbol and an expression separated by a metasymbol (e.g. ``symbol ::= expression``).

    Args:
        symbol (str): Symbol (non-terminal) for the derivation rule.
        value (Grammar | None): Grammar the symbol derives into. Defaults to None.

    Examples:
        >>> from grammatica.grammar import DerivationRule, CharRange
        >>> rule = DerivationRule(
        ...     "digits",
        ...     CharRange([("0", "9")]),
        ... )
        >>> print(rule.as_string(indent=4))
        DerivationRule(
            symbol='digits',
            value=CharRange(
                char_ranges=[
                    ('0', '9')
                ],
                negate=False
            )
        )
    """

    __slots__: tuple[str, ...] = ("_symbol", "value")

    separator: str = " ::= "
    """Separator metasymbol to use for the derivation rule."""

    def __init__(self, symbol: str, value: G | None = None) -> None:
        super().__init__()

        self._symbol: str
        self.symbol = symbol

        self.value: G | None = value
        """Grammar the symbol derives into."""

    @property
    def symbol(self) -> str:
        """str: Symbol (non-terminal) for the derivation rule."""
        return self._symbol

    @symbol.setter
    def symbol(self, value: str) -> None:
        if not value:
            raise ValueError("Derivation rule symbol cannot be empty")
        prefix, trailing = value[0], value[1:]
        if not prefix.isalpha():
            raise ValueError(
                "Derivation rule symbol must start with an alphabetic character (a-z)"
            )
        if trailing and not trailing.replace("-", "").isalnum():
            raise ValueError(
                "Derivation rule symbol must contain only alphanumeric characters (a-z, 0-9), and hyphens (-) after the first character"
            )
        self._symbol = value.casefold()
        if self._symbol != value:
            warnings.warn(
                f"Derivation rule symbols are case insensitive, used {self._symbol!r} instead of {value!r}",
                UserWarning,
                stacklevel=1,
            )

    def render(
        self,
        *,
        full: bool = True,
        wrap: bool = False,
        enable_cache: bool = True,
        cache: dict[tuple[Grammar, tuple[tuple[str, Hashable], ...]], str | None]
        | None = None,
        **_kwargs: Unpack[_UnusedDerivationRuleRenderKwargs],
    ) -> str | None:
        """Render the grammar as a regular expression.

        Args:
            full (bool, optional): If True, Render the full variation of the grammar.
                If False, render the minimal variation of the grammar. Defaults to True.
            wrap (bool, optional): If True, wrap the expression in parentheses.
                If False, do not wrap the expression in parentheses. Defaults to False.
            enable_cache (bool, optional): If True, cache rendered grammar expressions
                for all grammars and their render arguments. If False, render all
                grammar expressions without caching. Defaults to True.
            cache (dict[tuple[Grammar, tuple[tuple[str, Hashable], ...]], str | None] | None, optional):
                Cache to store rendered grammar expressions for grammars and their
                render arguments. Defaults to None.

        Returns:
            str | None: Rendered expression, or None if resolved to empty.

        Examples:
            Create a derivation rule where the symbol ``digits`` derives into a
            :class:`grammatica.grammar.CharRange` grammar that matches digits ``0-9``

            >>> from grammatica.grammar import DerivationRule, CharRange
            >>> rule = DerivationRule(
            ...     "digits",
            ...     CharRange([("0", "9")]),
            ... )
            >>> print(rule.render())
            digits ::= [0-9]

            Create a derivation rule where the symbol ``bool`` derives into an
            :class:`grammatica.grammar.group.Or` grammar that matches either ``true``
            or ``false``

            >>> from grammatica.grammar import DerivationRule, String
            >>> from grammatica.grammar.group import Or
            >>> rule = DerivationRule(
            ...     "bool",
            ...     Or([String("true"), String("false")]),
            ... )
            >>> print(rule.render())
            bool ::= "true" | "false"

            Force wrapping the grammar by providing :py:obj:`True` to the ``wrap`` argument

            >>> from grammatica.grammar import DerivationRule, String
            >>> from grammatica.grammar.group import Or
            >>> rule = DerivationRule(
            ...     "bool",
            ...     Or([String("true"), String("false")]),
            ... )
            >>> print(rule.render(wrap=True))
            bool ::= ("true" | "false")

            Derivation rules without a valid expression (``value`` is :py:obj:`None`)
            renders as :py:obj:`None`

            >>> from grammatica.grammar import DerivationRule
            >>> rule = DerivationRule("noop", None)
            >>> rule.render(full=True) is None
            True
            >>> rule.render(full=False) is None
            True

            Derivation rules having an expression that renders as :py:obj:`None`
            then renders as :py:obj:`None`

            >>> from grammatica.grammar import DerivationRule, String
            >>> rule = DerivationRule("noop", String(""))
            >>> rule.render(full=True) is None
            True
            >>> rule.render(full=False) is None
            True
        """
        key: tuple[Grammar, tuple[tuple[str, Hashable], ...]] | None
        if enable_cache:
            if cache is None:
                cache = {}
            key = (self, (("full", full), ("wrap", wrap)))
            if key in cache:
                return cache[key]
        else:
            key = None
        rendered: str | None
        if self.value is None:
            rendered = None
        else:
            expr = self.value.render(
                full=False,
                wrap=wrap,
                enable_cache=enable_cache,
                cache=cache,
            )
            if expr is None:
                rendered = None
            elif full:
                rendered = self._symbol + self.separator + expr
            else:
                rendered = self._symbol
        if enable_cache:
            if TYPE_CHECKING:
                key = cast("tuple[Grammar, tuple[tuple[str, Hashable], ...]]", key)
                cache = cast(
                    "dict[tuple[Grammar, tuple[tuple[str, Hashable], ...]], str | None]",
                    cache,
                )
            cache[key] = rendered
        return rendered

    def simplify(self) -> DerivationRule[Grammar] | None:
        """Simplify the grammar.

        Attempts to reduce redundancy and optimize the grammar.

        Note:
            The resulting grammar and its parts are copies, and the original grammar
            is not modified.

        Returns:
            DerivationRule[Grammar] | None: Simplified expression, or None if resolved to empty.

        Examples:
            >>> from grammatica.grammar import CharRange, DerivationRule, String
            >>> from grammatica.grammar.group import And
            >>> hero = And([String("Samwise"), String(" "), String("Gamgee")])
            >>> rule = DerivationRule("hero", hero)
            >>> simplified_rule = rule.simplify()
            >>> simplified_rule
            DerivationRule(symbol='hero', value=String(value='Samwise Gamgee'))

            Derivation rules having an expression that simplifies to :py:class:`None`
            results in the derivation rule simplifying to :py:class:`None`

            >>> from grammatica.grammar import String
            >>> empty_string = String("")
            >>> rule = DerivationRule("empty", empty_string)
            >>> simplified_rule = rule.simplify()
            >>> simplified_rule is None
            True

            Derivation rules without a valid expression (``value`` is :py:obj:`None`)
            simplify to :py:obj:`None`

            >>> from grammatica.grammar import DerivationRule
            >>> rule = DerivationRule("noop", None)
            >>> simplified_rule = rule.simplify()
            >>> simplified_rule is None
            True
        """
        if self.value is None:
            return None
        simplified = self.value.simplify()
        if simplified is None:
            return None
        return DerivationRule(self._symbol, simplified)

    def attrs_dict(self) -> dict[str, Any]:
        """Return instance attributes of the grammar.

        Returns:
            dict[str, Any]: Dictionary of attribute names and values.
        """
        return {
            "symbol": self._symbol,
            "value": self.value,
        } | super().attrs_dict()

    def _members(self) -> tuple[tuple[str, Hashable], ...]:
        """Return hashable instance attributes of the grammar.

        Returns:
            tuple[tuple[str, Hashable], ...]: Tuple of attribute name and value tuples.
        """
        return (
            ("symbol", self.symbol),
            ("value", self.value),
            *super()._members(),
        )

    @override
    def as_string(self, indent: int | None = None) -> str:
        """Return a string representation of the grammar.

        Args:
            indent (int, optional): Number of spaces to indent each level. Defaults to None.

        Returns:
            str: String representation of the grammar.

        Raises:
            ValueError: If the attribute type is not supported.
        """
        attrs = self.attrs_dict()
        n = len(attrs)
        msg = f"{type(self).__name__}("
        for j, (name, value) in enumerate(attrs.items()):
            if indent is None:
                if j > 0:
                    msg += ", "
            else:
                if j > 0:
                    msg += ","
                msg += "\n" + (" " * indent)
            msg += f"{name}="
            if indent is None:
                msg += value_to_string(value, indent=indent)
            else:
                msg += value_to_string(value, indent=indent).replace(
                    "\n",
                    "\n" + (" " * indent),
                )
                if j == n - 1:
                    msg += "\n"
        msg += ")"
        return msg

    def copy(self, *, memo: dict[int, Any] | None = None) -> Self:
        """Create a copy of the grammar.

        Args:
            memo (dict[int, Any] | None, optional): Identity map to handle
                shared and circular references. Defaults to None.

        Returns:
            DerivationRule[Grammar]: Copy of the grammar.
        """
        memo = memo or {}
        self_id = id(self)
        if self_id not in memo:
            cls: type[Self] = type(self)
            value: G | None = None if self.value is None else self.value.copy(memo=memo)
            memo[self_id] = cls(symbol=self._symbol, value=value)
        return cast("Self", memo[self_id])
