"""Encode non-ASCII text into RFC 2047 quoted-printable words for email headers.

Only the Q encoding of RFC 2047 is implemented. The B (base64) encoding is
valid too, but Q is friendlier to human eyes for mostly-ASCII strings and is
what most mail user agents reach for when the text is short.

A single encoded word is limited to 75 characters including the ``=?UTF-8?Q?...?=``
framing. Longer input is split into multiple words separated by a single space.
When the recipient decodes adjacent encoded words the separating whitespace is
discarded, so the original text is reconstructed exactly.
"""

from __future__ import annotations

import string

__all__ = ["encode_word", "encode_header"]

# Characters that survive unencoded inside a Q-encoded word. RFC 2047 says the
# printable ASCII range may be used, but ``?`` and ``_`` are special (the
# delimiter and the space substitute), and ``=`` introduces a hex escape, so
# all three must be encoded. The rest of the printable set is left alone so the
# output stays readable.
_SAFE = frozenset(string.ascii_letters + string.digits + "!*+-/")

# The framing around a single encoded word: ``=?UTF-8?Q?`` ... ``?=``.
_PREFIX = "=?UTF-8?Q?"
_SUFFIX = "?="
_OVERHEAD = len(_PREFIX) + len(_SUFFIX)
_MAX_WORD = 75
_MAX_TEXT = _MAX_WORD - _OVERHEAD


def _q_encode_byte(byte: int) -> str:
    """Return the Q encoding of a single byte as a string of one or three chars."""
    char = chr(byte)
    if byte < 128 and char in _SAFE:
        return char
    # Space becomes underscore inside a Q word; everything else that is not
    # safe becomes an =XX escape. Underscore itself is not in the safe set, so
    # a literal underscore is encoded as =5F and cannot be confused with a
    # space on decode.
    if byte == 0x20:
        return "_"
    return "=%02X" % byte


def encode_word(text: str) -> str:
    """Encode ``text`` as one or more RFC 2047 Q-encoded words.

    Returns a string that is safe to place in an unstructured header field.
    Empty input yields an empty string. Input that fits in a single word is
    returned as a single word; longer input is split on character boundaries so
    that no multi-byte UTF-8 sequence is broken across words.
    """
    if text == "":
        return ""

    # Encode each character independently first, then pack the resulting
    # fragments into words. Encoding per character (rather than per byte) keeps
    # multi-byte sequences intact, which matters because a Q word must decode
    # to valid UTF-8 on its own.
    fragments = [_encode_char(ch) for ch in text]

    words: list[str] = []
    current = ""
    for fragment in fragments:
        if len(current) + len(fragment) <= _MAX_TEXT:
            current += fragment
        else:
            words.append(current)
            current = fragment
    if current:
        words.append(current)

    return " ".join(_PREFIX + body + _SUFFIX for body in words)


def _encode_char(ch: str) -> str:
    """Q-encode a single character, preserving its UTF-8 byte sequence."""
    return "".join(_q_encode_byte(b) for b in ch.encode("utf-8"))


def encode_header(text: str) -> str:
    """Encode ``text`` for use as the value of an unstructured header field.

    ASCII-only input is returned unchanged. Anything else is passed through
    :func:`encode_word`. This mirrors what a mail user agent does: leave plain
    ASCII headers alone so they remain greppable, and only invoke RFC 2047 when
    it is actually needed.
    """
    try:
        text.encode("ascii")
    except UnicodeEncodeError:
        return encode_word(text)
    return text
