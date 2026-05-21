"""
Huffman Code Lab — local web server and backend API.

The application is intentionally self-contained: it uses only Python standard
library modules, serves the browser interface from the ./web directory and
provides JSON endpoints for building, inspecting, encoding and decoding
Huffman codes.
"""

from __future__ import annotations

import json
import mimetypes
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

from huffman.core import build_huffman_code
from huffman.metrics import build_metrics
from huffman.validation import get_probability_sum, normalize_symbols, validate_symbols

HOST = "localhost"
PORT = 8000
MAX_JSON_BODY_SIZE = 1_000_000

BASE_DIR = Path(__file__).resolve().parent
WEB_DIR = BASE_DIR / "web"


class HuffmanRequestHandler(BaseHTTPRequestHandler):
    """Static file handler and JSON API handler for Huffman Code Lab."""

    server_version = "HuffmanCodeLabHTTP/0.5"

    def do_GET(self) -> None:
        """Serve index.html, styles.css, app.js and other static files from ./web."""
        requested_path = self._resolve_requested_path()

        if requested_path is None:
            self._send_plain_text(403, "403 Forbidden")
            return

        if not requested_path.exists() or not requested_path.is_file():
            self._send_plain_text(404, "404 Not Found")
            return

        self._send_file(requested_path)

    def do_POST(self) -> None:
        """Route JSON API requests."""
        parsed_url = urlparse(self.path)
        path = parsed_url.path

        routes = {
            "/api/build": self._handle_build,
            "/api/normalize": self._handle_normalize,
            "/api/encode": self._handle_encode,
            "/api/decode": self._handle_decode,
        }

        handler = routes.get(path)
        if handler is None:
            self._send_json(
                404,
                {
                    "ok": False,
                    "error": f"Unknown API endpoint: {path}",
                },
            )
            return

        try:
            payload = self._read_json_body()
            response_data = handler(payload)
        except ValueError as exc:
            self._send_json(
                400,
                {
                    "ok": False,
                    "error": str(exc),
                },
            )
            return
        except Exception as exc:  # Defensive boundary for the local API layer.
            self._send_json(
                500,
                {
                    "ok": False,
                    "error": f"Internal server error: {exc}",
                },
            )
            return

        self._send_json(
            200,
            {
                "ok": True,
                "data": response_data,
            },
        )

    def _handle_build(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Validate symbols, build Huffman code and calculate metrics."""
        symbols = _read_symbols_from_payload(payload)
        validated_symbols = validate_symbols(symbols)
        huffman_result = build_huffman_code(validated_symbols)
        metrics = build_metrics(validated_symbols, huffman_result["codes"])

        return {
            "symbols": validated_symbols,
            "codes": huffman_result["codes"],
            "tree": huffman_result["tree"],
            "steps": huffman_result["steps"],
            "metrics": metrics,
        }

    def _handle_normalize(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Normalize positive weights to probabilities."""
        symbols = _read_symbols_from_payload(payload)
        normalized_symbols = normalize_symbols(symbols)
        probability_sum = get_probability_sum(normalized_symbols)

        return {
            "symbols": normalized_symbols,
            "sum": probability_sum,
        }

    def _handle_encode(self, payload: dict[str, Any]) -> dict[str, str]:
        """Encode a text message using the provided code table."""
        message = payload.get("message")
        codes = payload.get("codes")

        if not isinstance(message, str):
            raise ValueError("Field 'message' must be a string.")

        if not isinstance(codes, dict):
            raise ValueError("Field 'codes' must be an object.")

        normalized_codes = _validate_code_table(codes)
        encoded_parts: list[str] = []

        for symbol in message:
            if symbol not in normalized_codes:
                raise ValueError(f"Symbol {symbol!r} is not present in the alphabet.")
            encoded_parts.append(normalized_codes[symbol])

        return {
            "encoded": "".join(encoded_parts),
        }

    def _handle_decode(self, payload: dict[str, Any]) -> dict[str, str]:
        """Decode a binary string using the provided serialized Huffman tree."""
        encoded = payload.get("encoded")
        tree = payload.get("tree")

        if not isinstance(encoded, str):
            raise ValueError("Field 'encoded' must be a string.")

        if any(bit not in {"0", "1"} for bit in encoded):
            raise ValueError("Encoded string must contain only 0 and 1.")

        if not isinstance(tree, dict):
            raise ValueError("Field 'tree' must be an object.")

        decoded = _decode_with_serialized_tree(encoded, tree)

        return {
            "decoded": decoded,
        }

    def _read_json_body(self) -> dict[str, Any]:
        """Read and parse a JSON request body."""
        content_length_header = self.headers.get("Content-Length")

        if content_length_header is None:
            raise ValueError("Request body is required.")

        try:
            content_length = int(content_length_header)
        except ValueError as exc:
            raise ValueError("Invalid Content-Length header.") from exc

        if content_length < 0:
            raise ValueError("Invalid Content-Length header.")

        if content_length > MAX_JSON_BODY_SIZE:
            raise ValueError("Request body is too large.")

        raw_body = self.rfile.read(content_length)

        if not raw_body:
            raise ValueError("Request body is required.")

        try:
            payload = json.loads(raw_body.decode("utf-8"))
        except UnicodeDecodeError as exc:
            raise ValueError("Request body must be encoded as UTF-8.") from exc
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON body: {exc.msg}.") from exc

        if not isinstance(payload, dict):
            raise ValueError("JSON body must be an object.")

        return payload

    def _resolve_requested_path(self) -> Path | None:
        """
        Convert the URL path into a safe file path inside WEB_DIR.

        Returns None if the request tries to access files outside WEB_DIR.
        """
        parsed_url = urlparse(self.path)
        raw_path = unquote(parsed_url.path)

        if raw_path in ("", "/"):
            relative_path = Path("index.html")
        else:
            relative_path = Path(raw_path.lstrip("/"))

        candidate = (WEB_DIR / relative_path).resolve()

        try:
            candidate.relative_to(WEB_DIR.resolve())
        except ValueError:
            return None

        return candidate

    def _send_file(self, file_path: Path) -> None:
        content_type, _ = mimetypes.guess_type(file_path.name)
        content_type = content_type or "application/octet-stream"

        content = file_path.read_bytes()

        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def _send_plain_text(self, status_code: int, message: str) -> None:
        content = message.encode("utf-8")

        self.send_response(status_code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _send_json(self, status_code: int, payload: dict[str, Any]) -> None:
        content = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")

        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, format: str, *args: object) -> None:
        """Keep request logs compact and useful for PyCharm console."""
        print(f"[{self.log_date_time_string()}] {self.address_string()} - {format % args}")


def _read_symbols_from_payload(payload: dict[str, Any]) -> list[dict[str, Any]]:
    symbols = payload.get("symbols")

    if not isinstance(symbols, list):
        raise ValueError("Field 'symbols' must be a list.")

    return symbols


def _validate_code_table(codes: dict[Any, Any]) -> dict[str, str]:
    normalized_codes: dict[str, str] = {}

    for raw_symbol, raw_code in codes.items():
        symbol = str(raw_symbol)

        if not isinstance(raw_code, str):
            raise ValueError(f"Code for symbol {symbol!r} must be a string.")

        if raw_code == "":
            raise ValueError(f"Code for symbol {symbol!r} must not be empty.")

        if any(bit not in {"0", "1"} for bit in raw_code):
            raise ValueError(f"Code for symbol {symbol!r} must contain only 0 and 1.")

        normalized_codes[symbol] = raw_code

    return normalized_codes


def _decode_with_serialized_tree(encoded: str, tree: dict[str, Any]) -> str:
    _validate_tree_node(tree)

    if tree.get("is_leaf") is True:
        symbol = tree.get("symbol")
        if not isinstance(symbol, str) or symbol == "":
            raise ValueError("Leaf tree node must contain a symbol.")

        if encoded == "":
            return ""

        if any(bit != "0" for bit in encoded):
            raise ValueError("For a single-symbol alphabet, encoded string may contain only 0.")

        return symbol * len(encoded)

    decoded_symbols: list[str] = []
    current_node = tree

    for position, bit in enumerate(encoded, start=1):
        next_node = current_node.get("left") if bit == "0" else current_node.get("right")

        if not isinstance(next_node, dict):
            raise ValueError(f"Encoded string cannot be decoded at bit position {position}.")

        _validate_tree_node(next_node)
        current_node = next_node

        if current_node.get("is_leaf") is True:
            symbol = current_node.get("symbol")
            if not isinstance(symbol, str) or symbol == "":
                raise ValueError("Leaf tree node must contain a symbol.")
            decoded_symbols.append(symbol)
            current_node = tree

    if current_node is not tree:
        raise ValueError("Encoded string ends in the middle of a Huffman code.")

    return "".join(decoded_symbols)


def _validate_tree_node(node: dict[str, Any]) -> None:
    if "is_leaf" not in node:
        raise ValueError("Tree node does not contain 'is_leaf'.")

    if node.get("is_leaf") is True:
        if not isinstance(node.get("symbol"), str) or node.get("symbol") == "":
            raise ValueError("Leaf tree node must contain a symbol.")
        return

    if node.get("is_leaf") is False:
        left = node.get("left")
        right = node.get("right")
        if not isinstance(left, dict) or not isinstance(right, dict):
            raise ValueError("Internal tree node must contain left and right children.")
        return

    raise ValueError("Tree node field 'is_leaf' must be a boolean.")


def open_browser(url: str) -> None:
    """Open the application page in the default browser."""
    webbrowser.open(url)


def run_server() -> None:
    """Start the local HTTP server."""
    url = f"http://{HOST}:{PORT}"

    if not WEB_DIR.exists():
        raise RuntimeError(f"Static directory not found: {WEB_DIR}")

    server = ThreadingHTTPServer((HOST, PORT), HuffmanRequestHandler)

    print("Huffman Code Lab is running")
    print(f"Open in browser: {url}")
    print("API endpoints:")
    print("  POST /api/build")
    print("  POST /api/normalize")
    print("  POST /api/encode")
    print("  POST /api/decode")
    print("Press Ctrl+C to stop the server.")

    threading.Timer(0.8, open_browser, args=(url,)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Huffman Code Lab...")
    finally:
        server.server_close()
        print("Server stopped.")


if __name__ == "__main__":
    run_server()
