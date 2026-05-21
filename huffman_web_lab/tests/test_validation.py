"""
Tests for input validation utilities.

The tests use plain ``assert`` statements and can be launched directly with
standard Python:

    python tests/test_validation.py
"""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from huffman.validation import get_probability_sum, normalize_symbols, validate_symbols


def assert_raises_value_error(func, expected_text: str) -> None:
    try:
        func()
    except ValueError as exc:
        message = str(exc)
        assert expected_text in message, f"Expected {expected_text!r} in {message!r}"
    else:
        raise AssertionError("Expected ValueError, but no exception was raised.")


def test_valid_input_is_normalized_to_internal_structure() -> None:
    symbols = [
        {"symbol": " A ", "probability": "0.4"},
        {"symbol": "B", "probability": 0.3},
        {"symbol": "C", "probability": 0.2},
        {"symbol": "D", "probability": 0.1},
    ]

    result = validate_symbols(symbols)

    assert result == [
        {"symbol": "A", "probability": 0.4},
        {"symbol": "B", "probability": 0.3},
        {"symbol": "C", "probability": 0.2},
        {"symbol": "D", "probability": 0.1},
    ]


def test_empty_list_is_rejected() -> None:
    assert_raises_value_error(
        lambda: validate_symbols([]),
        "alphabet must contain at least one symbol",
    )


def test_empty_symbol_is_rejected() -> None:
    assert_raises_value_error(
        lambda: validate_symbols([{"symbol": "   ", "probability": 1.0}]),
        "must not be empty",
    )


def test_duplicate_symbol_is_rejected() -> None:
    assert_raises_value_error(
        lambda: validate_symbols(
            [
                {"symbol": "A", "probability": 0.5},
                {"symbol": "A", "probability": 0.5},
            ]
        ),
        "Duplicate symbol",
    )


def test_negative_probability_is_rejected() -> None:
    assert_raises_value_error(
        lambda: validate_symbols(
            [
                {"symbol": "A", "probability": -0.1},
                {"symbol": "B", "probability": 1.1},
            ]
        ),
        "greater than 0",
    )


def test_zero_probability_is_rejected() -> None:
    assert_raises_value_error(
        lambda: validate_symbols(
            [
                {"symbol": "A", "probability": 0},
                {"symbol": "B", "probability": 1.0},
            ]
        ),
        "greater than 0",
    )


def test_non_numeric_probability_is_rejected() -> None:
    assert_raises_value_error(
        lambda: validate_symbols(
            [
                {"symbol": "A", "probability": "abc"},
                {"symbol": "B", "probability": 1.0},
            ]
        ),
        "must be a number",
    )


def test_probability_sum_less_than_one_is_rejected() -> None:
    assert_raises_value_error(
        lambda: validate_symbols(
            [
                {"symbol": "A", "probability": 0.4},
                {"symbol": "B", "probability": 0.4},
            ]
        ),
        "sum of probabilities must be equal to 1",
    )


def test_probability_sum_greater_than_one_is_rejected() -> None:
    assert_raises_value_error(
        lambda: validate_symbols(
            [
                {"symbol": "A", "probability": 0.7},
                {"symbol": "B", "probability": 0.7},
            ]
        ),
        "sum of probabilities must be equal to 1",
    )


def test_weight_normalization_works_for_common_example() -> None:
    symbols = [
        {"symbol": "A", "probability": 40},
        {"symbol": "B", "probability": 30},
        {"symbol": "C", "probability": 20},
        {"symbol": "D", "probability": 10},
    ]

    result = normalize_symbols(symbols)

    assert result == [
        {"symbol": "A", "probability": 0.4},
        {"symbol": "B", "probability": 0.3},
        {"symbol": "C", "probability": 0.2},
        {"symbol": "D", "probability": 0.1},
    ]
    assert abs(sum(float(item["probability"]) for item in result) - 1.0) < 1e-12


def test_probability_sum_helper() -> None:
    symbols = [
        {"symbol": "A", "probability": 0.4},
        {"symbol": "B", "probability": 0.3},
        {"symbol": "C", "probability": 0.2},
        {"symbol": "D", "probability": 0.1},
    ]

    assert get_probability_sum(symbols) == 1.0


def test_boolean_probability_is_rejected() -> None:
    assert_raises_value_error(
        lambda: validate_symbols([{"symbol": "A", "probability": True}]),
        "must be a number",
    )


if __name__ == "__main__":
    test_valid_input_is_normalized_to_internal_structure()
    test_empty_list_is_rejected()
    test_empty_symbol_is_rejected()
    test_duplicate_symbol_is_rejected()
    test_negative_probability_is_rejected()
    test_zero_probability_is_rejected()
    test_non_numeric_probability_is_rejected()
    test_probability_sum_less_than_one_is_rejected()
    test_probability_sum_greater_than_one_is_rejected()
    test_weight_normalization_works_for_common_example()
    test_probability_sum_helper()
    test_boolean_probability_is_rejected()
    print("test_validation.py: OK")
