import unittest

from src.hash_table import HashTable
from src.linear_probing_hash_table import LinearProbingHashTable


def _horner_hash(key, capacity):
    value = 0
    for character in key:
        value = (value * 31 + ord(character)) % capacity
    return value


class HashTableTests(unittest.TestCase):
    table_type = HashTable

    def test_colliding_keys_can_both_be_retrieved(self):
        first_key = "url-0"
        second_key = "url-8"
        self.assertNotEqual(first_key, second_key)
        self.assertEqual(_horner_hash(first_key, 8), _horner_hash(second_key, 8))

        table = self.table_type()
        table.put(first_key, "first value")
        table.put(second_key, "second value")

        self.assertEqual(table.get(first_key), "first value")
        self.assertEqual(table.get(second_key), "second value")

    def test_missing_key_raises_key_error(self):
        table = self.table_type()

        with self.assertRaises(KeyError):
            table.get("missing")

    def test_resize_can_be_disabled_and_retains_entries(self):
        table = self.table_type(capacity=8, max_load=None)
        first_key = "url-0"
        second_key = "url-8"
        table.put(first_key, "first value")
        table.put(second_key, "second value")

        self.assertEqual(table.capacity, 8)
        self.assertEqual(table.get(first_key), "first value")
        self.assertEqual(table.get(second_key), "second value")
        self.assertEqual(len(table), 2)

    def test_resize_after_load_factor_exceeds_three_quarters(self):
        table = self.table_type()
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


class ChainingProbeCountTests(unittest.TestCase):
    def test_probe_count_counts_compared_nodes(self):
        table = HashTable(capacity=8, max_load=None)
        first_key = "url-0"
        second_key = "url-8"
        table.put(first_key, "first value")
        table.put(second_key, "second value")

        self.assertEqual(table.probe_count(second_key), 1)
        self.assertEqual(table.probe_count(first_key), 2)
        self.assertEqual(table.probe_count("missing"), 0)


class LinearProbingHashTableTests(HashTableTests):
    table_type = LinearProbingHashTable

    def test_probe_wraps_from_last_bucket_to_zero(self):
        table = self.table_type(capacity=4, max_load=None)
        colliding_keys = [
            f"wrap-{index}"
            for index in range(100)
            if table._index(f"wrap-{index}") == table.capacity - 1
        ][:2]
        self.assertEqual(len(colliding_keys), 2)

        table.put(colliding_keys[0], "first")
        table.put(colliding_keys[1], "second")

        self.assertEqual(table.probe_path(colliding_keys[1]), [3, 0])
        self.assertEqual(table.get(colliding_keys[0]), "first")
        self.assertEqual(table.get(colliding_keys[1]), "second")

    def test_probe_count_counts_checked_slots(self):
        table = self.table_type(capacity=8, max_load=None)
        first_key = "url-0"
        second_key = "url-8"
        table.put(first_key, "first value")
        table.put(second_key, "second value")

        self.assertEqual(table.probe_count(second_key), 2)
        self.assertEqual(table.probe_count(first_key), 1)
        self.assertEqual(table.probe_count("missing"), 1)

    def test_full_fixed_table_searches_and_insertions_terminate(self):
        table = self.table_type(capacity=3, max_load=None)
        for index in range(3):
            table.put(f"key-{index}", index)

        self.assertEqual(table.capacity, 3)
        self.assertEqual(len(table), 3)
        for index in range(3):
            self.assertEqual(table.get(f"key-{index}"), index)
        self.assertEqual(table.probe_count("missing"), 3)
        with self.assertRaises(KeyError):
            table.get("missing")
        with self.assertRaises(OverflowError):
            table.put("another-key", 3)

        table.put("key-0", "updated")
        self.assertEqual(table.get("key-0"), "updated")
        self.assertEqual(len(table), 3)


if __name__ == "__main__":
    unittest.main()
