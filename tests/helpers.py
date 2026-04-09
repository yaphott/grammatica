from __future__ import annotations

import sys
from typing import TYPE_CHECKING, cast

from grammatica.grammar.base import G, Grammar
from grammatica.grammar.group.base import GroupGrammar
from grammatica.utils import value_to_string

if sys.version_info >= (3, 11):
    from typing import Self
else:
    from typing_extensions import Self

if TYPE_CHECKING:
    from collections.abc import Sequence
    from typing import Any

    from grammatica.grammar.base import G2
    from grammatica.grammar.group.and_ import And
    from grammatica.grammar.group.or_ import Or


class NoOpGrammar(Grammar):
    def __init__(self) -> None:
        pass

    def render(self, **kwargs: Any) -> None:
        return None

    def simplify(self) -> None:
        return None

    def attrs_dict(self) -> dict[str, Any]:
        attrs: dict[str, Any] = super().attrs_dict()
        return attrs

    def copy(self, *, memo: dict[int, Any] | None = None) -> Self:
        memo = memo or {}
        self_id = id(self)
        if self_id not in memo:
            cls: type[Self] = type(self)
            memo[self_id] = cls()
        return cast("Self", memo[self_id])


class NoOpGrammarAlt(Grammar):
    def __init__(self) -> None:
        pass

    def render(self, **_kwargs: dict[str, Any]) -> str:
        return ""

    def simplify(self) -> Grammar | None:
        return None

    def attrs_dict(self) -> dict[str, Any]:
        attrs: dict[str, Any] = super().attrs_dict()
        return attrs

    def copy(self, *, memo: dict[int, Any] | None = None) -> Self:
        memo = memo or {}
        self_id = id(self)
        if self_id not in memo:
            cls: type[Self] = type(self)
            memo[self_id] = cls()
        return cast("Self", memo[self_id])


class NoOpGroupGrammar(GroupGrammar[G]):
    separator = " "

    def __init__(
        self,
        subexprs: Sequence[G],
        quantifier: int | tuple[int, int | None] = (1, 1),
    ) -> None:
        super().__init__(
            subexprs=subexprs,
            quantifier=quantifier,
        )

    @staticmethod
    def simplify_subexprs(
        original_subexprs: Sequence[Grammar],
        quantifier: tuple[int, int | None],
    ) -> Grammar | None:
        return None

    def needs_wrapped(self) -> bool:
        return False

    def attrs_dict(self) -> dict[str, Any]:
        attrs: dict[str, Any] = super().attrs_dict()
        return attrs

    def copy(self, *, memo: dict[int, Any] | None = None) -> Self:
        memo = memo or {}
        self_id = id(self)
        if self_id not in memo:
            cls: type[Self] = type(self)
            subexprs: list[G] = [subexpr.copy(memo=memo) for subexpr in self.subexprs]
            memo[self_id] = cls(subexprs=subexprs, quantifier=self.quantifier)
        return cast("Self", memo[self_id])


def fmt_result(result: Any, indent: int = 2) -> str:
    formatted: str
    try:
        formatted = value_to_string(result, indent=indent)
    except ValueError:
        formatted = repr(result)
    return formatted
