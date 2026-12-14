"""Direct build123d modeling; no framework-specific geometry language."""

from pathlib import Path

from build123d import Box, Cylinder

from firform import Design


def build(output: Path) -> None:
    solid = Box(30, 20, 8) - Cylinder(3, 12)
    design = Design("cad-plate")
    design.add("plate", solid, color="#d9a441")
    design.write(output)
