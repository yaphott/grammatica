"""Base component classes."""

from __future__ import annotations

import sys
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, TypedDict

from grammatica.utils import value_to_string

if sys.version_info >= (3, 11):
    from typing import Self, Unpack
else:
    from typing_extensions import Self, Unpack

if TYPE_CHECKING:
    from collections.abc import Hashable
    from typing import Any, TypeGuard


class EqualsCheckQuantifierKwargs(TypedDict, total=False):
    """Keyword arguments for equality checks that include quantifiers.

    Args:
        check_quantifier (bool, optional): Include the quantifier in the comparison.
    """

    check_quantifier: bool


class _UnusedComponentEqualsKwargs(EqualsCheckQuantifierKwargs, total=False):
    """Keyword arguments for component equality checks.

    Args:
        check_quantifier (bool, optional): Include the quantifier in the comparison.
    """


class Component(ABC):
    """Base class for components."""

    __slots__: tuple[str, ...] = ()

    def __init__(self) -> None:  # noqa: B027
        pass

    @abstractmethod
    def attrs_dict(self) -> dict[str, Any]:
        """Return instance attributes of the component.

        Returns:
            dict[str, Any]: Dictionary of attribute names and values.
        """
        return {}

    @abstractmethod
    def _members(self) -> tuple[tuple[str, Hashable], ...]:
        """Return hashable instance attributes of the component.

        Returns:
            tuple[tuple[str, Hashable], ...]: Tuple of attribute name and value tuples.
        """
        return ()

    @abstractmethod
    def copy(self, *, memo: dict[int, Any] | None = None) -> Self:
        """Create a copy of the component.

        Args:
            memo (dict[int, Any] | None, optional): Identity map to handle
                shared and circular references. Defaults to None.

        Returns:
            Component: Copy of the component.
        """
        raise NotImplementedError(f"copy not implemented for {type(self).__name__}")

    def __deepcopy__(self, memo: dict[int, Any]) -> Self:
        return self.copy(memo=memo)

    def as_string(self, indent: int | None = None) -> str:
        """Return a string representation of the component.

        Args:
            indent (int, optional): Number of spaces to indent each level. Defaults to None.

        Returns:
            str: String representation of the component.

        Raises:
            ValueError: If the attribute type is not supported.
        """
        attrs = self.attrs_dict()
        n = len(attrs)
        msg = f"{type(self).__name__}("
        for i, (name, value) in enumerate(attrs.items()):
            if indent is None:
                if i > 0:
                    msg += ", "
            else:
                if i > 0:
                    msg += ","
                msg += "\n" + (" " * indent)
            msg += f"{name}="
            if indent is None:
                msg += value_to_string(value, indent=indent)
            else:
                msg += value_to_string(value, indent=indent).replace(
                    "\n",
                    "\n" + (" " * indent),
                )
                if i == n - 1:
                    msg += "\n"
        msg += ")"
        return msg

    def __repr__(self) -> str:
        return self.__str__()

    def __str__(self) -> str:
        return self.as_string(indent=None)

    def equals(self, other: object, **_kwargs: Unpack[_UnusedComponentEqualsKwargs]) -> bool:
        """Check equality with another value.

        Args:
            other (Any): Value to compare against.

        Returns:
            bool: True if the values are equal, False otherwise.
        """
        if self is other:
            return True
        if not isinstance(other, type(self)):
            return False
        return self.attrs_dict() == other.attrs_dict()

    def __eq__(self, other: object) -> bool:
        return self.equals(other)

    def __hash__(self) -> int:
        return hash((type(self), self._members()))


def is_component(value: Component | Any) -> TypeGuard[Component]:  # noqa: D103
    return isinstance(value, Component)
