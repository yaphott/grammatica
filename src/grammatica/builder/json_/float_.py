"""Classes and utilities for compositions that construct a grammar to match a JSON float.

RFC8259 defines a JSON number as:
    number = [ minus ] int [ frac ] [ exp ]
    decimal-point = %x2E       ; .
    digit1-9 = %x31-39         ; 1-9
    e = %x65 / %x45            ; e E
    exp = e [ minus / plus ] 1*DIGIT
    frac = decimal-point 1*DIGIT
    int = zero / ( digit1-9 *DIGIT )
    minus = %x2D               ; -
    plus = %x2B                ; +
    zero = %x30                ; 0

Note: JSON does not natively support NaN, Infinity, or -Infinity.
"""

from __future__ import annotations

import decimal
import sys
from typing import TYPE_CHECKING, cast

from grammatica.builder.json_.base import JSONComposition
from grammatica.grammar.char_range import CharRange
from grammatica.grammar.group.and_ import And
from grammatica.grammar.group.or_ import Or
from grammatica.grammar.string import String

if sys.version_info >= (3, 11):
    from typing import Self
else:
    from typing_extensions import Self

if TYPE_CHECKING:
    from collections.abc import Hashable, Sequence
    from typing import Any, Literal


class JSONFloatLiteral(JSONComposition):
    r"""Composition that constructs a grammar to match a JSON float literal.

    Args:
        value (Decimal | float | str): Float value to match.
        precision (int): Maximum number of fractional digits to include in representations.
        format_ (Literal["decimal", "exponent", "both", "auto"]): Notation format to match. Defaults to "decimal".
            - ``"decimal"``: Only match decimal notation (e.g. ``"1.25"``).
            - ``"exponent"``: Only match scientific notation (e.g. ``"1.25e0"``).
            - ``"both"``: Match either decimal or scientific notation.
            - ``"auto"``: Automatically select decimal or scientific notation based on the value and exponent thresholds.
        trailing_zeros (bool): Pad the fractional part with trailing zeros up to the specified precision. Defaults to False.
        exponent_char (Sequence[str]): Exponent characters to match. Defaults to ("e",).
        exponent_sign (Literal["always", "negative_only", "both"]): When to include a sign in exponents. Defaults to "negative_only".
            - ``"always"``: Always include ``+`` for positive exponents (e.g. ``"1e+10"``).
            - ``"negative_only"``: Only include sign for negative exponents (e.g. ``"1e10"`` and ``"1e-10"``).
            - ``"both"``: Match with or without ``+`` for positive exponents (e.g. ``"1e10"`` and ``"1e+10"``).
        min_exponent_digits (int): Minimum number of digits in the exponent part.
            For example, 1 for "e2", 2 for "e02", 3 for "e002". Defaults to 1.
        integer_format (Literal["with_decimal", "without_decimal", "both"]):
            Format for whole number values. Defaults to "with_decimal".
            - ``"with_decimal"``: Match with decimal point (e.g. ``"1.0"``).
            - ``"without_decimal"``: Match without decimal point (e.g. ``"1"``).
            - ``"both"``: Match with or without decimal point (e.g. ``"1"`` and ``"1.0"``).
        exponent_threshold_lower (int | None): For "auto" format, use exponent notation
            if \|value\| < 10^-n. None to disable. Defaults to None.
        exponent_threshold_upper (int | None): For "auto" format, use exponent notation
            if \|value\| >= 10^n. None to disable. Defaults to None.
    """

    __slots__: tuple[str, ...] = (
        "_value",
        "exponent_char",
        "exponent_sign",
        "exponent_threshold_lower",
        "exponent_threshold_upper",
        "format_",
        "integer_format",
        "min_exponent_digits",
        "precision",
        "trailing_zeros",
    )

    def __init__(
        self,
        value: decimal.Decimal | float | str,
        *,
        precision: int = 17,
        format_: Literal["decimal", "exponent", "both", "auto"] = "decimal",
        trailing_zeros: bool = False,
        exponent_char: Sequence[str] = ("e",),
        exponent_sign: Literal["always", "negative_only", "both"] = "negative_only",
        min_exponent_digits: int = 1,
        integer_format: Literal["with_decimal", "without_decimal", "both"] = "with_decimal",
        exponent_threshold_lower: int | None = None,
        exponent_threshold_upper: int | None = None,
    ) -> None:
        super().__init__()

        self._value: decimal.Decimal = coerce_to_decimal(value)

        self.precision: int = precision
        """Maximum number of fractional digits to include in representations."""
        self.format_: Literal["decimal", "exponent", "both", "auto"] = format_
        """Notation formats to match."""
        self.trailing_zeros: bool = trailing_zeros
        """Pad with trailing zeros."""
        self.exponent_char: tuple[str, ...] = tuple(exponent_char)
        """Exponent characters to match."""
        self.exponent_sign: Literal["always", "negative_only", "both"] = exponent_sign
        """When to include a sign in exponents."""
        self.min_exponent_digits: int = min_exponent_digits
        """Minimum number of digits in the exponent part."""
        self.integer_format: Literal["with_decimal", "without_decimal", "both"] = (
            integer_format
        )
        """Format for whole number values."""
        self.exponent_threshold_lower: int | None = exponent_threshold_lower
        r"""For "auto" format, use exponent notation if \|value\| < 10^-n. None to disable."""
        self.exponent_threshold_upper: int | None = exponent_threshold_upper
        r"""For "auto" format, use exponent notation if \|value\| >= 10^n. None to disable."""

    @property
    def value(self) -> decimal.Decimal:
        """decimal.Decimal: Float value to match."""
        return self._value

    @value.setter
    def value(self, value: decimal.Decimal | float | str) -> None:
        self._value = coerce_to_decimal(value)

    def attrs_dict(self) -> dict[str, Any]:
        """Return instance attributes of the composition.

        Returns:
            dict[str, Any]: Dictionary of attribute names and values.
        """
        return {
            "value": self.value,
            "precision": self.precision,
            "format_": self.format_,
            "trailing_zeros": self.trailing_zeros,
            "exponent_char": self.exponent_char,
            "exponent_sign": self.exponent_sign,
            "min_exponent_digits": self.min_exponent_digits,
            "integer_format": self.integer_format,
            "exponent_threshold_lower": self.exponent_threshold_lower,
            "exponent_threshold_upper": self.exponent_threshold_upper,
        } | super().attrs_dict()

    def _members(self) -> tuple[tuple[str, Hashable], ...]:
        """Return hashable instance attributes of the composition.

        Returns:
            tuple[tuple[str, Hashable], ...]: Tuple of attribute name and value tuples.
        """
        return (
            ("value", self.value),
            ("precision", self.precision),
            ("format_", self.format_),
            ("trailing_zeros", self.trailing_zeros),
            ("exponent_char", self.exponent_char),
            ("exponent_sign", self.exponent_sign),
            ("min_exponent_digits", self.min_exponent_digits),
            ("integer_format", self.integer_format),
            ("exponent_threshold_lower", self.exponent_threshold_lower),
            ("exponent_threshold_upper", self.exponent_threshold_upper),
            *super()._members(),
        )

    def _decimal_representations(
        self,
        decimal_value: decimal.Decimal,
    ) -> tuple[list[String | And[String | And[String]]], int]:
        """Generate all valid decimal notation representation grammars.

        Args:
            decimal_value (decimal.Decimal): Value to represent in decimal notation.

        Returns:
            tuple[list[String | And[String | And[String]]], int]: Valid decimal string representation grammars and count of representations.
        """
        results: list[String | And[String | And[String]]] = []
        n = 0

        if decimal_value == 0:
            match self.integer_format:
                case "both":
                    if self.trailing_zeros:
                        results.append(
                            And(
                                [
                                    String("0"),
                                    And(
                                        [
                                            String("." + ("0" * self.precision)),
                                        ],
                                    ),
                                ],
                                quantifier=(0, 1),
                            )
                        )
                    else:
                        results.append(
                            And(
                                [
                                    String("0"),
                                    And(
                                        [
                                            String(".0"),
                                        ],
                                        quantifier=(0, 1),
                                    ),
                                ],
                                quantifier=(0, 1),
                            )
                        )
                case "with_decimal":
                    if self.trailing_zeros:
                        zeros = "0" * self.precision
                        results.append(String(f"0.{zeros}"))
                    else:
                        results.append(String("0.0"))
                case "without_decimal":
                    results.append(String("0"))
                case _:
                    # assert_never(self.integer_format)
                    raise ValueError(f"Invalid integer_format value: {self.integer_format!r}")
            n += 1
            return results, n

        int_part, frac_part = decimal_to_str_parts(
            decimal_value,
            precision=self.precision,
            trailing_zeros=self.trailing_zeros,
        )
        is_whole = all(c == "0" for c in frac_part)
        if is_whole:
            match self.integer_format:
                case "both":
                    frac_subexpr: String
                    if self.trailing_zeros:
                        frac_subexpr = String("." + frac_part)
                    else:
                        frac_subexpr = String(".0")
                    results.append(
                        And(
                            [
                                String(int_part),
                                And([frac_subexpr], quantifier=(0, 1)),
                            ],
                        )
                    )
                case "with_decimal":
                    if self.trailing_zeros:
                        results.append(String(int_part + "." + frac_part))
                    else:
                        results.append(String(int_part + ".0"))
                case "without_decimal":
                    results.append(String(int_part))
                case _:
                    raise ValueError(f"Invalid integer_format value: {self.integer_format!r}")
        else:
            results.append(String(int_part + "." + frac_part))
        n += 1
        return results, n

    def _exponent_representations(
        self,
        decimal_value: decimal.Decimal,
    ) -> tuple[
        list[String | CharRange | And[String] | Or[String]],
        int,
    ]:
        """Generate all valid scientific notation representations.

        Args:
            decimal_value (decimal.Decimal): Value to represent in exponent notation.

        Returns:
            tuple[list[String | CharRange | And[String] | Or[String]], int]:
                Valid scientific notation string representation grammars and count.
        """
        subexprs: list[String | CharRange | And[String] | Or[String]] = []
        n = 0

        if decimal_value == 0:
            num_zeros = self.precision - 1
            if self.trailing_zeros and (num_zeros > 0):
                zeros = "0" * num_zeros
                subexprs.append(String(f"0.{zeros}"))
            else:
                subexprs.append(String("0"))
            n += 1

            if len(self.exponent_char) == 1:
                subexprs.append(String(self.exponent_char[0]))
            elif all(len(exp_char) == 1 for exp_char in self.exponent_char):
                subexprs.append(CharRange.from_chars(self.exponent_char))
            else:
                subexprs.append(Or([String(exp_char) for exp_char in self.exponent_char]))
            n += 1

            if self.exponent_sign == "always":
                subexprs.append(String("+"))
                n += 1
            elif self.exponent_sign == "both":
                subexprs.append(And([String("+")], quantifier=(0, 1)))
                n += 1
            elif self.exponent_sign == "negative_only":
                pass
            else:
                raise ValueError(f"Invalid exponent_sign value: {self.exponent_sign!r}")

            exp_zero = "0".zfill(self.min_exponent_digits)
            subexprs.append(String(exp_zero))
            n += 1
        else:
            subexprs, n = decimal_to_exponent_grammars(
                value=decimal_value,
                precision=self.precision,
                trailing_zeros=self.trailing_zeros,
                exponent_char=self.exponent_char,
                exponent_sign=self.exponent_sign,
                min_exponent_digits=self.min_exponent_digits,
            )
        return subexprs, n

    def _should_use_exponent(self, decimal_value: decimal.Decimal) -> bool:
        """Determine if exponent notation should be used based on thresholds.

        Args:
            decimal_value(decimal.Decimal): Value to evaluate against thresholds.

        Returns:
            True if exponent notation should be used, False for decimal notation.
        """
        if decimal_value == 0:
            return False
        abs_value = abs(decimal_value)
        if self.exponent_threshold_lower is not None:
            thresh = decimal.Decimal(10) ** (-self.exponent_threshold_lower)
            if abs_value < thresh:
                return True
        if self.exponent_threshold_upper is not None:
            thresh = decimal.Decimal(10) ** self.exponent_threshold_upper
            if abs_value >= thresh:
                return True
        return False

    def grammar(
        self,
    ) -> (
        String
        | CharRange
        | And[String]
        | And[String | And[String]]
        | Or[String]
        | Or[String | CharRange | And[String] | And[String | And[String]] | Or[String]]
    ):
        """Construct a grammar for the composition.

        Returns:
            String | CharRange | And[String] | And[String | And[String]] | Or[String] | Or[String | CharRange | And[String] | And[String | And[String]] | Or[String]]:
                Grammar that matches the float literal.

        Raises:
            ValueError: If precision is not positive.
            ValueError: If min_exponent_digits is not positive.

        Examples:
            >>> from grammatica.builder.json_ import JSONFloatLiteral
            >>> comp = JSONFloatLiteral(1.25)
            >>> g = comp.grammar()
            >>> g
            String(value='1.25')
        """
        if self.precision < 1:
            raise ValueError(f"precision must be positive: {self.precision!r}")
        if self.min_exponent_digits < 1:
            raise ValueError(
                f"min_exponent_digits must be positive: {self.min_exponent_digits!r}"
            )
        resolved_format: Literal["decimal", "exponent", "both"]
        if self.format_ == "auto":
            resolved_format = (
                "exponent" if self._should_use_exponent(self._value) else "decimal"
            )
        else:
            resolved_format = self.format_
        subexprs: list[
            String | CharRange | And[String] | And[String | And[String]] | Or[String]
        ] = []
        n = 0
        if self._value.is_signed():
            subexprs.append(String("-"))
            n += 1
        if resolved_format in ("decimal", "both"):
            dec_reprs, dec_reprs_n = self._decimal_representations(self._value)
            subexprs.extend(dec_reprs)
            n += dec_reprs_n
        if resolved_format in ("exponent", "both"):
            exp_reprs, exp_reprs_n = self._exponent_representations(self._value)
            subexprs.extend(exp_reprs)
            n += exp_reprs_n
        if n == 1:
            return subexprs[0]
        return Or(subexprs)

    def copy(self, *, memo: dict[int, Any] | None = None) -> Self:
        """Create a copy of the composition.

        Args:
            memo (dict[int, Any] | None, optional): Identity map to handle
                shared and circular references. Defaults to None.

        Returns:
            JSONFloatLiteral: Copy of the composition.
        """
        memo = memo or {}
        self_id = id(self)
        if self_id not in memo:
            cls: type[Self] = type(self)
            memo[self_id] = cls(
                value=self._value,
                precision=self.precision,
                format_=self.format_,
                trailing_zeros=self.trailing_zeros,
                exponent_char=self.exponent_char,
                exponent_sign=self.exponent_sign,
                min_exponent_digits=self.min_exponent_digits,
                integer_format=self.integer_format,
                exponent_threshold_lower=self.exponent_threshold_lower,
                exponent_threshold_upper=self.exponent_threshold_upper,
            )
        return cast("Self", memo[self_id])


