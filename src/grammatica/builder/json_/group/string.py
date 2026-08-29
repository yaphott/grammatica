"""Classes and utilities for compositions that construct a grammar to match a JSON string."""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING, cast

from grammatica.builder.json_.base import JSONComposition
from grammatica.builder.json_.constants import CHAR_ENCODE_MAP, PRINTABLE_CHARS
from grammatica.builder.json_.group.base import GroupJSONComposition
from grammatica.grammar.char_range import CharRange
from grammatica.grammar.group.and_ import And
from grammatica.grammar.group.or_ import Or
from grammatica.grammar.string import String

if sys.version_info >= (3, 11):
    from typing import Self
else:
    from typing_extensions import Self

if TYPE_CHECKING:
    from collections.abc import Hashable, Sequence
    from typing import Any


_HEX_CHAR_RANGE: CharRange = CharRange([("0", "9"), ("A", "F"), ("a", "f")])
_ESCAPED_CHAR: Or[CharRange | And[String | Or[CharRange | And[String | And[CharRange]]]]] = Or(
    [
        # Safe characters (excludes quote, backslash, and control characters)
        CharRange.from_ords(
            [
                # Quote and backslash
                ord('"'),
                ord("\\"),
                # Control characters
                *list(range(32)),
                127,
            ],
            negate=True,
        ),
        # Escaped characters
        And(
            [
                String("\\"),
                Or(
                    [
                        CharRange.from_chars(
                            # Backslash
                            "\\"
                            # Forwardslash
                            "/"
                            # Quote
                            '"'
                            # Whitespace
                            "bfnrt"
                        ),
                        # Unicode
                        And(
                            [
                                String("u"),
                                And([_HEX_CHAR_RANGE.copy()], quantifier=(4, 4)),
                            ]
                        ),
                    ],
                ),
            ]
        ),
    ],
)


class JSONString(GroupJSONComposition):
    """Composition that constructs a grammar to match a JSON string.

    Args:
        quantifier (int | tuple[int, int | None]): Minimum and maximum number of characters in the string (excluding quotes).

    See Also:
        :class:`grammatica.builder.json_.JSONStringLiteral`: JSON string composition with fixed content.
    """

    def __init__(self, *, quantifier: int | tuple[int, int | None] = (0, None)) -> None:
        super().__init__(
            quantifier=quantifier,
            item_ws=None,
            key_ws=None,
            multiline_item_ws=False,
        )

    def attrs_dict(self) -> dict[str, Any]:
        """Return instance attributes of the composition.

        Returns:
            dict[str, Any]: Dictionary of attribute names and values.
        """
        return super().attrs_dict()

    def _members(self) -> tuple[tuple[str, Hashable], ...]:
        """Return hashable instance attributes of the composition.

        Returns:
            tuple[tuple[str, Hashable], ...]: Tuple of attribute name and value tuples.
        """
        return super()._members()

    def grammar(
        self,
    ) -> (
        String
        | And[
            String | Or[CharRange | And[String | Or[CharRange | And[String | And[CharRange]]]]]
        ]
    ):
        r"""Construct a grammar for the composition.

        Returns:
            String | And[String | Or[CharRange | And[String | Or[CharRange | And[String | And[CharRange]]]]]]: Grammar for the composition.

        Examples:
            Create a composition and construct a grammar that matches a JSON string containing **one or more** characters

            >>> from grammatica.builder.json_ import JSONString
            >>> comp = JSONString(quantifier=(1, None))
            >>> g = comp.grammar()
            >>> print(g.as_string(indent=4))
            And(
                subexprs=[
                    String(value='"'),
                    Or(
                        subexprs=[
                            CharRange(
                                char_ranges=[
                                    ('\x00', '\x1f'),
                                    ('"', '"'),
                                    ('\\', '\\'),
                                    ('\x7f', '\x7f')
                                ],
                                negate=True
                            ),
                            And(
                                subexprs=[
                                    String(value='\\'),
                                    Or(
                                        subexprs=[
                                            CharRange(
                                                char_ranges=[
                                                    ('"', '"'),
                                                    ('/', '/'),
                                                    ('\\', '\\'),
                                                    ('b', 'b'),
                                                    ('f', 'f'),
                                                    ('n', 'n'),
                                                    ('r', 'r'),
                                                    ('t', 't')
                                                ],
                                                negate=False
                                            ),
                                            And(
                                                subexprs=[
                                                    String(value='u'),
                                                    And(
                                                        subexprs=[
                                                            CharRange(
                                                                char_ranges=[
                                                                    ('0', '9'),
                                                                    ('A', 'F'),
                                                                    ('a', 'f')
                                                                ],
                                                                negate=False
                                                            )
                                                        ],
                                                        quantifier=(4, 4)
                                                    )
                                                ],
                                                quantifier=(1, 1)
                                            )
                                        ],
                                        quantifier=(1, 1)
                                    )
                                ],
                                quantifier=(1, 1)
                            )
                        ],
                        quantifier=(1, None)
                    ),
                    String(value='"')
                ],
                quantifier=(1, 1)
            )
        """
        if self.quantifier == (0, 0):
            return String('""')
        escaped_char_grammar = _ESCAPED_CHAR.copy()
        escaped_char_grammar.quantifier = (1, None)
        return And(
            [
                String('"'),
                escaped_char_grammar,
                String('"'),
            ],
        )

    def copy(self, *, memo: dict[int, Any] | None = None) -> Self:
        """Create a copy of the composition.

        Args:
            memo (dict[int, Any] | None, optional): Identity map to handle
                shared and circular references. Defaults to None.

        Returns:
            JSONString: Copy of the composition.
        """
        memo = memo or {}
        self_id = id(self)
        if self_id not in memo:
            cls: type[Self] = type(self)
            memo[self_id] = cls(quantifier=self.quantifier)
        return cast("Self", memo[self_id])


