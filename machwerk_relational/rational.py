"""Input policy for reproducible exact rational arithmetic."""
from fractions import Fraction


def rational(value):
    """Accept integers, exact rationals, decimal/fraction strings; not floats.

    Convert measured decimals from their original text to avoid importing
    binary floating-point representation artifacts. No units are inferred.
    """
    if isinstance(value, bool) or not isinstance(value, (int, str, Fraction)):
        raise ValueError("use int, Fraction or exact decimal/rational string")
    try:
        return Fraction(value)
    except (ValueError, ZeroDivisionError) as error:
        raise ValueError(f"invalid rational {value!r}") from error
