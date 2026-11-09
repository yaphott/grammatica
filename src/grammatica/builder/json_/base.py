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
) -> _T | And[_T] | Or[And[_U | And[_T]] | _T | And[_T]]:
    """Construct a whitespace grammar that separates items in JSON arrays and objects.

    Args:
        indent (int): Allowed count of space characters to use for each indentation level.
        allow_multiline (bool): If True, allow multiline whitespace. If False, only allow
            singleline whitespace.
        space (Grammar): Grammar matching space characters.
        newline (Grammar): Grammar matching newline characters.
        allow_compact (bool): If True, allow compact (no whitespace) formatting. If False,
            only allow non-compact formatting. Defaults to True.
        max_level (int): Maximum indentation level to support, or -1 if unlimited. Defaults to -1.

    Returns:
        Grammar: Whitespace grammar for separating JSON items.

    Raises:
        ValueError: If ``indent`` is non-positive.
    """
    if indent < 1:
        raise ValueError(f"Indent must be positive: {indent}")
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


def _iter_extract_derivation_rules(
    g: DerivationRule[Grammar] | GroupGrammar[Grammar] | Grammar,
    *,
    _found: list[DerivationRule[Grammar]] | None = None,
) -> Iterator[DerivationRule[Grammar]]:
    if _found is None:
        _found = []
    match g:
        case DerivationRule():
            if g in _found:
                return
            _found.append(g)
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

        self.indent: int = indent
        self.max_level: int = max_level
        self.allow_multiline: bool = allow_multiline
        self.allow_compact: bool = allow_compact
        self.compact: bool = compact

        space_chars_tuple = tuple(space_chars)
        space_chars_n = len(space_chars_tuple)
        if space_chars_n < 1:
            raise ValueError("space_chars must not be empty")
        self.space: String | Or[String]
        if space_chars_n < 2:
            self.space = String(space_chars_tuple[0])
        else:
            subexprs = list(map(String, space_chars_tuple))
            self.space = Or(subexprs)

        newline_chars_tuple = tuple(newline_chars)
        newline_chars_n = len(newline_chars_tuple)
        if newline_chars_n < 1:
            raise ValueError("newline_chars must not be empty")
        self.newline: String | Or[String]
        if newline_chars_n < 2:
            self.newline = String(newline_chars_tuple[0])
        else:
            subexprs = list(map(String, newline_chars_tuple))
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

    def build(
        self,
        value: (  # noqa: FBT001
            bool
            | int
            | float
            | str
            | list[JSONValue]
            | dict[JSONObjectKey, JSONValue]
            | None
            | Grammar
            | JSONComposition
        ),
    ) -> list[DerivationRule[Grammar]]:
        from grammatica.builder.json_.utils import build_json_grammar

        item_ws_rule: DerivationRule[Grammar] | None = None
        key_ws_rule: DerivationRule[Grammar] | None = None
        rules: list[DerivationRule[Grammar]] = []

        if isinstance(value, Grammar):
            rules.extend(_iter_extract_derivation_rules(value))

        if not self.compact:
            item_ws = item_ws_grammar(
                indent=self.indent,
                max_level=self.max_level,
                allow_multiline=self.allow_multiline,
                allow_compact=self.allow_compact,
                space=self.space,
                newline=self.newline,
            )
            item_ws_rule = DerivationRule(ITEM_WS_SYMBOL, item_ws)
            rules.append(item_ws_rule)

            key_ws: And[String] | String
            if self.allow_compact:
                key_ws = And([String(" ")], quantifier=(0, 1))
            else:
                key_ws = String(" ")
            key_ws_rule = DerivationRule(KEY_WS_SYMBOL, key_ws)
            rules.append(key_ws_rule)

        root: Grammar = build_json_grammar(
            value,
            item_ws=item_ws_rule,
            key_ws=key_ws_rule,
        )
        root_rule: DerivationRule[Grammar] = DerivationRule(ROOT_SYMBOL, root)
        rules.append(root_rule)

        return rules
