"""Voyager R1. Run with uv run --extra cad python designs/voyager/voyager.py OUTPUT."""

import shutil
import sys
from pathlib import Path

import numpy as np
import trimesh
from manifold3d import CrossSection as CS
from manifold3d import FillRule

from cadkit import Design
from cadkit.contracts import Connection, Profile, load_assembly, write_json
from cadkit.inspection import clearance
from cadkit.packaging import package
from cadkit.visualization import render, section


def disc(x, y, r):
    return CS.circle(r, 32).translate((x, y))


def line(a, b, width):
    return (disc(*a, width / 2) + disc(*b, width / 2)).hull()


def poly(points):
    return CS([points], FillRule.EvenOdd)


def spiral(x, y, r, angle, sign=1, width=2.3):
    t = np.linspace(0, 1, 72)
    a = angle + sign * 6.9 * t
    points = np.column_stack((np.cos(a), np.sin(a))) * (r * (1 - 0.82 * t))[:, None] + [x, y]
    return sum((line(p, q, width) for p, q in zip(points, points[1:])), CS())


def ship():
    # Stepped stern, sheer line, bowsprit and a pierced gun deck.
    s = poly(
        [
            (-24, -3),
            (-16, -3),
            (-15, -6),
            (-9, -6),
            (-8, -8),
            (12, -8),
            (22, -5),
            (27, -4),
            (19, -15),
            (12, -18),
            (-16, -18),
            (-22, -12),
        ]
    )
    s += line((17, -9), (32, -1), 2.4)
    for x in range(-17, 18, 5):
        s -= disc(x, -11, 1.12)
    for x, h, w in [(-16, 15, 11), (0, 25, 16), (15, 17, 11)]:
        s += line((x, -10), (x, h), 2.5)
        for top, wide in [(h - 4, w * 0.76), ((h - 4 - 5) / 2, w)]:
            low = (h - 4 - 5) / 2 + 2 if top == h - 4 else (-2 if x < 0 else -5)
            # Billowing canvas, scalloped foot.
            t = np.linspace(0, 1, 18)
            arc = wide * 0.19 * np.sin(np.pi * t)
            y = top + (low - top) * t
            sail = poly(
                [
                    (x - wide * 0.43, top),
                    (x + wide * 0.43, top),
                    *zip(x + wide * (0.43 + 0.1 * t) + arc, y),
                    *zip(x + wide * (0.53 - 1.06 * t), low + 1.3 * np.sin(np.pi * t)),
                    *zip((x - wide * (0.43 + 0.1 * t) + arc)[::-1], y[::-1]),
                ]
            )
            s += sail
        s += poly([(x + 1, h), (x - 5, h + 1), (x - 10, h - 1), (x - 5, h - 2), (x + 1, h - 3)])
    return s


def outline(style, r):
    a = np.linspace(0, 2 * np.pi, 180, endpoint=False)
    if style == "compass":
        return poly([(0, r), (r * 1.17, 0), (0, -r), (-r * 1.17, 0)]).offset(10).scale((0.8, 0.8))
    return poly(np.column_stack((r * np.cos(a) * (0.86 if style == "storm" else 1), r * np.sin(a))))


def layers(style):
    final = style == "voyager"
    frame, boat, sea = [
        outline(style, r) - outline(style, r - w) for r, w in [(40, 4), (37, 3), (35, 2.6)]
    ]
    boat += ship().scale((0.85 if style == "compass" else 1, 1))
    if final:
        boat += line((0, 24), (0, 33), 3)
        boat += line((-33, -10), (-16, -16), 3.4) + line((13, -16), (32, -12), 3.4)
    else:
        boat += line((-32, -15), (32, -15), 3.4)
    for side in (-1, 1):
        frame += spiral(
            side * (26 if final else 29), 9, 10 if final else 9, 0 if side == 1 else np.pi, side
        )
    if style == "compass":
        frame += poly([(0, 39), (-6, 30), (0, 20), (6, 30)])
        frame -= disc(0, 30, 2)
    elif style == "storm":
        sea += spiral(-17, 0, 15, -np.pi / 2, -1, 4)
        frame += disc(12, 22, 9) - disc(9, 24, 8)
    else:
        frame += line((0, 38), (0, 26), 2.8)
        frame += poly([(0, 35), (-6, 29), (0, 24), (6, 29)]) - disc(0, 29, 2)
    x = np.linspace(-36, 36, 140)
    for i in range(3):
        y = -15 - i * 6 + 2 * np.sin(0.28 * x + i * 1.7) + 0.003 * x * x
        if final:
            y = -16 - i * 6.4 + 2.6 * np.sin(0.235 * x + i * 0.58) + 0.003 * x * x
        sea += poly([*zip(x, y), *zip(x[::-1], (y - 3.3)[::-1])])
    if final:
        sea += spiral(-23, -8, 8.8, -1.5, -1, 3.2)
    sea += spiral(21, -10, 7.6, -1.5, 1, 3)
    if not final:
        sea += spiral(-17, -17, 6.8, -1.5, -1, 2.8)
    sea = sea ^ outline(style, 35)
    boat = boat ^ outline(style, 37)
    for name, form, color, depth in [
        ("frame", frame, "#fff9e5", 3),
        ("ship", boat, "#232837", 2.4),
        ("surf", sea, "#1685dc", 2.4),
    ]:
        form += line((0, 33), (0, 40), 12) + line((0, -33), (0, -35), 10)
        if final:
            form = form.offset(1.05).offset(-1.05).offset(-0.75).offset(0.75)
        form -= disc(0, 40, 2.8) + disc(0, -35, 1.6)
        form = form.offset(0.65).offset(-0.65).offset(-0.42).offset(0.42).simplify(0.05)
        if len(form.decompose()) != 1:
            raise ValueError(f"{name} is disconnected")
        yield name, form, color, depth


