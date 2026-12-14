"""Ignis Capricorn: the six printable components (assembly frame, standing state).

Millimetres, Z-up, z = 0 on the table. Every function returns a manifold3d Manifold
in its assembled position. Print orientations are recorded in design.py.

Load path (the whole interior is captured, nothing is glued or snapped):

    crown funnel -> arch finial -> arch feet -> zodiac crag pads -> pavilion terrace
    -> pavilion plinth -> base deck;  flame plug -> base socket, flame tips under the
    pavilion vault;  base lugs -> enclosure ledges (gravity-seated bayonet).
"""

from __future__ import annotations

import goat as goat_mod
import ignis_lock as lk
import numpy as np
from ignis_lib import (
    cyl,
    level_set,
    oriented,
    revolve,
    sd_capsule,
    smax,
    smin,
    star_polygon,
    to_manifold,
    tube,
    union,
    wedge,
)
from manifold3d import CrossSection as CS
from manifold3d import Manifold as M

SEG = 192

# ================================================================== enclosure profile
Z_RIB0 = 14.0
R_RIB0 = 32.6
Z_EQ, R_EQ = 48.0, 34.0
Z_RING, R_RING = 78.0, 10.0
P_UPPER = 1.2  # keeps |dR/dz| <= 0.96 so every rib climbs at >= 45 degrees
RIB_R = 1.65
RIB_CLIMB_DEG = 50.0
# Fibonacci lattice: 5 major ribs wind one way at 50 degrees, 8 minor ribs the other
# way at 60 degrees; crossings form a phyllotactic (sunflower) diamond net
FAMILIES = ((5, 1, 50.0, 1.65, 0.0), (8, -1, 60.0, 1.32, 22.5))
RING_TUBE = 1.9
FUNNEL_GAP = 0.5


def rib_radius(z):
    """Centre-line radius of the ribbed egg at height z (the 'celestial ogive')."""
    z = np.asarray(z, float)
    lower = R_EQ - (R_EQ - R_RIB0) * np.clip((Z_EQ - z) / (Z_EQ - Z_RIB0), 0, 1) ** 2
    upper = R_EQ - (R_EQ - R_RING) * np.clip((z - Z_EQ) / (Z_RING - Z_EQ), 0, 1) ** P_UPPER
    return np.where(z < Z_EQ, lower, upper)


def funnel_z(r):
    """Underside of the crown funnel (45 degrees, rising toward the axis)."""
    r0 = R_RING - RING_TUBE * 0.5
    return Z_RING - 0.5 + (r0 - np.asarray(r, float))


def inner_envelope(z):
    """Radius inside which nothing of the enclosure exists at height z (rotation-safe)."""
    z = np.asarray(z, float)
    rib = rib_radius(np.clip(z, Z_RIB0, Z_RING)) - RIB_R
    crown = np.maximum(funnel_z(0) - z, 0.0) + 0.0  # funnel: r_in = apex - z
    out = np.where(z <= Z_RING - RING_TUBE, rib, np.minimum(rib, crown))
    return np.where(z < lk.COLLAR_TOP, lk.LEDGE_R, out)


def rib_path(start_deg, hand, samples=260, climb=RIB_CLIMB_DEG):
    """Constant-climb spiral on the ogive: climb angle >= ``climb`` wherever the
    profile allows, never less than the profile's own slope (>= 45 degrees)."""
    z = np.linspace(Z_RIB0, Z_RING, samples)
    r = rib_radius(z)
    dr = np.gradient(r, z)
    h = 1 / np.tan(np.radians(climb))
    dtheta = np.sqrt(np.maximum(h**2 - dr**2, 0)) / r
    theta = np.radians(start_deg) + hand * np.concatenate(
        [[0], np.cumsum(0.5 * (dtheta[1:] + dtheta[:-1]) * np.diff(z))]
    )
    return np.stack([r * np.cos(theta), r * np.sin(theta), z], 1), theta


