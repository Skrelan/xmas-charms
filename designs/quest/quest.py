"""Quest: a galleon that sails a spiral maelstrom inside a woven helical cage.

Millimetres, right-handed Z-up. Assembly frame: the QuestLock collar's bottom face is
z = 0 and the spin axis is the Z axis.

Parts (each single-colour, printed on its own):
  cage  - QuestLock collar, woven helical ribs, crown hub with top bearing and eye.
  sea   - QuestLock plug, fractal spiral sea, upright pivot pin.
  ship  - galleon whose keel socket sits on the pivot and whose mainmast pin turns
          in the crown bearing, so the ship spins freely and cannot fall out.

Concept variants share the sea, ship and interface and differ only in the enclosure.
"""

from __future__ import annotations

import sys
from pathlib import Path

import manifold3d
import numpy as np
import trimesh
from manifold3d import CrossSection as CS
from manifold3d import Manifold as M
from manifold3d import OpType
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "interface"))
import questlock as ql  # noqa: E402

COLORS = {
    "cage": "#f4efe1",  # white PLA; orange #e8742a is the warm "gold" alternative
    "sea": "#1f6fd1",  # blue PLA
    "ship": "#1d1b22",  # black PLA
}

# Vertical stack (assembly z, mm)
KEEL_Z = 14.0  # ship's keel bottom
PIVOT_R = 3.5  # sea pivot pin radius
SOCKET_R = 3.95  # ship keel socket radius
SOCKET_TOP = 6.0  # socket cylinder height above keel, then a 45 degree roof
MAST_R = 2.6
TOP_PIN_R = 2.1
CUP_R = 2.5
LIFT_PLAY = 1.0  # ship can lift this far before the top pin meets the cup roof


# ---------------------------------------------------------------- mesh helpers
def to_manifold(mesh: trimesh.Trimesh) -> M:
    m = M(manifold3d.Mesh(np.asarray(mesh.vertices, np.float32), np.asarray(mesh.faces, np.uint32)))
    if m.status() != manifold3d.Error.NoError:
        raise ValueError(f"not a manifold: {m.status()}")
    return m


def to_trimesh(m: M) -> trimesh.Trimesh:
    """Manifold output as a triangle mesh that survives STL's float32 storage.

    Boolean output can contain distinct vertices at coincident positions and needle
    triangles that collapse once coordinates are stored as float32. Vertices are
    snapped to float32 and welded (exactly, then on 1e-6 and 1e-5 mm grids); if that is
    not enough, Manifold's own simplify() collapses sub-micron edges (1e-5, then 1e-4
    mm) first. The first variant that is watertight, has no zero-area triangles and
    keeps the volume is returned; otherwise this raises. It only normalises geometry
    this module generated, at tolerances far below a 0.4 mm nozzle.
    """
    for tolerance in (None, 1e-5, 1e-4):
        mesh = _welded(m if tolerance is None else m.simplify(tolerance), m.volume())
        if mesh is not None:
            return mesh
    raise ValueError("generated mesh does not survive float32 welding")


def _welded(m: M, volume: float) -> trimesh.Trimesh | None:
    out = m.to_mesh()
    single = np.asarray(out.vert_properties)[:, :3].astype(np.float32) + np.float32(0.0)
    tri = np.asarray(out.tri_verts)
    for grid in (None, 1e-6, 1e-5):
        keys = single.view(np.int32) if grid is None else np.round(single / grid).astype(np.int64)
        _, first, inverse = np.unique(keys, axis=0, return_index=True, return_inverse=True)
        faces = inverse.reshape(-1)[tri]
        keep = (
            (faces[:, 0] != faces[:, 1])
            & (faces[:, 1] != faces[:, 2])
            & (faces[:, 0] != faces[:, 2])
        )
        mesh = trimesh.Trimesh(single[first].astype(np.float64), faces[keep], process=False)
        mesh.remove_unreferenced_vertices()
        if (
            mesh.is_watertight
            and not np.count_nonzero(mesh.area_faces <= 1e-12)
            and abs(mesh.volume - volume) <= 1e-3 * max(1.0, abs(volume))
        ):
            return mesh
    return None


def union(items):
    return M.batch_boolean(list(items), OpType.Add)


def oriented(vertices, faces) -> trimesh.Trimesh:
    mesh = trimesh.Trimesh(vertices, faces, process=False)
    if mesh.volume < 0:
        mesh.invert()
    return mesh


