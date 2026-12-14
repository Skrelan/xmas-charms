"""Run with uv run --extra cad python designs/voyager/release_swell.py NEW_FOLDER."""

import shutil
import sys
from pathlib import Path

import manifold3d as md
import numpy as np
from swell import KEEL, PROFILE, SEAM, cylinder, mesh, model

from cadkit.contracts import load_assembly, write_json
from cadkit.geometry import parts
from cadkit.inspection import inspect
from cadkit.packaging import package
from cadkit.visualization import render, section


def fit(kit):
    items = parts(kit / "assembly.json")
    sea, ship, cage = [
        md.Manifold(
            md.Mesh(np.array(m.vertices, dtype=np.float32), np.array(m.faces, dtype=np.uint32))
        )
        for _, m in items
    ]
    assert all(not solid.is_empty() for solid in [sea, ship, cage])

    def probe(points, r, h):
        return [
            [
                abs((cylinder(r, h, -1).translate((x, y, 0)) ^ solid).volume())
                for solid in (sea, ship, cage)
            ]
            for x, y in points
        ]

    def lift(a, b, h):
        return [abs((a.translate((0, 0, i)) ^ b).volume()) for i in range(h + 1)]

    report = {
        "units": "mm and mm³",
        "ship_lift_over_sea_mm3": lift(ship, sea, 7),
        "frame_lift_over_insert_mm3": lift(cage, ship + sea, 62),
        "keel_1_6mm_probe_to_z23_mm3": probe(KEEL, 0.8, 24),
        "seam_2mm_probe_to_z9_mm3": probe(SEAM, 1, 10),
        "limitations": "Lift array index is displacement in mm. 1 mm steps. "
        "Probe columns sea, ship, frame. Rigid nominal geometry only. "
        "Cord routing, knots, print variation and impacts untested.",
    }
    write_json(kit / "fit.json", report)
    print(report, flush=True)


def build(root):
    path = model(root / "source")
    kit = root / "kit"
    print(package(path, kit, PROFILE), flush=True)
    write_json(kit / "inspection.json", inspect(path))
    fit(kit)
    layout = load_assembly(path)
    layout.parts[1].transform[2][3] += 23
    layout.parts[2].transform[2][3] += 96
    write_json(kit / "layers.json", layout.model_dump())
    render(kit / "layers.json", kit / "previews/order.png", camera=(13, -83), size=1400)
    section(path, kit / "previews/through-keel.png", [0, 0, 0], [1, 0, 0])
    render(path, kit / "previews/front.png", view="front", size=1080)
    for name in ["egg.py", "swell.py", "studio.py", "release_swell.py", "SWELL.md"]:
        source = Path(__file__).with_name(name)
        if source.exists():
            shutil.copy2(source, kit / name)
    folder = kit / "coupons"
    folder.mkdir()
    for name, h in [("ring", 3), ("tab", 2.4)]:
        body = md.Manifold.cube((32, 8, h))
        for i, d in enumerate([2.1, 2.36, 2.9, 3.2]):
            body -= cylinder(d / 2, h + 2, -1).translate((4 + i * 8, 4, 0))
        m = mesh(body)
        assert m.is_volume
        m.export(folder / f"{name}.stl")


if __name__ == "__main__":
    build(Path(sys.argv[1]))
