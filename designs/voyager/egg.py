"""Voyager R2. Build in a fresh directory with uv run --extra cad python egg.py OUTPUT."""

import sys
from pathlib import Path

import manifold3d
import numpy as np
import trimesh
from manifold3d import CrossSection as CS
from manifold3d import Manifold as M

from cadkit import Design
from cadkit.contracts import Connection, Profile, load_assembly, write_json
from cadkit.inspection import clearance, inspect
from cadkit.manufacturing import analyze
from cadkit.packaging import package
from cadkit.visualization import render, section

PROFILE = Profile(
    max_weight_g=25,
    adhesives_allowed=False,
    print_duration_target_minutes=60,
    durability_targets=["40–50 ft accidental fall, physically unverified"],
)


def cylinder(r, h, z=0, n=32):
    return M.cylinder(h, r, circular_segments=n).translate((0, 0, z))


def band():
    return cylinder(33, 2.4, n=96) - cylinder(29.4, 4, -1, 96)


def lace(body, offset=20):
    for a in (offset, offset + 180):
        tab = cylinder(3.8, 2.4).translate((28.6, 0, 0)).rotate((0, 0, a))
        hole = cylinder(1.65, 6, -1).translate((28.6, 0, 0)).rotate((0, 0, a))
        body = (body + tab) - hole
    return body


def rib(radius, height, curve):
    def bend(v):
        x, y, z = v.T
        r, a = curve(z / height)
        return np.column_stack([x + r * np.cos(a), y + r * np.sin(a), z])

    return CS.circle(radius, 14).extrude(height, 27).warp_batch(bend)


def crown(count, twist):
    body = band()
    for i in range(count):
        angle = np.radians((-49 if count == 4 else -10) + 360 * i / count)
        body += rib(2.08, 51, lambda t: (31 - 29.5 * t**1.66, angle + twist * t))
    body += M.cylinder(4, 2.4, 5.7, 32).translate((0, 0, 51))
    # Rounded lug with a peaked opening above a circular pass-through.
    eye = (
        CS.circle(6.5, 40).translate((0, 58)) ^ CS.square((14, 11)).translate((-7, 57))
    ) + CS.square((4, 3)).translate((-2, 52))
    bore = (CS.circle(2.8, 32).translate((0, 58)) + CS.circle(0.09, 12).translate((0, 62.3))).hull()
    body += (eye.hull() - bore).extrude(5).rotate((90, 0, 0)).translate((0, 2.5, 0))
    return lace(body)


def tide(n, sweep):
    body = band()
    for i in range(n):
        a = np.radians(2.5 + 360 * i / n)
        for sign in [-1, 1]:
            body += rib(
                1.54, 32, lambda t: (31 - 18 * (0.4 * t + 0.6 * t * t), a + sign * sweep * t)
            )
            f = 25 / 32
            tip = np.degrees(a + sign * sweep * f)
            start = 31 - 18 * (0.4 * f + 0.6 * f * f)
            foot = M.cylinder(7, 1.1, 6.4, 24).translate((start, 0, 25))
            body += foot.rotate((0, 0, tip))
    body -= cylinder(11.6, 8, 25, 64)
    body -= cylinder(30, 7, 25, 64) - M.cylinder(9, 22, 16, 64).translate((0, 0, 24))
    # Printed wide rim down, turned over for assembly.
    return lace(body, -20).rotate((180, 0, 0)).translate((0, 0, 32))


def canvas(x, z, w, h, angle):
    def billow(v):
        u, y, t = v.T
        f = t / h
        width = np.minimum(w * 0.5, 1.6 + 0.78 * t) * (1 - 0.15 * f)
        return np.column_stack([u * width, y + 1.6 * np.sin(np.pi * f) * (1 - 0.65 * u * u), t])

    blank = CS.square((2, 1.8), center=True).extrude(h, 15).refine(2)
    return blank.warp_batch(billow).rotate((0, 0, angle)).translate((x, 0, z))


def vessel():
    base = band() + M.cube((62, 3, 2.4)).translate((-31, -1.5, 0))

    def deck(z, rx, ry):
        return cylinder(1, 0.4, z, 40).scale((rx, ry, 1))

    base += (deck(0, 20, 4) + deck(6, 25, 8)).hull()
    base += M.cube((9, 10, 4)).translate((-17.5, -5, 5))
    for x, h, w, angle in [(-13, 26, 13, 38), (0, 36, 17, 35), (13, 24, 12, 40)]:
        base += cylinder(1.55, h - 4, 4, 20).translate((x, 0, 0))
        base += canvas(x, 6, w, (h - 6) * 0.55, angle)
        base += canvas(x, 6 + (h - 6) * 0.55, w * 0.8, (h - 6) * 0.45, angle)
    for x in range(-15, 16, 5):
        base -= (
            CS([[(-1.2, 0), (0, -1.35), (1.2, 0), (0, 1.35)]])
            .extrude(22)
            .rotate((90, 0, 0))
            .translate((x, 11, 4.05))
        )
    return lace(base)


