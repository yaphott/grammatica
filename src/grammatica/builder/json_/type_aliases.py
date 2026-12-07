"""Type aliases for compositions and rule builders that construct a grammar to match a JSON value."""

from __future__ import annotations

import sys
from typing import (
    TYPE_CHECKING,
    Literal,
    TypeVar,
)

from grammatica.builder.type_aliases import (
    MultipleDigitsGrammar,
    MultipleDigitsSubexpressions,
    NumberPartGrammar,
    OneDigitGrammar,
    TwoDigitGrammar,
)

from grammatica.grammar.base import Grammar
from grammatica.grammar.char_range import CharRange
from grammatica.grammar.group.and_ import And
from grammatica.grammar.group.or_ import Or
from grammatica.grammar.string import String

if sys.version_info >= (3, 12):
    from typing import TypeAliasType
else:
    from typing_extensions import TypeAliasType

if TYPE_CHECKING:
    from grammatica.builder.base import Composition


__all__ = [
    "BoundedExprGrammar",
    "BoundlessExprGrammar",
    "EscapedCharGrammar",
    "FloatFormat",
    "ItemWsGrammar",
    "JSONArrayGrammar",
    "JSONArrayLiteralGrammar",
    "JSONBooleanGrammar",
    "JSONBooleanLiteralGrammar",
    "JSONComposite",
    "JSONFloatGrammar",
    "JSONFloatLiteralGrammar",
    "JSONIntegerGrammar",
    "JSONIntegerLiteralGrammar",
    "JSONNullLiteralGrammar",
    "JSONObjectGrammar",
    "JSONObjectKey",
    "JSONScalar",
    "JSONStringGrammar",
    "JSONStringLiteralGrammar",
    "JSONValue",
    "KeyWsGrammar",
    "NoLowerBoundExprGrammar",
    "NoUpperBoundExprGrammar",
]

_T = TypeVar("_T", bound=Grammar)
_U = TypeVar("_U", bound=Grammar)

# Input JSON values

JSONValue = TypeAliasType("JSONValue", "JSONScalar | JSONComposite")
JSONScalar = TypeAliasType(
    "JSONScalar",
    # "str | bool | int | float | Grammar | Composition | None",
    "str | bool | int | Grammar | Composition | None",
)
JSONObjectKey = TypeAliasType("JSONObjectKey", "str | Grammar | Composition")
JSONComposite = TypeAliasType(
    "JSONComposite",
    "list[JSONValue] | dict[JSONObjectKey, JSONValue]",
)

FloatFormat = TypeAliasType("FloatFormat", Literal["decimal", "exponent", "both"])

# Output JSON composition grammars

JSONNullLiteralGrammar = TypeAliasType("JSONNullLiteralGrammar", "String")
EscapedCharGrammar = TypeAliasType(
    "EscapedCharGrammar",
    "Or[CharRange | And[String | Or[CharRange | And[String | And[CharRange]]]]]",
)

JSONStringGrammar = TypeAliasType(
    "JSONStringGrammar",
    "String | And[String | EscapedCharGrammar]",
)
JSONStringLiteralGrammar = TypeAliasType(
    "JSONStringLiteralGrammar",
    "String | And[String | Or[String]]",
)

JSONBooleanGrammar = TypeAliasType("JSONBooleanGrammar", "Or[String]")
JSONBooleanLiteralGrammar = TypeAliasType("JSONBooleanLiteralGrammar", "String")

UnboundedPositiveDigitsGrammar = TypeAliasType(
    "UnboundedPositiveDigitsGrammar",
    "And[CharRange | And[CharRange]]",
)

BoundlessExprGrammar = TypeAliasType(
    "BoundlessExprGrammar",
    "Or[And[And[String] | CharRange | And[CharRange]] | String]",
)
NoLowerBoundExprGrammar = TypeAliasType(
    "NoLowerBoundExprGrammar",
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
    ],
)
NoUpperBoundExprGrammar = TypeAliasType(
    "NoUpperBoundExprGrammar",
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
    ],
)
BoundedExprGrammar = TypeAliasType(
    "BoundedExprGrammar",
    Or[And[And[String] | String] | String]
    | And[
        String
        | OneDigitGrammar
        | TwoDigitGrammar
        | MultipleDigitsGrammar
        | NumberPartGrammar
        | Or[OneDigitGrammar | TwoDigitGrammar | MultipleDigitsGrammar | NumberPartGrammar]
        | MultipleDigitsSubexpressions
    ]
    | Or[
        And[
            String
            | OneDigitGrammar
            | TwoDigitGrammar
            | MultipleDigitsGrammar
            | NumberPartGrammar
            | Or[OneDigitGrammar | TwoDigitGrammar | MultipleDigitsGrammar | NumberPartGrammar]
            | MultipleDigitsSubexpressions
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
    | Or[OneDigitGrammar | TwoDigitGrammar | MultipleDigitsGrammar | NumberPartGrammar],
)
JSONIntegerGrammar = TypeAliasType(
    "JSONIntegerGrammar",
    "BoundlessExprGrammar | NoLowerBoundExprGrammar | BoundedExprGrammar",
)
JSONIntegerLiteralGrammar = TypeAliasType("JSONIntegerLiteralGrammar", "String")

JSONFloatGrammar = TypeAliasType("JSONFloatGrammar", "Grammar")  # TODO
JSONFloatLiteralGrammar = TypeAliasType("JSONFloatLiteralGrammar", "Grammar")  # TODO

JSONArrayGrammar = TypeAliasType("JSONArrayGrammar", "String | And[Grammar]")
JSONArrayLiteralGrammar = TypeAliasType("JSONArrayLiteralGrammar", "String | And[Grammar]")

JSONObjectGrammar = TypeAliasType("JSONObjectGrammar", "String | And[Grammar]")

# Utils

ItemWsGrammar = TypeAliasType(
    "ItemWsGrammar",
    "_T | And[_T] | Or[And[_U | And[_T]] | _T | And[_T]]",
    type_params=(_T, _U),
)
KeyWsGrammar = TypeAliasType(
    "KeyWsGrammar",
    "And[_T] | _T",
    type_params=(_T,),
)
