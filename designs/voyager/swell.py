"""Voyager R3 • Swell. Local geometry in mm with Z up."""

import sys
from pathlib import Path

import numpy as np
from egg import (
    PROFILE,
    Connection,
    Design,
    analyze,
    cylinder,
    load_assembly,
    mesh,
    render,
    write_json,
)
from manifold3d import CrossSection as CS
from manifold3d import Manifold as M

from cadkit.inspection import collision, inspect


def ring(r, inner, h):
    return cylinder(r, h, 0, 128) - cylinder(inner, h + 2, -1, 128)


def pierce(b, locations, r, h=30):
    for x, y in locations:
        b -= cylinder(r, h, -1, 24).translate((x, y, 0))
    return b


SEAM = [(26.4 * np.cos(a), 26.4 * np.sin(a)) for a in np.radians([34, 214])]
KEEL = [(0, 3.5), (0, -3.5)]


def cage(phase=-9, twist=1.88, *, count=4, pair=0, width=6.06, extra=0):
    b = ring(29.2, 23.6, 3)
    # Rounded rectangular ribbon with a raised central cord.
    blade = CS.square((1.14, width - 1.96), center=True).offset(0.98, circular_segments=16)
    blade += CS.circle(0.74, 12).translate((1.32, 0))

    def sweep(v):
        x, y, z = v.T
        t = z / 81
        radius = 26.35 + 28 * t - 51.6 * t**2 + 3.65 * np.sin(np.pi * t) ** 2
        a = np.radians(phase) + twist * (t + 0.012 * np.sin(np.pi * t * 2)) + extra * t**16
        return np.column_stack(
            ((radius + x) * np.cos(a) - y * np.sin(a), (radius + x) * np.sin(a) + y * np.cos(a), z)
        )

    strand = blade.extrude(81, 70).warp_batch(sweep)
    if pair:
        companion = CS.circle(1.47, 16).extrude(81, 70).warp_batch(sweep)
    for i in range(count):
        azimuth = 360 * i / count
        b += strand.rotate((0, 0, azimuth))
        if pair:
            b += companion.rotate((0, 0, azimuth + pair))
    b += M.cylinder(4, 2.8, 5, 48).translate((0, 0, 81))
    eye = (CS.circle(6.1, 48).translate((0, 90)) + CS.square((4, 2)).translate((-2, 83))).hull()
    bore = (CS.circle(2.8, 32).translate((0, 90)) + CS.circle(0.08, 10).translate((0, 94.1))).hull()
    b += (eye - bore).extrude(4.4).rotate((90, 0, 0)).translate((0, 2.2, 0))
    return pierce(b, SEAM, 1.45, 6)


def curl():
    t = np.linspace(0, 1, 48)
    a = -0.6 + 7.55 * t
    r = 7.25 - 6.25 * t
    points = list(zip(r * np.cos(a), r * np.sin(a)))
    points = [(10, -7.5), (8, -6)] + points
    disks = [
        CS.circle(1.65 - 0.55 * i / len(points), 12).translate(p) for i, p in enumerate(points)
    ]
    return sum(((a + b).hull() for a, b in zip(disks, disks[1:])), CS())


def sea(*, bearing=None):
    base = ring(22.5, 19, 2.4) + M.cube((40, 6, 2.4)).translate((-20, -3, 0))
    for x, y in SEAM:
        base += (
            cylinder(3.5, 2.4).translate((x, y, 0))
            + cylinder(3.5, 2.4).translate((x * 0.76, y * 0.76, 0))
        ).hull()
    if bearing is None:
        base += M.cube((12, 11, 14)).translate((-6, -5.5, 0))
    else:
        base += bearing

    def swell(v):
        x, y, z = v.T
        a = np.arctan2(y, x)
        return np.column_stack(
            (x, y, z * (0.79 + 0.17 * np.cos(6 * a + np.pi - 0.52) + 0.04 * np.cos(12 * a)))
        )

    shell = ring(20.4, 18.8, 18.9).warp_batch(swell)
    base += shell.rotate((0, 0, -19))

    def wrap(v):
        u, w, d = v.T
        a = u / 21
        return np.column_stack(((19.8 + d) * np.sin(a), -(19.8 + d) * np.cos(a), w + 10))

    def relief(v):
        x, y, z = v.T
        return np.column_stack((x, y, z + 1.05))

    profile = curl()
    roll = profile.extrude(1.12).refine(2).warp_batch(wrap)
    for i in range(1, 4):
        step = profile.offset(-0.29 * i).simplify(0.075).extrude(0.33 * i).refine(2)
        roll += step.warp_batch(relief).warp_batch(wrap)
    for i in range(6):
        base += roll.rotate((0, 0, 60 * i - 19))
    base = pierce(base, SEAM, 1.45)
    return pierce(base, KEEL, 1.18) if bearing is None else base