def tube(path, radius, sides=18, closed=False, rope=None, rope_weight=1.0) -> M:
    """Sweep a circle along a polyline with parallel-transport frames.

    ``rope=(strands, amplitude, lay_mm)`` twists the section into a laid rope: the
    radius swells along ``strands`` helices that complete a turn every ``lay_mm``.
    """
    p = np.asarray(path, float)
    n = len(p)
    r = np.broadcast_to(np.asarray(radius, float), (n,))
    t = (np.roll(p, -1, 0) - np.roll(p, 1, 0)) if closed else np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    seed = np.array([0, 0, 1.0]) if abs(t[0, 2]) < 0.9 else np.array([1.0, 0, 0])
    normals = np.zeros_like(p)
    normals[0] = np.cross(t[0], seed)
    normals[0] /= np.linalg.norm(normals[0])
    for i in range(1, n):
        v = normals[i - 1] - np.dot(normals[i - 1], t[i]) * t[i]
        normals[i] = v / np.linalg.norm(v)
    binormals = np.cross(t, normals)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    rr = np.repeat(r[:, None], sides, 1)
    if rope:
        strands, amp, lay = rope
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        weight = np.broadcast_to(np.asarray(rope_weight, float), (n,))[:, None]
        rr = rr * (1 + amp * weight * np.cos(strands * (a[None, :] - 2 * np.pi * s[:, None] / lay)))
    rings = p[:, None, :] + rr[:, :, None] * (
        np.cos(a)[None, :, None] * normals[:, None, :]
        + np.sin(a)[None, :, None] * binormals[:, None, :]
    )
    verts = rings.reshape(-1, 3)
    idx = np.arange(n * sides).reshape(n, sides)
    faces = []
    last = n if closed else n - 1
    for i in range(last):
        i2 = (i + 1) % n
        for j in range(sides):
            j2 = (j + 1) % sides
            faces += [(idx[i, j], idx[i, j2], idx[i2, j2]), (idx[i, j], idx[i2, j2], idx[i2, j])]
    if not closed:
        c0, c1 = len(verts), len(verts) + 1
        verts = np.vstack([verts, p[0], p[-1]])
        for j in range(sides):
            j2 = (j + 1) % sides
            faces += [(c0, idx[0, j2], idx[0, j]), (c1, idx[-1, j], idx[-1, j2])]
    return to_manifold(oriented(verts, np.array(faces)))


def polar_heightfield(height, r_max, z_bottom, nr=110, nt=420) -> M:
    """Closed solid under z = height(r, theta) over a disc, flat bottom."""
    rs = np.linspace(r_max / nr, r_max, nr)
    th = np.linspace(0, 2 * np.pi, nt, endpoint=False)
    rr, tt = np.meshgrid(rs, th, indexing="ij")
    top = np.stack([rr * np.cos(tt), rr * np.sin(tt), height(rr, tt)], -1).reshape(-1, 3)
    centre = np.array([[0, 0, float(height(np.array(0.0), np.array(0.0)))]])
    ring_b = np.stack([r_max * np.cos(th), r_max * np.sin(th), np.full(nt, z_bottom)], -1)
    verts = np.vstack([top, centre, ring_b, [[0, 0, z_bottom]]])
    t_idx = np.arange(nr * nt).reshape(nr, nt)
    c_top = nr * nt
    b_idx = c_top + 1 + np.arange(nt)
    c_bot = c_top + 1 + nt
    faces = []
    for j in range(nt):
        j2 = (j + 1) % nt
        faces.append((c_top, t_idx[0, j], t_idx[0, j2]))
        faces.append((c_bot, b_idx[j2], b_idx[j]))
        faces.append((t_idx[-1, j], b_idx[j], b_idx[j2]))
        faces.append((t_idx[-1, j], b_idx[j2], t_idx[-1, j2]))
    for i in range(nr - 1):
        a, b = t_idx[i], t_idx[i + 1]
        for j in range(nt):
            j2 = (j + 1) % nt
            faces += [(a[j], b[j], b[j2]), (a[j], b[j2], a[j2])]
    return to_manifold(oriented(verts, np.array(faces)))


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def revolve(points, n=128):
    return M.revolve(CS([points]), n)


# ---------------------------------------------------------------- the sea
def breaker(phase):
    """Asymmetric breaking crest: slow rise, steep fall. Periodic in 2*pi."""
    f = np.mod(phase / (2 * np.pi), 1.0)
    return np.where(f < 0.78, (f / 0.78) ** 2.2, (1 - (f - 0.78) / 0.22) ** 0.55)


