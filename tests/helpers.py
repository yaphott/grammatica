from __future__ import annotations

from typing import TYPE_CHECKING, cast

from grammatica.grammar import Grammar
from grammatica.grammar.group import G, GroupGrammar
from grammatica.utils import value_to_string

if TYPE_CHECKING:
    from collections.abc import Sequence
    from typing import Any


class NoOpGrammar(Grammar):
    def __init__(self):
        pass

    def render(self, **kwargs: Any):
        return None

    def simplify(self):
        return None

    def attrs_dict(self) -> dict[str, Any]:
        return {}

    def copy(self) -> NoOpGrammar:
        return NoOpGrammar()


class NoOpGrammarAlt(Grammar):
    def __init__(self):
        pass

    def render(self, **kwargs: Any):
        return None

    def simplify(self):
        return None

    def attrs_dict(self) -> dict[str, Any]:
        return {}

    def copy(self) -> NoOpGrammarAlt:
        return NoOpGrammarAlt()


class NoOpGroupGrammar(GroupGrammar[G]):
    separator = " "

    def __init__(
        self,
        subexprs: Sequence[G],
        quantifier: int | tuple[int, int | None] = (1, 1),
    ):
        super().__init__(
            subexprs=subexprs,
            quantifier=quantifier,
        )

    @classmethod
    def simplify_subexprs(
        cls,
        original_subexprs: Sequence[Grammar],
        quantifier: tuple[int, int | None],
    ) -> Grammar | None:
        return None

    def needs_wrapped(self) -> bool:
        return False

    def attrs_dict(self) -> dict[str, Any]:  # pylint: disable=W0246
        return super().attrs_dict()

    def copy(self) -> NoOpGroupGrammar[G]:
        subexprs = cast(list[G], [subexpr.copy() for subexpr in self.subexprs])
        return NoOpGroupGrammar(subexprs=subexprs, quantifier=self.quantifier)


def fmt_result(result: Any, indent: int = 2) -> str:
    try:
        return value_to_string(result, indent=indent)
    except ValueError:
        return repr(result)