def rib_climb_angles():
    """Minimum climb angle (degrees above horizontal) along each rib family."""
    out = {}
    for count, hand, climb, _, _ in FAMILIES:
        p, _ = rib_path(0, hand, climb=climb)
        d = np.diff(p, axis=0)
        out[f"{count}-rib family"] = float(
            np.degrees(np.arctan2(d[:, 2], np.hypot(d[:, 0], d[:, 1]))).min()
        )
    return out


RIBBONS = 6  # per hand
RIBBON_W = 4.6  # in-surface width at the waist
RIBBON_T = 2.0  # thickness through the shell
WEAVE_A = 0.5  # radial over/under amplitude (crossings still fuse: 1.0 mm overlap)


def surface_normal(points):
    """Outward normal of the ogive surface of revolution at path points."""
    z = points[:, 2]
    th = np.arctan2(points[:, 1], points[:, 0])
    dr = np.gradient(rib_radius(z), z)
    n = np.stack([np.cos(th), np.sin(th), -dr], 1)
    return n / np.linalg.norm(n, axis=1)[:, None]


def ribbon(path, width, thick, offset, groove=0.35) -> M:
    """Sweep a flat ribbon (rounded edges, engraved centre groove) lying in the shell."""
    p = np.asarray(path, float)
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    n = surface_normal(p)
    n = n - (n * t).sum(1)[:, None] * t
    n /= np.linalg.norm(n, axis=1)[:, None]
    b = np.cross(t, n)
    # section: rounded-end flat bar with a shallow V groove along the outer face.
    # u = a * (w/2 - t/2) + c * (t/2) across the width, v through the thickness.
    k = 7
    sec = []  # (a, c, v)
    for ang in np.linspace(-np.pi / 2, np.pi / 2, k):  # +u rounded end
        sec.append((1.0, np.cos(ang), 0.5 * thick * np.sin(ang)))
    sec += [(0.12, 0.0, 0.5 * thick), (0.0, 0.0, 0.5 * thick - groove), (-0.12, 0.0, 0.5 * thick)]
    for ang in np.linspace(np.pi / 2, 3 * np.pi / 2, k):  # -u rounded end
        sec.append((-1.0, np.cos(ang), 0.5 * thick * np.sin(ang)))
    poly = np.array(sec)
    m = len(poly)
    w = np.broadcast_to(np.asarray(width, float), (len(p),))
    off = np.broadcast_to(np.asarray(offset, float), (len(p),))
    u = poly[None, :, 0] * (w[:, None] / 2 - thick / 2) + poly[None, :, 1] * (thick / 2)
    v = poly[None, :, 2] + off[:, None]
    rings = p[:, None, :] + u[:, :, None] * b[:, None, :] + v[:, :, None] * n[:, None, :]
    verts = rings.reshape(-1, 3)
    idx = np.arange(len(p) * m).reshape(len(p), m)
    j = np.arange(m)
    j2 = (j + 1) % m
    faces = [
        np.concatenate(
            [
                np.stack([idx[i, j], idx[i, j2], idx[i + 1, j2]], 1),
                np.stack([idx[i, j], idx[i + 1, j2], idx[i + 1, j]], 1),
            ]
        )
        for i in range(len(p) - 1)
    ]
    c0, c1 = len(verts), len(verts) + 1
    verts = np.vstack([verts, rings[0].mean(0), rings[-1].mean(0)])
    faces.append(np.stack([np.full(m, c0), idx[0, j2], idx[0, j]], 1))
    faces.append(np.stack([np.full(m, c1), idx[-1, j], idx[-1, j2]], 1))
    return to_manifold(oriented(verts, np.concatenate(faces)))


def weave_ribbons(count=RIBBONS, width=RIBBON_W, thick=RIBBON_T, amp=WEAVE_A, climb=RIB_CLIMB_DEG):
    """Two counter-wound ribbon families in a plain over/under weave.

    With twist T(z), ribbon L_i is at theta_i + T and R_j at theta_j - T (offset pi/count),
    so crossings sit on rows T_k = pi/(2 count) + k pi/count. A radial offset of
    +/- amp cos(count (T - T0)) alternates over/under row by row for every ribbon.
    """
    out = []
    t0 = np.pi / (2 * count)
    for i in range(count):
        for hand, off in ((1, 0.0), (-1, 180.0 / count)):
            path, theta = rib_path(i * 360.0 / count + off, hand, climb=climb)
            twist = hand * (theta - np.radians(i * 360.0 / count + off))
            z = path[:, 2]
            fade = np.clip((z - Z_RIB0) / 6.0, 0, 1) * np.clip((Z_RING - 3.0 - z) / 6.0, 0, 1)
            radial = hand * amp * np.cos(count * (twist - t0)) * fade - 0.15
            wid = width * (1.0 - 0.32 * np.clip((z - Z_EQ) / (Z_RING - Z_EQ), 0, 1) ** 1.5)
            out.append(ribbon(path, wid, thick, radial))
    return out