def coerce_to_decimal(value: decimal.Decimal | float | str) -> decimal.Decimal:
    """Coerce a float-like value to Decimal.

    Args:
        value (decimal.Decimal | float | str): Value to coerce.

    Returns:
        decimal.Decimal: Value coerced to Decimal.

    Raises:
        ValueError: If the value is NaN or Infinity (not valid JSON).
        InvalidOperation: If the string value cannot be parsed as Decimal.
        TypeError: If the type of the value is unsupported.
    """
    if isinstance(value, decimal.Decimal):
        decimal_value = value
    elif isinstance(value, float):
        decimal_value = decimal.Decimal(str(value))
    elif isinstance(value, str):
        try:
            decimal_value = decimal.Decimal(value)
        except decimal.InvalidOperation as err:
            raise ValueError(f"Invalid string for Decimal conversion: {value}") from err
    else:
        raise TypeError(f"Unsupported type: {type(value).__name__!r}")
    return decimal_value


def decimal_to_str_parts(
    value: decimal.Decimal,
    *,
    precision: int,
    trailing_zeros: bool,
) -> tuple[str, str]:
    """Convert a Decimal to its string components.

    Args:
        value (decimal.Decimal): Value to convert (must not be NaN, Inf, or zero).
        precision (int): Maximum number of fractional digits.
        trailing_zeros (bool): Preserve trailing zeros.

    Returns:
        tuple[str, str]: Integer part and fractional part.
    """
    assert value != 0

    abs_value = abs(value)
    value_str = str(abs_value)
    if ("E" in value_str) or ("e" in value_str):
        # Scientific notation (e.g. "1E+10" or "1E-10")
        abs_value = abs_value.normalize()
        _sign, digits, exp = abs_value.as_tuple()
        exp = cast("int", exp)
        if exp >= 0:
            # Integer value with positive exponent
            int_part = "".join(str(d) for d in digits) + ("0" * exp)
            frac_part = ("0" * precision) if trailing_zeros else "0"
        else:
            # Has fractional part
            digit_str = ""
            digit_str_n = 0
            for d in digits:
                digit_str += str(d)
                digit_str_n += 1
            exp_abs = abs(exp)
            if exp_abs >= digit_str_n:
                # All digits are fractional, need leading zeros
                int_part = "0"
                frac_part = "0" * (exp_abs - digit_str_n) + digit_str
            else:
                # Split digits into integer and fractional parts
                split_point = digit_str_n - exp_abs
                int_part = digit_str[:split_point] or "0"
                frac_part = digit_str[split_point:]
            frac_part_n = len(frac_part)
            # Handle precision and trailing zeros
            if trailing_zeros:
                if frac_part_n < precision:
                    frac_part = frac_part + ("0" * (precision - frac_part_n))
                elif frac_part_n > precision:
                    frac_part = frac_part[:precision]
            else:
                if frac_part_n > precision:
                    frac_part = frac_part[:precision]
                frac_part = frac_part.rstrip("0") or "0"
    elif "." in value_str:
        # Decimal notation with fractional part (e.g. "1.25")
        int_part, frac_part = value_str.split(".", maxsplit=1)
        frac_part_n = len(frac_part)
        # Handle precision and trailing zeros
        if trailing_zeros:
            if frac_part_n < precision:
                frac_part = frac_part + ("0" * (precision - frac_part_n))
            elif frac_part_n > precision:
                frac_part = frac_part[:precision]
        else:
            if frac_part_n > precision:
                frac_part = frac_part[:precision]
            frac_part = frac_part.rstrip("0") or "0"
    else:
        # Integer value (no decimal point)
        int_part = value_str
        frac_part = "0" * precision if trailing_zeros else "0"
    return int_part, frac_part


