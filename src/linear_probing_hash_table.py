"""A resizable string-keyed hash table using linear probing."""

from typing import TypeVar

from src.hash_table import HashTable, _Node

_Value = TypeVar("_Value")


class LinearProbingHashTable(HashTable[_Value]):
    """A hash table that resolves collisions by checking subsequent slots."""

    def put(self, key: str, value: _Value) -> None:
        node, index, _ = self._find_slot(key)
        if node is not None:
            node.value = value
            return
        if index is None:
            if self._max_load is None:
                raise OverflowError("hash table is full")
            self._resize()
            node, index, _ = self._find_slot(key)
            if node is not None:
                node.value = value
                return
            if index is None:
                raise OverflowError("hash table is full")

        self._buckets[index] = _Node(key, value)
        self._size += 1
        if (
            self._max_load is not None
            and self._size / self.capacity > self._max_load
        ):
            self._resize()

    def _find(self, key: str) -> tuple[_Node[_Value] | None, int]:
        node, _, indices = self._find_slot(key)
        return node, len(indices)

    def probe_path(self, key: str) -> list[int]:
        """Return the bucket indices checked while searching for key."""
        _, _, indices = self._find_slot(key)
        return indices

    def _find_slot(
        self, key: str
    ) -> tuple[_Node[_Value] | None, int | None, list[int]]:
        index = self._index(key)
        indices = []
        for _ in range(self.capacity):
            indices.append(index)
            node = self._buckets[index]
            if node is None or node.key == key:
                return node, index, indices
            index = (index + 1) % self.capacity
        return None, None, indices

    def _resize(self) -> None:
        old_buckets = self._buckets
        self._buckets = [None] * (self.capacity * 2)
        self._size = 0

        for node in old_buckets:
            if node is not None:
                _, index, _ = self._find_slot(node.key)
                if index is None:
                    raise OverflowError("hash table resize could not fit entries")
                self._buckets[index] = _Node(node.key, node.value)
                self._size += 1
