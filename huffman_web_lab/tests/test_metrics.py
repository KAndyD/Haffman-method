"""
Tests for Huffman code quality metrics.

The tests use plain ``assert`` statements and can be launched directly with
standard Python:

    python tests/test_metrics.py
"""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from huffman.metrics import (
    build_metrics,
    calculate_average_length,
    calculate_efficiency,
    calculate_entropy,
    calculate_kraft_sum,
    calculate_redundancy,
    is_prefix_free,
)


def assert_almost_equal(actual: float, expected: float, tolerance: float = 1e-12) -> None:
    assert abs(actual - expected) <= tolerance, f"Expected {expected}, got {actual}"


def test_entropy_for_uniform_distribution_of_four_symbols_is_two() -> None:
    symbols = [
        {"symbol": "A", "probability": 0.25},
        {"symbol": "B", "probability": 0.25},
        {"symbol": "C", "probability": 0.25},
        {"symbol": "D", "probability": 0.25},
    ]

    entropy = calculate_entropy(symbols)

    assert_almost_equal(entropy, 2.0)


def test_average_length_for_simple_huffman_code() -> None:
    symbols = [
        {"symbol": "A", "probability": 0.4},
        {"symbol": "B", "probability": 0.3},
        {"symbol": "C", "probability": 0.2},
        {"symbol": "D", "probability": 0.1},
    ]
    codes = {
        "A": "0",
        "B": "10",
        "C": "111",
        "D": "110",
    }

    average_length = calculate_average_length(symbols, codes)

    assert_almost_equal(average_length, 1.9)


def test_prefix_free_code_is_detected_as_valid() -> None:
    codes = {
        "A": "0",
        "B": "10",
        "C": "111",
        "D": "110",
    }

    assert is_prefix_free(codes) is True


def test_non_prefix_free_code_is_detected_as_invalid() -> None:
    codes = {
        "A": "0",
        "B": "01",
        "C": "10",
    }

    assert is_prefix_free(codes) is False


def test_duplicate_code_is_not_prefix_free() -> None:
    codes = {
        "A": "0",
        "B": "0",
    }

    assert is_prefix_free(codes) is False


def test_kraft_sum_for_complete_binary_prefix_code_is_one() -> None:
    codes = {
        "A": "00",
        "B": "01",
        "C": "10",
        "D": "11",
    }

    kraft_sum = calculate_kraft_sum(codes)

    assert_almost_equal(kraft_sum, 1.0)


def test_kraft_sum_for_simple_huffman_code_is_one() -> None:
    codes = {
        "A": "0",
        "B": "10",
        "C": "111",
        "D": "110",
    }

    kraft_sum = calculate_kraft_sum(codes)

    assert_almost_equal(kraft_sum, 1.0)


def test_efficiency_is_between_zero_and_one() -> None:
    entropy = 1.846439344671
    average_length = 1.9

    efficiency = calculate_efficiency(entropy, average_length)

    assert 0.0 <= efficiency <= 1.0
    assert_almost_equal(efficiency, entropy / average_length)


def test_redundancy_is_average_length_minus_entropy() -> None:
    entropy = 1.846439344671
    average_length = 1.9

    redundancy = calculate_redundancy(entropy, average_length)

    assert_almost_equal(redundancy, 0.053560655329)


def test_build_metrics_returns_all_required_fields() -> None:
    symbols = [
        {"symbol": "A", "probability": 0.4},
        {"symbol": "B", "probability": 0.3},
        {"symbol": "C", "probability": 0.2},
        {"symbol": "D", "probability": 0.1},
    ]
    codes = {
        "A": "0",
        "B": "10",
        "C": "111",
        "D": "110",
    }

    metrics = build_metrics(symbols, codes)

    assert set(metrics.keys()) == {
        "entropy",
        "average_length",
        "redundancy",
        "efficiency",
        "is_prefix_free",
        "kraft_sum",
    }
    assert_almost_equal(float(metrics["average_length"]), 1.9)
    assert metrics["is_prefix_free"] is True
    assert 0.0 <= float(metrics["efficiency"]) <= 1.0
    assert_almost_equal(float(metrics["kraft_sum"]), 1.0)


if __name__ == "__main__":
    test_entropy_for_uniform_distribution_of_four_symbols_is_two()
    test_average_length_for_simple_huffman_code()
    test_prefix_free_code_is_detected_as_valid()
    test_non_prefix_free_code_is_detected_as_invalid()
    test_duplicate_code_is_not_prefix_free()
    test_kraft_sum_for_complete_binary_prefix_code_is_one()
    test_kraft_sum_for_simple_huffman_code_is_one()
    test_efficiency_is_between_zero_and_one()
    test_redundancy_is_average_length_minus_entropy()
    test_build_metrics_returns_all_required_fields()
    print("test_metrics.py: OK")
