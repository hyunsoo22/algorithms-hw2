import unittest

from src.hash_table import HashTable
from src.linear_probing_hash_table import LinearProbingHashTable
from src.shortener import Shortener


class ShortenerTests(unittest.TestCase):
    table_type = HashTable

    def test_repeated_url_returns_existing_code(self):
        shortener = Shortener(self.table_type)
        url = "https://example.com/article"

        code = shortener.shorten(url)

        self.assertEqual(code, "0")
        self.assertEqual(shortener.shorten(url), code)
        self.assertEqual(shortener.shorten("https://example.com/other"), "1")
        self.assertEqual(shortener.expand(code), url)

    def test_url_of_exactly_2048_characters_is_accepted(self):
        shortener = Shortener(self.table_type)
        prefix = "https://example.com/"
        url = prefix + "a" * (2048 - len(prefix))

        self.assertEqual(len(url), 2048)
        code = shortener.shorten(url)
        self.assertEqual(shortener.expand(code), url)

    def test_url_longer_than_2048_characters_raises_value_error(self):
        shortener = Shortener(self.table_type)
        prefix = "https://example.com/"
        url = prefix + "a" * (2049 - len(prefix))

        self.assertEqual(len(url), 2049)
        with self.assertRaises(ValueError):
            shortener.shorten(url)

        # A rejected URL must not consume the first sequential code.
        self.assertEqual(shortener.shorten("https://example.com/valid"), "0")

    def test_invalid_urls_raise_value_error_without_changing_state(self):
        shortener = Shortener(self.table_type)
        invalid_urls = (
            "",
            "example.com/path",
            "https://",
            "ftp://example.com/file",
            "https://example.com/has space",
            "https://example.com:99999/",
        )

        for url in invalid_urls:
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    shortener.shorten(url)

        self.assertEqual(shortener.shorten("https://example.com/valid"), "0")

    def test_expanding_unknown_code_raises_key_error(self):
        shortener = Shortener(self.table_type)

        with self.assertRaises(KeyError):
            shortener.expand("z")


class LinearProbingShortenerTests(ShortenerTests):
    table_type = LinearProbingHashTable


if __name__ == "__main__":
    unittest.main()
