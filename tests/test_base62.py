import unittest

from src.base62 import decode, encode


class Base62Tests(unittest.TestCase):
    def test_encode_zero(self):
        self.assertEqual(encode(0), "0")

    def test_encode_uses_digit_lowercase_uppercase_order(self):
        self.assertEqual(encode(9), "9")
        self.assertEqual(encode(10), "a")
        self.assertEqual(encode(35), "z")
        self.assertEqual(encode(36), "A")
        self.assertEqual(encode(61), "Z")
        self.assertEqual(encode(62), "10")

    def test_decode_uses_digit_lowercase_uppercase_order(self):
        self.assertEqual(decode("9"), 9)
        self.assertEqual(decode("a"), 10)
        self.assertEqual(decode("z"), 35)
        self.assertEqual(decode("A"), 36)
        self.assertEqual(decode("Z"), 61)
        self.assertEqual(decode("10"), 62)

    def test_encode_and_decode_round_trip(self):
        values = [0, 1, 61, 62, 63, 3843, 3844, 10**30]
        for value in values:
            with self.subTest(value=value):
                self.assertEqual(decode(encode(value)), value)

    def test_encode_rejects_negative_and_non_integer_values(self):
        with self.assertRaises(ValueError):
            encode(-1)
        with self.assertRaises(TypeError):
            encode(1.5)

    def test_decode_rejects_empty_or_invalid_strings(self):
        for value in ("", "a?", "-1"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    decode(value)

    def test_decode_rejects_non_string_values(self):
        with self.assertRaises(TypeError):
            decode(62)


if __name__ == "__main__":
    unittest.main()
