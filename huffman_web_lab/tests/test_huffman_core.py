"""
Tests for the pure Huffman core module.

The tests use plain ``assert`` statements and can be launched directly with
standard Python:

    python tests/test_huffman_core.py
"""

from pathlib import Path
import json
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from huffman.core import build_huffman_code, build_huffman_tree, generate_codes


def assert_prefix_free(codes: dict[str, str]) -> None:
    values = list(codes.values())
    for i, first in enumerate(values):
        for j, second in enumerate(values):
            if i == j:
                continue
            assert not second.startswith(first), f"Code {first!r} is a prefix of {second!r}"


def average_length(symbols: list[dict[str, float | str]], codes: dict[str, str]) -> float:
    return sum(float(item["probability"]) * len(codes[str(item["symbol"])]) for item in symbols)


def test_simple_example_builds_expected_deterministic_code() -> None:
    symbols = [
        {"symbol": "A", "probability": 0.4},
        {"symbol": "B", "probability": 0.3},
        {"symbol": "C", "probability": 0.2},
        {"symbol": "D", "probability": 0.1},
    ]

    result = build_huffman_code(symbols)

    assert result["codes"] == {
        "A": "0",
        "B": "10",
        "D": "110",
        "C": "111",
    }
    assert len(result["steps"]) == 3
    assert result["tree"]["probability"] == 1.0
    assert_prefix_free(result["codes"])


def test_uniform_distribution_is_deterministic() -> None:
    symbols = [
        {"symbol": "A", "probability": 0.25},
        {"symbol": "B", "probability": 0.25},
        {"symbol": "C", "probability": 0.25},
        {"symbol": "D", "probability": 0.25},
    ]

    result = build_huffman_code(symbols)

    assert result["codes"] == {
        "A": "00",
        "B": "01",
        "C": "10",
        "D": "11",
    }
    assert_prefix_free(result["codes"])
    assert len(result["steps"]) == 3


def test_single_symbol_gets_zero_code() -> None:
    symbols = [{"symbol": "A", "probability": 1.0}]

    result = build_huffman_code(symbols)

    assert result["codes"] == {"A": "0"}
    assert result["steps"] == []
    assert result["tree"]["symbol"] == "A"
    assert result["tree"]["is_leaf"] is True


def test_all_symbols_receive_codes() -> None:
    symbols = [
        {"symbol": "A", "probability": 0.5},
        {"symbol": "B", "probability": 0.2},
        {"symbol": "C", "probability": 0.15},
        {"symbol": "D", "probability": 0.1},
        {"symbol": "E", "probability": 0.05},
    ]

    result = build_huffman_code(symbols)

    assert set(result["codes"].keys()) == {"A", "B", "C", "D", "E"}
    assert all(result["codes"].values())
    assert_prefix_free(result["codes"])


def test_average_length_for_simple_example() -> None:
    symbols = [
        {"symbol": "A", "probability": 0.4},
        {"symbol": "B", "probability": 0.3},
        {"symbol": "C", "probability": 0.2},
        {"symbol": "D", "probability": 0.1},
    ]

    result = build_huffman_code(symbols)
    calculated_average_length = average_length(symbols, result["codes"])

    assert abs(calculated_average_length - 1.9) < 1e-12


def test_tree_and_steps_are_json_serializable() -> None:
    symbols = [
        {"symbol": "A", "probability": 0.4},
        {"symbol": "B", "probability": 0.3},
        {"symbol": "C", "probability": 0.2},
        {"symbol": "D", "probability": 0.1},
    ]

    result = build_huffman_code(symbols)

    serialized = json.dumps(result, ensure_ascii=False)
    assert "codes" in serialized
    assert "tree" in serialized
    assert "steps" in serialized


def test_low_level_tree_building_and_code_generation() -> None:
    symbols = [
        {"symbol": "X", "probability": 0.6},
        {"symbol": "Y", "probability": 0.4},
    ]

    root, steps = build_huffman_tree(symbols)
    codes = generate_codes(root)

    assert codes == {"Y": "0", "X": "1"}
    assert len(steps) == 1
    assert steps[0]["combined_probability"] == 1.0
    assert_prefix_free(codes)


if __name__ == "__main__":
    test_simple_example_builds_expected_deterministic_code()
    test_uniform_distribution_is_deterministic()
    test_single_symbol_gets_zero_code()
    test_all_symbols_receive_codes()
    test_average_length_for_simple_example()
    test_tree_and_steps_are_json_serializable()
    test_low_level_tree_building_and_code_generation()
    print("test_huffman_core.py: OK")