def enclosure(families=None, detail=True) -> M:
    ribs = weave_ribbons()
    ring = M.revolve(CS.circle(RING_TUBE, 32).translate((R_RING, 0)), SEG).translate((0, 0, Z_RING))
    # crown funnel cap: 45-degree cone shell, underside is the arch keeper
    r0 = R_RING - RING_TUBE * 0.5
    thick = 3.2  # vertical; 2.3 mm perpendicular to the 45-degree shell
    cap = revolve(
        [
            (0, funnel_z(0)),
            (r0 + 0.3, funnel_z(r0 + 0.3)),
            (R_RING + 0.9, Z_RING + 0.6),
            (0.01, funnel_z(0) + thick),
        ],
        SEG,
    )
    top_z = funnel_z(0) + thick
    # hanging eye: a rounded ring (axis along Y) with a teardrop-topped 5.8 mm hole, so
    # the hole roof prints at 45 degrees; a 3 mm gable web ties it into the cap
    hole_r, tube_r = 2.9, 1.95
    eye_c = top_z + hole_r + 0.4
    loop = (
        M.revolve(CS.circle(tube_r, 32).translate((hole_r + tube_r, 0)), 96)
        .rotate((90, 0, 0))
        .translate((0, 0, eye_c))
    )
    tear = CS(
        [
            [
                (hole_r * np.cos(t), hole_r * np.sin(t))
                for t in np.linspace(-5 * np.pi / 4, np.pi / 4, 40)
            ]
            + [(0, hole_r * np.sqrt(2))]
        ]
    )
    tear_cut = M.extrude(tear, 10).rotate((90, 0, 0)).translate((0, 5, eye_c))
    web = CS([[(-5.0, top_z - 4.0), (5.0, top_z - 4.0), (2.6, eye_c), (-2.6, eye_c)]])
    web = M.extrude(web, 3.0).rotate((90, 0, 0)).translate((0, 1.5, 0)) - M.extrude(
        tear, 10
    ).rotate((90, 0, 0)).translate((0, 5, eye_c))
    loop = loop - tear_cut
    body = union(ribs + [ring, cap, loop, web, lk.collar(outer_detail=detail)])
    return body


