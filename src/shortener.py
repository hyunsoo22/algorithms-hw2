"""In-memory URL shortening backed by custom hash tables."""

from urllib.parse import urlsplit

from src.base62 import encode
from src.hash_table import HashTable


class Shortener:
    """Shorten valid HTTP(S) URLs and expand generated codes."""

    def __init__(
        self, table_type: type[HashTable[str]] = HashTable
    ) -> None:
        self._url_to_code: HashTable[str] = table_type()
        self._code_to_url: HashTable[str] = table_type()
        self._next_id = 0

    def shorten(self, url: str) -> str:
        """Return the existing or newly assigned code for a URL."""
        self._validate_url(url)

        try:
            return self._url_to_code.get(url)
        except KeyError:
            pass

        code = encode(self._next_id)
        self._url_to_code.put(url, code)
        self._code_to_url.put(code, url)
        self._next_id += 1
        return code

    def expand(self, code: str) -> str:
        """Return the original URL for code, or raise KeyError if absent."""
        return self._code_to_url.get(code)

    @staticmethod
    def _validate_url(url: str) -> None:
        if not isinstance(url, str):
            raise ValueError("URL must be a string")
        if not url or len(url) > 2048:
            raise ValueError("URL must contain between 1 and 2048 characters")
        if any(character.isspace() for character in url):
            raise ValueError("URL must not contain whitespace")

        try:
            parts = urlsplit(url)
            hostname = parts.hostname
            port = parts.port
        except ValueError as error:
            raise ValueError(f"invalid URL: {error}") from error

        if parts.scheme.lower() not in ("http", "https") or not hostname:
            raise ValueError("URL must be an absolute HTTP(S) URL with a host")
        if port is not None and not 1 <= port <= 65535:
            raise ValueError("URL port must be between 1 and 65535")
