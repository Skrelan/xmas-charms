"""Ember Orrery | 2027. CC0. Sketch in X,Z with relief toward the viewer."""

from math import cos, pi, sin

import manifold3d as m
import numpy as np
import trimesh
from scipy.interpolate import CubicSpline

from cadkit import Design
from cadkit.contracts import Connection, load_assembly, write_json

C = m.CrossSection
M = m.Manifold
names = (
    "01_enclosure_gold 02_fire_goat_white 03_sanctuary_black "
    "04_eternal_flame_red 05_celestial_arch_blue 06_universal_base_orange"
).split()
colors = "#dfa43c #fff3db #292439 #e33621 #185bb5 #c4602b".split()


def oval(x, z, r, h=None, n=64):
    return C.circle(1, n).scale((r, h or r)).translate((x, z))


def rect(x, z, w, h):
    return C.square((w, h), True).translate((x, z))


def poly(*points):
    return C([points], m.FillRule.EvenOdd)


def twin(a):
    return a + a.mirror((1, 0))


def slab(a, y, d):
    return a.extrude(d).rotate((90, 0, 0)).translate((0, y, 0))


def mesh(a):
    assert a.status() == m.Error.NoError
    b = a.to_mesh()
    return trimesh.Trimesh(b.vert_properties[:, :3], b.tri_verts, process=False)


def stroke(points):
    discs = [oval(x, z, r, n=12) for x, z, r in points]
    return C.batch_boolean([C.batch_hull([a, b]) for a, b in zip(discs, discs[1:])], m.OpType.Add)


gap = 0.25
stations = [10, -5, 0, -13, 5]


def smooth(points, n=48):
    return CubicSpline(np.arange(len(points)), points)(np.linspace(0, len(points) - 1, n))


def roundoff(a, r=0.6):
    return a.offset(-r).offset(r, circular_segments=16)


def lens(x, z, w, h):
    return poly((x - w, z), (x, z + h), (x + w, z), (x, z - h))


def holes():
    return twin(oval(6, 6, 1.65, n=32))


def panel(a, y, d=3):
    tab = rect(0, 7, 22, 10) - holes()
    return slab(tab + a, y + 1.5, d)


def base(g=gap, ys=stations):
    outline = rect(0, -1.5, 23, 25).offset(2.5, circular_segments=32)
    body = outline.extrude(10)
    for y in ys:
        body -= rect(0, y, 22 + 2 * g, 3 + 2 * g).extrude(10).translate((0, 0, 2))
    return body - slab(holes(), 20, 40)


def shell():
    p = smooth([(9, 12), (22, 18), (32, 32), (34, 50), (29, 66), (15, 79), (0, 88)], 85)
    rail = twin(stroke([(x, z, 1.65) for x, z in p]))
    # Scalloped depth, full-depth impact pads at shoulders and hips
    profile = [(11.5, 0), (11.5, 100)] + [
        (7.6 - 23.8 * cos((z - 32) * pi / 31) ** 6 if 19 < z < 79 else 7.7, z)
        for z in np.arange(95, 7, -0.5)
    ]
    mask = poly(*profile).extrude(90).rotate((90, 0, 90)).translate((-45, 0, 0))
    eye = oval(0, 92, 6.7)
    lace = twin(
        stroke([(x, z, 1.15) for x, z in smooth([(31, 59), (26, 65), (22, 71), (12, 73), (0, 83)])])
    )
    return (
        panel(lace + rect(0, 84, 4, 4) + rect(0, 12, 22, 3.6), 10)
        + (slab(rail, 11.5, 27) ^ mask)
        + slab(eye, 11.5, 18)
        - slab(oval(0, 92, 2.95), 14, 35)
    )


def celestial():
    path = smooth([(8, 12), (19, 21), (26, 35), (27, 53), (21, 64), (10, 70), (0, 77)])
    band = twin(stroke([(x * 0.93, z, 2.05) for x, z in path]))
    moon = oval(0, 71, 7) - oval(2.7, 74, 5.7)
    body = panel(band + moon + rect(0, 12, 21, 3), 5)
    stars = C()
    for x, z in path[6:46:5]:
        x *= 0.93
        stars += lens(x, z, 1.15, 1.55) + lens(x, z, 1.65, 0.6)
    return body - slab(twin(stars), 4.4, 1.2)


def palace():
    wall = rect(0, 19, 23, 16)
    cuts = C()
    for x, w, h in [(12, 6, 36), (19, 7, 43)]:
        roof = poly(
            (x - w * 0.63, h),
            (x - w * 0.63, h + 2),
            (x - 2, h + 4),
            (x, h + 9),
            (x + 2, h + 4),
            (x + w * 0.63, h + 2),
            (x + w * 0.63, h),
        )
        wall += roundoff(rect(x, (h + 22) / 2, w, h - 21) + roof + rect(x, h, w + 2, 2), 0.65)
        for z in [26, 34]:
            cuts += rect(x, z, 2.7, 5) + lens(x, z + 2, 1.35, 2.6)
    wall += oval(0, 29, 10, 12) + rect(0, 28, 33, 5)
    rose = oval(0, 35, 1.35)
    for theta in range(0, 360, 60):
        rose += oval(0, 3.32, 0.8, 1.25, n=24).rotate(theta).translate((0, 35))
    cuts += rect(6, 25, 2.25, 8) + lens(6, 29, 1.125, 2.1)
    cuts += rect(0, 20, 6, 11) + lens(0, 25, 3, 5)
    # Pierced lancets with a recessed reveal
    return (
        panel(twin(wall), 0)
        - slab(twin(cuts), -0.55, 2)
        - slab(twin(cuts).offset(-0.6) + rose, 2, 5)
    )