# ================================================================== base
def base(detail=True) -> M:
    c = lk.SEAM_CHAMFER
    prof = [
        (0, 0),
        (lk.R_FOOT - 2.4, 0),
        (lk.R_FOOT - 0.7, 0.7),
        (lk.R_FOOT, 2.4),
        (lk.R_FOOT, lk.SHOULDER_Z - c),
        (lk.R_FOOT - c, lk.SHOULDER_Z),
        (lk.R_RIM, lk.SHOULDER_Z),
        (lk.R_RIM, lk.Z_DECK - 0.5),
        (lk.R_RIM - 0.5, lk.Z_DECK),
        (0, lk.Z_DECK),
    ]
    body = revolve(prof, SEG) + lk.lugs()
    # underside shell: the cavity follows the outer skin at >= 2.0 mm with 45-degree
    # slopes and two 5.5 mm bridged ceiling strips; six radial fins (1.6 mm) tie the
    # deck to the table plane for stiffness and give the bridges short spans
    cavity = revolve(
        [
            (3.0, -1.0),
            (32.4, -1.0),
            (32.4, 0.6),
            (27.8, 5.2),
            (27.8, 6.8),
            (25.0, 9.6),
            (19.5, 9.6),
            (16.5, 6.6),
            (13.5, 9.6),
            (8.0, 9.6),
            (3.0, 4.6),
        ],
        SEG,
    )
    fins = union([M.cube((60.0, 1.6, 30.0), True).rotate((0, 0, a)) for a in (0, 60, 120)])
    cavity = cavity - fins
    body = body - cavity + lk.base_bosses()
    if detail:
        # deck ornament: a ring of twelve recessed eight-point stars between the hall
        # plinth and the rim, plus an engraved orbit line (0.6 mm deep)
        stars = []
        for i in range(12):
            ang = np.radians(i * 30 + 15)
            st = CS([star_polygon(8, 2.0, 0.95, rot=i * 30)]).translate(
                (23.6 * np.cos(ang), 23.6 * np.sin(ang))
            )
            stars.append(M.extrude(st, 1.0).translate((0, 0, lk.Z_DECK - 0.6)))
        orbit = revolve(
            [
                (27.6, lk.Z_DECK - 0.5),
                (28.2, lk.Z_DECK - 0.5),
                (28.2, lk.Z_DECK + 1),
                (27.6, lk.Z_DECK + 1),
            ],
            SEG,
        )
        orbit2 = revolve(
            [
                (19.0, lk.Z_DECK - 0.5),
                (19.5, lk.Z_DECK - 0.5),
                (19.5, lk.Z_DECK + 1),
                (19.0, lk.Z_DECK + 1),
            ],
            SEG,
        )
        body = body - union(stars + [orbit, orbit2])
    return body


# ================================================================== sanctuary (pavilion)
HALL_IN = 12.6
HALL_OUT = 16.4
PLINTH_OUT = 17.2
PLINTH_TOP = 14.5
WALL_TOP = 26.4
VAULT_SPRING = 24.5
TERRACE_R = 20.5


def pointed_outline(half_w, spring, apex, n=28, bottom=-5.0):
    """Pointed (two-centred) arch outline in (x, z), bottom at z=0 open below spring."""
    h = apex - spring
    rho = (half_w**2 + h**2) / (2 * half_w)
    xc = half_w - rho  # right arc centre (negative when pointed)
    a_top = np.arctan2(h, -xc)
    right = [(xc + rho * np.cos(t), spring + rho * np.sin(t)) for t in np.linspace(0, a_top, n)]
    left = [(-x, z) for x, z in reversed(right)]
    return [(-half_w, bottom), (half_w, bottom)] + right + left[1:]


def radial_prism(outline_xz, angle_deg, r0, r1) -> M:
    """Extrude an (x, z) outline radially from r0 to r1 at a polar angle."""
    cs = CS([outline_xz])
    pr = M.extrude(cs, r1 - r0).rotate((90, 0, 0))  # outline in XZ, extruded toward -Y
    pr = pr.translate((0, -r0, 0)).rotate((0, 0, 0))
    # -Y is angle 270; rotate to the requested angle
    return pr.rotate((0, 0, angle_deg - 270.0))


