from __future__ import annotations

from typing import TYPE_CHECKING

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


class NoOpGrammarAlt(Grammar):
    def __init__(self):
        pass

    def render(self, **kwargs: Any):
        return None

    def simplify(self):
        return None

    def attrs_dict(self) -> dict[str, Any]:
        return {}


class NoOpGroupGrammar(GroupGrammar[G]):
    separator = " "

    def __init__(
        self,
        exprs: Sequence[G],
        quantifier: int | tuple[int, int | None] | None = None,
    ):
        super().__init__(
            subexprs=exprs,
            quantifier=quantifier if quantifier else (1, 1),
        )

    @staticmethod
    def simplify_subexprs(
        original_subexprs: Sequence[G],
        quantifier: tuple[int, int | None],
    ) -> Grammar | None:
        return None

    def needs_wrapped(self) -> bool:
        return False

    def attrs_dict(self) -> dict[str, Any]:  # pylint: disable=W0246
        return super().attrs_dict()


def fmt_result(result: Any, indent: int = 2) -> str:
    try:
        return value_to_string(result, indent=indent)
    except ValueError:
        return repr(result)