class JSONStringLiteral(JSONComposition):
    """Composition that constructs a grammar to match a JSON string literal.

    Args:
        value (str | Sequence[str]): String value to match.
        ensure_ascii (bool, optional): If True, non-ASCII (non-printable) characters
            must match their Unicode-escaped representation in the constructed grammar.
            If False, they must match their literal representation. Defaults to True.

    Raises:
        ValueError: If the quantifier lower bound is negative.
        ValueError: If the quantifier upper bound is not positive or None (infinity).
        ValueError: If the quantifier lower bound is greater than quantifier upper bound.

    See Also:
        :class:`grammatica.builder.json_.JSONString`: JSON string composition with flexible content.
    """

    __slots__: tuple[str, ...] = ("ensure_ascii", "value")

    def __init__(
        self,
        value: str | Sequence[str],
        *,
        ensure_ascii: bool = True,
    ) -> None:
        super().__init__()

        self.value: list[str] = [value] if isinstance(value, str) else list(value)
        """String value to match."""
        self.ensure_ascii: bool = ensure_ascii
        """If True, non-ASCII (non-printable) characters must match their Unicode-escaped
        representation in the constructed grammar. If False, they must match their
        literal representation."""

    def attrs_dict(self) -> dict[str, Any]:
        """Return instance attributes of the composition.

        Returns:
            dict[str, Any]: Dictionary of attribute names and values.
        """
        return {
            "value": self.value,
            "ensure_ascii": self.ensure_ascii,
        } | super().attrs_dict()

    def _members(self) -> tuple[tuple[str, Hashable], ...]:
        """Return hashable instance attributes of the composition.

        Returns:
            tuple[tuple[str, Hashable], ...]: Tuple of attribute name and value tuples.
        """
        return (
            ("value", tuple(self.value)),
            ("ensure_ascii", self.ensure_ascii),
            *super()._members(),
        )

    def grammar(self) -> String | And[String | Or[String]]:
        """Construct a grammar for the composition.

        Returns:
            String | And[String | Or[String]]: Grammar for the composition.

        Examples:
            Create a composition and construct a grammar that matches the JSON string value ``"gandalf"``

            >>> from grammatica.builder.json_ import JSONStringLiteral
            >>> comp = JSONStringLiteral("gandalf")
            >>> g = comp.grammar()
            >>> g
            String(value='"gandalf"')

            Create a composition and construct a grammar that matches either JSON string value `"frodo"` or `"sam"`

            >>> from grammatica.builder.json_ import JSONStringLiteral
            >>> comp = JSONStringLiteral(["frodo", "sam"])
            >>> g = comp.grammar()
            >>> print(g.as_string(indent=4))
            And(
                subexprs=[
                    String(value='"'),
                    Or(
                        subexprs=[
                            String(value='frodo'),
                            String(value='sam')
                        ],
                        quantifier=(1, 1)
                    ),
                    String(value='"')
                ],
                quantifier=(1, 1)
            )
        """
        if not self.value:
            return String('""')
        subexprs_n = len(self.value)
        if subexprs_n < 1:
            return String('""')
        if subexprs_n < 2:
            encoded = (
                _encode_ascii(self.value[0]) if self.ensure_ascii else _encode(self.value[0])
            )
            return String('"' + encoded + '"')
        return And(
            [
                String('"'),
                Or(
                    [
                        String(_encode_ascii(v) if self.ensure_ascii else _encode(v))
                        for v in self.value
                    ]
                ),
                String('"'),
            ]
        )

    def copy(self, *, memo: dict[int, Any] | None = None) -> Self:
        """Create a copy of the composition.

        Args:
            memo (dict[int, Any] | None, optional): Identity map to handle
                shared and circular references. Defaults to None.

        Returns:
            JSONStringLiteral: Copy of the composition.
        """
        memo = memo or {}
        self_id = id(self)
        if self_id not in memo:
            cls: type[Self] = type(self)
            memo[self_id] = cls(
                value=self.value,
                ensure_ascii=self.ensure_ascii,
            )
        return cast("Self", memo[self_id])


def _encode_ascii_char(char: str) -> str:
    """Encode an ASCII-only JSON representation of a character.

    Args:
        char (str): Character to encode.

    Returns:
        str: Encoded character.
    """
    if char in PRINTABLE_CHARS:
        return char
    if char in CHAR_ENCODE_MAP:
        return CHAR_ENCODE_MAP[char]
    n = ord(char)
    if n < 0x10000:
        return f"\\u{n:04x}"
    # Surrogate pair
    n -= 0x10000
    s1 = 0xD800 | ((n >> 10) & 0x3FF)
    s2 = 0xDC00 | (n & 0x3FF)
    return f"\\u{s1:04x}\\u{s2:04x}"


def _encode_ascii(text: str) -> str:
    """Encode an ASCII-only JSON representation of text.

    Args:
        text (str): Text to encode.

    Returns:
        str: Encoded text.
    """
    return "".join(map(_encode_ascii_char, text))


def _encode_char(char: str) -> str:
    """Encode a JSON representation of a character.

    Args:
        char (str): Character to encode.

    Returns:
        str: Encoded string.
    """
    if char in CHAR_ENCODE_MAP:
        return CHAR_ENCODE_MAP[char]
    return char


def _encode(text: str) -> str:
    """Encode a JSON representation of text.

    Args:
        text (str): Text to encode.

    Returns:
        str: Encoded text.
    """
    return "".join(map(_encode_char, text))