def sanctuary(detail=True) -> M:
    wall = revolve(
        [
            (HALL_IN, lk.Z_DECK),
            (PLINTH_OUT, lk.Z_DECK),
            (PLINTH_OUT, lk.Z_DECK + 1.2),
            (PLINTH_OUT - 0.4, lk.Z_DECK + 1.6),
            (PLINTH_OUT - 0.4, PLINTH_TOP - 0.4),
            (HALL_OUT, PLINTH_TOP),
            (HALL_OUT, WALL_TOP),
            (TERRACE_R, WALL_TOP + (TERRACE_R - HALL_OUT)),  # 45-degree corbel
            (TERRACE_R, lk.Z_TERRACE),
            (lk.OCULUS_R, lk.Z_TERRACE),
            (lk.OCULUS_R, VAULT_SPRING + (HALL_IN - lk.OCULUS_R)),  # 45-degree vault
            (HALL_IN, VAULT_SPRING),
        ],
        SEG,
    )
    # octagonal faceting of the outer wall (8 flats) keeps a crisp architectural read
    r8 = HALL_OUT / np.cos(np.radians(15.0))
    octagon = [
        (r8 * np.cos(np.radians(15.0 + 30 * i)), r8 * np.sin(np.radians(15.0 + 30 * i)))
        for i in range(12)
    ]
    octa = M.extrude(CS([octagon]), WALL_TOP - PLINTH_TOP + 0.02).translate(
        (0, 0, PLINTH_TOP - 0.01)
    )
    keep = (
        octa
        + cyl(TERRACE_R + 1, 40, WALL_TOP)
        + cyl(TERRACE_R + 1, PLINTH_TOP - lk.Z_DECK + 0.02, lk.Z_DECK - 0.01)
    )
    hall = wall ^ keep  # octagonal shaft with corners rounded by the cylinder
    # six pointed arches between six piers; piers at 0 and 180 carry the arch feet and
    # an opening faces the front (270) so the fire is framed
    openings = []
    for a in (30, 90, 150, 210, 270, 330):
        out = pointed_outline(4.6, 3.2, 10.4, bottom=0.0)
        openings.append(
            radial_prism(out, a, HALL_IN - 1.0, PLINTH_OUT + 2.0).translate((0, 0, PLINTH_TOP))
        )
    hall = hall - union(openings)
    if detail:
        cuts = []
        # recessed lancet windows (observatory slits) on each pier face, 0.9 mm deep
        for a in (0, 60, 120, 180, 240, 300):
            win = pointed_outline(0.8, 5.0, 6.6)
            cuts.append(
                radial_prism(win, a, HALL_OUT - 0.9, HALL_OUT + 3).translate(
                    (0, 0, PLINTH_TOP + 1.6)
                )
            )
            # rose: a recessed eight-point star above the slit
            st = CS([star_polygon(8, 1.25, 0.62)])
            rose = (
                M.extrude(st, 4)
                .rotate((90, 0, 0))
                .translate((0, -(HALL_OUT - 0.7), PLINTH_TOP + 9.4))
            )
            cuts.append(rose.rotate((0, 0, a - 270)))
        # frieze of sixteen small pointed niches on the terrace band (0.8 mm deep)
        band_z = WALL_TOP + (TERRACE_R - HALL_OUT)
        for i in range(16):
            a = i * 22.5 + 11.25
            niche = pointed_outline(0.75, 0.6, 1.75)
            cuts.append(
                radial_prism(niche, a, TERRACE_R - 0.8, TERRACE_R + 2).translate(
                    (0, 0, band_z + 0.55)
                )
            )
        # gothic ribs on the corbel: shallow radial grooves
        for i in range(16):
            a = np.radians(i * 22.5)
            g = tube(
                [
                    (np.cos(a) * (HALL_OUT + 0.6), np.sin(a) * (HALL_OUT + 0.6), WALL_TOP + 0.6),
                    (
                        np.cos(a) * (TERRACE_R + 0.3),
                        np.sin(a) * (TERRACE_R + 0.3),
                        WALL_TOP + (TERRACE_R - HALL_OUT) + 0.3,
                    ),
                ],
                0.45,
                sides=10,
            )
            cuts.append(g)
        hall = hall - union(cuts)
    hall = hall - lk.module_holes(hall=True)
    # arch pin sockets in the terrace (over the 0 / 180 degree piers)
    hall = (
        hall
        - lk.pin_socket(lk.PIN_X, lk.Z_TERRACE, lk.PIN_SOCKET_DEPTH)
        - lk.pin_socket(-lk.PIN_X, lk.Z_TERRACE, lk.PIN_SOCKET_DEPTH)
    )
    return hall


def vault_limit(z):
    """Free radius under the pavilion (for the flame), before margins."""
    z = np.asarray(z, float)
    return np.where(
        z < VAULT_SPRING, HALL_IN, np.maximum(HALL_IN - (z - VAULT_SPRING), lk.OCULUS_R)
    )


# ================================================================== eternal flame
FLAME_MARGIN = 0.8
FLAME_TOP = 31.0


