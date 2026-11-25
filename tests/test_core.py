import unittest

from mini_quoted_printable_header import encode_header, encode_word


class EncodeWordTests(unittest.TestCase):
    def test_empty_string(self):
        self.assertEqual(encode_word(""), "")

    def test_ascii_safe_characters_survive(self):
        self.assertEqual(encode_word("abcXYZ019"), "=?UTF-8?Q?abcXYZ019?=")

    def test_space_becomes_underscore(self):
        self.assertEqual(encode_word("a b"), "=?UTF-8?Q?a_b?=")

    def test_question_mark_is_escaped(self):
        # A bare ? would terminate the word early.
        self.assertEqual(encode_word("a?b"), "=?UTF-8?Q?a=3Fb?=")

    def test_underscore_is_escaped(self):
        # A bare _ would decode as a space, so it must be =5F.
        self.assertEqual(encode_word("a_b"), "=?UTF-8?Q?a=5Fb?=")

    def test_equals_is_escaped(self):
        self.assertEqual(encode_word("a=b"), "=?UTF-8?Q?a=3Db?=")

    def test_non_ascii_uses_utf8_bytes(self):
        # U+00E9 is C3 A9 in UTF-8.
        self.assertEqual(encode_word("\u00e9"), "=?UTF-8?Q?=C3=A9?=")

    def test_emoji_is_encoded_without_splitting(self):
        # U+1F600 is F0 9F 98 80.
        self.assertEqual(encode_word("\U0001F600"), "=?UTF-8?Q?=F0=9F=98=80?=")

    def test_long_input_is_split_into_words(self):
        text = "a" * 100
        encoded = encode_word(text)
        words = encoded.split(" ")
        self.assertGreater(len(words), 1)
        for word in words:
            self.assertLessEqual(len(word), 75)
            self.assertTrue(word.startswith("=?UTF-8?Q?"))
            self.assertTrue(word.endswith("?="))

    def test_long_non_ascii_input_round_trips_shape(self):
        # The split must not break a multi-byte character: every word must
        # contain a whole number of UTF-8 characters. We check by decoding each
        # word's body back through the Q rules and re-encoding.
        text = "\u00e9" * 60
        encoded = encode_word(text)
        for word in encoded.split(" "):
            body = word[len("=?UTF-8?Q?") : -len("?=")]
            raw = bytearray()
            i = 0
            while i < len(body):
                if body[i] == "_":
                    raw.append(0x20)
                    i += 1
                elif body[i] == "=":
                    raw.append(int(body[i + 1 : i + 3], 16))
                    i += 3
                else:
                    raw.append(ord(body[i]))
                    i += 1
            # Raises UnicodeDecodeError if a character was split.
            raw.decode("utf-8")


class EncodeHeaderTests(unittest.TestCase):
    def test_ascii_passthrough(self):
        self.assertEqual(encode_header("Hello, world"), "Hello, world")

    def test_empty_string(self):
        self.assertEqual(encode_header(""), "")

    def test_non_ascii_is_encoded(self):
        self.assertEqual(encode_header("caf\u00e9"), "=?UTF-8?Q?caf=C3=A9?=")

    def test_mixed_ascii_and_non_ascii(self):
        self.assertEqual(encode_header("a\u00e9b"), "=?UTF-8?Q?a=C3=A9b?=")


if __name__ == "__main__":
    unittest.main()
