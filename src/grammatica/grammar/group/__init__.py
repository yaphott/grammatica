"""Grammar classes and utility functions for handling grouped grammar expressions."""

from grammatica.grammar.group.and_ import (
    And,
    group_repeating_subexprs,
    merge_adjacent_default_and_grammars,
)
from grammatica.grammar.group.base import GroupGrammar
from grammatica.grammar.group.or_ import Or, merge_adjacent_default_or_grammars

__all__ = [
    "And",
    "GroupGrammar",
    "Or",
    "group_repeating_subexprs",
    "merge_adjacent_default_and_grammars",
    "merge_adjacent_default_or_grammars",
]
