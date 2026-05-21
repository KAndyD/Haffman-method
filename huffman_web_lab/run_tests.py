"""
Run the Huffman Code Lab test suite with standard Python.

Usage:
    python run_tests.py
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent

TEST_FILES = [
    PROJECT_ROOT / "tests" / "test_huffman_core.py",
    PROJECT_ROOT / "tests" / "test_validation.py",
    PROJECT_ROOT / "tests" / "test_metrics.py",
    PROJECT_ROOT / "tests" / "test_integration.py",
]


def run_test_file(path: Path) -> None:
    print(f"\n=== Running {path.relative_to(PROJECT_ROOT)} ===")
    result = subprocess.run([sys.executable, str(path)], cwd=PROJECT_ROOT)
    if result.returncode != 0:
        raise SystemExit(result.returncode)


def main() -> None:
    for test_file in TEST_FILES:
        if not test_file.exists():
            raise SystemExit(f"Test file not found: {test_file}")
        run_test_file(test_file)

    print("\nAll Huffman Code Lab tests passed successfully.")


if __name__ == "__main__":
    main()
