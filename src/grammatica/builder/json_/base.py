"""Base composition and rule builder classes for building grammars that match a JSON value.

Provides abstractions for building grammars that match a JSON value.
"""

from __future__ import annotations

import logging
import sys
from abc import ABC, abstractmethod
from itertools import chain
from typing import TYPE_CHECKING, TypeVar

from grammatica.builder.base import Composition, RuleBuilder
from grammatica.builder.constants import BASE_RESERVED_SYMBOLS, ROOT_SYMBOL
from grammatica.builder.json_.constants import (
    ITEM_WS_SYMBOL,
    JSON_RESERVED_SYMBOLS,
    KEY_WS_SYMBOL,
)
from grammatica.grammar.base import Grammar
from grammatica.grammar.derivation_rule import DerivationRule
from grammatica.grammar.group.and_ import And
from grammatica.grammar.group.base import GroupGrammar
from grammatica.grammar.group.or_ import Or
from grammatica.grammar.string import String

if sys.version_info >= (3, 11):
    from typing import Self
else:
    from typing_extensions import Self

if TYPE_CHECKING:
    from collections.abc import (
        Hashable,
        Iterable,
        Iterator,
    )
    from typing import (
        Any,
        Literal,
        overload,
    )

    from grammatica.builder.json_.type_aliases import (
        ItemWsGrammar,
        JSONObjectKey,
        JSONValue,
        KeyWsGrammar,
    )


if TYPE_CHECKING:
    _T = TypeVar("_T", bound=Grammar)
    _U = TypeVar("_U", bound=Grammar)

logger: logging.Logger = logging.getLogger(__name__)


class JSONComposition(Composition, ABC):
    """Base class for JSON compositions."""

    __slots__: tuple[str, ...] = ()

    def __init__(self) -> None:
        super().__init__()

    @abstractmethod
    def attrs_dict(self) -> dict[str, Any]:
        """Return instance attributes of the composition.

        Returns:
            dict[str, Any]: Dictionary of attribute names and values.
        """
        return super().attrs_dict()

    @abstractmethod
    def _members(self) -> tuple[tuple[str, Hashable], ...]:
        """Return hashable instance attributes of the composition.

        Returns:
            tuple[tuple[str, Hashable], ...]: Tuple of attribute name and value tuples.
        """
        return super()._members()

    @abstractmethod
    def grammar(self) -> Grammar:
        """Construct a grammar for the composition.

        Returns:
            Grammar: Grammar for the composition.
        """
        raise NotImplementedError(f"grammar not implemented for {type(self).__name__}")

    @abstractmethod
    def copy(self, *, memo: dict[int, Any] | None = None) -> Self:
        """Create a copy of the composition.

        Args:
            memo (dict[int, Any] | None, optional): Identity map to handle
                shared and circular references. Defaults to None.

        Returns:
            JSONComposition: Copy of the composition.
        """
        raise NotImplementedError(f"copy not implemented for {type(self).__name__}")


def item_ws_grammar(
    *,
    indent: int,
    allow_multiline: bool,
    space: _T,
    newline: _U,
    allow_compact: bool = True,
    max_level: int = -1,
) -> ItemWsGrammar[_T, _U]:
    """Construct a whitespace grammar that separates items in JSON arrays and objects.

    Args:
        indent (int): Number of space characters to use for each indentation level.
        allow_multiline (bool): If True, allow both single-line and multi-line whitespace.
            If False, only allow single-line whitespace.
        space (Grammar): Grammar matching space characters.
        newline (Grammar): Grammar matching newline characters.
        allow_compact (bool, optional): If True, allow compact (no item or key-value
            separation whitespace) formatting. If False, only allow non-compact formatting.
            Defaults to True.
        max_level (int, optional): Maximum indentation level to support, or -1 for unlimited.
            Defaults to -1.

    Returns:
        Grammar: Whitespace grammar for separating items.

    Raises:
        ValueError: If ``indent`` is non-positive.
        ValueError: If ``max_level`` equals 0.
    """
    if indent < 1:
        raise ValueError(f"indent must be positive: {indent}")
    if max_level == 0:
        raise ValueError("max_level cannot be 0")

    quantifier = (
        0 if allow_compact else 1,
        1,
    )
    allow_multiline &= (indent > 0) and (max_level != 0)
    if not allow_multiline:
        if quantifier == (1, 1):
            return space
        return And([space], quantifier=quantifier)
    indent_ws: _T | And[_T]
    if indent < 2:
        indent_ws = space
    else:
        indent_ws = And(
            [space],
            quantifier=(
                0,
                None if max_level < 0 else indent * max_level,
            ),
        )
    multiline_ws_grammar: And[_U | And[_T]] = And(
        [
            newline,
            And(
                [space],
                quantifier=(
                    0,
                    None if max_level < 0 else indent * max_level,
                ),
            ),
        ],
    )
    grammar: Or[And[_U | And[_T]] | _T | And[_T]] = Or(
        [multiline_ws_grammar, indent_ws],
        quantifier=quantifier,
    )
    return grammar


