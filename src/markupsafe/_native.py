"""Default HTML escape entity pairs. Order matters: ``&`` must be replaced
first to prevent double-escaping the ``&`` in subsequent entity
replacements."""
_ESCAPE_PAIRS: tuple[tuple[str, str], ...] = (
    ("&", "&amp;"),
    (">", "&gt;"),
    ("<", "&lt;"),
    ("'", "&apos;"),
    ('"', "&#34;"),
)

"""XML-standard escape pairs using named entities for quotes.
Some XML toolchains prefer ``&apos;`` and ``&quot;`` over numeric
character references."""
_XML_ESCAPE_PAIRS: tuple[tuple[str, str], ...] = (
    ("&", "&amp;"),
    (">", "&gt;"),
    ("<", "&lt;"),
    ("'", "&apos;"),
    ('"', "&quot;"),
)


def make_escape_inner(
    pairs: tuple[tuple[str, str], ...] = _ESCAPE_PAIRS,
) -> "callable":
    """Create an escape function that applies the given entity pair
    replacements in order.

    :param pairs: A tuple of ``(character, replacement)`` pairs.
    :return: A function that escapes a string using the given pairs.
    """

    def _escape(s: str, /) -> str:
        for char, replacement in pairs:
            s = s.replace(char, replacement)
        return s

    return _escape


def _escape_inner(s: str, /) -> str:
    """Default HTML escape using the standard entity pair table."""
    for char, replacement in _ESCAPE_PAIRS:
        s = s.replace(char, replacement)
    return s