def solid(form, depth, step):
    if step:
        from build123d import Face, Solid, Wire

        def wire(p):
            return Wire.make_polygon([(float(x), float(y), 0) for x, y in p])

        outer, *holes = form.to_polygons()
        body = Solid.extrude(Face(wire(outer), [wire(p) for p in holes]), (0, 0, depth))
        assert body.is_valid and abs(body.volume - form.area() * depth) < 0.01
        return body
    m = form.extrude(depth).to_mesh()
    return trimesh.Trimesh(m.vert_properties[:, :3], m.tri_verts, process=False)


def model(style, out, step=False):
    d = Design("voyager-" + style, "1")
    offset = 0
    for name, form, color, depth in layers(style):
        d.add(
            name,
            solid(form, depth, step),
            color=color,
            transform=[[1, 0, 0, 0], [0, 0, -1, -offset], [0, 1, 0, 40], [0, 0, 0, 1]],
        )
        offset += depth
    path = d.write(out)
    a = load_assembly(path)
    a.assembly_sequence = ["frame", "ship", "surf"]
    a.connections = [
        Connection(parts=p, method="cord", notes="Tie at both poles")
        for p in [("frame", "ship"), ("ship", "surf")]
    ]
    path.unlink()
    write_json(path, a.model_dump())
    return path


def coupons(root):
    # One strip per printer/color. Test doubled 1.2 mm cord as a 2.4 mm bundle.
    for name, depth in [("frame", 3), ("ship", 2.4), ("surf", 2.4)]:
        strip = line((0, 0), (32, 0), 10) + disc(-1, 0, 6)
        for i, r in enumerate([2.8, 1.35, 1.45, 1.6, 1.7]):
            strip -= disc(i * 8, 0, r)
        d = Design(name + "-coupon")
        d.add(name, solid(strip, depth, False))
        d.write(root / name)


def separated(out):
    # Cadkit radial explosion moves the two front layers together.
    assembly = load_assembly(out / "assembly.json")
    for part, y in zip(assembly.parts, (48, 0, -48), strict=True):
        part.transform[1][3] = y
    layout = out / "layout.json"
    write_json(layout, assembly.model_dump())
    render(layout, out / "previews/layers.png", camera=(15, -30), size=1450)


def build(root):
    for style in ["porthole", "storm", "compass"]:
        path = model(style, root / "concepts" / style)
        render(path, path.parent / "front.png", view="front", size=850)
    path = model("voyager", root / "source", True)
    profile = Profile(
        max_weight_g=25,
        adhesives_allowed=False,
        durability_targets=["40 to 50 ft accidental fall, physically unverified"],
        print_duration_target_minutes=60,
    )
    out = root / "kit"
    print(package(path, out, profile))
    write_json(out / "clearance.json", clearance(path))
    section(path, out / "previews/section.png", [0, 0, 0], [1, 0, 0])
    render(path, out / "previews/front.png", view="front", size=1550)
    render(path, out / "previews/detail.png", camera=(9, -74), size=1550)
    coupons(out / "coupons")
    separated(out)
    for file in ("voyager.py", "README.md"):
        shutil.copy2(Path(__file__).with_name(file), out / file)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
