"""Classes and utilities for string literal expressions."""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING, cast

from grammatica.constants import (
    ALWAYS_SAFE_CHARS,
    CHAR_ESCAPE_MAP,
    STRING_LITERAL_ESCAPE_CHARS,
)
from grammatica.grammar.base import (
    Grammar,
    RenderFullKwargs,
    RenderWrapKwargs,
)
from grammatica.utils import escape_char

if sys.version_info >= (3, 11):
    from typing import Self, Unpack
else:
    from typing_extensions import Self, Unpack

if sys.version_info >= (3, 12):
    from typing import override
else:
    from typing_extensions import override

if TYPE_CHECKING:
    from collections.abc import Hashable, Iterable
    from typing import Any, TypeGuard


class _UnusedStringRenderKwargs(RenderWrapKwargs, RenderFullKwargs, total=False):
    pass


class String(Grammar):
    """Grammar that exactly matches a string.

    Args:
        value (Iterable[str]): Characters to match exactly.

    Examples:
        >>> from grammatica.grammar import String
        >>> g = String("gandalf")
        >>> g
        String(value='gandalf')
    """

    __slots__: tuple[str, ...] = ("value",)

    def __init__(self, value: Iterable[str]) -> None:
        super().__init__()

        self.value: str = "".join(value)
        """String to match exactly."""

    def render(
        self,
        *,
        enable_cache: bool = True,
        cache: dict[tuple[Grammar, tuple[tuple[str, Hashable], ...]], str | None]
        | None = None,
        **_kwargs: Unpack[_UnusedStringRenderKwargs],
    ) -> str | None:
        r"""Render the grammar as a regular expression.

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
            Some characters are always safe and do not require escaping

            >>> from grammatica.grammar import String
            >>> g = String("gandalf")
            >>> print(g.render())
            "gandalf"

            Characters such as whitespace are escaped using a backslash (``\``)

            >>> from grammatica.grammar import String
            >>> g = String("line\nbreak")
            >>> print(g.render())
            "line\nbreak"

            Otherwise characters are escaped to their hexadecimal representation

            >>> from grammatica.grammar import String
            >>> g = String("\u6c34\u706b")
            >>> print(g.render())
            "\x6C34\x706B"

            Empty strings are rendered as :py:obj:`None`

            >>> from grammatica.grammar import String
            >>> g = String("")
            >>> g.render() is None
            True
        """
        key: tuple[Grammar, tuple[tuple[str, Hashable], ...]] | None
        if enable_cache:
            if cache is None:
                cache = {}
            key = (self, ())
            if key in cache:
                return cache[key]
        else:
            key = None
        rendered: str | None
        if len(self.value) < 1:
            rendered = None
        else:
            rendered = '"' + "".join(map(self._escape, self.value)) + '"'
        if enable_cache:
            if TYPE_CHECKING:
                key = cast("tuple[Grammar, tuple[tuple[str, Hashable], ...]]", key)
                cache = cast(
                    "dict[tuple[Grammar, tuple[tuple[str, Hashable], ...]], str | None]",
                    cache,
                )
            cache[key] = rendered
        return rendered

    def simplify(self) -> String | None:
        """Simplify the grammar.

        Attempts to reduce redundancy and optimize the grammar.

        Returns:
            String | None: Copy of the grammar, or None if resolved to empty.

        Examples:
            Non-empty strings remain unchanged

            >>> from grammatica.grammar import String
            >>> original = String("hello")
            >>> simplified = original.simplify()
            >>> original == simplified
            True
            >>> original is not simplified
            True

            Empty strings are simplified to :py:obj:`None`

            >>> from grammatica.grammar import String
            >>> g = String("")
            >>> g.simplify() is None
            True
        """
        if len(self.value) == 0:
            return None
        return String(self.value)

    @staticmethod
    def _escape(char: str) -> str:
        """Escape a character for use in a string literal.

        Args:
            char (str): Character to escape.

        Returns:
            str: Escaped character.
        """
        if char in ALWAYS_SAFE_CHARS:
            return char
        if char in CHAR_ESCAPE_MAP:
            return CHAR_ESCAPE_MAP[char]
        if char in STRING_LITERAL_ESCAPE_CHARS:
            return "\\" + char
        return escape_char(char)

    def attrs_dict(self) -> dict[str, Any]:
        """Return instance attributes of the grammar.

        Returns:
            dict[str, Any]: Dictionary of attribute names and values.
        """
        return {"value": self.value} | super().attrs_dict()

    def _members(self) -> tuple[tuple[str, Hashable], ...]:
        """Return hashable instance attributes of the grammar.

        Returns:
            tuple[tuple[str, Hashable], ...]: Tuple of attribute name and value tuples.
        """
        return (
            ("value", self.value),
            *super()._members(),
        )

    @override
    def as_string(self, indent: int | None = None) -> str:
        return super().as_string(indent=None)

    def copy(self, *, memo: dict[int, Any] | None = None) -> Self:
        """Create a copy of the grammar.

        Args:
            memo (dict[int, Any] | None, optional): Identity map to handle
                shared and circular references. Defaults to None.

        Returns:
            String: Copy of the grammar.
        """
        memo = memo or {}
        self_id = id(self)
        if self_id not in memo:
            cls: type[Self] = type(self)
            memo[self_id] = cls(value=self.value)
        return cast("Self", memo[self_id])


def merge_adjacent_string_grammars(subexprs: list[Grammar], n: int) -> int:
    """Merge adjacent String grammars in-place.

    Args:
        subexprs (list[Grammar]): Subexpressions to merge.
        n (int): Number of subexpressions.

    Returns:
        int: Number of subexpressions after merging.

    Examples:
        >>> from grammatica.grammar import String
        >>> from grammatica.grammar.string import merge_adjacent_string_grammars
        >>> subexprs = [String("a"), String("b"), String("c")]
        >>> n = merge_adjacent_string_grammars(subexprs, 3)
        >>> n
        1
        >>> subexprs[0]
        String(value='abc')
    """
    if n < 2:
        return n

    last_idx = -1
    for i in range(n - 1, -1, -1):
        s = subexprs[i]
        if is_string_grammar(s):
            if last_idx < 1:
                last_idx = i
            else:
                n -= 1
        else:
            if last_idx > 0:
                subexprs[i + 1] = String(
                    "".join(
                        s.value
                        for s in cast(
                            "list[String]",
                            subexprs[i + 1 : last_idx + 1],
                        )
                    )
                )
                del subexprs[i + 2 : last_idx + 1]
            last_idx = -1
    if last_idx > 0:
        subexprs[0] = String(
            "".join(
                s.value
                for s in cast(
                    "list[String]",
                    subexprs[0 : last_idx + 1],
                )
            )
        )
        del subexprs[1 : last_idx + 1]
    return n


def is_string_grammar(value: Any) -> TypeGuard[String]:  # noqa: D103
    return isinstance(value, String)
