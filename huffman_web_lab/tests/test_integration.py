"""
End-to-end smoke tests for Huffman Code Lab.

The tests use only Python standard library and plain ``assert`` statements.
They cover algorithm datasets, invalid input cases, local JSON API endpoints and
static frontend contract checks.

Run directly:

    python tests/test_integration.py
"""

from __future__ import annotations

import json
import sys
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app import HuffmanRequestHandler


class QuietHuffmanRequestHandler(HuffmanRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass
from huffman.core import build_huffman_code
from huffman.metrics import build_metrics
from huffman.validation import normalize_symbols, validate_symbols


def assert_almost_equal(actual: float, expected: float, tolerance: float = 1e-9) -> None:
    assert abs(actual - expected) <= tolerance, f"Expected {expected}, got {actual}"


def assert_raises_value_error(func, expected_text: str) -> None:
    try:
        func()
    except ValueError as exc:
        message = str(exc)
        assert expected_text in message, f"Expected {expected_text!r} in {message!r}"
    else:
        raise AssertionError("Expected ValueError, but no exception was raised.")


def assert_prefix_free(codes: dict[str, str]) -> None:
    values = list(codes.values())
    for i, first in enumerate(values):
        for j, second in enumerate(values):
            if i == j:
                continue
            assert not second.startswith(first), f"Code {first!r} is a prefix of {second!r}"


def encode_message(message: str, codes: dict[str, str]) -> str:
    return "".join(codes[symbol] for symbol in message)


def decode_with_codes(encoded: str, codes: dict[str, str]) -> str:
    reverse_codes = {code: symbol for symbol, code in codes.items()}
    decoded: list[str] = []
    buffer = ""

    for bit in encoded:
        buffer += bit
        if buffer in reverse_codes:
            decoded.append(reverse_codes[buffer])
            buffer = ""

    assert buffer == "", f"Encoded string ended inside a codeword: {buffer!r}"
    return "".join(decoded)


def test_algorithm_required_datasets() -> None:
    datasets = [
        (
            "simple",
            [
                {"symbol": "A", "probability": 0.4},
                {"symbol": "B", "probability": 0.3},
                {"symbol": "C", "probability": 0.2},
                {"symbol": "D", "probability": 0.1},
            ],
            "ABACD",
        ),
        (
            "uniform",
            [
                {"symbol": "A", "probability": 0.25},
                {"symbol": "B", "probability": 0.25},
                {"symbol": "C", "probability": 0.25},
                {"symbol": "D", "probability": 0.25},
            ],
            "ABCD",
        ),
        (
            "skewed",
            [
                {"symbol": "A", "probability": 0.7},
                {"symbol": "B", "probability": 0.1},
                {"symbol": "C", "probability": 0.1},
                {"symbol": "D", "probability": 0.05},
                {"symbol": "E", "probability": 0.05},
            ],
            "ABCDEA",
        ),
        (
            "single",
            [{"symbol": "A", "probability": 1.0}],
            "AAAA",
        ),
        (
            "russian",
            [
                {"symbol": "А", "probability": 0.4},
                {"symbol": "Б", "probability": 0.3},
                {"symbol": "В", "probability": 0.2},
                {"symbol": "Г", "probability": 0.1},
            ],
            "АБВГА",
        ),
    ]

    for name, symbols, message in datasets:
        validated_symbols = validate_symbols(symbols)
        result = build_huffman_code(validated_symbols)
        codes = result["codes"]
        metrics = build_metrics(validated_symbols, codes)

        assert set(codes) == {item["symbol"] for item in validated_symbols}, name
        assert all(code for code in codes.values()), name
        assert_prefix_free(codes)
        assert metrics["is_prefix_free"] is True, name
        assert float(metrics["kraft_sum"]) <= 1.0 + 1e-9, name
        assert float(metrics["average_length"]) >= float(metrics["entropy"]) - 1e-9, name

        encoded = encode_message(message, codes)
        decoded = decode_with_codes(encoded, codes)
        assert decoded == message, name

        json.dumps(result, ensure_ascii=False)

    simple_result = build_huffman_code(validate_symbols(datasets[0][1]))
    simple_metrics = build_metrics(validate_symbols(datasets[0][1]), simple_result["codes"])
    assert_almost_equal(float(simple_metrics["average_length"]), 1.9)

    uniform_result = build_huffman_code(validate_symbols(datasets[1][1]))
    uniform_metrics = build_metrics(validate_symbols(datasets[1][1]), uniform_result["codes"])
    assert_almost_equal(float(uniform_metrics["entropy"]), 2.0)
    assert_almost_equal(float(uniform_metrics["average_length"]), 2.0)
    assert_almost_equal(float(uniform_metrics["efficiency"]), 1.0)

    single_result = build_huffman_code(validate_symbols(datasets[3][1]))
    assert single_result["codes"] == {"A": "0"}
    assert single_result["steps"] == []


def test_invalid_input_cases() -> None:
    invalid_cases = [
        (lambda: validate_symbols([]), "alphabet must contain at least one symbol"),
        (lambda: validate_symbols([{"symbol": "", "probability": 1.0}]), "must not be empty"),
        (
            lambda: validate_symbols(
                [
                    {"symbol": "A", "probability": 0.5},
                    {"symbol": "A", "probability": 0.5},
                ]
            ),
            "Duplicate symbol",
        ),
        (
            lambda: validate_symbols(
                [
                    {"symbol": "A", "probability": -0.1},
                    {"symbol": "B", "probability": 1.1},
                ]
            ),
            "greater than 0",
        ),
        (
            lambda: validate_symbols(
                [
                    {"symbol": "A", "probability": 0},
                    {"symbol": "B", "probability": 1.0},
                ]
            ),
            "greater than 0",
        ),
        (
            lambda: validate_symbols(
                [
                    {"symbol": "A", "probability": 0.4},
                    {"symbol": "B", "probability": 0.4},
                ]
            ),
            "sum of probabilities must be equal to 1",
        ),
        (
            lambda: validate_symbols(
                [
                    {"symbol": "A", "probability": 0.7},
                    {"symbol": "B", "probability": 0.7},
                ]
            ),
            "sum of probabilities must be equal to 1",
        ),
        (
            lambda: validate_symbols(
                [
                    {"symbol": "A", "probability": "not-a-number"},
                    {"symbol": "B", "probability": 1.0},
                ]
            ),
            "must be a number",
        ),
    ]

    for func, expected_message in invalid_cases:
        assert_raises_value_error(func, expected_message)

    normalized = normalize_symbols(
        [
            {"symbol": "A", "probability": 40},
            {"symbol": "B", "probability": 30},
            {"symbol": "C", "probability": 20},
            {"symbol": "D", "probability": 10},
        ]
    )
    assert normalized == [
        {"symbol": "A", "probability": 0.4},
        {"symbol": "B", "probability": 0.3},
        {"symbol": "C", "probability": 0.2},
        {"symbol": "D", "probability": 0.1},
    ]


class TestApiServer:
    def __init__(self) -> None:
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), QuietHuffmanRequestHandler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"

    def __enter__(self) -> "TestApiServer":
        self.thread.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def post(self, path: str, payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = Request(
            self.base_url + path,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urlopen(request, timeout=5) as response:
                return response.status, json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            return error.code, json.loads(error.read().decode("utf-8"))


def test_api_endpoints() -> None:
    symbols = [
        {"symbol": "A", "probability": 0.4},
        {"symbol": "B", "probability": 0.3},
        {"symbol": "C", "probability": 0.2},
        {"symbol": "D", "probability": 0.1},
    ]

    with TestApiServer() as api:
        status, build_response = api.post("/api/build", {"symbols": symbols})
        assert status == 200
        assert build_response["ok"] is True
        assert set(build_response["data"]) == {"symbols", "codes", "tree", "steps", "metrics"}

        codes = build_response["data"]["codes"]
        tree = build_response["data"]["tree"]

        status, normalize_response = api.post(
            "/api/normalize",
            {
                "symbols": [
                    {"symbol": "A", "probability": 40},
                    {"symbol": "B", "probability": 30},
                    {"symbol": "C", "probability": 20},
                    {"symbol": "D", "probability": 10},
                ]
            },
        )
        assert status == 200
        assert normalize_response["ok"] is True
        assert normalize_response["data"]["sum"] == 1.0

        status, encode_response = api.post("/api/encode", {"message": "ABAC", "codes": codes})
        assert status == 200
        assert encode_response["ok"] is True
        encoded = encode_response["data"]["encoded"]
        assert encoded == encode_message("ABAC", codes)

        status, decode_response = api.post("/api/decode", {"encoded": encoded, "tree": tree})
        assert status == 200
        assert decode_response["ok"] is True
        assert decode_response["data"]["decoded"] == "ABAC"

        status, bad_encode_response = api.post("/api/encode", {"message": "ABAX", "codes": codes})
        assert status == 400
        assert bad_encode_response["ok"] is False
        assert "X" in bad_encode_response["error"]

        status, bad_decode_response = api.post("/api/decode", {"encoded": "01012", "tree": tree})
        assert status == 400
        assert bad_decode_response["ok"] is False
        assert "0 and 1" in bad_decode_response["error"]


def test_frontend_static_contract() -> None:
    index_html = (PROJECT_ROOT / "web" / "index.html").read_text(encoding="utf-8")
    app_js = (PROJECT_ROOT / "web" / "app.js").read_text(encoding="utf-8")

    required_html_fragments = [
        "Huffman Code Lab",
        "Алфавит и вероятности",
        "Кодовые обозначения",
        "Дерево Хаффмана",
        "Шаги построения",
        "Кодирование сообщения",
        "Декодирование",
        "Как читать результат",
        "sourceMessageInput",
        "encodedInput",
        "treeSvg",
    ]

    for fragment in required_html_fragments:
        assert fragment in index_html, f"Missing frontend fragment: {fragment}"

    assert "Backend API подключен локально" not in index_html
    assert "/api/build" in app_js
    assert "/api/normalize" in app_js
    assert "/api/encode" in app_js
    assert "/api/decode" in app_js


if __name__ == "__main__":
    test_algorithm_required_datasets()
    test_invalid_input_cases()
    test_api_endpoints()
    test_frontend_static_contract()
    print("test_integration.py: OK")