SEA_R = ql.LEDGE_R - ql.RADIAL_CLEARANCE - 0.2


def sea_height(r, th):
    """Logarithmic-spiral maelstrom with Fibonacci-frequency octaves (5, 8, 13, 21 arms).

    Each octave is a self-similar copy of the breaking crest wound on a tighter
    logarithmic spiral, so crests carry smaller crests: a short fractal cascade.
    """
    r = np.asarray(r, float)
    th = np.asarray(th, float)
    spiral = np.log1p(r / 3.0)
    amp = 4.4 * smoothstep(4.0, 16.0, r)
    h = 7.6 + 2.6 * (r / SEA_R) ** 2
    for k, (arms, weight, wind) in enumerate(
        [(5, 1.0, 1.9), (8, 0.42, 2.6), (13, 0.2, 3.5), (21, 0.09, 4.6)]
    ):
        warp = 0.35 * np.sin(3 * th + 0.4 * r + k)
        h = h + amp * weight * breaker(arms * (th + wind * spiral) + warp + 1.3 * k)
    rim = smoothstep(SEA_R - 1.6, SEA_R, r)
    return h * (1 - rim) + 11.0 * rim


def sea(ship_solid: M | None = None) -> M:
    body = ql.plug(top=ql.BOSS_TOP)
    body += polar_heightfield(sea_height, SEA_R, ql.BOSS_TOP - 0.2)
    # Mass relief: annular tent cavity open underneath. Both roof faces are 45 degrees,
    # so it prints without support and a brush reaches every surface.
    body -= revolve(
        [
            (6.0, ql.FLANGE_BOTTOM - 1),
            (21.0, ql.FLANGE_BOTTOM - 1),
            (21.0, 1.0),
            (16.0, 6.0),
            (6.0, -4.0),
        ]
    )
    if ship_solid is not None:
        body -= swept_envelope(ship_solid, gap=1.4)
    apex = KEEL_Z + SOCKET_TOP + SOCKET_R  # pin tip touches the socket roof apex
    cone_h = PIVOT_R / np.tan(np.radians(33))
    pin = revolve(
        [
            (0, 6.0),
            (PIVOT_R + 2.0, 6.0),
            (PIVOT_R + 2.0, 9.0),
            (PIVOT_R, 11.0),
            (PIVOT_R, apex - cone_h),
            (0, apex),
        ],
        64,
    )
    # Placed in the locked position: lugs over ledges, flexure bumps in their dimples.
    return (body + pin).rotate((0, 0, ql.LOCK_DEG))


def swept_envelope(solid: M, gap: float) -> M:
    """Solid of revolution covering everything the spinning ship sweeps, grown by gap."""
    mesh = to_trimesh(solid)
    pts, _ = trimesh.sample.sample_surface(mesh, 60000, seed=7)
    rho = np.hypot(pts[:, 0], pts[:, 1])
    step = 0.4
    bins = np.arange(0, rho.max() + step, step)
    which = np.digitize(rho, bins)
    low = np.full(len(bins), np.inf)
    for i in range(len(bins)):
        sel = which == i + 1
        if sel.any():
            low[i] = pts[sel, 2].min()
    # Lower surface z_min(rho) must be non-increasing in reach: anything beyond also
    # sweeps everything above it, so take the running minimum from the outside in.
    low = np.minimum.accumulate(low[::-1])[::-1]
    finite = np.isfinite(low)
    rr, zz = bins[finite] + step, low[finite] - gap
    top = zz.max() + 60
    poly = [(0.0, zz[0])] + [(r + gap, z) for r, z in zip(rr, zz, strict=True)]
    poly += [(rr[-1] + gap, top), (0.0, top)]
    return revolve(poly, 160)


# ---------------------------------------------------------------- the ship
def ellipse_ring(a, b, z, n=48):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.column_stack([a * np.cos(t), b * np.sin(t), np.full(n, z)])


def rounded_box(x0, x1, half_y, z0, z1, r=1.2):
    sq = CS.square((x1 - x0 - 2 * r, 2 * half_y - 2 * r), True).offset(r, circular_segments=12)
    return sq.extrude(z1 - z0).translate(((x0 + x1) / 2, 0, z0))


