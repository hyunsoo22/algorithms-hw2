import unittest

from src.hash_table import HashTable


def _horner_hash(key, capacity):
    value = 0
    for character in key:
        value = (value * 31 + ord(character)) % capacity
    return value


class HashTableTests(unittest.TestCase):
    def test_colliding_keys_can_both_be_retrieved(self):
        first_key = "url-0"
        second_key = "url-8"
        self.assertNotEqual(first_key, second_key)
        self.assertEqual(_horner_hash(first_key, 8), _horner_hash(second_key, 8))

        table = HashTable()
        table.put(first_key, "first value")
        table.put(second_key, "second value")

        self.assertEqual(table.get(first_key), "first value")
        self.assertEqual(table.get(second_key), "second value")

    def test_missing_key_raises_key_error(self):
        table = HashTable()

        with self.assertRaises(KeyError):
            table.get("missing")

    def test_resize_can_be_disabled_without_changing_probe_counts(self):
        table = HashTable(capacity=8, max_load=None)
        first_key = "url-0"
        second_key = "url-8"
        table.put(first_key, "first value")
        table.put(second_key, "second value")

        self.assertEqual(table.capacity, 8)
        self.assertEqual(table.get(first_key), "first value")
        self.assertEqual(table.probe_count(second_key), 1)
        self.assertEqual(table.probe_count(first_key), 2)
        self.assertEqual(table.probe_count("missing"), 0)

    def test_resize_after_load_factor_exceeds_three_quarters(self):
        table = HashTable()
        self.assertEqual(table.capacity, 8)

        for index in range(6):
            table.put(f"key-{index}", index)
        self.assertEqual(table.capacity, 8)

        # Updating an existing key must not increase the item count.
        table.put("key-0", "updated")
        self.assertEqual(table.capacity, 8)

        table.put("key-6", 6)
        self.assertEqual(table.capacity, 16)
        self.assertEqual(table.get("key-0"), "updated")
        for index in range(1, 7):
            self.assertEqual(table.get(f"key-{index}"), index)


if __name__ == "__main__":
    unittest.main()
