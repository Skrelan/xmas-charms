"""Draft geometry for the three Ignis Capricorn concept directions.

Drafts share the IGNIS-70 base and a coarse goat so they can be compared fairly; they
are lightweight (coarse tessellation, no fine ornament) and are NOT manufacturing
validated. Concept A (Arcane Sanctum) is the refined design in parts.py.
"""

from __future__ import annotations

import goat as goat_mod
import ignis_lock as lk
import numpy as np
import parts as P
from ignis_lib import cyl, level_set, revolve, star_polygon, tube, union
from manifold3d import CrossSection as CS
from manifold3d import Manifold as M

SEG = 96


def coarse_goat(offset, yaw=-8.0, scale=0.94, step=0.5, floor=None):
    floor = lk.Z_PAD if floor is None else floor

    def f(p):
        q = p - np.array(offset)
        return np.maximum(goat_mod.field(q, yaw_deg=yaw, scale=scale), floor - p[..., 2])

    return level_set(f, (-24, -26, floor - 0.5), (24, 24, 75), step)


def ogive_shell(r_max=33.5, z0=lk.COLLAR_TOP, z_eq=46.0, z_top=82.0, thick=2.0, n=SEG):
    zs = np.linspace(z0, z_top, 60)
    r = np.where(
        zs < z_eq,
        r_max - 1.5 * ((z_eq - zs) / (z_eq - z0)) ** 2,
        r_max * (1 - ((zs - z_eq) / (z_top - z_eq)) ** 1.6) ** 0.62,
    )
    outer = list(zip(np.maximum(r, 0.01), zs))
    inner = [(max(rr - thick, 0.01), z) for rr, z in zip(np.maximum(r, 0.01), zs)][::-1]
    return revolve(outer + inner, n), zs, r


# ------------------------------------------------------------------ concept B
def concept_hidden_kingdom():
    """Jali dome over a Rajput chhatri; flames ring the platform; cusped arch behind."""
    shell, zs, rs = ogive_shell()
    holes = []
    rows = np.arange(19.0, 74.0, 6.2)
    for k, z in enumerate(rows):
        rr = float(np.interp(z, zs, rs))
        count = max(6, int(2 * np.pi * rr / 7.4))
        for i in range(count):
            a = 360.0 * (i + 0.5 * (k % 2)) / count
            star = (
                M.extrude(CS([star_polygon(8, 2.6, 1.45)]), 12)
                .rotate((90, 0, 0))
                .translate((0, -(rr - 6), z))
            )
            holes.append(star.rotate((0, 0, a - 270)))
    jali = shell - union(holes)
    crown = cyl(7, 3, 80.5, r2=3) + M.revolve(CS.circle(1.8, 24).translate((4.6, 0)), 48).rotate(
        (90, 0, 0)
    ).translate((0, 0, 88.5))
    enclosure = jali + crown + lk.collar(outer_detail=False)

    # chhatri: platform, four broad columns, onion dome
    plat = cyl(18, 3, lk.Z_DECK) + cyl(16.5, 2, lk.Z_DECK + 3)
    cols = union(
        [
            cyl(2.2, 22, lk.Z_DECK + 5).translate(
                (12.5 * np.cos(np.radians(a)), 12.5 * np.sin(np.radians(a)), 0)
            )
            for a in (45, 135, 225, 315)
        ]
    )
    zb = lk.Z_DECK + 27.0
    onion = [(0, zb), (16.5, zb), (16.5, zb + 1.5), (14.5, zb + 2.0)]
    for t in np.linspace(0, 1, 24):
        r = 14.5 * np.sin(np.pi * (0.25 + 0.75 * t)) ** 1.4 * (1 - t) ** 0.35
        onion.append((max(r, 0.3), zb + 2 + 15 * t))
    onion.append((0, zb + 19))
    dome = revolve(onion, SEG)
    sanctuary = plat + cols + dome
    goat = coarse_goat((-2.0, -1.0, lk.Z_DECK + 4.4), yaw=-8, scale=0.62, floor=lk.Z_DECK + 5.0)

    # flame ring around the platform (mathematical tongues on a helix)
    tongues = []
    for i in range(9):
        a0 = 2 * np.pi * i / 9
        t = np.linspace(0, 1, 30)
        r = 22.5 - 1.5 * t
        a = a0 + 0.5 * t
        path = np.stack([r * np.cos(a), r * np.sin(a), lk.Z_DECK + 0.6 + 13 * t], 1)
        tongues.append(tube(path, 2.4 * np.sqrt(1 - t**2) + 0.3, sides=12))
    flame = union(tongues) + revolve(
        [(20.2, lk.Z_DECK), (25.0, lk.Z_DECK), (25.0, lk.Z_DECK + 1.6), (20.2, lk.Z_DECK + 1.6)],
        SEG,
    )

    # cusped (multifoil) arch behind the chhatri
    w, spring = 22.0, 45.0
    outline = CS.square((2 * w, spring - lk.Z_DECK)).translate((-w, lk.Z_DECK)) + CS.circle(
        w, 64
    ).translate((0, spring))
    opening = CS.square((2 * (w - 4), spring - lk.Z_DECK)).translate(
        (-(w - 4), lk.Z_DECK - 1)
    ) + CS.circle(w - 4, 64).translate((0, spring))
    for k in range(5):
        ang = np.radians(30 + 30 * k)
        opening = opening - CS.circle(2.6, 32).translate(
            ((w - 4) * np.cos(ang), spring + (w - 4) * np.sin(ang))
        )
    arch = (
        M.extrude((outline - opening) ^ CS.square((80, 66)).translate((-40, lk.Z_DECK)), 3.5)
        .rotate((90, 0, 0))
        .translate((0, 22.5, 0))
    )
    arch = arch ^ cyl(29, 80, 0)
    return {
        "enclosure": enclosure,
        "goat": goat,
        "sanctuary": sanctuary,
        "flame": flame,
        "arch": arch,
        "base": P.base(detail=False),
    }


