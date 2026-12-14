"""Concept draft: arcane-sanctum (the selected direction, built at draft resolution)."""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
os.environ.setdefault("IGNIS_GOAT_STEP", "0.5")
import design as main  # noqa: E402


def build(output: Path) -> None:
    main.build(output)
