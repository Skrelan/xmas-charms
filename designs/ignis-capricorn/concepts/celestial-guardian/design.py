"""Concept draft: celestial-guardian.

Lightweight geometry for comparison; not manufacturing-validated.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import concepts  # noqa: E402
from design import ORDER, PALETTES  # noqa: E402
from ignis_lib import to_trimesh  # noqa: E402

from cadkit import Design  # noqa: E402


def build(output: Path) -> None:
    solids = concepts.CONCEPTS["celestial-guardian"]()
    design = Design("ignis-concept-celestial-guardian")
    for name in ORDER:
        design.add(name, to_trimesh(solids[name]), color=PALETTES["gold"][name])
    design.write(output)