def flames():
    # Variable-width streams with a common hearth
    a = rect(0, 13, 21, 5)
    for pts in [
        [(0, 14, 3), (12, 19, 4), (19, 25, 3), (19, 33, 2.4), (23, 40, 1.45)],
        [(2, 14, 3), (8, 20, 4), (12, 26, 2.6), (11, 33, 1.35)],
        [(0, 13, 3), (0, 21, 3), (3, 28, 1.35)],
    ]:
        a += stroke(smooth(pts, 36))

    body = panel(twin(a), -13)
    beads = [
        M.sphere(r, 16).translate((x, -14.25, z))
        for x, z, r in smooth(
            [(3, 14, 1.25), (12, 19, 1.65), (17, 24, 1.22), (19, 31, 0.85), (20, 36, 0.6)], 32
        )
    ]
    wave = M.batch_boolean([M.batch_hull([a, b]) for a, b in zip(beads, beads[1:])], m.OpType.Add)
    return body + wave + wave.mirror((1, 0, 0))


def dome(x, z, w, h, d, y=-5):
    return M.sphere(1, 36).scale((w, d, h)).translate((x, y, z))


def goat():
    # Ram with paired involute-like coils and a long tapered beard
    t = np.linspace(0, 2 * pi * 1.06, 90)
    r = 12 - 1.31 * t
    horn = stroke(
        [(14 + v * cos(2.93 - u), 53 + v * sin(2.93 - u), 4.1 - 0.39 * u) for u, v in zip(t, r)]
    )
    cheek = poly((0, 63), (9, 57), (7, 46), (4, 37), (0, 32), (-4, 37), (-7, 46), (-9, 57))
    neck = poly((-10, 11), (-14, 22), (-8, 34), (-6, 47), (6, 47), (8, 34), (14, 22), (10, 11))
    ear = poly((5, 48), (15, 48), (19, 45), (11, 43), (5, 45))
    shape = roundoff(cheek + neck + twin(ear + horn), 0.85)
    a = panel(shape, -5)
    a += dome(0, 52, 8.8, 10.5, 5.1) + dome(0, 45, 4.4, 9, 5.5) + dome(0, 39, 4.7, 4.6, 5.3)
    for s in [-1, 1]:
        a -= dome(s * 5.45, 50, 2.15, 1.2, 4.9, -9)
        a += dome(s * 5.25, 50, 1.34, 0.83, 2.68, -5.9)
        a -= dome(s * 2.3, 39, 0.87, 1.05, 2, -10)
    # Carved brow, flame-shaped fleece and tapered horn fluting
    crown = stroke(smooth([(0, 53, 1), (3, 53, 1.6), (6, 54, 1.45), (9, 56, 0.65)], 18))
    ridges = C()
    for u in np.linspace(0.48, 5.65, 12):
        v = 12 - 1.31 * u
        angle = 2.93 - u
        x, z = 14 + v * cos(angle), 53 + v * sin(angle)
        length = (4.1 - 0.39 * u) * 0.83
        ridges += stroke(
            [
                (x + radial * cos(angle + b), z + radial * sin(angle + b), w)
                for radial, b, w in [(-length, -0.18, 0.43), (0, 0, 0.78), (length, 0.18, 0.45)]
            ]
        )
    a += slab(twin(ridges), -6.15, 1.15)
    a += slab(twin(crown), -5.7, 4)
    beard = roundoff(poly((-4, 38), (-5, 33), (-3, 29), (0, 25), (3, 29), (5, 33), (4, 38)), 0.7)
    a += slab(beard, -6, 2.5)
    rune = lens(0, 57, 2.3, 4) - lens(0, 57, 1, 1.9)
    a -= slab(rune, -8.1, 3)
    a -= slab(twin(stroke([(1, 36, 0.55), (1.6, 32, 0.55), (1, 29, 0.42)])), -7.45, 2)
    return a.trim_by_plane((0, -1, 0), 3.5)


def build(output):
    design = Design("ember-orrery-2027", "6")
    for i, (part, color, fn) in enumerate(
        zip(names, colors, [shell, goat, palace, flames, celestial, base])
    ):
        a = mesh(fn())
        tr = np.eye(4)
        if i != 5:
            tr[:3, :3] = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]
            tr[2, 3] = a.bounds[1, 1]
        a.apply_transform(tr)
        design.add(part, a, color=color, transform=np.linalg.inv(tr).tolist())
    path = design.write(output)
    manifest = load_assembly(path)
    manifest.assembly_sequence = [names[i] for i in [0, 4, 2, 1, 3, 5]]
    manifest.connections = [
        Connection(
            parts=(p, names[5]),
            method="slot and cord",
            clearance_mm=gap,
            notes="Per side. Lace both channels after seating stack.",
        )
        for p in names[:5]
    ]
    path.unlink()
    write_json(path, manifest.model_dump())
