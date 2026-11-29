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

    def __init__(self) -> None:
        self._buckets: list[_Node[_Value] | None] = [None] * 8
        self._size = 0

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
        if self._size / self.capacity > 0.75:
            self._resize()

    def get(self, key: str) -> _Value:
        """Return the value for key, or raise KeyError when it is absent."""
        node = self._buckets[self._index(key)]
        while node is not None:
            if node.key == key:
                return node.value
            node = node.next
        raise KeyError(key)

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