if TYPE_CHECKING:

    @overload
    def key_ws_grammar(*, space: _T, allow_compact: Literal[True] = ...) -> And[_T]: ...
    @overload
    def key_ws_grammar(*, space: _T, allow_compact: Literal[False] = ...) -> _T: ...
    # Fallback
    @overload
    def key_ws_grammar(*, space: _T, allow_compact: bool = ...) -> And[_T] | _T: ...


def key_ws_grammar(
    *,
    space: _T,
    allow_compact: bool = True,
) -> KeyWsGrammar[_T]:
    """Construct a whitespace grammar that separates key-value pairs in JSON objects.

    Args:
        space (Grammar): Grammar matching space characters.
        allow_compact (bool, optional): If True, allow compact formatting (no item or key-value separation whitespace).
            If False, only allow non-compact formatting. Defaults to True.

    Returns:
        Grammar: Whitespace grammar for separating key-value pairs.
    """
    if not allow_compact:
        return space
    return And([space], quantifier=(0, 1))


def _iter_extract_derivation_rules(
    g: DerivationRule[Grammar] | GroupGrammar[Grammar] | Grammar,
    *,
    _found: dict[DerivationRule[Grammar], None] | None = None,
) -> Iterator[DerivationRule[Grammar]]:
    if _found is None:
        _found = {}
    match g:
        case DerivationRule():
            if g in _found:
                return
            _found[g] = None
            yield g
            if g.value is not None:
                yield from _iter_extract_derivation_rules(g.value, _found=_found)
        case GroupGrammar():
            yield from chain.from_iterable(
                _iter_extract_derivation_rules(subexpr, _found=_found)
                for subexpr in g.subexprs
            )
        case _:
            pass