def flame_field(p, tongues=7):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    r = np.hypot(x, y)
    th = np.arctan2(y, x)
    d = np.full(p.shape[:-1], 10.0)
    z0 = lk.Z_DECK + 0.4
    for ring, (count, r0, hmin, hmax, twist, phase) in enumerate(
        [(tongues, 7.6, 12.5, 16.5, 0.075, 0.0), (tongues, 4.2, 15.0, 17.5, -0.06, np.pi / tongues)]
    ):
        for i in range(count):
            h = hmin + (hmax - hmin) * (0.5 + 0.5 * np.cos(2.0 * i + ring))
            s = np.clip((z - z0) / h, 0, 1)
            centre_r = r0 * (1 - s) ** 0.9 + 0.6 * np.sin(np.pi * s) * (1 - s)
            ang = (
                2 * np.pi * i / count
                + phase
                + twist * (z - z0)
                + 0.25 * np.sin(2.2 * np.pi * s + i)
            )
            cx, cy = centre_r * np.cos(ang), centre_r * np.sin(ang)
            w = (
                2.55
                * np.sqrt(np.clip(1 - s**2.2, 0, 1))
                * (1.0 - 0.25 * s)
                * (1 if ring == 0 else 0.85)
            )
            # tangential / radial axes for an almond section
            tx, ty = -np.sin(ang), np.cos(ang)
            dx, dy = x - cx, y - cy
            dt = dx * tx + dy * ty
            dn = dx * np.cos(ang) + dy * np.sin(ang)
            q = np.sqrt((dt / 1.25) ** 2 + (dn / 0.8) ** 2)
            tongue = q - w
            tongue = np.where(z < z0, np.maximum(tongue, z0 - z), tongue)
            tongue = np.maximum(tongue, z - (z0 + h))
            d = smin(d, tongue, 1.0)
    # central torch flame
    core = sd_capsule(p, (0, 0, z0), (0, 0, FLAME_TOP - 2.2), 3.2, 1.5)
    core = smin(
        core, sd_capsule(p, (0, 0, FLAME_TOP - 2.2), (0.6, 0.3, FLAME_TOP - 1.4), 1.5, 1.2), 1.0
    )
    d = smin(d, core, 1.4)
    # hearth disc on the deck
    hearth = np.maximum(np.maximum(r - 11.6, z - (lk.Z_DECK + 1.6)), lk.Z_DECK - z)
    d = smin(d, hearth, 1.0)
    # solid ember mound inside the tongues: no closed pockets between the two rings
    mound = sd_capsule(p, (0, 0, lk.Z_DECK), (0, 0, lk.Z_DECK + 6.5), 9.0, 3.5)
    d = smin(d, mound, 1.0)
    # carve flame-lick grooves: a slow helical channel set on the surface
    groove = 0.18 * np.sin(5 * th + 0.35 * z) * np.clip((z - lk.Z_DECK - 2) / 6, 0, 1)
    d = d + groove
    # keep clear of the pavilion interior and vault, and below FLAME_TOP
    limit = vault_limit(z) - FLAME_MARGIN
    d = np.maximum(d, r - limit)
    d = np.maximum(d, z - FLAME_TOP)
    d = np.maximum(d, lk.Z_DECK - z)
    return d


def flame(step=0.25) -> M:
    shape = level_set(
        flame_field, (-12.5, -12.5, lk.Z_DECK - 0.2), (12.5, 12.5, FLAME_TOP + 0.3), step
    )
    return shape - lk.module_holes(core=True)


# ================================================================== zodiac: goat on its crag
GOAT_OFFSET = (-3.0, -10.0, lk.Z_PAD - 4.0)
GOAT_YAW = -8.0
GOAT_SCALE = 0.94
CRAG_R = TERRACE_R - 0.2
CRAG_BOTTOM = lk.Z_TERRACE
PAD_HALF = (2.6, 2.6)


def crag_height(x, y):
    """Rocky top of the zodiac plinth; flat pads where the arch feet stand."""
    r = np.hypot(x, y)
    base = (
        lk.Z_PAD
        - 0.3
        + 0.55 * np.sin(0.8 * x + 0.4) * np.sin(0.7 * y - 0.3)
        + 0.35 * np.sin(1.9 * x - 1.3 * y)
    )
    base = base - 1.4 * np.clip((r - (CRAG_R - 2.6)) / 2.6, 0, 1) ** 1.5
    for sx in (-1, 1):
        pad = np.maximum(np.abs(x - sx * lk.PIN_X) - PAD_HALF[0], np.abs(y) - PAD_HALF[1])
        blend = np.clip((pad) / 1.6, 0, 1)
        base = lk.Z_PAD * (1 - blend) + base * blend
    return base


