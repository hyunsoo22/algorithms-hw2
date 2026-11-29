"""Base-62 conversion using digits, lowercase letters, then uppercase letters."""

_ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
_BASE = len(_ALPHABET)
_VALUES = {character: value for value, character in enumerate(_ALPHABET)}


def encode(n: int) -> str:
    """Return the base-62 representation of a non-negative integer."""
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("n must be an integer")
    if n < 0:
        raise ValueError("n must be non-negative")
    if n == 0:
        return "0"

    encoded = []
    while n:
        n, remainder = divmod(n, _BASE)
        encoded.append(_ALPHABET[remainder])
    return "".join(reversed(encoded))


def decode(s: str) -> int:
    """Return the integer represented by a non-empty base-62 string."""
    if not isinstance(s, str):
        raise TypeError("s must be a string")
    if not s:
        raise ValueError("s must not be empty")

    value = 0
    for character in s:
        try:
            digit = _VALUES[character]
        except KeyError:
            raise ValueError(f"invalid base-62 character: {character!r}") from None
        value = value * _BASE + digit
    return value