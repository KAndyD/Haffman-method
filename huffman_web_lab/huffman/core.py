"""
Core Huffman algorithm module.

This module contains a pure Python implementation of the Huffman coding
algorithm. It does not depend on the web layer and can be tested separately.
The implementation is deterministic: equal probabilities are resolved by the
original insertion order, so repeated runs produce stable codes and trees.
"""

from __future__ import annotations

from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import count
from typing import Any


@dataclass(frozen=True)
class HuffmanNode:
    """A node of a Huffman tree.

    Leaf nodes contain a symbol. Internal nodes have no symbol and reference
    left and right children.

    The ``order`` field is used only to make heap operations deterministic when
    several nodes have the same probability.
    """

    probability: float
    order: int
    symbol: str | None = None
    left: "HuffmanNode | None" = None
    right: "HuffmanNode | None" = None

    @property
    def is_leaf(self) -> bool:
        return self.left is None and self.right is None


HeapItem = tuple[float, int, HuffmanNode]


def build_huffman_tree(symbols: list[dict[str, Any]]) -> tuple[HuffmanNode, list[dict[str, Any]]]:
    """Build a deterministic Huffman tree.

    Args:
        symbols: A list of dictionaries with keys ``symbol`` and ``probability``.

    Returns:
        A tuple ``(root, steps)`` where ``root`` is the Huffman tree root and
        ``steps`` is a JSON-serializable merge history.

    Notes:
        Full input validation is implemented later in ``huffman.validation``.
        This function still performs minimal defensive checks because the core
        module should fail clearly when called incorrectly.
    """

    if not symbols:
        raise ValueError("Cannot build a Huffman tree for an empty alphabet.")

    order_counter = count()
    heap: list[HeapItem] = []

    for item in symbols:
        try:
            symbol = str(item["symbol"])
            probability = float(item["probability"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("Each item must contain a symbol and a numeric probability.") from exc

        order = next(order_counter)
        node = HuffmanNode(probability=probability, order=order, symbol=symbol)
        heappush(heap, (node.probability, node.order, node))

    steps: list[dict[str, Any]] = []

    if len(heap) == 1:
        return heap[0][2], steps

    step_number = 1

    while len(heap) > 1:
        _, _, left = heappop(heap)
        _, _, right = heappop(heap)

        combined_probability = _clean_probability(left.probability + right.probability)
        parent_order = next(order_counter)
        parent = HuffmanNode(
            probability=combined_probability,
            order=parent_order,
            left=left,
            right=right,
        )

        steps.append(
            {
                "step": step_number,
                "left": summarize_node(left),
                "right": summarize_node(right),
                "combined_probability": combined_probability,
                "new_node": summarize_node(parent),
            }
        )

        heappush(heap, (parent.probability, parent.order, parent))
        step_number += 1

    return heap[0][2], steps


def generate_codes(root: HuffmanNode) -> dict[str, str]:
    """Generate Huffman codes for all leaves of the tree.

    For a single-symbol alphabet, the code is defined as ``"0"``. This keeps
    encoding and decoding practical for the educational web application.
    """

    codes: dict[str, str] = {}

    def walk(node: HuffmanNode, prefix: str) -> None:
        if node.is_leaf:
            if node.symbol is None:
                raise ValueError("Leaf node must contain a symbol.")
            codes[node.symbol] = prefix or "0"
            return

        if node.left is not None:
            walk(node.left, prefix + "0")
        if node.right is not None:
            walk(node.right, prefix + "1")

    walk(root, "")
    return codes


def build_huffman_code(symbols: list[dict[str, Any]]) -> dict[str, Any]:
    """Build Huffman codes and return a JSON-serializable result.

    Result format:
        {
            "codes": {"A": "0", "B": "10", ...},
            "tree": {...},
            "steps": [...]
        }
    """

    root, steps = build_huffman_tree(symbols)
    codes = generate_codes(root)

    return {
        "codes": codes,
        "tree": serialize_tree(root),
        "steps": steps,
    }


def serialize_tree(node: HuffmanNode) -> dict[str, Any]:
    """Convert a Huffman tree node to a JSON-serializable dictionary."""

    result: dict[str, Any] = {
        "symbol": node.symbol,
        "probability": _clean_probability(node.probability),
        "label": get_node_label(node),
        "is_leaf": node.is_leaf,
    }

    if node.left is not None:
        result["left"] = serialize_tree(node.left)
    else:
        result["left"] = None

    if node.right is not None:
        result["right"] = serialize_tree(node.right)
    else:
        result["right"] = None

    return result


def summarize_node(node: HuffmanNode) -> dict[str, Any]:
    """Return a compact JSON-serializable node summary for merge steps."""

    return {
        "symbol": node.symbol,
        "probability": _clean_probability(node.probability),
        "label": get_node_label(node),
        "is_leaf": node.is_leaf,
    }


def get_node_label(node: HuffmanNode) -> str:
    """Build a human-readable label for a leaf or internal subtree."""

    if node.is_leaf:
        return str(node.symbol)

    leaf_symbols = sorted(_collect_leaf_symbols(node))
    return "+".join(leaf_symbols)


def _collect_leaf_symbols(node: HuffmanNode) -> list[str]:
    if node.is_leaf:
        return [str(node.symbol)]

    symbols: list[str] = []
    if node.left is not None:
        symbols.extend(_collect_leaf_symbols(node.left))
    if node.right is not None:
        symbols.extend(_collect_leaf_symbols(node.right))
    return symbols


def _clean_probability(value: float) -> float:
    """Reduce floating-point noise in sums while keeping numeric values."""

    return round(float(value), 12)
