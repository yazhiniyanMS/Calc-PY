"""Converting results to display text.

The output of :func:`format_number` is always valid calculator input, so a
result can be recalled from history or memory and edited further.
"""

from __future__ import annotations

import math

MINUS = "\u2212"  # typographic minus sign, accepted by the lexer

#: Significant digits shown, in line with hardware scientific calculators.
DEFAULT_SIGNIFICANT_DIGITS = 12


def format_number(value: float, significant: int = DEFAULT_SIGNIFICANT_DIGITS) -> str:
    """Format *value* using up to *significant* significant digits.

    Values in ``[1e-4, 10**significant)`` are shown in positional notation
    with trailing zeros removed; everything else switches to scientific
    notation written as ``mantissaE±exponent`` (for example ``1.5E−7``).
    """
    if not math.isfinite(value):
        raise ValueError(f"cannot format non-finite value {value!r}")
    if value == 0:
        return "0"
    text = f"{value:.{significant}g}"
    if "e" in text:
        mantissa, exponent = text.split("e")
        if "." in mantissa:
            mantissa = mantissa.rstrip("0").rstrip(".")
        text = f"{mantissa}E{int(exponent)}"
    elif "." in text:
        text = text.rstrip("0").rstrip(".")
    if text in ("-0", "0"):
        return "0"
    return text.replace("-", MINUS)
