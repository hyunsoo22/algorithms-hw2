"""A string-keyed hash table using Horner hashing and separate chaining."""

from typing import Generic, TypeVar

_Value = TypeVar("_Value")


class _Node(Generic[_Value]):
    def __init__(
        self, key: str, value: _Value, next_node: "_Node[_Value] | None" = None
    ) -> None:
        self.key = key
        self.value = value
        self.next = next_node


class HashTable(Generic[_Value]):
    """A resizable hash table with separate chaining."""

    def __init__(
        self, capacity: int = 8, max_load: float | None = 0.75
    ) -> None:
        if not isinstance(capacity, int) or isinstance(capacity, bool):
            raise TypeError("capacity must be an integer")
        if capacity < 1:
            raise ValueError("capacity must be positive")
        if max_load is not None and max_load <= 0:
            raise ValueError("max_load must be positive or None")

        self._buckets: list[_Node[_Value] | None] = [None] * capacity
        self._size = 0
        self._max_load = max_load

    @property
    def capacity(self) -> int:
        return len(self._buckets)

    def __len__(self) -> int:
        return self._size

    def _index(self, key: str, capacity: int | None = None) -> int:
        bucket_count = self.capacity if capacity is None else capacity
        value = 0
        for character in key:
            value = (value * 31 + ord(character)) % bucket_count
        return value

    def put(self, key: str, value: _Value) -> None:
        """Insert or replace a value for key."""
        index = self._index(key)
        node = self._buckets[index]
        while node is not None:
            if node.key == key:
                node.value = value
                return
            node = node.next

        self._buckets[index] = _Node(key, value, self._buckets[index])
        self._size += 1
        if (
            self._max_load is not None
            and self._size / self.capacity > self._max_load
        ):
            self._resize()

    def get(self, key: str) -> _Value:
        """Return the value for key, or raise KeyError when it is absent."""
        node, _ = self._find(key)
        if node is not None:
            return node.value
        raise KeyError(key)

    def probe_count(self, key: str) -> int:
        """Return the number of nodes compared while searching for key."""
        _, comparisons = self._find(key)
        return comparisons

    def _find(self, key: str) -> tuple[_Node[_Value] | None, int]:
        node = self._buckets[self._index(key)]
        comparisons = 0
        while node is not None:
            comparisons += 1
            if node.key == key:
                return node, comparisons
            node = node.next
        return None, comparisons

    def _resize(self) -> None:
        new_capacity = self.capacity * 2
        new_buckets: list[_Node[_Value] | None] = [None] * new_capacity

        for bucket in self._buckets:
            node = bucket
            while node is not None:
                next_node = node.next
                index = self._index(node.key, new_capacity)
                new_buckets[index] = _Node(
                    node.key, node.value, new_buckets[index]
                )
                node = next_node

        self._buckets = new_buckets
