from __future__ import annotations

import importlib
import inspect
import re
from enum import Enum, auto
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path
    from typing import Any, TextIO


CURRENT_MODULE_PATTERN: str = r"^[ \t]*\.\.[ \t]+currentmodule::[ \t]+(.+)[ \t]*$"
CURRENT_MODULE_RE: re.Pattern[str] = re.compile(CURRENT_MODULE_PATTERN)


class Position(Enum):
    AUTOSUMMARY = auto()
    ITEMS = auto()


def _load_object(name: str) -> Any:
    """Import an object using its full name.

    Args:
        name (str): Full name of the object to import (e.g., "module.submodule.Class.method").

    Returns:
        Any: Imported object.

    Raises:
        ImportError: If no module can be imported from the provided name.
    """
    for maxsplit in range(name.count(".") + 1):
        module_name, *func_parts = name.rsplit(".", maxsplit)
        try:
            obj = importlib.import_module(module_name)
        except ImportError:
            pass
        else:
            break
    else:
        raise ImportError(f"No module can be imported from {name!r}")
    print(f"Loaded module {module_name!r} for {name!r}")
    print(f"Function parts: {func_parts}")
    for part in func_parts:
        obj = getattr(obj, part)
    if callable(obj):
        obj = inspect.unwrap(obj)
    return obj


def _iter_api_items(fd: TextIO, module_name: str) -> Iterator[tuple[str, Any, str, str]]:
    """Extract information about all public API items.

    Args:
        fd (TextIO): File descriptor of the API documentation page containing the table of contents with all the public API.
        module_name (str): Name of the module to extract.

    Yields:
        tuple[str, Any, str, str]: Name of the object, the object itself, the section name, and the subsection name.
    """
    prev_line = current_section = current_subsection = ""
    position: Position | None = None
    for line in fd:
        line_stripped = line.strip()
        if len(line_stripped) == len(prev_line):
            if set(line_stripped) == set("-"):
                current_section = prev_line
                continue

            if set(line_stripped) == set("~"):
                current_subsection = prev_line
                continue

        if (m := CURRENT_MODULE_RE.match(line_stripped)) is not None:
            module_name = m.group(1)
            continue

        if line_stripped == ".. autosummary::":
            position = Position.AUTOSUMMARY
            continue

        if position == Position.AUTOSUMMARY:
            if line_stripped == "":
                position = Position.ITEMS
                continue

        if position == Position.ITEMS:
            if line_stripped == "":
                position = None
                continue

            func_name = f"{module_name}.{line_stripped}"
            func = _load_object(func_name)
            yield (
                func_name,
                func,
                current_section,
                current_subsection,
            )

        prev_line = line_stripped


def iter_api_items(api_ref_dir: Path, module_name: str) -> Iterator[tuple[str, Any, str, str]]:
    for p in api_ref_dir.rglob("*.rst"):
        with p.open(encoding="utf-8") as f:
            yield from _iter_api_items(f, module_name)