def sail_panel(x, z0, height, width, bottom=None, billow=None, thick=2.2):
    """One wind-filled square sail. Billow is zero at top and bottom edges, so stacked
    panels meet at full thickness and read as separate sails bent to their yards.

    The belly is a half sine, so its steepest face leans pi * billow / height from
    vertical; billow is capped at 0.28 * height to keep that under 45 degrees.
    Only the lowest panel uses ``bottom``: it widens from the deck at 38 degrees from
    vertical so its lower corners never overhang.
    """
    billow = min(0.28 * height, 2.6) if billow is None else billow
    body = M.cube((thick, 1, 1)).translate((-thick / 2, -0.5, 0)).refine(24)
    flare = np.tan(np.radians(38))

    def warp(v):
        px, py, pz = v[:, 0], v[:, 1], v[:, 2]
        h = pz * height
        w = np.full_like(h, width) if bottom is None else np.minimum(bottom + 2 * h * flare, width)
        u = 2 * py
        bulge = billow * (1 - 0.75 * u * u) * np.sin(np.pi * pz)
        return np.column_stack([x + px + bulge, u * w / 2, z0 + h])

    return body.warp_batch(warp)


def yard(x, z, width, thick=2.2):
    """Spar across the head of a sail. It grows out of the sail at 45 degrees in both
    directions, so its arms and lower face print without support."""
    return M.batch_hull(
        [
            # arms flare 0.9 mm over 1.1 mm of height: 39 degrees from vertical
            M.cube((thick, width, 0.2), True).translate((x, 0, z - 1.6)),
            M.cube((thick + 1.0, width + 1.8, 0.8), True).translate((x, 0, z)),
        ]
    )


def rig(x, z0, tiers, bottom=9.0, brace=0.0):
    """Stack of sails, each narrower than the one below (no overhanging corners), with
    a yard at the head of every sail so the stack reads as separate canvases.

    ``brace`` turns the whole stack about the mast, as a crew trims yards to the wind.
    A turn about a vertical axis leaves every overhang angle unchanged."""
    panels, z = [], z0
    for i, (height, width) in enumerate(tiers):
        panels.append(sail_panel(x, z, height + 0.3, width, bottom if i == 0 else None))
        z += height
        panels.append(yard(x, z, width))
    stack = union(panels).translate((-x, 0, 0)).rotate((0, 0, brace)).translate((x, 0, 0))
    return stack, z + 0.4


def flat_sail(outline, thick=1.6):
    """Fore-and-aft sail: a thin panel in the XZ plane from an (x, z) outline. Its lower
    edge must rise at 45 degrees or more, or sit on something."""
    pts = np.asarray(outline, float)
    area = np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1])
    pts = pts if area > 0 else pts[::-1]  # counter-clockwise for a positive fill
    panel = CS([[tuple(p) for p in pts]]).extrude(thick).rotate((90, 0, 0))
    return panel.translate((0, thick / 2, 0))


def bow_taper(v):
    """Fine the bow and sweep the sheer up toward it."""
    x, y, z = v[:, 0], v[:, 1], v[:, 2]
    s = smoothstep(4.0, 17.5, x)
    y = y * (1 - 0.45 * s**1.4)
    z = z + 1.4 * s * np.clip(z / 7.0, 0, 1)
    return np.column_stack([x, y, z])