def decimal_to_exponent_grammars(
    value: decimal.Decimal,
    *,
    precision: int,
    trailing_zeros: bool,
    exponent_char: Sequence[str],
    exponent_sign: Literal["always", "negative_only", "both"],
    min_exponent_digits: int = 1,
) -> tuple[
    list[String | CharRange | And[String] | Or[String]],
    int,
]:
    """Convert a real non-zero Decimal to its scientific notation representation grammars.

    Args:
        value (decimal.Decimal): Non-zero value to convert (must not be NaN, Inf, or zero).
        precision (int): Number of significant digits in mantissa.
        trailing_zeros (bool): If True, preserve trailing zeros in mantissa. If False,
            exclude trailing zeros in the mantissa.
        exponent_char (Sequence[str]): Characters to use for exponent (e.g. "e", "E", "eE").
        exponent_sign (Literal["always", "negative_only", "both"]): When to include sign in exponent.
        min_exponent_digits (int): Minimum number of digits in exponent part.
            Use 1 for "e2", 2 for "e02", 3 for "e002". Defaults to 1.

    Returns:
        tuple[list[String | CharRange | And[String] | Or[String]], int]:
            Valid scientific notation representation grammars and count of representations.
    """
    assert value != 0
    abs_value = abs(value)

    _sign, digits, exp = abs_value.normalize().as_tuple()
    exp = cast("int", exp)

    sign_prefix: str = "-" if value.is_signed() else ""
    num_digits: int = len(digits)
    exponent: int = exp + num_digits - 1

    mantissa_str: str
    if num_digits <= precision:
        has_multiple_digits: bool
        if num_digits == 1:
            mantissa_str = str(digits[0])
            has_multiple_digits = False
        else:
            mantissa_str = str(digits[0]) + "." + "".join(map(str, digits[1:]))
            has_multiple_digits = True
        if trailing_zeros and (num_digits < precision):
            if has_multiple_digits:
                mantissa_str += "0" * (precision - num_digits)
            else:
                mantissa_str += "." + ("0" * (precision - 1))
    else:
        mantissa_str = str(digits[0]) + "." + "".join(map(str, digits[1:precision]))
    mantissa_with_sign: str = f"{sign_prefix}{mantissa_str}"

    exp_sign_str: str
    optional_plus: bool
    if exponent < 0:
        exp_sign_str = "-"
        optional_plus = False
    elif exponent_sign == "always":
        exp_sign_str = "+"
        optional_plus = False
    elif exponent_sign == "negative_only":
        exp_sign_str = ""
        optional_plus = False
    elif exponent_sign == "both":
        exp_sign_str = ""
        optional_plus = True
    else:
        raise ValueError(f"Invalid exponent_sign value: {exponent_sign!r}")
    exp_abs = abs(exponent)
    exp_digits = str(exp_abs).zfill(min_exponent_digits)
    exp_suffix = f"{exp_sign_str}{exp_digits}"

    subexprs: list[String | CharRange | And[String] | Or[String]] = []
    n: int = 0
    if len(exponent_char) > 1:
        exponent_grammar: CharRange | Or[String]
        if all(len(c) == 1 for c in exponent_char):
            exponent_grammar = CharRange.from_chars(exponent_char)
        else:
            exponent_grammar = Or([String(c) for c in exponent_char])
        subexprs.extend([String(mantissa_with_sign), exponent_grammar])
        n += 2
        if optional_plus:
            subexprs.append(And([String("+")], quantifier=(0, 1)))
            n += 1
        subexprs.append(String(exp_suffix))
        n += 1
    else:
        single_exp_char = exponent_char[0]
        if optional_plus:
            subexprs.extend(
                [
                    String(f"{mantissa_with_sign}{single_exp_char}"),
                    And([String("+")], quantifier=(0, 1)),
                    String(exp_suffix),
                ]
            )
            n += 3
        else:
            subexprs.append(String(f"{mantissa_with_sign}{single_exp_char}{exp_suffix}"))
            n += 1
    return subexprs, n
