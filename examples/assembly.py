"""Three independent colored parts with assembly and print-space placements."""

from pathlib import Path

import trimesh

from firform import Design
from firform.contracts import Connection, load_assembly, write_json


def translation(x: float, y: float, z: float) -> list[list[float]]:
    return trimesh.transformations.translation_matrix([x, y, z]).tolist()


def build(output: Path) -> None:
    design = Design("three-part-study")
    design.add(
        "base",
        trimesh.creation.box([40, 30, 4]),
        color="#355070",
        transform=translation(0, 0, 2),
        print_transform=translation(0, 0, 2),
    )
    design.add(
        "column",
        trimesh.creation.cylinder(radius=4, height=20, sections=48),
        color="#d4a548",
        transform=translation(0, 0, 14),
        print_transform=translation(0, 0, 10),
    )
    design.add(
        "cap",
        trimesh.creation.box([20, 20, 4]),
        color="#bb5566",
        transform=translation(0, 0, 26),
        print_transform=translation(0, 0, 2),
    )
    path = design.write(output)
    # Explicit authored metadata; source stays editable and no repair is performed.
    assembly = load_assembly(path)
    assembly.connections = [
        Connection(parts=("base", "column"), method="adhesive"),
        Connection(parts=("column", "cap"), method="adhesive"),
    ]
    assembly.assembly_sequence = ["base", "column", "cap"]
    # This script owns its new output and deliberately updates its own manifest.
    path.unlink()
    write_json(path, assembly.model_dump())
