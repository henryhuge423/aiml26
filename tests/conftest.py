"""Ensure local test scratch directory exists in fresh checkouts and extracted archives."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
(ROOT / ".test_tmp").mkdir(exist_ok=True)
