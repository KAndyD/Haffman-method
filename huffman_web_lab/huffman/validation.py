"""
Input validation utilities for Huffman Code Lab.

This module is independent from the web layer. It converts raw user-like input
into a clean internal representation and raises clear ``ValueError`` exceptions
when the input cannot be used to build a Huffman code.
"""

from __future__ import annotations

from math import isfinite
from typing import Any

PROBABILITY_SUM_TOLERANCE = 1e-9
NORMALIZATION_DECIMAL_PLACES = 12

NormalizedSymbol = dict[str, str | float]


def validate_symbols(symbols: list[dict[str, Any]]) -> list[NormalizedSymbol]:
    """Validate an alphabet with probabilities.

    Args:
        symbols: A list of dictionaries in the form::

            [
                {"symbol": "A", "probability": 0.4},
                {"symbol": "B", "probability": 0.6},
            ]

    Returns:
        A normalized internal representation where symbols are stripped strings
        and probabilities are finite positive floats.

    Raises:
        ValueError: If the alphabet is empty, a symbol is invalid, probabilities
        are invalid, symbols are duplicated, or the probability sum is not 1.
    """

    normalized = _normalize_common_fields(symbols, probability_name="Probability")
    probability_sum = _clean_float(sum(float(item["probability"]) for item in normalized))

    if abs(probability_sum - 1.0) > PROBABILITY_SUM_TOLERANCE:
        raise ValueError(
            "The sum of probabilities must be equal to 1. "
            f"Current sum: {probability_sum}."
        )

    return normalized


def normalize_symbols(symbols: list[dict[str, Any]]) -> list[NormalizedSymbol]:
    """Treat probabilities as positive weights and normalize them to sum to 1.

    Example:
        ``40, 30, 20, 10`` becomes ``0.4, 0.3, 0.2, 0.1``.
    """

    normalized_weights = _normalize_common_fields(symbols, probability_name="Weight")
    total_weight = sum(float(item["probability"]) for item in normalized_weights)

    if total_weight <= 0:
        raise ValueError("The total weight must be greater than 0.")

    result: list[NormalizedSymbol] = []

    for item in normalized_weights:
        probability = round(
            float(item["probability"]) / total_weight,
            NORMALIZATION_DECIMAL_PLACES,
        )
        result.append(
            {
                "symbol": str(item["symbol"]),
                "probability": probability,
            }
        )

    # After rounding, compensate the last value so that the displayed/internal
    # distribution sums to exactly 1 within the chosen decimal precision.
    rounded_sum = round(
        sum(float(item["probability"]) for item in result),
        NORMALIZATION_DECIMAL_PLACES,
    )
    correction = round(1.0 - rounded_sum, NORMALIZATION_DECIMAL_PLACES)

    if result and correction != 0:
        result[-1]["probability"] = round(
            float(result[-1]["probability"]) + correction,
            NORMALIZATION_DECIMAL_PLACES,
        )

    return result


def get_probability_sum(symbols: list[dict[str, Any]]) -> float:
    """Return the sum of numeric probability values.

    The function performs the same basic parsing as validation, so invalid
    values fail early with a clear ``ValueError``.
    """

    normalized = _normalize_common_fields(symbols, probability_name="Probability")
    return _clean_float(sum(float(item["probability"]) for item in normalized))


def _normalize_common_fields(
    symbols: list[dict[str, Any]],
    *,
    probability_name: str,
) -> list[NormalizedSymbol]:
    """Validate fields shared by strict validation and weight normalization."""

    if not isinstance(symbols, list):
        raise ValueError("Symbols must be provided as a list.")

    if not symbols:
        raise ValueError("The alphabet must contain at least one symbol.")

    seen_symbols: set[str] = set()
    normalized: list[NormalizedSymbol] = []

    for index, item in enumerate(symbols, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Item #{index} must be an object with symbol and probability.")

        symbol = _parse_symbol(item, index)
        probability = _parse_positive_number(item, index, probability_name)

        if symbol in seen_symbols:
            raise ValueError(f"Duplicate symbol found: {symbol!r}.")

        seen_symbols.add(symbol)
        normalized.append(
            {
                "symbol": symbol,
                "probability": probability,
            }
        )

    return normalized


def _parse_symbol(item: dict[str, Any], index: int) -> str:
    if "symbol" not in item:
        raise ValueError(f"Item #{index} does not contain a symbol.")

    raw_symbol = item["symbol"]

    if raw_symbol is None:
        raise ValueError(f"Symbol in item #{index} must not be empty.")

    symbol = str(raw_symbol).strip()

    if not symbol:
        raise ValueError(f"Symbol in item #{index} must not be empty.")

    return symbol


def _parse_positive_number(item: dict[str, Any], index: int, value_name: str) -> float:
    if "probability" not in item:
        raise ValueError(f"Item #{index} does not contain a probability.")

    raw_value = item["probability"]

    if isinstance(raw_value, bool):
        raise ValueError(f"{value_name} for symbol in item #{index} must be a number.")

    try:
        value = float(raw_value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{value_name} for symbol in item #{index} must be a number.") from exc

    if not isfinite(value):
        raise ValueError(f"{value_name} for symbol in item #{index} must be finite.")

    if value <= 0:
        raise ValueError(f"{value_name} for symbol in item #{index} must be greater than 0.")

    return _clean_float(value)


def _clean_float(value: float) -> float:
    """Reduce harmless floating-point noise while keeping a numeric float."""

    return round(float(value), NORMALIZATION_DECIMAL_PLACES)
