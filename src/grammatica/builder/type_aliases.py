"""Type aliases for compositions and rule builders that construct grammars."""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

if sys.version_info >= (3, 12):
    from typing import TypeAliasType
else:
    from typing_extensions import TypeAliasType

if TYPE_CHECKING:
    from grammatica.grammar.char_range import CharRange
    from grammatica.grammar.group.and_ import And
    from grammatica.grammar.group.or_ import Or
    from grammatica.grammar.string import String


__all__ = [
    "MultipleDigitsGrammar",
    "MultipleDigitsSubexpressions",
    "NumberPartGrammar",
    "OneDigitGrammar",
    "TwoDigitGrammar",
]


OneDigitGrammar = TypeAliasType("OneDigitGrammar", "CharRange")
TwoDigitGrammar = TypeAliasType("TwoDigitGrammar", "And[CharRange]")
MultipleDigitsSubexpressions = TypeAliasType(
    "MultipleDigitsSubexpressions",
    "CharRange | And[CharRange]",
)
MultipleDigitsGrammar = TypeAliasType(
    "MultipleDigitsGrammar",
    "And[MultipleDigitsSubexpressions]",
)
NumberPartGrammar = TypeAliasType(
    "NumberPartGrammar",
    "String | CharRange | And[NumberPartGrammar] | Or[NumberPartGrammar]",
)