def ship(top_pin_tip_z: float) -> M:
    """Galleon in assembly coordinates. Keel bottom at KEEL_Z on the spin axis."""
    deck = 7.0
    k = 1.08  # hull length scale (r3: a longer hull holds the middle of the cage)
    hull_pts = np.vstack(
        [
            ellipse_ring(13.0 * k, 3.4, 0.0),
            ellipse_ring(5.9, 5.9, 0.0),
            ellipse_ring(15.6 * k, 6.2, 3.6),
            ellipse_ring(16.8 * k, 6.7, deck),
        ]
    )
    taper = lambda v: bow_taper(v / [k, 1, 1]) * [k, 1, 1]  # noqa: E731
    hull = M.hull_points(hull_pts.tolist()).refine_to_length(0.8).warp_batch(taper)
    stern, bow = -16.8 * k, 16.8 * k
    # Castle bases are cut from the hull's own outline just below the deck, so they
    # never form a ledge beyond the hull side; above that they lean out < 45 degrees.
    outline = hull.slice(deck - 0.6)

    def base(x0, x1):
        box = CS.square((x1 - x0, 20.0)).translate((x0, -10.0))
        return (outline ^ box).extrude(0.61).translate((0, 0, deck - 0.6))

    hull += M.batch_hull(
        [base(stern - 1, -10.0), rounded_box(stern - 0.4, -11.0, 4.8, deck + 4.4, deck + 4.6)]
    )
    hull += M.batch_hull(
        [base(10.6, bow + 1), rounded_box(11.0, bow - 1.6, 3.9, deck + 2.0, deck + 2.2)]
    )
    # Recessed gun ports and stern lights: decoration that cannot snap off.
    cuts = []
    for x in (-12.4, -7.6, -2.8, 2.0, 6.8):
        a, b = 15.9 * k, 6.3
        y = b * np.sqrt(max(0.0, 1 - (x / a) ** 2))
        for s in (-1, 1):
            cuts.append(M.cube((1.7, 2.0, 1.7), True).translate((x, s * y, 4.4)))
    for y in (-2.7, 0.0, 2.7):
        cuts.append(M.cube((2.0, 1.5, 1.8), True).translate((stern - 0.5, y, deck + 2.2)))
    hull -= union(cuts)
    parts = [hull]
    # Bowsprit at 50 degrees from horizontal: inside the overhang limit.
    a = np.radians(50)
    start = np.array([bow - 2.6, 0, deck - 0.5])
    tip = start + 7.5 * np.array([np.cos(a), 0, np.sin(a)])
    parts += [tube(np.linspace(start, tip, 8), 1.5, 14), M.sphere(1.5, 20).translate(tip.tolist())]
    # Square sails on three masts. Square sails face the bow, so from the beam they show
    # their edges; the yards and the fore-and-aft sails below give the side view a ship.
    fore_x, mizzen_x = 10.2, -10.2
    tops = {}
    for x, tiers in [
        (fore_x, [(8.5, 13.5), (7.0, 11.0), (5.0, 8.0)]),
        (0.0, [(10.0, 17.0), (8.5, 14.0), (6.5, 10.5), (5.0, 7.0)]),
        (mizzen_x, [(8.0, 11.0), (6.0, 8.5), (4.5, 6.0)]),
    ]:
        sails, top = rig(x, deck - 0.5, tiers, brace=30.0)
        parts.append(sails)
        tops[x] = top
        if x:
            parts.append(M.cylinder(top + 2.0 - deck, 1.9, 1.9, 24).translate((x, 0, deck)))
            parts.append(M.sphere(2.3, 24).translate((x, 0, top + 2.0)))
    # Jib: from the bowsprit to the foremast head. Its foot is the 50 degree bowsprit,
    # so it prints without support, and it braces the bowsprit against the foremast.
    head = tops[fore_x] - 0.5
    parts.append(
        flat_sail(
            [
                (start[0], start[2] + 1.0),
                (tip[0] - 0.6, tip[2] + 0.2),
                (fore_x + 1.4, head),
                (fore_x + 1.0, head - 3.0),
            ]
        )
    )
    # Staysails between the masts: each foot runs up a stay at 45 degrees or steeper,
    # and each panel ties one mast head to the next.
    for x0, x1, z0, z1 in [
        (fore_x - 1.2, 1.4, head - 1.0, tops[0.0] - 1.0),
        (mizzen_x + 1.2, -1.4, tops[mizzen_x] - 1.5, tops[mizzen_x] + 7.0),
    ]:
        assert abs(z1 - z0) >= abs(x1 - x0), "staysail foot would overhang"
        xm = (x0 + x1) / 2
        parts.append(flat_sail([(x0, z0), (x1, z1), (x1, z1 + 1.2), (xm, (z0 + z1) / 2 + 4.0)]))
    # Spanker: stands on the stern castle roof, aft edge leaning in toward the mizzen.
    roof = deck + 4.5
    gaff = tops[mizzen_x] - 4.0
    parts.append(
        flat_sail(
            [
                (mizzen_x + 0.5, roof),
                (stern + 0.2, roof),
                (mizzen_x - 3.2, gaff),
                (mizzen_x + 0.5, gaff + 2.0),
            ]
        )
    )
    # Mainmast doubles as the spin axle: fairing, mast, crow's nest, shoulder, top pin.
    shoulder = top_pin_tip_z - KEEL_Z - 4.0
    nest = tops[0.0] + 1.4
    parts.append(
        revolve(
            [
                (0, deck - 1),
                (6.2, deck - 1),
                (MAST_R, deck + 6.0),
                (MAST_R, nest + 0.8),
                (0, nest + 0.8),
            ],
            48,
        )
    )
    # Topmast above the crow's nest: laid rope like the cage ribs. Strand valleys stay
    # at MAST_R, crowns swell 0.33 mm beyond it, and the lay fades out at both ends.
    zs = np.arange(nest + 0.5, shoulder + 0.01, 0.25)
    fade = smoothstep(nest + 0.5, nest + 3.0, zs) * (1 - smoothstep(shoulder - 6, shoulder - 3, zs))
    path = np.column_stack([np.zeros_like(zs), np.zeros_like(zs), zs])
    rope_r = MAST_R + 0.165 * fade
    parts.append(tube(path, rope_r, 32, rope=(2, 0.06, 7.0), rope_weight=fade))
    parts.append(
        revolve(
            [
                (0, shoulder - 0.5),
                (TOP_PIN_R, shoulder - 0.5),
                (TOP_PIN_R, shoulder + 3.6),
                (TOP_PIN_R - 0.4, shoulder + 4.0),
                (0, shoulder + 4.0),
            ],
            48,
        )
    )
    parts.append(
        revolve(
            [
                (MAST_R - 0.3, nest - 1.9),
                (4.2, nest),
                (4.2, nest + 1.6),
                (MAST_R - 0.3, nest + 1.6),
            ],
            48,
        )
    )
    body = union(parts)
    # Keel socket: rides on the sea's pivot point; 45 degree roof prints cleanly.
    body -= revolve(
        [(0, -1), (SOCKET_R, -1), (SOCKET_R, SOCKET_TOP), (0, SOCKET_TOP + SOCKET_R)], 64
    )
    return body.translate((0, 0, KEEL_Z))