def sail(x, z, width, h, angle):
    # Curved cloth narrows at the head and bellies towards the bow.
    def shape(v):
        u, y, t = v.T
        f = t / h
        span = np.minimum(width * (1 - 0.3 * f - 0.13 * np.sin(np.pi * f)), 1.25 + 0.71 * t)
        belly = np.sin(np.pi * f)
        return np.column_stack((u * span + 1.32 * belly, y - 1.1 * belly - 0.45 * (1 - u * u), t))

    cloth = CS.square((2, 1.55), center=True).extrude(h, 10).refine(3).warp_batch(shape)
    return cloth.rotate((0, 0, angle)).translate((x, 0, z))


def ship():
    def level(x, y, z):
        return cylinder(1, 0.32, z, 48).scale((x, y, 1))

    b = (level(13, 6, 0) + level(20.5, 7.5, 8)).hull()
    for z in (2.5, 6.9):
        b += (
            level(13 + z * 0.89, 5.5 + z * 0.25, z)
            + level(13.8 + z * 0.89, 6.25 + z * 0.25, z + 0.92)
        ).hull()
    b += M.cube((6, 8, 3)).translate((-16, -4, 7.8))
    b += (
        cylinder(1.28, 1, 7).translate((16, 0, 0)) + cylinder(0.95, 1, 13).translate((21, 0, 0))
    ).hull()
    for x in [-11, -7, -3, 3, 7, 11]:
        b -= (
            CS([[(-1, 0), (0, -1.1), (1, 0), (0, 1.1)]])
            .extrude(20)
            .rotate((90, 0, 0))
            .translate((x, 10, 5.55))
        )
    for x, h, w, angle in [(-11.7, 33, 6.1, 32), (0, 44, 8, 28), (11.8, 30, 5.5, 32)]:
        b += cylinder(1.42, h - 7, 7, 24).translate((x, 0, 0))
        b += sail(x, 9, w, (h - 13) * 0.55, angle)
        b += sail(x, 10 + (h - 13) * 0.55, w * 0.78, (h - 13) * 0.45, angle)
    flag = CS([[(-0.2, 40), (-5, 45), (-3, 45.5), (-4.3, 47), (-0.2, 47)][::-1]])
    b += flag.extrude(1.6).rotate((90, 0, 0)).translate((0, 0.8, 0))
    b += cylinder(1.24, 5, 42)
    return pierce(b, KEEL, 1.18)


def model(out, phase=-9, twist=1.88, *, revision="3", **options):
    design = Design("voyager-swell", revision)
    for name, body, color, z in [
        ("sea", sea(), "#1272ba", 0),
        ("ship", ship(), "#292734", 14),
        ("ribbons", cage(phase, twist, **options), "#edaf43", 2.4),
    ]:
        m = mesh(body)
        print(name, m.body_count, m.is_volume, m.volume * 0.00124, len(m.faces), flush=True)
        design.add(
            name, m, color=color, transform=[[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, z], [0, 0, 0, 1]]
        )
    path = design.write(out)
    a = load_assembly(path)
    a.assembly_sequence = ["sea", "ship", "ribbons"]
    a.connections = [Connection(parts=("sea", n), method="cord") for n in ["ship", "ribbons"]]
    path.unlink()
    write_json(path, a.model_dump())
    return path


if __name__ == "__main__":
    out = Path(sys.argv[1])
    p = model(out, *map(float, sys.argv[2:]))
    print(inspect(p, True)["valid"])
    print([v["overhang_area_mm2_estimate"] for v in analyze(p, PROFILE)["parts"].values()])
    print([v.get("intersection_mm3") for v in collision(p)["pairs"]])
    render(p, out / "view.png", camera=(6, -83), size=760)
