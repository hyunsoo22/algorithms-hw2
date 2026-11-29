"""Standard-library HTTP server for the URL shortener."""

import argparse
import html
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qsl, unquote, urlsplit

from src.base62 import decode
from src.hash_table import HashTable
from src.linear_probing_hash_table import LinearProbingHashTable
from src.shortener import Shortener

_MAX_FORM_BYTES = 16_384


class ShortenerHTTPServer(HTTPServer):
    def __init__(
        self,
        server_address: tuple[str, int],
        shortener: Shortener | None = None,
        linear_shortener: Shortener | None = None,
    ) -> None:
        self.shortener = shortener if shortener is not None else Shortener()
        self.linear_shortener = (
            linear_shortener
            if linear_shortener is not None
            else Shortener(LinearProbingHashTable)
        )
        super().__init__(server_address, ShortenerRequestHandler)


class ShortenerRequestHandler(BaseHTTPRequestHandler):
    server: ShortenerHTTPServer

    def do_GET(self) -> None:
        request = urlsplit(self.path)
        path = request.path
        if path == "/":
            self._send_page(200, "URL 단축기", self._home_content())
            return
        if path == "/table":
            method = next(
                (
                    value
                    for name, value in parse_qsl(
                        request.query, keep_blank_values=True
                    )
                    if name == "method"
                ),
                "chaining",
            )
            if method not in ("chaining", "linear"):
                self._send_not_found()
                return
            self._send_page(
                200,
                "해시 테이블",
                self._table_content(self._shortener_for(method)),
            )
            return

        segments = path.split("/")
        if len(segments) == 3 and segments[1] in ("chaining", "linear"):
            method = segments[1]
            raw_code = segments[2]
        elif len(segments) == 2 and segments[1]:
            method = "chaining"
            raw_code = segments[1]
        else:
            self._send_not_found()
            return

        code = unquote(raw_code)
        try:
            decode(code)
            url = self._shortener_for(method).expand(code)
        except (KeyError, ValueError):
            self._send_not_found()
            return

        self.send_response(302)
        self.send_header("Location", url)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self) -> None:
        if urlsplit(self.path).path != "/shorten":
            self._send_not_found()
            return

        content_length = self.headers.get("Content-Length")
        if content_length is None:
            self._send_bad_request("요청 본문 길이가 없습니다.")
            return
        try:
            body_length = int(content_length)
        except ValueError:
            self._send_bad_request("요청 본문 길이가 올바르지 않습니다.")
            return
        if not 0 <= body_length <= _MAX_FORM_BYTES:
            self._send_bad_request("요청 본문 크기가 올바르지 않습니다.")
            return

        try:
            form_body = self.rfile.read(body_length).decode("utf-8")
            fields = parse_qsl(
                form_body,
                keep_blank_values=True,
                encoding="utf-8",
                errors="strict",
            )
        except UnicodeDecodeError:
            self._send_bad_request("요청은 UTF-8 인코딩이어야 합니다.")
            return

        url = next((value for name, value in fields if name == "url"), None)
        if url is None:
            self._send_bad_request("URL 입력이 필요합니다.")
            return

        method = next(
            (value for name, value in fields if name == "method"),
            "chaining",
        )
        if method not in ("chaining", "linear"):
            self._send_bad_request("해시 테이블 방식을 선택해 주세요.")
            return

        try:
            code = self._shortener_for(method).shorten(url)
        except ValueError as error:
            self._send_bad_request(str(error))
            return

        escaped_code = html.escape(code, quote=True)
        short_link = f"/{method}/{escaped_code}"
        content = (
            '<p>단축 링크: '
            f'<a href="{short_link}">{short_link}</a></p>'
            '<p><a href="/">다른 URL 줄이기</a></p>'
        )
        self._send_page(200, "단축 완료", content)

    def _shortener_for(self, method: str) -> Shortener:
        if method == "linear":
            return self.server.linear_shortener
        return self.server.shortener

    def _home_content(self) -> str:
        return (
            '<form method="post" action="/shorten">'
            '<label for="url">URL</label>'
            '<input id="url" name="url" type="url" required>'
            '<label for="method">충돌 처리 방식</label>'
            '<select id="method" name="method">'
            '<option value="chaining">개별 체이닝</option>'
            '<option value="linear">선형 탐지</option>'
            "</select>"
            '<button type="submit">줄이기</button>'
            "</form>"
            '<p><a href="/table?method=chaining">'
            "개별 체이닝 테이블 보기</a></p>"
            '<p><a href="/table?method=linear">선형 탐지 테이블 보기</a></p>'
        )

    def _table_content(self, shortener: Shortener) -> str:
        table = shortener._url_to_code
        is_linear = isinstance(table, LinearProbingHashTable)
        rows = []
        for bucket_index, bucket in enumerate(table._buckets):
            chain = []
            node = bucket
            while node is not None:
                if chain and not is_linear:
                    chain.append(
                        '<span class="chain-arrow" aria-label="다음 노드">'
                        " → </span>"
                    )
                chain.append(
                    self._render_node(
                        node.key,
                        node.value,
                        table,
                        bucket_index,
                    )
                )
                node = node.next

            contents = "".join(chain) if chain else "비어 있음"
            rows.append(
                f'<tr data-bucket-index="{bucket_index}">'
                f"<th scope=\"row\">{bucket_index}</th>"
                f'<td class="bucket-chain">{contents}</td></tr>'
            )

        return (
            '<p><a href="/">URL 단축기로 돌아가기</a></p>'
            f"<p>방식: {'선형 탐지' if is_linear else '개별 체이닝'}</p>"
            '<table><thead><tr><th>칸 번호</th><th>저장 노드</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table>'
        )

    @staticmethod
    def _render_node(
        url: str,
        code: str,
        table: HashTable[str],
        bucket_index: int,
    ) -> str:
        escaped_url = html.escape(url, quote=True)
        escaped_code = html.escape(code, quote=True)
        trace = ShortenerRequestHandler._hash_trace(url, table.capacity)
        link_prefix = "/chaining"
        if isinstance(table, LinearProbingHashTable):
            indices = table.probe_path(url)
            link_prefix = "/linear"
            trace += (
                f"<p>시작 칸: {table._index(url)}</p>"
                f"<p>확인한 칸 순서: "
                f"{html.escape(' → '.join(str(index) for index in indices))}</p>"
                f"<p>최종 저장 칸: {bucket_index}</p>"
            )
        short_link = f"{link_prefix}/{escaped_code}"
        return (
            '<article class="chain-node">'
            f"<p>원본 URL: <code>{escaped_url}</code></p>"
            f"<p>단축 코드: <code>{escaped_code}</code></p>"
            f'<p>짧은 링크: <a href="{short_link}">'
            f"{short_link}</a></p>"
            "<details><summary>글자별 호너 해시 계산</summary>"
            f"{trace}</details></article>"
        )

    @staticmethod
    def _hash_trace(key: str, capacity: int) -> str:
        value = 0
        steps = ["<p>h<sub>0</sub> = 0</p><ol>"]
        for step, character in enumerate(key, start=1):
            previous = value
            value = (value * 31 + ord(character)) % capacity
            escaped_character = html.escape(character)
            escaped_literal = html.escape(repr(character), quote=True)
            steps.append(
                f'<li data-step="{step}">문자 {escaped_character}: '
                f"h<sub>{step}</sub> = ({previous} × 31 + "
                f"ord({escaped_literal}) [{ord(character)}]) "
                f"% {capacity} = {value}</li>"
            )
        steps.append("</ol>")
        steps.append(f"<p>Final bucket index: {value}</p>")
        return "".join(steps)

    def _send_page(self, status: int, title: str, content: str) -> None:
        document = (
            "<!doctype html><html lang=\"ko\"><head>"
            '<meta charset="utf-8">'
            f"<title>{html.escape(title)}</title>"
            "</head><body>"
            f"<h1>{html.escape(title)}</h1>{content}"
            "</body></html>"
        )
        payload = document.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _send_bad_request(self, message: str) -> None:
        content = f"<p class=\"error\">{html.escape(message)}</p>"
        self._send_page(400, "잘못된 요청", content)

    def _send_not_found(self) -> None:
        self._send_page(404, "찾을 수 없음", "<p>페이지 또는 코드가 없습니다.</p>")


def create_server(
    host: str = "0.0.0.0",
    port: int = 8000,
    shortener: Shortener | None = None,
    linear_shortener: Shortener | None = None,
) -> ShortenerHTTPServer:
    """Create a server, binding publicly by default for forwarded ports."""
    return ShortenerHTTPServer(
        (host, port), shortener=shortener, linear_shortener=linear_shortener
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the URL shortener server.")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    server = create_server(args.host, args.port)
    print(f"Serving on http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