# ------------------------------------------------------------------ concept C
def concept_celestial_guardian():
    """Goat emerging from a cratered planet; armillary enclosure; crescent-moon arch."""
    # armillary enclosure: three tilted orbit rings + six meridians + collar + crown
    rings = []
    for tilt, rad, z in ((0, 33.0, 40.0), (24, 30.5, 48.0), (-24, 30.5, 48.0)):
        rings.append(
            M.revolve(CS.circle(1.7, 20).translate((rad, 0)), SEG)
            .rotate((tilt, 0, 0))
            .translate((0, 0, z))
        )
    merid = []
    for a in range(0, 180, 30):
        t = np.linspace(-np.pi / 2, np.pi / 2, 60)
        r = 33.5 * np.cos(t * 0.92)
        z = 47 + 36 * np.sin(t)
        keep = z > lk.COLLAR_TOP - 0.5
        pts = np.stack([r * np.cos(np.radians(a)), r * np.sin(np.radians(a)), z], 1)[keep]
        merid.append(tube(pts, 1.5, sides=12))
        merid.append(tube(pts * [-1, -1, 1], 1.5, sides=12))
    eye = (
        M.revolve(CS.circle(1.9, 24).translate((4.8, 0)), 48)
        .rotate((90, 0, 0))
        .translate((0, 0, 86.5))
    )
    enclosure = union(rings + merid + [eye, lk.collar(outer_detail=False)])

    # planet: cratered spherical cap, black, with a raised equatorial band
    planet = M.sphere(17.0, SEG).translate((0, 0, lk.Z_DECK + 9.0)) ^ cyl(30, 40, lk.Z_DECK)
    craters = [
        M.sphere(rr, 32).translate(
            (
                17.2 * np.cos(np.radians(a)) * np.cos(np.radians(e)),
                17.2 * np.sin(np.radians(a)) * np.cos(np.radians(e)),
                lk.Z_DECK + 9 + 17.2 * np.sin(np.radians(e)),
            )
        )
        for a, e, rr in (
            (20, 20, 3),
            (110, 35, 2.4),
            (200, 10, 3.4),
            (290, 40, 2.2),
            (250, 15, 1.8),
            (60, 50, 2.0),
        )
    ]
    sanctuary = planet - union(craters)
    sanctuary = sanctuary + M.revolve(CS.square((4.0, 1.6)).translate((17.5, -0.8)), SEG).rotate(
        (14, 0, 0)
    ).translate((0, 0, lk.Z_DECK + 9))
    goat = coarse_goat((-2.0, -3.0, lk.Z_DECK + 21.0), yaw=-8, scale=0.82, floor=lk.Z_DECK + 22.0)

    # fiery planetary landscape: lava ribbons spiralling up the planet
    lava = []
    for i in range(6):
        t = np.linspace(0, 1, 40)
        a = 2 * np.pi * i / 6 + 2.2 * t
        rr = 18.2 * np.cos(t * 1.15)
        z = lk.Z_DECK + 9 + 18.2 * np.sin(t * 1.15)
        lava.append(
            tube(np.stack([rr * np.cos(a), rr * np.sin(a), z], 1), 1.4 * (1 - 0.6 * t), sides=10)
        )
    flame = union(lava) + revolve(
        [(17.0, lk.Z_DECK), (24.0, lk.Z_DECK), (24.0, lk.Z_DECK + 2.0), (17.0, lk.Z_DECK + 2.0)],
        SEG,
    )

    # crescent arch: two offset circles in the XZ plane
    moon = CS.circle(24.0, 96).translate((0, 52)) - CS.circle(21.5, 96).translate((0, 49.5))
    moon = moon ^ CS.square((80, 60)).translate((-40, lk.Z_DECK + 18))
    arch = M.extrude(moon, 3.5).rotate((90, 0, 0)).translate((0, 20, 0)) ^ cyl(28, 70, 0)
    return {
        "enclosure": enclosure,
        "goat": goat,
        "sanctuary": sanctuary,
        "flame": flame,
        "arch": arch,
        "base": P.base(detail=False),
    }


CONCEPTS = {
    "hidden-kingdom": concept_hidden_kingdom,
    "celestial-guardian": concept_celestial_guardian,
}