def zodiac_field(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    r = np.hypot(x, y)
    plinth = np.maximum(np.maximum(r - CRAG_R, z - crag_height(x, y)), CRAG_BOTTOM - z)
    q = p - np.array(GOAT_OFFSET)
    g = goat_mod.field(q, yaw_deg=GOAT_YAW, scale=GOAT_SCALE)
    d = smin(plinth, g, 1.4)
    # keep a 0.45 mm air gap in front of the arch plane above the pads
    slab = np.maximum(np.abs(y) - (ARCH_Y + 0.45), lk.Z_PAD - z)
    d = np.maximum(d, -slab)
    # flat pads are exact: re-impose them after blending
    for sx in (-1, 1):
        box = np.maximum(
            np.maximum(np.abs(x - sx * lk.PIN_X) - PAD_HALF[0], np.abs(y) - PAD_HALF[1]),
            CRAG_BOTTOM - z,
        )
        cap = np.maximum(box, lk.Z_PAD - z)  # region above the pad top inside the pad box
        d = np.maximum(d, -cap)
    d = np.maximum(d, CRAG_BOTTOM - z)
    return d


def zodiac(step=0.25) -> M:
    body = level_set(zodiac_field, (-21, -21, CRAG_BOTTOM - 0.1), (21, 21, 72.0), step)
    for sx in (-1, 1):
        body = body - lk.pin_socket(sx * lk.PIN_X, lk.Z_PAD, lk.Z_PAD - CRAG_BOTTOM + 0.5)
    return body


# ================================================================== celestial arch
ARCH_Y = 2.0  # half thickness in Y
ARCH_BAND = 4.3
ARCH_MAX_X = 17.0
ARCH_ENVELOPE_MARGIN = 2.3
ARCH_SPRING = 52.0


def arch_outline(step=0.25):
    """Outer and inner (x, z) outlines of the arch, derived from the enclosure envelope."""
    zs = np.arange(lk.Z_PAD, funnel_z(0) + 0.01, step)
    # two-centred lancet (springing ARCH_SPRING, apex on the funnel) inside the envelope
    h = funnel_z(0) - ARCH_SPRING
    rho = (ARCH_MAX_X**2 + h**2) / (2 * ARCH_MAX_X)
    xc = ARCH_MAX_X - rho
    lancet = np.where(
        zs < ARCH_SPRING, ARCH_MAX_X, xc + np.sqrt(np.maximum(rho**2 - (zs - ARCH_SPRING) ** 2, 0))
    )
    xo = np.minimum(np.minimum(ARCH_MAX_X, lancet), inner_envelope(zs) - ARCH_ENVELOPE_MARGIN)
    keep = xo > 0.2
    zs, xo = zs[keep], xo[keep]
    xi = xo - ARCH_BAND * np.where(xo < ARCH_MAX_X - 1e-6, 1.35, 1.0)
    return zs, xo, xi


ROSE_Z = 71.0
ROSE_R = 7.4


def arch(detail=True) -> M:
    """Celestial arch: an ogive band that follows the enclosure, crowned by a rose window.

    The silhouette is the enclosure's own inner envelope less a margin, so the arch is a
    nested echo of the cage and clears it at every rotation of the bayonet twist.
    """
    zs, xo, xi = arch_outline()
    outer = [(x, z) for x, z in zip(xo, zs)] + [(-x, z) for x, z in zip(xo[::-1], zs[::-1])]
    band = CS([outer])
    # lancet opening below the rose window
    open_top = ROSE_Z - ROSE_R - 1.2
    half = float(xi[0])
    spring = open_top - 14.5
    head = pointed_outline(half, spring, open_top, n=40, bottom=lk.Z_PAD - 1.0)
    band = band - CS([head])
    # rose window: pierced eight-point star in a ring, with a crescent moon at its heart
    rose_ring = CS.circle(ROSE_R, 72) - CS.circle(ROSE_R - 1.5, 72)
    star = CS([star_polygon(8, ROSE_R - 1.1, ROSE_R * 0.5, rot=22.5)])
    moon = CS.circle(2.1, 48) - CS.circle(1.75, 48).translate((0.85, 0.4))
    tracery = (rose_ring + star - moon).translate((0, ROSE_Z))  # pierced gaps and moon
    hole = CS.circle(ROSE_R - 1.5, 72).translate((0, ROSE_Z))
    band = band - hole + tracery
    body = M.extrude(band, 2 * ARCH_Y).rotate((90, 0, 0)).translate((0, ARCH_Y, 0))
    # stepped molding: a 0.7 mm rebate along every front edge (prints as a top-face step)
    rebate = band - band.offset(-0.7)
    body = body - M.extrude(rebate, 1.6).rotate((90, 0, 0)).translate((0, -ARCH_Y + 0.6, 0))
    # finial: clipped under the crown funnel (rotationally symmetric, so the bayonet
    # twist never meets it) with FUNNEL_GAP
    zf = funnel_z(0) - FUNNEL_GAP
    clip = revolve([(0, 0), (40, 0), (40, zf - 40), (0, zf)], SEG)
    body = body ^ clip
    if detail:
        cuts = []
        y0 = -ARCH_Y

        def front(cs, depth=0.6):
            return M.extrude(cs, depth + 1).rotate((90, 0, 0)).translate((0, y0 + depth, 0))

        # engraved orbit line along each leg's centre
        leg = [((a + b) / 2, z) for a, b, z in zip(xo, xi, zs) if b > 0.6 and z < open_top - 2]
        line = CS()
        pts = leg[::3]
        for (xa, za), (xb, zb) in zip(pts[:-1], pts[1:]):
            seg = CS.square((float(np.hypot(xb - xa, zb - za)) + 0.3, 0.5), True)
            seg = seg.rotate(float(np.degrees(np.arctan2(zb - za, xb - xa)))).translate(
                ((xa + xb) / 2, (za + zb) / 2)
            )
            line = line + seg
        line = line + line.mirror((1, 0))
        # lunar phases climbing the legs: recessed discs with a flush lit crescent
        leg_x = (xo[0] + xi[0]) / 2
        phases = CS()
        for side in (-1, 1):
            for k, zc in enumerate(np.linspace(lk.Z_PAD + 5.0, lk.Z_PAD + 23.0, 4)):
                f = (k + 1) / 5.0
                disc = CS.circle(1.3, 40).translate((side * leg_x, zc))
                lit = CS.circle(1.3, 40).translate((side * leg_x + side * (2 * f - 1) * 2.6, zc))
                phases = phases + (disc - lit)
        # keep the groove out of the phase discs
        clear = CS()
        for side in (-1, 1):
            for zc in np.linspace(lk.Z_PAD + 5.0, lk.Z_PAD + 23.0, 4):
                clear = clear + CS.circle(1.9, 40).translate((side * leg_x, zc))
        cuts.append(front((line - clear) + phases, 0.6))
        # zodiac stars on the shoulders and in the gable above the rose
        for sx, zz, rr in [(-1, 59.5, 0.95), (1, 61.5, 0.8), (0, ROSE_Z + ROSE_R + 2.6, 0.95)]:
            j = np.argmin(np.abs(zs - zz))
            xm = 0.0 if sx == 0 else sx * (xo[j] + max(xi[j], 0)) / 2
            cuts.append(front(CS([star_polygon(8, rr, rr * 0.45)]).translate((xm, zz)), 0.5))
        body = body - union(cuts)
    body = body + lk.arch_pin(lk.PIN_X) + lk.arch_pin(-lk.PIN_X)
    return body


# ================================================================== registry
def all_parts(detail=True, goat_step=0.25):
    return {
        "enclosure": enclosure(detail=detail),
        "goat": zodiac(goat_step),
        "sanctuary": sanctuary(detail=detail),
        "flame": flame(),
        "arch": arch(detail=detail),
        "base": base(detail=detail),
    }


__all__ = ["all_parts", "oriented", "to_manifold", "wedge", "smax"]
