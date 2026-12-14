"""Voyager R5. Two hemispheres around a cord-coupled rotating galleon."""

import sys
from pathlib import Path

import numpy as np
from egg import PROFILE, band, cylinder, lace, mesh, tide
from manifold3d import CrossSection as CS
from manifold3d import Manifold as M
from swell import KEEL, pierce, ship
from turn import CLEARANCE, ENDPLAY, RADIUS, RIM

from cadkit import Design
from cadkit.contracts import Connection, load_assembly, write_json
from cadkit.inspection import collision, inspect
from cadkit.manufacturing import analyze
from cadkit.visualization import render

HEIGHT = 31.2
SEAM = [(28.6 * np.cos(a), 28.6 * np.sin(a)) for a in np.radians([20, 200])]
BASE = RIM + ENDPLAY
DECK = BASE + HEIGHT


def rotor():
    # Fluted edge, rounded scallops and eight windows through the turning dial.
    b = cylinder(16.7, RIM, 0, 120)
    for i in range(24):
        b -= cylinder(1.4, 6, -1, 16).translate((17.45, 0, 0)).rotate((0, 0, i * 15))
    for i in range(8):
        b -= cylinder(2.7, 6, -1, 24).translate((11, 0, 0)).rotate((0, 0, i * 45))
    b += cylinder(RADIUS, DECK - RIM + 0.4, RIM - 0.4, 64)

    # Twisted gold petals turn behind the blue lattice.
    def flute(v):
        x, y, z = v.T
        f = z / 17
        a = 1.05 * f
        r = 5.35 + 3.95 * np.sin(f * np.pi)
        return np.column_stack(
            (
                (r + x) * np.cos(a) - y * np.sin(a),
                (r + x) * np.sin(a) + y * np.cos(a),
                z + RIM - 0.2,
            )
        )

    bead = CS.circle(1.2, 14).extrude(17, 23).warp_batch(flute)
    for i in range(6):
        b += bead.rotate((0, 0, 60 * i))
    return pierce(b, KEEL, 1.18, DECK + 2)


def compass_band():
    # A graduated bezel with longer cardinal and intercardinal marks.
    pieces = []
    for i in range(64):
        r = 0.85 if i % 8 == 0 else 0.63 if i % 2 == 0 else 0.5
        h = 3.55 if i % 8 == 0 else 2.4 if i % 2 == 0 else 1.5
        mark = cylinder(r, h, 0, 12) + M.cylinder(r, r, 0.12, 12).translate((0, 0, h))
        pieces.append(mark.translate((32.83, 0, 0)).rotate((0, 0, i * 360 / 64)))
    return M.compose(pieces)


def basket():
    # Inverted for printing with the load-bearing spokes on the bed.
    shell = tide(8, 0.754).scale((1, 1, HEIGHT / 32))
    hub = cylinder(8.25, 13, HEIGHT - 13, 64)
    for i in range(12):
        petal = M.cylinder(10.5, 0.68, 1.46, 14).translate((8.12, 0, HEIGHT - 10.5))
        petal += M.cylinder(2.5, 0.14, 0.68, 14).translate((8.12, 0, HEIGHT - 13))
        hub += petal.rotate((0, 0, i * 30))
    for i in range(6):
        hub += M.cube((25, 3, 2.25)).translate((6, -1.5, HEIGHT - 2.25)).rotate((0, 0, 60 * i))
    return (shell + hub) - cylinder(RADIUS + CLEARANCE, HEIGHT + 2, -1, 64)


def swept(start, twist, split, profile):
    def bend(v):
        x, y, z = v.T
        f = z / 52
        r = 31.1 - 29.65 * f**1.65
        a = np.radians(start + twist * f + split * np.sin(1.52 * np.pi * f))
        return np.column_stack(
            ((r + x) * np.cos(a) - y * np.sin(a), (r + x) * np.sin(a) + y * np.cos(a), z)
        )

    return profile.extrude(52, 45).warp_batch(bend)


def jewel():
    # A pierced north star rising out of the band, printed point up.
    star = CS([[(0, 1), (3.55, 4.9), (1.8, 5.6), (0, 9), (-1.8, 5.6), (-3.55, 4.9)]])
    star -= CS([[(0, 3.2), (1.3, 4.8), (0, 6.5), (-1.3, 4.8)]])
    return star.extrude(2.5).rotate((90, 0, 0)).translate((0, -30, 0))


def crown(phase=-59, twist=33, split=8.5):
    body = lace(band()) + compass_band()
    primary = CS.circle(1.64, 18) + CS.circle(0.68, 12).translate((1.48, 0))
    for a in range(0, 360, 90):
        body += swept(a + phase, twist, split, primary)
        body += swept(a + phase, twist, -split, CS.circle(1.34, 16))
    for angle in (0, 90, 180, 270):
        body += jewel().rotate((0, 0, angle))
    # A collar shaped like a short stack of turned beads.
    body += M.cylinder(3.4, 2.35, 5.15, 48).translate((0, 0, 52))
    body += M.cylinder(1.9, 5.15, 3.15, 48).translate((0, 0, 55.4))
    eye = (CS.circle(6.1, 48).translate((0, 60.6)) + CS.square((4, 2)).translate((-2, 54))).hull()
    bore = (
        CS.circle(2.8, 32).translate((0, 60.6)) + CS.circle(0.1, 12).translate((0, 64.75))
    ).hull()
    body += (eye - bore).extrude(4.6).rotate((90, 0, 0)).translate((0, 2.3, 0))
    return body