def mesh(body):
    m = body.simplify(0.012).to_mesh()
    return trimesh.Trimesh(m.vert_properties[:, :3], m.tri_verts, process=False)


def model(out, count=4, twist=0.52, n=8, sweep=0.754):
    d = Design("voyager-egg", "2")
    for name, body, color, z in [
        ("tide", tide(n, sweep), "#138add", 0),
        ("galleon", vessel(), "#272433", 32),
        ("crown", crown(count, twist), "#fff5d5", 34.4),
    ]:
        m = mesh(body)
        print(name, m.is_volume, m.body_count, m.volume * 0.00124, flush=True)
        d.add(
            name,
            m,
            color=color,
            transform=trimesh.transformations.translation_matrix([0, 0, z]).tolist(),
            print_transform=(
                [[1, 0, 0, 0], [0, -1, 0, 0], [0, 0, -1, 32], [0, 0, 0, 1]]
                if name == "tide"
                else np.eye(4).tolist()
            ),
        )
    p = d.write(out)
    a = load_assembly(p)
    a.assembly_sequence = ["tide", "galleon", "crown"]
    a.connections = [
        Connection(parts=pair, method="cord")
        for pair in [("tide", "galleon"), ("galleon", "crown")]
    ]
    p.unlink()
    write_json(p, a.model_dump())
    return p


def study(out, *args):
    p = model(out, *args)
    print(inspect(p, True)["valid"])
    print([v["overhang_area_mm2_estimate"] for v in analyze(p, PROFILE)["parts"].values()])
    render(p, out / "view.png", camera=(10, -72), size=800)


def checks(out):
    from cadkit.geometry import parts

    items = parts(out / "assembly.json")
    solids = [
        M(
            manifold3d.Mesh(
                np.array(m.vertices, dtype=np.float32), np.array(m.faces, dtype=np.uint32)
            )
        )
        for _, m in items
    ]
    assert all(not b.is_empty() for b in solids)
    # Probe a short straight threading path on either side of the joint.
    probes = [
        cylinder(1.2, 15.2, 25.6).translate((28.6, 0, 0)).rotate((0, 0, a)) for a in (20, 200)
    ]
    report = {
        "cord_probe_diameter_mm": 2.4,
        "cord_probe_z_mm": [25.6, 40.8],
        "probe_overlap_mm3": [[abs((p ^ b).volume()) for b in solids] for p in probes],
        "crown_lift_overlap_mm3": {
            str(i): abs((solids[1] ^ solids[2].translate((0, 0, i))).volume()) for i in range(36)
        },
        "limits": "Rigid 1 mm lift samples only. No knot, printer error or strength model.",
    }
    write_json(out / "fit.json", report)


def exploded(out):
    layout = load_assembly(out / "assembly.json")
    layout.parts[0].transform[2][3] -= 18
    layout.parts[2].transform[2][3] += 47
    path = out / "exploded.json"
    write_json(path, layout.model_dump())
    render(path, out / "previews/stack.png", camera=(16, -75), size=1350)


def build(root):
    import shutil

    p = model(root / "source")
    out = root / "kit"
    print(package(p, out, PROFILE), flush=True)
    checks(out)
    write_json(out / "clearance.json", clearance(p))
    section(p, out / "previews/section.png", [0, 0, 0], [0, 1, 0])
    render(p, out / "previews/portrait.png", camera=(12, -83), size=1450)
    render(p, out / "previews/side.png", view="right", size=900)
    exploded(out)
    for name, diameter in zip(["a", "b", "c", "d"], [2.8, 3.1, 3.3, 3.6], strict=True):
        tab = lace(band()) ^ M.cube((14, 14, 4)).translate((22, -7, -1)).rotate((0, 0, 20))
        center = cylinder(3.6, 2.4).translate((28.6, 0, 0)).rotate((0, 0, 20))
        bore = cylinder(diameter / 2, 4, -1).translate((28.6, 0, 0)).rotate((0, 0, 20))
        m = mesh((tab + center) - bore)
        assert m.is_volume and m.body_count == 1
        folder = out / "coupons"
        folder.mkdir(exist_ok=True)
        m.export(folder / f"{name}-{diameter}.stl")
    shutil.copy2(__file__, out / "egg.py")
    guide = Path(__file__).with_name("EGG.md")
    if guide.exists():
        shutil.copy2(guide, out / "EGG.md")


if __name__ == "__main__":
    build(Path(sys.argv[1]))
