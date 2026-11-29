import html
import threading
import unittest
from http.client import HTTPConnection
from urllib.parse import urlencode

from src.hash_table import HashTable
from src.linear_probing_hash_table import LinearProbingHashTable
from src.server import create_server
from src.shortener import Shortener


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.shortener = Shortener()
        self.linear_shortener = Shortener(LinearProbingHashTable)
        self.server = create_server(
            host="127.0.0.1",
            port=0,
            shortener=self.shortener,
            linear_shortener=self.linear_shortener,
        )
        self.thread = threading.Thread(target=self.server.serve_forever)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def _request(self, method, path, body=None):
        connection = HTTPConnection("127.0.0.1", self.server.server_port)
        headers = {}
        if body is not None:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        result = response.status, response.getheaders(), response.read()
        connection.close()
        return result

    def test_home_form_and_shorten_redirect_flow(self):
        status, _, body = self._request("GET", "/")
        page = body.decode("utf-8")

        self.assertEqual(status, 200)
        self.assertIn('<form method="post" action="/shorten">', page)
        self.assertIn('name="url"', page)
        self.assertIn('name="method"', page)
        self.assertIn('<option value="linear">선형 탐지</option>', page)
        self.assertIn("줄이기", page)

        url = "https://example.com/article"
        status, _, body = self._request(
            "POST", "/shorten", urlencode((("url", url),))
        )
        self.assertEqual(status, 200)
        self.assertIn(b'<a href="/chaining/0">/chaining/0</a>', body)

        status, headers, _ = self._request("GET", "/chaining/0")
        self.assertEqual(status, 302)
        self.assertEqual(dict(headers)["Location"], url)

        status, headers, _ = self._request("GET", "/0")
        self.assertEqual(status, 302)
        self.assertEqual(dict(headers)["Location"], url)

        status, _, body = self._request(
            "POST",
            "/shorten",
            urlencode((("url", url), ("method", "linear"))),
        )
        self.assertEqual(status, 200)
        self.assertIn(b'<a href="/linear/0">/linear/0</a>', body)
        status, headers, _ = self._request("GET", "/linear/0")
        self.assertEqual(status, 302)
        self.assertEqual(dict(headers)["Location"], url)

    def test_invalid_url_returns_bad_request(self):
        status, _, body = self._request(
            "POST", "/shorten", urlencode((("url", "https://example.com/a b"),))
        )

        self.assertEqual(status, 400)
        self.assertIn(b"URL must not contain whitespace", body)

    def test_unknown_code_and_path_return_not_found(self):
        for path in ("/z", "/!", "/unknown/path"):
            with self.subTest(path=path):
                status, _, _ = self._request("GET", path)
                self.assertEqual(status, 404)

    def test_table_shows_collision_chain_and_character_hash_trace(self):
        table: HashTable[str] = self.shortener._url_to_code
        first_url = "https://example.com/<script>/a"
        second_url = "https://example.com/<script>/i"
        first_code = self.shortener.shorten(first_url)
        second_code = self.shortener.shorten(second_url)
        bucket_index = table._index(first_url)
        self.assertEqual(bucket_index, table._index(second_url))

        status, _, body = self._request("GET", "/table")
        page = body.decode("utf-8")

        self.assertEqual(status, 200)
        for index in range(table.capacity):
            self.assertIn(f'data-bucket-index="{index}"', page)
        self.assertIn(html.escape(first_url), page)
        self.assertIn(html.escape(second_url), page)
        self.assertNotIn("<script>", page)
        self.assertIn(f'href="/chaining/{first_code}"', page)
        self.assertIn(f'href="/chaining/{second_code}"', page)
        self.assertIn(f"단축 코드: <code>{second_code}</code>", page)
        self.assertIn("chain-arrow", page)
        self.assertIn("h<sub>0</sub> = 0", page)
        self.assertIn("ord(&#x27;a&#x27;)", page)
        self.assertIn(f"Final bucket index: {bucket_index}", page)
        self.assertIn(f'data-step="{len(first_url)}"', page)
        self.assertLess(
            page.index(f"원본 URL: <code>{html.escape(second_url)}"),
            page.index(f"원본 URL: <code>{html.escape(first_url)}"),
        )

    def test_linear_table_shows_start_probe_path_and_final_slot(self):
        table: LinearProbingHashTable[str] = (
            self.linear_shortener._url_to_code
        )
        first_url = "https://example.com/a"
        second_url = "https://example.com/i"
        first_code = self.linear_shortener.shorten(first_url)
        second_code = self.linear_shortener.shorten(second_url)
        start = table._index(first_url)
        first_slot = table.probe_path(first_url)[-1]
        second_path = table.probe_path(second_url)
        final_slot = second_path[-1]

        status, _, body = self._request("GET", "/table?method=linear")
        page = body.decode("utf-8")

        self.assertEqual(status, 200)
        self.assertIn("방식: 선형 탐지", page)
        self.assertIn(f'href="/linear/{first_code}"', page)
        self.assertIn(f'href="/linear/{second_code}"', page)
        self.assertIn(f"시작 칸: {start}", page)
        self.assertIn(
            "확인한 칸 순서: "
            + html.escape(" → ".join(str(index) for index in second_path)),
            page,
        )
        self.assertIn(f"최종 저장 칸: {final_slot}", page)
        self.assertNotEqual(first_slot, final_slot)


if __name__ == "__main__":
    unittest.main()