def rope(a, b, r):
    def tip(p):
        return cylinder(r, 0.42, 0, 12).translate(p)

    return (tip(a) + tip(b)).hull()


def galleon():
    b = ship()
    # Stepped transom with twin windows and a projecting rail.
    b += M.cube((6, 8, 4)).translate((-17, -4, 7.8))
    b += (
        M.cube((5.9, 7.9, 0.2)).translate((-16.95, -3.95, 10.5))
        + M.cube((7.2, 9, 1.0)).translate((-17.6, -4.5, 11.65))
    ).hull()
    for x in (-15.4, -12.6):
        b -= (
            CS([[(-0.9, 0), (0, -1.2), (0.9, 0), (0, 1.2)]])
            .extrude(12)
            .rotate((90, 0, 0))
            .translate((x, 6, 9.93))
        )
    # Stays run from the deck to the heads of the fore and mizzen masts.
    for side in (-1, 1):
        b += rope((16, 3 * side, 8), (11.8, 0, 28.8), 0.72)
        b += rope((-16, 3.5 * side, 12), (-11.7, 0, 31.7), 0.72)
    for x, h, w, theta in [(-11.7, 33, 6.1, 32), (0, 44, 8, 28), (11.8, 30, 5.5, 32)]:
        for z, span, hh in [
            (9, w, (h - 13) * 0.55),
            (10 + (h - 13) * 0.55, w * 0.78, (h - 13) * 0.45),
        ]:
            if x == 0 and z == 9:
                # Compass rose embossed on the belly of the mainsail.
                a = np.arange(16) * np.pi / 8
                radii = np.tile([3.9, 1.65, 2.75, 1.65], 4)
                rose = CS([np.column_stack((radii * np.cos(a), radii * np.sin(a)))])
                mark = rose.extrude(1.45).rotate((90, 0, 0)).translate((1.2, -1.45, 10.3))
                b += mark.rotate((0, 0, theta)).translate((x, 0, z))
            # Raised seams run with the curved canvas.
            for u in (-0.57, 0.57):

                def stitch(v):
                    xx, y, t = v.T
                    f = t / hh
                    belly = np.sin(np.pi * f)
                    half = np.minimum(span * (1 - 0.3 * f - 0.13 * belly), 1.25 + 0.71 * t)
                    return np.column_stack(
                        (
                            xx + u * half + 1.32 * belly,
                            y - 0.7 - 1.1 * belly - 0.45 * (1 - u * u),
                            t,
                        )
                    )

                seam = CS.circle(0.47, 10).extrude(hh, 18).warp_batch(stitch)
                b += seam.rotate((0, 0, theta)).translate((x, 0, z))
            spar = rope((-0.7 * span, 0, hh - 0.45), (0.7 * span, 0, hh - 0.45), 0.7)
            b += spar.rotate((0, 0, theta)).translate((x, 0, z))

    def trim_sails(v):
        x, y, z = v.T
        return np.column_stack((x, y, z - 0.155 * np.maximum(z - 10, 0)))

    return b.warp_batch(trim_sails)


def model(out, pattern=()):
    design = Design("voyager-astrolabe", "5")
    for name, body, color, z in [
        ("wheel", rotor(), "#efb44a", 0),
        ("sea", basket(), "#1268ae", BASE),
        ("ship", galleon(), "#282735", DECK),
        ("ribbons", crown(*pattern), "#fff0cc", DECK),
    ]:
        m = mesh(body)
        print(name, m.is_volume, m.body_count, m.volume * 0.00124, len(m.faces), flush=True)
        opts = {}
        if name == "sea":
            opts["print_transform"] = [
                [1, 0, 0, 0],
                [0, -1, 0, 0],
                [0, 0, -1, HEIGHT],
                [0, 0, 0, 1],
            ]
        design.add(
            name,
            m,
            color=color,
            transform=[[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, z], [0, 0, 0, 1]],
            **opts,
        )
    p = design.write(out)
    a = load_assembly(p)
    a.assembly_sequence = ["sea", "wheel", "ship", "ribbons"]
    a.connections = [
        Connection(parts=("wheel", "sea"), method="journal", clearance_mm=CLEARANCE),
        Connection(parts=("ship", "wheel"), method="cord"),
        Connection(parts=("sea", "ribbons"), method="cord"),
    ]
    p.unlink()
    write_json(p, a.model_dump())
    return p


if __name__ == "__main__":
    out = Path(sys.argv[1])
    p = model(out, tuple(map(float, sys.argv[2:])))
    print(inspect(p, True)["valid"])
    print([v["overhang_area_mm2_estimate"] for v in analyze(p, PROFILE)["parts"].values()])
    print([v.get("intersection_mm3") for v in collision(p)["pairs"]])
    render(p, out / "view.png", camera=(6, -90), size=900)