# ---------------------------------------------------------------- enclosures
RIB_START_Z = 7.7
RIB_ROOT_R = 28.2


def profile(points):
    z, r = np.array(points, float).T
    return PchipInterpolator(z, r)


TEARDROP = [
    (RIB_START_Z, RIB_ROOT_R),
    (10.0, RIB_ROOT_R),
    (20.0, 31.0),
    (30.0, 32.2),
    (40.0, 31.0),
    (50.0, 26.6),
    (59.0, 19.8),
    (68.0, 12.6),
    (74.5, 7.0),
    (78.0, 4.0),
]
GLOBE = [
    (RIB_START_Z, RIB_ROOT_R),
    (10.0, RIB_ROOT_R),
    (19.0, 31.6),
    (29.0, 33.2),
    (39.0, 32.4),
    (48.0, 28.6),
    (57.0, 22.0),
    (65.5, 14.6),
    (72.5, 8.6),
    (77.0, 4.6),
]


def loxodrome(prof, z_end, elevation_deg, phase, hand, lead_in=10.0, step=0.4):
    """Constant-elevation curve on a surface of revolution.

    The rib climbs at a fixed angle above horizontal wherever the surface allows it, so
    every rib is printable as long as elevation >= 45 degrees: the steepest helix the
    printer can draw. Where the surface itself is steeper, the rib simply runs along
    the meridian at the surface's own slope.
    """
    z = np.arange(RIB_START_Z, z_end + step, step)
    r = prof(z)
    dr = prof.derivative()(z)
    cot = 1 / np.tan(np.radians(elevation_deg))
    tangential = np.sqrt(np.clip(cot**2 - dr**2, 0, None))
    tangential[z < lead_in] = 0
    dtheta = hand * tangential / np.maximum(r, 1e-6)
    theta = phase + np.concatenate([[0], np.cumsum((dtheta[1:] + dtheta[:-1]) / 2 * step)])
    return np.column_stack([r * np.cos(theta), r * np.sin(theta), z])


def rib_radii(z, base, z_end):
    root = ql.COLLAR_TOP - 0.35  # flare starts inside the collar so no ring lies on its top face
    flare = 1.0 * np.exp(-np.clip(z - root, 0, None) / 3.0) * (z >= root)
    crown = 0.6 * smoothstep(z_end - 10, z_end, z)
    return base + flare + crown


def crossing_nodes(sets_a, sets_b, radius):
    """Spheres where opposite-handed ribs cross: weave knots that also act as fillets."""
    nodes = []
    pts_b = np.vstack(sets_b)
    tree = cKDTree(pts_b)
    for path in sets_a:
        d, _ = tree.query(path)
        for i in range(1, len(path) - 1):
            if d[i] < radius * 0.9 and d[i] <= d[i - 1] and d[i] <= d[i + 1] and path[i, 2] > 12:
                nodes.append(path[i])
    nodes = np.array(nodes)
    keep = []
    for p in nodes:
        if all(np.linalg.norm(p - q) > 3 * radius for q in keep):
            keep.append(p)
    return [M.sphere(radius * 1.28, 24).translate(p.tolist()) for p in keep]


