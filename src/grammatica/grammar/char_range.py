"""Classes and utilities for character range expressions that define sets of allowed or disallowed characters."""

from __future__ import annotations

import sys
from itertools import chain
from typing import TYPE_CHECKING, cast

from grammatica.constants import (
    ALWAYS_SAFE_CHARS,
    CHAR_ESCAPE_MAP,
    RANGE_ESCAPE_CHARS,
)
from grammatica.grammar.base import (
    Grammar,
    RenderFullKwargs,
    RenderWrapKwargs,
)
from grammatica.grammar.string import String
from grammatica.utils import escape_char

if sys.version_info >= (3, 11):
    from typing import Self, Unpack
else:
    from typing_extensions import Self, Unpack

if TYPE_CHECKING:
    from collections.abc import (
        Hashable,
        Iterable,
        Iterator,
    )
    from typing import Any


MAX_ORDINAL: int = 0x10FFFF


class _UnusedCharRangeRenderKwargs(
    RenderWrapKwargs,
    RenderFullKwargs,
    total=False,
):
    pass


class CharRange(Grammar):
    """Grammar that defines a set of allowed or disallowed characters.

    Note:
        Each character range is inclusive, meaning both start and end characters
        are included. For example, :py:data:`("a", "z")` includes all lowercase
        letters from :py:data:`"a"` to :py:data:`"z"`.

    Args:
        char_ranges (Iterable[tuple[str, str]]): Character ranges in the form of
            tuples ``(start, end)``.
        negate (bool, optional): Negate the character range. Defaults to False.

    Raises:
        ValueError: If the character range start is not a single character.
        ValueError: If the character range end is not a single character.

    Examples:
        Create a character range grammar that matches a lowercase letter ``a-z``

        >>> from grammatica.grammar import CharRange
        >>> lowercase_ascii = CharRange([("a", "z")])
        >>> lowercase_ascii
        CharRange(char_ranges=[('a', 'z')], negate=False)
        >>> print(lowercase_ascii.render())
        [a-z]

        Create a character range grammar that matches a hexadecimal digit ``0-9`` or ``A-F``

        >>> from grammatica.grammar import CharRange
        >>> hex_digit = CharRange([("0", "9"), ("A", "F")])
        >>> hex_digit
        CharRange(char_ranges=[('0', '9'), ('A', 'F')], negate=False)
        >>> print(hex_digit.render())
        [0-9A-F]

        Create a character range grammar that matches any non-digit character (anything but ``0-9``)

        >>> from grammatica.grammar import CharRange
        >>> non_digit = CharRange([("0", "9")], negate=True)
        >>> non_digit
        CharRange(char_ranges=[('0', '9')], negate=True)
        >>> print(non_digit.render())
        [^0-9]
    """

    __slots__: tuple[str, ...] = ("char_ranges", "negate")

    def __init__(
        self,
        char_ranges: Iterable[tuple[str, str]],
        *,
        negate: bool = False,
    ) -> None:
        super().__init__()

        ord_ranges: Iterator[tuple[int, int]] = map(
            self._char_range_to_ord_range,
            char_ranges,
        )
        ords: Iterator[int] = self._iter_ord_ranges_to_ords(ord_ranges)
        prepared_ord_ranges: Iterator[tuple[int, int]] = self._iter_ords_to_ord_ranges(ords)
        prepared_char_ranges: Iterator[tuple[str, str]] = map(
            self._ord_range_to_char_range,
            prepared_ord_ranges,
        )
        self.char_ranges: list[tuple[str, str]] = list(prepared_char_ranges)
        """Character ranges in the form of tuples ``(start, end)``. Each range is
            inclusive, meaning both start and end characters are included.
            For example, :py:data:`("a", "z")` includes all lowercase letters
            from :py:data:`"a"` to :py:data:`"z"`.
        """
        self.negate: bool = negate
        """Negate the character range."""

    def render(
        self,
        *,
        enable_cache: bool = True,
        cache: dict[tuple[Grammar, tuple[tuple[str, Hashable], ...]], str | None]
        | None = None,
        **_kwargs: Unpack[_UnusedCharRangeRenderKwargs],
    ) -> str | None:
        """Render the grammar as a regular expression.

        Args:
            enable_cache (bool, optional): If True, cache rendered grammar expressions
                for all grammars and their render arguments. If False, render all
                grammar expressions without caching. Defaults to True.
            cache (dict[tuple[Grammar, tuple[tuple[str, Hashable], ...]], str | None] | None, optional):
                Cache to store rendered grammar expressions for grammars and their
                render arguments. Defaults to None.

        Returns:
            str | None: Rendered expression, or None if resolved to empty.

        Examples:
            Render a character range that matches an alphanumeric character

            >>> from grammatica.grammar import CharRange
            >>> alphanum = CharRange([("0", "9"), ("A", "Z"), ("a", "z")])
            >>> alphanum.render()
            '[0-9A-Za-z]'

            Negate a character range by specifying `negate=True` to match any non-alphanumeric
            character

            >>> from grammatica.grammar import CharRange
            >>> alphanum = CharRange([("0", "9"), ("A", "Z"), ("a", "z")], negate=True)
            >>> alphanum.render()
            '[^0-9A-Za-z]'

            Empty character ranges are rendered as :py:obj:`None`

            >>> from grammatica.grammar import CharRange
            >>> g = CharRange([])
            >>> g.render() is None
            True
        """
        key: tuple[Grammar, tuple[tuple[str, Hashable], ...]] | None
        if enable_cache:
            key = (self, ())
            if cache is None:
                cache = {}
            if key in cache:
                return cache[key]
        else:
            key = None
        rendered: str | None
        if len(self.char_ranges) < 1:
            rendered = None
        else:
            ords: frozenset[int] = frozenset(
                chain.from_iterable(
                    range(ord(cstart), ord(cend) + 1) for cstart, cend in self.char_ranges
                )
            )
            rendered = "["
            if self.negate:
                rendered += "^"
            for start, end in self._iter_ords_to_ord_ranges(ords):
                start_esc = self._escape_char(chr(start))
                if start == end:
                    rendered += start_esc
                    continue
                end_esc = self._escape_char(chr(end))
                if end == start + 1:
                    rendered += f"{start_esc}{end_esc}"
                else:
                    rendered += f"{start_esc}-{end_esc}"
            rendered += "]"
        if enable_cache:
            cache = cast(
                "dict[tuple[Grammar, tuple[tuple[str, Hashable], ...]], str | None]",
                cache,
            )
            key = cast("tuple[Grammar, tuple[tuple[str, Hashable], ...]]", key)
            cache[key] = rendered
        return rendered

    def simplify(self) -> CharRange | String | None:
        """Simplify the grammar.

        Attempts to reduce redundancy and optimize the grammar.

        Note:
            The resulting grammar and its parts are copies, and the original grammar
            is not modified.

        Returns:
            CharRange | String | None: Simplified expression, or None if resolved to empty.

        Examples:
            Simplify a single-character range to a ``String``

            >>> from grammatica.grammar import CharRange
            >>> single_char = CharRange([("a", "a")])
            >>> simplified = single_char.simplify()
            >>> simplified
            String(value='a')

            Multiple-character range remains as ``CharRange``

            >>> from grammatica.grammar import CharRange
            >>> multi_char = CharRange([("a", "z")])
            >>> simplified = multi_char.simplify()
            >>> simplified
            CharRange(char_ranges=[('a', 'z')], negate=False)

            Empty character ranges resolve to :py:class:`None`

            >>> from grammatica.grammar import CharRange
            >>> empty_range = CharRange([("a", "a")])
            >>> empty_range.char_ranges.clear()  # Manually clear to simulate empty ranges
            >>> simplified = empty_range.simplify()
            >>> simplified is None
            True
        """
        n = len(self.char_ranges)
        if n == 0:
            return None
        if (n == 1) and (self.char_ranges[0][0] == self.char_ranges[0][1]):
            return String(self.char_ranges[0][0])
        return CharRange(self.char_ranges.copy(), negate=self.negate)

    @staticmethod
    def _escape_char(char: str) -> str:
        """Escape a character for use in a character range.

        Args:
            char (str): Character to escape.

        Returns:
            str: Escaped character.
        """
        if char in RANGE_ESCAPE_CHARS:
            return "\\" + char
        if char in ALWAYS_SAFE_CHARS:
            return char
        if char in CHAR_ESCAPE_MAP:
            return CHAR_ESCAPE_MAP[char]
        return escape_char(char)

    @classmethod
    def from_chars(cls, chars: Iterable[str], *, negate: bool = False) -> Self:
        """Create an instance of :class:`grammatica.grammar.CharRange` from an iterable of characters.

        Note:
            Duplicate characters in the input are ignored.

        Args:
            chars (Iterable[str]): Characters to include in the character ranges.
            negate (bool, optional): Negate the character ranges. Defaults to False.

        Returns:
            CharRange: Instance created from the provided characters.

        Examples:
            Create a character range grammar that matches a digit ``0-9``

            >>> from grammatica.grammar import CharRange
            >>> digit = CharRange.from_chars("0123456789")
            >>> digit
            CharRange(char_ranges=[('0', '9')], negate=False)

            Create a character range grammar that matches a lowercase letter ``a-z``

            >>> from grammatica.grammar import CharRange
            >>> lowercase_ascii = CharRange.from_chars("abcdefghijklmnopqrstuvwxyz")
            >>> lowercase_ascii
            CharRange(char_ranges=[('a', 'z')], negate=False)
        """
        return cls.from_ords(map(ord, chars), negate=negate)

    @staticmethod
    def _char_range_to_ord_range(char_range: tuple[str, str]) -> tuple[int, int]:
        """Convert a range of characters to a range of ordinals.

        Args:
            char_range (tuple[str, str]): Character range in the form of ``(start, end)``.
                The range is inclusive, meaning both start and end ordinals are included.
                For example, ("a", "z") includes all lowercase letters from 97 to 122.

        Returns:
            tuple[str, str]: Ordinal range corresponding to the provided character range.

        Raises:
            ValueError: If the character range start is empty or is multiple characters.
            ValueError: If the character range end is empty or is multiple characters.
        """
        if len(char_range[0]) != 1:
            raise ValueError(
                f"Character range start must be a single character, not {char_range[0]!r}"
            )
        if len(char_range[1]) != 1:
            raise ValueError(
                f"Character range end must be a single character, not {char_range[1]!r}"
            )
        return ord(char_range[0]), ord(char_range[1])

    @staticmethod
    def _ord_range_to_char_range(ord_range: tuple[int, int]) -> tuple[str, str]:
        """Convert a range of ordinals to a range of characters.

        Args:
            ord_range (tuple[int, int]): Ordinal range in the form of ``(start, end)``.
                The range is inclusive, meaning both start and end ordinals are included.
                For example, (97, 122) includes all lowercase letters from 'a' to 'z'.

        Returns:
            tuple[str, str]: Character range corresponding to the provided ordinal range.

        Raises:
            ValueError: If the ordinal range start is invalid.
            ValueError: If the ordinal range end is invalid.
        """
        if not 0 <= ord_range[0] <= MAX_ORDINAL:
            raise ValueError(
                f"Ordinal range start must be 0 <= start <= {MAX_ORDINAL}, not {ord_range[0]}"
            )
        if not 0 <= ord_range[1] <= MAX_ORDINAL:
            raise ValueError(
                f"Ordinal range end must be 0 <= end <= {MAX_ORDINAL}, not {ord_range[1]}"
            )
        return chr(ord_range[0]), chr(ord_range[1])

    @classmethod
    def from_ords(cls, ords: Iterable[int], *, negate: bool = False) -> Self:
        """Create an instance of :class:`grammatica.grammar.CharRange` from an iterable of ordinals.

        Note:
            Duplicate ordinals in the input are ignored.

        Args:
            ords (Iterable[int]): Ordinals to include in the character ranges.
            negate (bool, optional): Negate the character ranges. Defaults to False.

        Returns:
            CharRange: Instance created from the provided ordinals.

        Raises:
            ValueError: If an ordinal is invalid.

        Examples:
            Create a character range grammar that matches a digit ``0-9``

            >>> from grammatica.grammar import CharRange
            >>> ordinals = list(range(ord("0"), ord("9") + 1))
            >>> ordinals
            [48, 49, 50, 51, 52, 53, 54, 55, 56, 57]
            >>> digit = CharRange.from_ords(ordinals)
            >>> digit
            CharRange(char_ranges=[('0', '9')], negate=False)

            Create a character range grammar that matches a lowercase letter ``a-z``

            >>> from grammatica.grammar import CharRange
            >>> ordinals = list(range(ord("a"), ord("z") + 1))
            >>> ordinals
            [97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122]
            >>> lowercase_ascii = CharRange.from_ords(ordinals)
            >>> lowercase_ascii
            CharRange(char_ranges=[('a', 'z')], negate=False)
        """
        ord_ranges: Iterable[tuple[int, int]] = cls._iter_ords_to_ord_ranges(ords)
        try:
            char_ranges: Iterable[tuple[str, str]] = map(
                cls._ord_range_to_char_range,
                ord_ranges,
            )
        except ValueError:
            raise
        return cls(char_ranges=char_ranges, negate=negate)

    @staticmethod
    def _iter_ord_ranges_to_ords(ord_ranges: Iterable[tuple[int, int]]) -> Iterator[int]:
        """Generate ordinals from an iterable of ordinal ranges.

        Args:
            ord_ranges (Iterable[tuple[int, int]]): Ordinal ranges used to generate ordinals.

        Yields:
            int: Ordinals in the order of the ranges provided.
        """
        for ord_range in ord_ranges:
            yield from range(ord_range[0], ord_range[1] + 1)

    @staticmethod
    def _iter_ords_to_ord_ranges(ords: Iterable[int]) -> Iterator[tuple[int, int]]:
        """Generate ranges of consecutive ordinals from an iterable of ordinals.

        Args:
            ords (Iterable[int]): Ordinals to generate ordinal ranges from.

        Yields:
            tuple[int, int]: Ordinal range in the form of ``(start, end)``. The range
                is inclusive, meaning both start and end ordinals are included.
                For example, (97, 122) includes all lowercase letters from 'a' to 'z'.
        """
        iterator: Iterator[int] = iter(sorted(frozenset(ords)))
        start: int
        try:
            start = next(iterator)
        except StopIteration:
            return
        end: int = start
        for ord_ in iterator:
            if ord_ != end + 1:
                yield start, end
                start = ord_
            end = ord_
        yield start, end

    def attrs_dict(self) -> dict[str, Any]:
        """Return instance attributes of the grammar.

        Returns:
            dict[str, Any]: Dictionary of attribute names and values.
        """
        return {
            "char_ranges": self.char_ranges,
            "negate": self.negate,
        } | super().attrs_dict()

    def _members(self) -> tuple[tuple[str, Hashable], ...]:
        """Return hashable instance attributes of the grammar.

        Returns:
            tuple[tuple[str, Hashable], ...]: Tuple of attribute name and value tuples.
        """
        return (
            ("char_ranges", tuple(self.char_ranges)),
            ("negate", self.negate),
            *super()._members(),
        )

    def copy(self, *, memo: dict[int, Self | Any] | None = None) -> Self:
        """Create a copy of the grammar.

        Args:
            memo (dict[int, Any] | None, optional): Identity map to handle
                shared and circular references. Defaults to None.

        Returns:
            CharRange: Copy of the grammar.
        """
        memo = memo or {}
        self_id = id(self)
        if self_id not in memo:
            cls: type[Self] = type(self)
            memo[self_id] = cls(
                char_ranges=self.char_ranges.copy(),
                negate=self.negate,
            )
        return memo[self_id]
