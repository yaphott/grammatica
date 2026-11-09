#!/usr/bin/env python3
from __future__ import annotations

import argparse
import doctest
import inspect
import json
import logging
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, TypedDict

from scripts.helpers import iter_api_items

if TYPE_CHECKING:
    from typing import Literal


PROJECT_DIR: Path = Path(__file__).resolve().parent.parent
MODULE_NAME: str = "grammatica"

logger: logging.Logger = logging.getLogger(__name__)


@dataclass
class Args:
    prefix: str | None
    raise_on_error: bool
    output_format: Literal["text", "json"]
    verbosity: int


class ModuleResult(TypedDict):
    file: str
    n_failures: int
    n_tries: int
    referenced_sections: list[tuple[str, str | None]]
    public_apis: list[str]


def parse_args() -> Args:
    parser = argparse.ArgumentParser(formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument(
        "--prefix",
        type=str,
        default=None,
        metavar="PREFIX",
        help="Pattern for filtering which functions/methods to validate.",
    )
    parser.add_argument(
        "--raise-on-error",
        action="store_true",
        help="Raise an exception on the first error encountered.",
    )
    parser.add_argument(
        "--output-format",
        type=str,
        choices=["text", "json"],
        default="text",
        metavar="FORMAT",
        help="Format of the output report.",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="count",
        default=0,
        dest="verbosity",
        help="Increase logging verbosity (0-2).",
    )
    args = parser.parse_args()
    return Args(
        prefix=args.prefix,
        raise_on_error=args.raise_on_error,
        output_format=args.output_format,
        verbosity=args.verbosity,
    )


def validate_all(
    prefix: str | None,
    api_ref_dir: Path,
    *,
    raise_on_error: bool,
    verbose: bool,
) -> dict[str, ModuleResult]:
    """Execute and validate all docstring examples.

    Args:
        prefix (str | None): Prefix of object names to validate. If None, validate all objects.
        api_ref_dir (Path): Path to the reference API documentation.
        raise_on_error (bool): If True, raise an exception on the first error encountered.
            If False, ignore any errors that are encountered.
        verbose (bool): If True, enable verbose output. If False, disable verbose output.

    Returns:
        dict[str, ModuleResult]: Validation results for each module.
    """
    result: dict[str, ModuleResult] = {}
    for obj_name, obj, section, subsection in iter_api_items(api_ref_dir, MODULE_NAME):
        if prefix and not obj_name.startswith(prefix):
            continue

        module = inspect.getmodule(obj)
        if module is None:
            # logger.warning("Unable to determine module for %s", func_name)
            continue
        module_name = module.__name__

        if module_name not in result:
            src_file_path_str: str | None = inspect.getsourcefile(obj)
            if src_file_path_str is None:
                logger.warning("Unable to determine source filename for %r", obj_name)
                continue
            _src_file_path: Path = Path(src_file_path_str)
            rel_src_file_path: Path = _src_file_path.relative_to(PROJECT_DIR)
            logger.debug("Testing docstring for %r (located in %s)", obj_name, rel_src_file_path)
            n_failures: int
            n_tries: int
            n_failures, n_tries = doctest.testmod(
                m=module,
                verbose=verbose,
                name=module_name,
                optionflags=doctest.ELLIPSIS | doctest.NORMALIZE_WHITESPACE | doctest.DONT_ACCEPT_TRUE_FOR_1,
                raise_on_error=raise_on_error,
            )
            result[module_name] = {
                "file": str(rel_src_file_path),
                "n_failures": n_failures,
                "n_tries": n_tries,
                "referenced_sections": [],
                "public_apis": [],
            }

        section_key: tuple[str, str | None] = (section, subsection or None)
        if section_key not in result[module_name]["referenced_sections"]:
            result[module_name]["referenced_sections"].append(section_key)
        if obj_name not in result[module_name]["public_apis"]:
            result[module_name]["public_apis"].append(obj_name)

    return result


def main() -> None:
    args = parse_args()

    log_level: int
    if args.verbosity == 0:
        log_level = logging.ERROR
    elif args.verbosity == 1:
        log_level = logging.INFO
    else:
        log_level = logging.DEBUG
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    api_ref_dir = PROJECT_DIR / "docs" / "source" / "api_reference"
    if not api_ref_dir.is_dir():
        raise FileNotFoundError(f"API reference directory not found: {api_ref_dir}")

    result: dict[str, ModuleResult]
    try:
        result = validate_all(
            prefix=args.prefix,
            api_ref_dir=api_ref_dir,
            raise_on_error=args.raise_on_error,
            verbose=log_level <= logging.INFO,
        )
    except doctest.UnexpectedException as err:
        msg = f"DocTest raised an unexpected exception for {err.test.name}"
        if (err.test.filename is not None) and (err.test.lineno is not None):
            file_path = Path(err.test.filename).resolve()
            line_no = err.test.lineno + err.example.lineno + 1
            msg += f" at {file_path}:{line_no}"
        logger.error(msg, exc_info=err)
        print(msg)
        print("Error: " + str(err.exc_info[1]))
        sys.exit(1)
    except doctest.DocTestFailure as err:
        msg = f"DocTest failed for {err.test.name}"
        if (err.test.filename is not None) and (err.test.lineno is not None):
            file_path = Path(err.test.filename).resolve()
            line_no = err.test.lineno + err.example.lineno + 1
            msg += f" at {file_path}:{line_no}"
        logger.error(msg, exc_info=err)
        print(msg)
        print("Expected: " + err.example.want.removesuffix("\n"))
        print("Actual: " + err.got.removesuffix("\n"))
        sys.exit(1)

    if args.output_format == "json":
        print(json.dumps(result) + "\n", end="")
        sys.exit(0)

    for i, (module_name, res) in enumerate(result.items()):
        if i > 0:
            print()
        print(f"Module: {module_name}")
        print(f"  File: {res['file']}")
        print(f"  Doctests run: {res['n_tries']}")
        print(f"  Doctests failed: {res['n_failures']}")
        formatted_subsections: str = "\n".join(
            f"    - {section} / {subsection}" if subsection else f"    - {section}" for section, subsection in res["referenced_sections"]
        )
        print(f"  Referenced sections and subsections:\n{formatted_subsections}")
        formatted_public_apis: str = "\n".join(f"    - {api}" for api in res["public_apis"])
        print(f"  Public APIs tested:\n{formatted_public_apis}")
    sys.exit(0)


if __name__ == "__main__":
    main()