CUP_DEPTH = 3.6  # bore length above the funnel; the pin engages CUP_DEPTH - LIFT_PLAY


def crown(prof, z_end):
    """Hub where the ribs converge, with a 45 degree funnel bearing and a hanging eye.

    The hub starts where neighbouring ribs already touch, so its underside is carried
    by the ribs. The funnel guides the mainmast pin in during assembly; its 45 degree
    walls and the pointed cup roof print without support.
    """
    zs = np.linspace(RIB_START_Z + 20, z_end, 400)
    z_b = float(zs[np.argmin(np.abs(prof(zs) - 6.8))])
    outer = [(float(prof(z)) + 1.4, float(z)) for z in np.linspace(z_b, z_end, 12)]
    mouth = float(prof(z_b)) - 1.4
    cup_floor = z_b + mouth - CUP_R
    cup_top = cup_floor + CUP_DEPTH
    top = max(z_end + 1.0, cup_top + CUP_R + 2.0)
    hub = revolve(outer + [(4.6, top - 0.8), (0, top), (0, z_b)], 96)
    # The bearing cavity is cut from the whole cage later, so converging ribs cannot
    # intrude into the funnel or cup.
    bearing = revolve(
        [
            (0, z_b - 0.01),
            (mouth + 0.01, z_b - 0.01),
            (CUP_R, cup_floor),
            (CUP_R, cup_top),
            (0, cup_top + CUP_R),
        ],
        64,
    )
    # Hanging eye: 6.0 mm bore in the XZ plane, 4.4 mm section, peaked inside so its
    # roof prints without support.
    eye_c = top + 3.3  # keeps the eye from grazing the hub apex
    t = np.linspace(0, 2 * np.pi, 72, endpoint=False)
    loop = np.column_stack([5.2 * np.cos(t), np.zeros_like(t), eye_c + 5.2 * np.sin(t)])
    eye = tube(loop, 2.2, 20, closed=True)
    peak = CS([[(-2.2, 2.2), (2.2, 2.2), (0, 4.3)]]).extrude(10).rotate((90, 0, 0))
    eye -= peak.translate((0, 5, eye_c - 0.15))
    return hub + eye, bearing, cup_top


def running_scroll(waves=16, depth=0.5, z_mid=5.4):
    """Recessed Vitruvian scroll ("running dog") around the collar: breaking waves
    whose crests curl into shrinking logarithmic spirals. Recessed, so nothing
    projects to chip, and the collar's mating faces are untouched."""
    radius = ql.COLLAR_OUTER
    period = 2 * np.pi * radius / waves
    cu, cv, r0, k = 0.6 * period, 0.3, 2.5, 0.42
    alpha = np.radians(np.linspace(225, -180, 60))
    turns = (np.radians(225) - alpha) / (2 * np.pi)
    rad = r0 * k**turns
    curl = np.column_stack([cu + rad * np.cos(alpha), cv + rad * np.sin(alpha)])
    base = np.column_stack([np.linspace(0.4, curl[0, 0], 8)[:-1], np.full(7, curl[0, 1])])
    stroke = np.vstack([base, curl])
    grooves = []
    for i in range(waves):
        theta = (stroke[:, 0] + i * period) / radius
        pts = np.column_stack(
            [radius * np.cos(theta), radius * np.sin(theta), z_mid + stroke[:, 1]]
        )
        grooves.append(tube(pts, depth + 0.05, 12))
    return union(grooves)


