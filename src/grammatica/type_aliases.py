"""Type aliases for components."""

from __future__ import annotations

import sys

if sys.version_info >= (3, 12):
    from typing import TypeAliasType
else:
    from typing_extensions import TypeAliasType

__all__ = [
    "PyScalar",
]

PyScalar = TypeAliasType("PyScalar", "None | bool | int | float | complex | str | bytes")
