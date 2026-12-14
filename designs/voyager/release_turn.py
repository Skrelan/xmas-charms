"""Build the rotating Voyager R4 CAD, fit checks and print kit."""

import shutil
import sys
from pathlib import Path

import manifold3d as md
import numpy as np
from swell import KEEL, PROFILE, SEAM, cylinder, mesh
from turn import CLEARANCE, ENDPLAY, HEIGHT, RADIUS, RIM, model

from cadkit.contracts import load_assembly, write_json
from cadkit.geometry import parts
from cadkit.inspection import inspect
from cadkit.packaging import package
from cadkit.visualization import render, section, viewer


def verify(kit, *, height=HEIGHT, seam=SEAM, seam_z=RIM + ENDPLAY):
    # Check exported coordinates after STL quantization and assembly transforms.
    solids = [
        md.Manifold(
            md.Mesh(np.array(m.vertices, dtype=np.float32), np.array(m.faces, dtype=np.uint32))
        )
        for _, m in parts(kit / "assembly.json")
    ]
    wheel, sea, ship, frame = solids

    def overlap(a, b):
        c = a ^ b
        if c.status() != md.Error.NoError:
            raise ValueError(c.status())
        return abs(c.volume())

    def probe(xy, r, z, h):
        return [[overlap(cylinder(r, h, z).translate((x, y, 0)), b) for b in solids] for x, y in xy]

    samples = []
    # Sea and frame are stationary. Wheel and ship turn as a single unit.
    for angle in range(0, 360, 5):
        for lift in (0, ENDPLAY):
            row = {"angle_deg": angle, "lift_mm": lift}
            for name, part in [("ship", ship), ("wheel", wheel)]:
                moved = part.rotate((0, 0, angle)).translate((0, 0, lift))
                row[name + "_sea"] = overlap(moved, sea)
                row[name + "_frame"] = overlap(moved, frame)
            samples.append(row)
    peaks = {
        key: max(s[key] for s in samples)
        for key in ["ship_sea", "ship_frame", "wheel_sea", "wheel_frame"]
    }
    report = {
        "maximum_overlap_mm3": peaks,
        "radial_clearance_nominal_mm": CLEARANCE,
        "axial_play_nominal_mm": ENDPLAY,
        "keel_probe_1_6mm": probe(KEEL, 0.8, -1, 1 + RIM + ENDPLAY + height + 9),
        "seam_probe_2mm": probe(seam, 1, seam_z - 6, 12),
        "wheel_insertion": [
            overlap(wheel.translate((0, 0, -i)), sea)
            for i in range(int(height + RIM + ENDPLAY) + 2)
        ],
        "ship_lift_over_sea": [overlap(ship.translate((0, 0, i)), sea) for i in range(5)],
        "frame_lift_over_insert": [
            overlap(frame.translate((0, 0, i)), sea + ship) for i in range(63)
        ],
        "limits": "Overlaps in mm³. Lift arrays use 1 mm steps. "
        "Probes test wheel, sea, ship, frame in order. Samples are centered and rigid. "
        "No tilt, knots, friction, printed errors or impact model.",
        "rotation_samples": samples,
    }
    write_json(kit / "fit.json", report)
    print({k: v for k, v in report.items() if k != "rotation_samples"}, flush=True)
    paths = ("wheel_insertion", "ship_lift_over_sea", "frame_lift_over_insert")
    probes = ("keel_probe_1_6mm", "seam_probe_2mm")
    if (
        max(peaks.values()) > 1e-6
        or any(max(report[k]) > 1e-6 for k in paths)
        or any(max(row) > 1e-6 for k in probes for row in report[k])
    ):
        raise ValueError("Interference during rotation, assembly or threading")


def coupons(folder):
    folder.mkdir()
    items = {"pin": cylinder(RADIUS, 6, 0, 64)}
    for gap in (0.25, CLEARANCE, 0.45):
        items[f"gap-{gap}"] = cylinder(8.1, 4, 0, 64) - cylinder(RADIUS + gap, 6, -1, 64)
    for name, body in items.items():
        m = mesh(body)
        assert m.is_volume and m.body_count == 1
        m.export(folder / f"{name}.stl")


def build(root, *, astrolabe=False):
    if astrolabe:
        import astrolabe as r5

        p = r5.model(root / "source")
    else:
        p = model(root / "source")
    out = root / "kit"
    result = package(p, out, PROFILE)
    if not result["geometry_valid"]:
        raise ValueError("Invalid STL")
    write_json(out / "inspection.json", inspect(p))
    if astrolabe:
        verify(out, height=r5.HEIGHT, seam=r5.SEAM, seam_z=r5.DECK)
    else:
        verify(out)
    viewer(p, out / "turn.html", rotate_z=("ship", "wheel"))
    layout = load_assembly(p)
    for part, shift in zip(layout.parts, [-35, 0, 21, 92], strict=True):
        part.transform[2][3] += shift
    write_json(out / "layers.json", layout.model_dump())
    render(out / "layers.json", out / "previews/order.png", camera=(16, -80), size=1250)
    section(p, out / "previews/pivot.png", [0, 0, 0], [1, 0, 0])
    render(p, out / "previews/underside.png", camera=(-42, -87), size=840)
    coupons(out / "coupons")
    files = ["turn.py", "swell.py", "egg.py", "release_turn.py", "studio.py"]
    files += ["astrolabe.py", "ASTROLABE.md"] if astrolabe else ["TURN.md"]
    for name in files:
        source = Path(__file__).with_name(name)
        if source.exists():
            shutil.copy2(source, out / name)


if __name__ == "__main__":
    build(Path(sys.argv[1]), astrolabe="--astrolabe" in sys.argv[2:])