def cage(kind: str) -> tuple[M, float]:
    if kind in ("loxodrome", "phyllotaxis"):
        prof = profile(TEARDROP if kind == "loxodrome" else GLOBE)
        z_end = (TEARDROP if kind == "loxodrome" else GLOBE)[-1][0]
        counts = (6, 6) if kind == "loxodrome" else (5, 8)
        elevation = (47.0, 47.0) if kind == "loxodrome" else (52.0, 47.0)
        base_r = 1.6 if kind == "loxodrome" else 1.45
        sets = []
        for hand, n, el in zip((1, -1), counts, elevation, strict=True):
            sets.append(
                [
                    loxodrome(prof, z_end, el, 2 * np.pi * (i + 0.25 * (hand < 0)) / n, hand)
                    for i in range(n)
                ]
            )
        rope = (2, 0.09, 7.0) if kind == "phyllotaxis" else None
        if rope:
            base_r = 1.65  # laid-rope ribs: 3.0 mm across the strand valleys, 3.6 at crowns

        # The lay fades out where ribs merge into the collar and the crown, so those
        # junctions stay smooth fillets instead of notched rope ends.
        def lay(z):
            return smoothstep(ql.COLLAR_TOP + 2, ql.COLLAR_TOP + 7, z) * (
                1 - smoothstep(z_end - 9, z_end - 4, z)
            )

        ribs = [
            tube(p, rib_radii(p[:, 2], base_r, z_end), 24, rope=rope, rope_weight=lay(p[:, 2]))
            for s in sets
            for p in s
        ]
        nodes = crossing_nodes(sets[0], sets[1], base_r + 0.2)
    elif kind == "armillary":
        prof = profile(GLOBE)
        z_end = GLOBE[-1][0]
        z = np.arange(RIB_START_Z, z_end + 0.4, 0.4)
        ribs, nodes = [], []
        for i in range(6):
            a = np.pi * i / 3
            r = prof(z)
            p = np.column_stack([r * np.cos(a), r * np.sin(a), z])
            ribs.append(tube(p, rib_radii(z, 1.9, z_end), 16))
        # Two inclined great rings: ecliptic and horizon of an armillary sphere.
        for tilt, zc, rad in [(23.44, 31.0, 32.0), (-23.44, 31.0, 32.0)]:
            t = np.linspace(0, 2 * np.pi, 160, endpoint=False)
            ring = np.column_stack([rad * np.cos(t), rad * np.sin(t), np.zeros_like(t)])
            c, s = np.cos(np.radians(tilt)), np.sin(np.radians(tilt))
            ring = ring @ np.array([[1, 0, 0], [0, c, -s], [0, s, c]]).T
            ring[:, 2] += zc
            ribs.append(tube(ring, 1.7, 16, closed=True))
    else:
        raise ValueError(kind)
    hub, bearing, cup_top = crown(prof, z_end)
    body = union([ql.collar(), *ribs, *nodes, hub]) - bearing
    if kind == "phyllotaxis":
        body -= running_scroll()
    # Keep only real bodies: Booleans can leave zero-volume slivers where ribs graze.
    pieces = [p for p in body.decompose() if p.volume() > 1.0]
    if len(pieces) != 1:
        raise ValueError(f"cage is not one connected body: {len(pieces)} pieces")
    return pieces[0], cup_top


# ---------------------------------------------------------------- assembly
def solids(kind="loxodrome"):
    enclosure, cup_top = cage(kind)
    galleon = ship(cup_top - LIFT_PLAY)
    base = sea(galleon)
    return {"cage": enclosure, "sea": base, "ship": galleon}


def write_design(output: Path, kind: str = "loxodrome", revision: str = "r1") -> Path:
    """Write a firform assembly. Assembly placement is identity: solids are built in place."""
    from firform import Design
    from firform.contracts import Connection, load_assembly, write_json

    shapes = solids(kind)
    lift = {"cage": 0.0, "sea": -ql.FLANGE_BOTTOM, "ship": -KEEL_Z}
    design = Design(f"quest-{kind}", revision)
    for name in ("cage", "sea", "ship"):
        mesh = to_trimesh(shapes[name])
        bed = np.eye(4)
        bed[2, 3] = lift[name] - (mesh.bounds[0, 2] + lift[name])  # lowest point on the bed
        design.add(name, mesh, color=COLORS[name], print_transform=bed.tolist())
    path = design.write(output)
    assembly = load_assembly(path)
    assembly.assembly_sequence = ["ship", "sea", "cage"]
    assembly.connections = [
        Connection(
            parts=("cage", "sea"),
            method="twist-lock",
            clearance_mm=ql.RADIAL_CLEARANCE,
            intentional_intersection=True,
            notes=f"{ql.NAME}, shown locked. The only overlap is the two flexure bumps "
            "sitting 0.2 mm into their dimples: the designed detent preload, taken "
            "up by the flexure beams bending.",
        ),
        Connection(
            parts=("sea", "ship"),
            method="pivot",
            clearance_mm=SOCKET_R - PIVOT_R,
            notes="point pivot; ship spins freely",
        ),
        Connection(
            parts=("cage", "ship"),
            method="journal-bearing",
            clearance_mm=CUP_R - TOP_PIN_R,
            notes=f"mainmast pin in crown cup; lift play {LIFT_PLAY} mm",
        ),
    ]
    assembly.constraints = {
        "spin_axis": "Z through origin; ship rotates freely",
        "interface": ql.SPEC,
    }
    path.unlink()
    write_json(path, assembly.model_dump())
    return path
