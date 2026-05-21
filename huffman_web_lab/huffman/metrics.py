"""
Code quality metrics for Huffman Code Lab.

This module contains pure functions for evaluating a binary prefix code:
- entropy of the source;
- average code length;
- redundancy;
- efficiency;
- prefix-free property;
- Kraft sum.

The module does not depend on the web layer and uses only Python standard
library functionality.
"""

from __future__ import annotations

from math import isfinite, log2
from typing import Any

METRIC_DECIMAL_PLACES = 12


def calculate_entropy(symbols: list[dict[str, Any]]) -> float:
    """Calculate source entropy in bits per symbol.

    Formula:
        H = -sum(p_i * log2(p_i))

    Args:
        symbols: A list of dictionaries with keys ``symbol`` and ``probability``.

    Returns:
        Entropy measured in bits per symbol.
    """

    entropy = 0.0

    for index, item in enumerate(symbols, start=1):
        probability = _read_probability(item, index)
        entropy -= probability * log2(probability)

    return _clean_float(entropy)


def calculate_average_length(symbols: list[dict[str, Any]], codes: dict[str, str]) -> float:
    """Calculate average code length in bits per symbol.

    Formula:
        L = sum(p_i * len(code_i))
    """

    _ensure_codes_mapping(codes)

    average_length = 0.0

    for index, item in enumerate(symbols, start=1):
        symbol = _read_symbol(item, index)
        probability = _read_probability(item, index)

        if symbol not in codes:
            raise ValueError(f"Code for symbol {symbol!r} is missing.")

        code = _read_code(codes[symbol], symbol)
        average_length += probability * len(code)

    return _clean_float(average_length)


def calculate_redundancy(entropy: float, average_length: float) -> float:
    """Calculate code redundancy.

    Formula:
        R = L - H
    """

    entropy = _read_metric_value(entropy, "Entropy")
    average_length = _read_metric_value(average_length, "Average length")
    return _clean_float(average_length - entropy)


def calculate_efficiency(entropy: float, average_length: float) -> float:
    """Calculate code efficiency as a value from 0 to 1.

    Formula:
        eta = H / L

    If ``average_length`` is 0, efficiency is defined as 0 to avoid division by
    zero. The final value is clamped to the range [0, 1], because tiny floating
    point deviations or manually supplied non-optimal inputs should not produce
    an impossible percentage for the UI.
    """

    entropy = _read_metric_value(entropy, "Entropy")
    average_length = _read_metric_value(average_length, "Average length")

    if average_length == 0:
        return 0.0

    efficiency = entropy / average_length
    efficiency = max(0.0, min(1.0, efficiency))
    return _clean_float(efficiency)


def is_prefix_free(codes: dict[str, str]) -> bool:
    """Return True if no codeword is a prefix of another codeword."""

    try:
        code_values = [_read_code(code, str(symbol)) for symbol, code in codes.items()]
    except (AttributeError, ValueError):
        return False

    for first_index, first_code in enumerate(code_values):
        for second_index, second_code in enumerate(code_values):
            if first_index == second_index:
                continue
            if second_code.startswith(first_code):
                return False

    return True


def calculate_kraft_sum(codes: dict[str, str]) -> float:
    """Calculate Kraft sum for a binary code.

    Formula:
        K = sum(2^(-len(code_i)))

    For every valid binary prefix code, the Kraft sum must be less than or equal
    to 1.
    """

    _ensure_codes_mapping(codes)

    kraft_sum = 0.0

    for symbol, code in codes.items():
        code = _read_code(code, str(symbol))
        kraft_sum += 2 ** (-len(code))

    return _clean_float(kraft_sum)


def build_metrics(symbols: list[dict[str, Any]], codes: dict[str, str]) -> dict[str, float | bool]:
    """Build a combined metrics dictionary for frontend/API usage."""

    entropy = calculate_entropy(symbols)
    average_length = calculate_average_length(symbols, codes)
    redundancy = calculate_redundancy(entropy, average_length)
    efficiency = calculate_efficiency(entropy, average_length)
    prefix_free = is_prefix_free(codes)
    kraft_sum = calculate_kraft_sum(codes)

    return {
        "entropy": entropy,
        "average_length": average_length,
        "redundancy": redundancy,
        "efficiency": efficiency,
        "is_prefix_free": prefix_free,
        "kraft_sum": kraft_sum,
    }


def _read_symbol(item: dict[str, Any], index: int) -> str:
    try:
        symbol = str(item["symbol"])
    except (KeyError, TypeError) as exc:
        raise ValueError(f"Item #{index} does not contain a valid symbol.") from exc

    if symbol == "":
        raise ValueError(f"Symbol in item #{index} must not be empty.")

    return symbol


def _read_probability(item: dict[str, Any], index: int) -> float:
    try:
        probability = float(item["probability"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"Probability for item #{index} must be a number.") from exc

    if not isfinite(probability):
        raise ValueError(f"Probability for item #{index} must be finite.")

    if probability <= 0:
        raise ValueError(f"Probability for item #{index} must be greater than 0.")

    return probability


def _ensure_codes_mapping(codes: dict[str, str]) -> None:
    if not isinstance(codes, dict):
        raise ValueError("Codes must be provided as a dictionary.")


def _read_code(code: str, symbol: str) -> str:
    if not isinstance(code, str):
        raise ValueError(f"Code for symbol {symbol!r} must be a string.")

    if any(bit not in {"0", "1"} for bit in code):
        raise ValueError(f"Code for symbol {symbol!r} must contain only 0 and 1.")

    return code


def _read_metric_value(value: float, name: str) -> float:
    try:
        numeric_value = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a number.") from exc

    if not isfinite(numeric_value):
        raise ValueError(f"{name} must be finite.")

    return numeric_value


def _clean_float(value: float) -> float:
    """Reduce harmless floating-point noise while keeping a numeric float."""

    return round(float(value), METRIC_DECIMAL_PLACES)