class JSONRuleBuilder(RuleBuilder):
    r"""Derivation rule builder tot match a JSON value.

    Args:
        indent (int, optional): Number of spaces to use for indentation. Defaults to 2.
        max_level (int, optional): Maximum indentation level to support, or -1 for unlimited.
            Defaults to -1.
        allow_multiline (bool, optional): If True, allow both single-line and multi-line whitespace.
            If False, only allow single-line whitespace. Defaults to True.
        allow_compact (bool, optional): If True, allow compact formatting (no item or key-value separation whitespace).
            If False, only allow non-compact formatting. Defaults to True.
        compact (bool, optional): If True, force compact formatting (no item or key-value separation whitespace).
            If False, do not force compact formatting. Defaults to False.
        space_chars (Iterable[str], optional): Space characters allowed for item
            and key-value separation. Defaults to (" ", "\t").
        newline_chars (Iterable[str], optional): Newline characters allowed for item
            and key-value separation. Defaults to ("\n",).

    Raises:
        ValueError: If ``indent`` is negative.
        ValueError: If ``max_level`` is not positive.
        ValueError: If ``space_chars`` is empty.
        ValueError: If ``newline_chars`` is empty.
    """

    slots: tuple[str, ...] = (
        "indent",
        "max_level",
        "allow_multiline",
        "allow_compact",
        "compact",
        "space",
        "newline",
    )

    def __init__(
        self,
        *,
        indent: int = 2,
        max_level: int = 3,
        allow_multiline: bool = True,
        allow_compact: bool = True,
        compact: bool = False,
        space_chars: Iterable[str] = (" ", "\t"),
        newline_chars: Iterable[str] = ("\n",),
    ) -> None:
        super().__init__()

        if indent < 0:
            raise ValueError("indent must be non-negative")
        self.indent: int = indent
        """Number of spaces to use for indentation."""
        if max_level < 1:
            raise ValueError("max_level must be positive")
        self.max_level: int = max_level
        """Maximum indentation level to support, or -1 for unlimited."""
        self.allow_multiline: bool = allow_multiline
        """If True, allow both single-line and multi-line whitespace. If False, only allow single-line whitespace."""
        self.allow_compact: bool = allow_compact
        """If True, allow compact formatting (no item or key-value separation whitespace). If False, only allow non-compact formatting."""
        self.compact: bool = compact
        """If True, force compact formatting (no item or key-value separation whitespace). If False, do not force compact formatting."""

        space_chars_tuple = tuple(space_chars)
        space_chars_n = len(space_chars_tuple)
        if space_chars_n < 1:
            raise ValueError("space_chars must not be empty")
        self.space: String | Or[String]
        """Space seperation character grammar."""
        if space_chars_n < 2:
            self.space = String(space_chars_tuple[0])
        else:
            subexprs = tuple(map(String, space_chars_tuple))
            self.space = Or(subexprs)

        newline_chars_tuple = tuple(newline_chars)
        newline_chars_n = len(newline_chars_tuple)
        if newline_chars_n < 1:
            raise ValueError("newline_chars must not be empty")
        self.newline: String | Or[String]
        """Newline separation character grammar."""
        if newline_chars_n < 2:
            self.newline = String(newline_chars_tuple[0])
        else:
            subexprs = tuple(map(String, newline_chars_tuple))
            self.newline = Or(subexprs)

    def attrs_dict(self) -> dict[str, Any]:
        """Return instance attributes of the builder.

        Returns:
            dict[str, Any]: Dictionary of attribute names and values.
        """
        return {
            "indent": self.indent,
            "max_level": self.max_level,
            "allow_multiline": self.allow_multiline,
            "allow_compact": self.allow_compact,
            "compact": self.compact,
            "space": self.space,
            "newline": self.newline,
        } | super().attrs_dict()

    @abstractmethod
    def _members(self) -> tuple[tuple[str, Hashable], ...]:
        """Return hashable instance attributes of the builder.

        Returns:
            tuple[tuple[str, Hashable], ...]: Tuple of attribute name and value tuples.
        """
        return (
            ("indent", self.indent),
            ("max_level", self.max_level),
            ("allow_multiline", self.allow_multiline),
            ("allow_compact", self.allow_compact),
            ("compact", self.compact),
            ("space", self.space),
            ("newline", self.newline),
            *super()._members(),
        )

    def iter_build(
        self,
        value: (  # noqa: FBT001
            bool
            | int
            # | float
            | str
            | list[JSONValue]
            | dict[JSONObjectKey, JSONValue]
            | Grammar
            | JSONComposition
            | None
        ),
    ) -> Iterator[DerivationRule[Grammar]]:
        """Generate derivation rules to match a JSON value.

        Args:
            value (bool | int | str | list[JSONValue] | dict[JSONObjectKey, JSONValue] | Grammar | JSONComposition | None):
                Value used to build the grammar.

        Yields:
            DerivationRule[Grammar]: Required derivation rules.

        Raises:
            ValueError: If the symbol of a derivation rule is in the reserved symbols.
        """
        from grammatica.builder.json_.utils import build_json_grammar

        root_rule: DerivationRule[Grammar]
        if isinstance(value, Grammar):
            for rule in _iter_extract_derivation_rules(value):
                if (rule.symbol in BASE_RESERVED_SYMBOLS) or (
                    rule.symbol in JSON_RESERVED_SYMBOLS
                ):
                    msg: str = "\n".join(
                        (
                            f"Symbol is reserved: {rule.symbol!r}",
                            f"All reserved symbols: {sorted(BASE_RESERVED_SYMBOLS | JSON_RESERVED_SYMBOLS)}",
                        )
                    )
                    raise ValueError(msg)
                yield rule
            root_rule = DerivationRule(
                ROOT_SYMBOL,
                build_json_grammar(value, item_ws=None, key_ws=None),
            )
        elif not self.compact:
            item_ws_rule: DerivationRule[Grammar] = DerivationRule[Grammar](
                ITEM_WS_SYMBOL,
                item_ws_grammar(
                    indent=self.indent,
                    max_level=self.max_level,
                    allow_multiline=self.allow_multiline,
                    allow_compact=self.allow_compact,
                    space=self.space,
                    newline=self.newline,
                ),
            )
            yield item_ws_rule
            key_ws_rule: DerivationRule[Grammar] = DerivationRule(
                KEY_WS_SYMBOL,
                key_ws_grammar(
                    space=self.space,
                    allow_compact=self.allow_compact,
                ),
            )
            yield key_ws_rule
            root_rule = DerivationRule(
                ROOT_SYMBOL,
                build_json_grammar(value, item_ws=item_ws_rule, key_ws=key_ws_rule),
            )
        else:
            root_rule = DerivationRule(
                ROOT_SYMBOL,
                build_json_grammar(value, item_ws=None, key_ws=None),
            )
        yield root_rule
