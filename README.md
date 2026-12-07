# mini-quoted-printable-header

Encodes non-ASCII text into RFC 2047 quoted-printable words for email header fields.

```python
from mini_quoted_printable_header import encode_header, encode_word

encode_header("Hello, world")
# 'Hello, world'

encode_header("caf\u00e9")
# '=?UTF-8?Q?caf=C3=A9?='

encode_word("a b")
# '=?UTF-8?Q?a_b?='
```

Only the Q encoding is implemented. The B (base64) encoding is equally valid
per RFC 2047, but Q keeps mostly-ASCII text readable in the raw header, which
is what you want when debugging a message by eye. The trade-off is that Q is
longer than base64 for text that is mostly non-ASCII, so a long non-ASCII
subject will produce more encoded words than a base64 encoder would.

A single encoded word is capped at 75 characters including the
`=?UTF-8?Q?` ... `?=` framing, as RFC 2047 requires. Longer input is split
into multiple words separated by a single space; adjacent encoded words are
glued back together by the decoder with the separating whitespace dropped, so
the original text is reconstructed exactly. Splitting happens on character
boundaries, never inside a UTF-8 byte sequence.

The awkward edge you will hit is the underscore. Inside a Q-encoded word a
literal `_` means a space, so a real underscore must be written as `=5F`.
This library does that for you, but if you hand-roll a Q word elsewhere,
remember that `a_b` and `a b` encode differently and only one of them is what
you meant. The `?` and `=` characters are likewise escaped, because they are
part of the word framing and the escape syntax respectively.

`encode_header` returns ASCII input unchanged and only calls `encode_word`
when the input contains a non-ASCII character. This matches what a mail user
agent does: plain ASCII headers stay greppable, and RFC 2047 is invoked only
when it has to be.

## Performance

The window keeps a bounded buffer, so `push` is constant time and memory does not
grow with the length of the stream. `peak` and `trough` are linear in the window
size, which is the trade that keeps `push` cheap.

## Limitations

Values are coerced to floats, so very large integers lose precision. If you need
exact integer aggregates over a window, this is the wrong tool.

