"""Geometry helpers for Ignis Capricorn (collection-specific, not part of cadkit).

Millimetres, right-handed Z-up. Solids are manifold3d Manifolds until export.
"""

from __future__ import annotations

import manifold3d
import numpy as np
import trimesh
from manifold3d import CrossSection as CS
from manifold3d import Manifold as M
from manifold3d import OpType


def to_manifold(mesh: trimesh.Trimesh) -> M:
    m = M(manifold3d.Mesh(np.asarray(mesh.vertices, np.float32), np.asarray(mesh.faces, np.uint32)))
    if m.status() != manifold3d.Error.NoError:
        raise ValueError(f"not a manifold: {m.status()}")
    return m


def to_trimesh(m: M) -> trimesh.Trimesh:
    """Manifold -> watertight trimesh that survives float32 STL storage.

    Vertices are snapped to float32 and welded (exact, then 1e-6 and 1e-5 mm grids);
    collapsed triangles are dropped. The first weld that stays watertight with
    unchanged volume is returned, otherwise this raises. Only used on geometry this
    project generated; it is not a repair of user input.
    """
    out = m.to_mesh()
    tri = np.asarray(out.tri_verts)
    raw = np.asarray(out.vert_properties)[:, :3].astype(np.float64)
    # Level-set snapping can leave distinct vertices at one point (surface pinches).
    # Nudge each copy 0.2 micron toward its own triangles so STL keeps them apart.
    single = raw.astype(np.float32)
    _, inverse, counts = np.unique(single, axis=0, return_inverse=True, return_counts=True)
    dup = np.flatnonzero(counts[inverse.reshape(-1)] > 1)
    if len(dup):
        centroid = raw[tri].mean(axis=1)
        for v in dup:
            rows = np.flatnonzero((tri == v).any(axis=1))
            direction = centroid[rows].mean(axis=0) - raw[v]
            raw[v] += 2e-4 * direction / max(np.linalg.norm(direction), 1e-12)
        single = raw.astype(np.float32)
    volume = trimesh.Trimesh(single.astype(np.float64), tri, process=False).volume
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
    raise ValueError("generated mesh does not survive float32 welding")


def union(items) -> M:
    items = [i for i in items if i is not None and not i.is_empty()]
    return M.batch_boolean(items, OpType.Add) if len(items) > 1 else items[0]


def cyl(r, h, z=0.0, n=128, r2=None) -> M:
    return M.cylinder(h, r, r if r2 is None else r2, n).translate((0, 0, z))


def revolve(points, n=192, degrees=360.0) -> M:
    """Revolve an (r, z) polygon about Z."""
    return M.revolve(CS([[(float(r), float(z)) for r, z in points]]), n, degrees)


def wedge(a0, a1, z0=-200.0, z1=200.0, r=300.0, n=96) -> M:
    """Angular prism between a0..a1 degrees (CCW from +X)."""
    angles = np.radians(np.linspace(a0, a1, n))
    pts = [(0.0, 0.0)] + [(r * np.cos(a), r * np.sin(a)) for a in angles]
    return M.extrude(CS([pts]), z1 - z0).translate((0, 0, z0))


def oriented(vertices, faces) -> trimesh.Trimesh:
    mesh = trimesh.Trimesh(vertices, faces, process=False)
    if mesh.volume < 0:
        mesh.invert()
    return mesh


def tube(path, radius, sides=20, closed=False) -> M:
    """Sweep a circle (radius may vary per point) along a polyline, parallel-transport frames."""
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
    rings = p[:, None, :] + r[:, None, None] * (
        np.cos(a)[None, :, None] * normals[:, None, :]
        + np.sin(a)[None, :, None] * binormals[:, None, :]
    )
    verts = rings.reshape(-1, 3)
    idx = np.arange(n * sides).reshape(n, sides)
    j = np.arange(sides)
    j2 = (j + 1) % sides
    last = n if closed else n - 1
    faces = []
    for i in range(last):
        i2 = (i + 1) % n
        faces.append(np.stack([idx[i, j], idx[i, j2], idx[i2, j2]], 1))
        faces.append(np.stack([idx[i, j], idx[i2, j2], idx[i2, j]], 1))
    faces = np.concatenate(faces)
    if not closed:
        c0, c1 = len(verts), len(verts) + 1
        verts = np.vstack([verts, p[0], p[-1]])
        caps = np.concatenate(
            [
                np.stack([np.full(sides, c0), idx[0, j2], idx[0, j]], 1),
                np.stack([np.full(sides, c1), idx[-1, j], idx[-1, j2]], 1),
            ]
        )
        faces = np.concatenate([faces, caps])
    return to_manifold(oriented(verts, faces))


def sphere(r, c=(0, 0, 0), n=48) -> M:
    return M.sphere(r, n).translate(tuple(float(v) for v in c))


# ------------------------------------------------------------------ implicit modelling
def smin(a, b, k):
    """Polynomial smooth minimum (distance fields, negative inside)."""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def sd_ellipsoid(p, c, r):
    """Approximate ellipsoid distance (Inigo Quilez bound), p: (..., 3)."""
    q = (p - np.asarray(c, float)) / np.asarray(r, float)
    k0 = np.linalg.norm(q, axis=-1)
    k1 = np.linalg.norm(q / np.asarray(r, float), axis=-1)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)


def sd_capsule(p, a, b, ra, rb):
    """Round cone / tapered capsule between a (radius ra) and b (radius rb)."""
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    ba = b - a
    pa = p - a
    h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    d = np.linalg.norm(pa - h[..., None] * ba, axis=-1)
    return d - (ra + (rb - ra) * h)


def sd_polyline(p, pts, radii):
    """Distance to a tube along a polyline with per-vertex radius (min over segments)."""
    pts = np.asarray(pts, float)
    radii = np.asarray(radii, float)
    best = np.full(p.shape[:-1], np.inf)
    for i in range(len(pts) - 1):
        best = np.minimum(best, sd_capsule(p, pts[i], pts[i + 1], radii[i], radii[i + 1]))
    return best


def level_set(field, lo, hi, step=0.25, edge=None) -> M:
    """Mesh {field < 0} (field negative inside, vectorised over (..., 3) arrays).

    The field is sampled once on a regular grid with NumPy, then manifold3d's
    marching-tetrahedra level set reads it with trilinear interpolation.
    """
    lo = np.asarray(lo, float) - 2 * step
    hi = np.asarray(hi, float) + 2 * step
    shape = np.ceil((hi - lo) / step).astype(int) + 1
    axes = [lo[i] + step * np.arange(shape[i]) for i in range(3)]
    grid = np.empty(tuple(shape), np.float64)
    gx, gy = np.meshgrid(axes[0], axes[1], indexing="ij")
    for k, z in enumerate(axes[2]):
        pts = np.stack([gx, gy, np.full_like(gx, z)], -1)
        grid[:, :, k] = field(pts)
    grid[0, :, :] = grid[-1, :, :] = grid[:, 0, :] = grid[:, -1, :] = grid[:, :, 0] = grid[
        :, :, -1
    ] = 1.0
    g = -grid  # manifold: positive inside
    nx, ny, nz = shape
    lx, ly, lz = lo
    inv = 1.0 / step
    flat = g.ravel()
    sy, sx = nz, ny * nz

    def f(x, y, z):
        fx = (x - lx) * inv
        fy = (y - ly) * inv
        fz = (z - lz) * inv
        i = min(max(int(fx), 0), nx - 2)
        j = min(max(int(fy), 0), ny - 2)
        k = min(max(int(fz), 0), nz - 2)
        tx, ty, tz = fx - i, fy - j, fz - k
        b = i * sx + j * sy + k
        c000, c001 = flat[b], flat[b + 1]
        c010, c011 = flat[b + sy], flat[b + sy + 1]
        c100, c101 = flat[b + sx], flat[b + sx + 1]
        c110, c111 = flat[b + sx + sy], flat[b + sx + sy + 1]
        c00 = c000 + (c001 - c000) * tz
        c01 = c010 + (c011 - c010) * tz
        c10 = c100 + (c101 - c100) * tz
        c11 = c110 + (c111 - c110) * tz
        c0 = c00 + (c01 - c00) * ty
        c1 = c10 + (c11 - c10) * ty
        return float(c0 + (c1 - c0) * tx)

    flat = flat.tolist()
    bounds = [*(lo + step), *(lo + step * (shape - 2))]
    return M.level_set(f, bounds, edge or step)


def rotz(deg):
    a = np.radians(deg)
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def star_polygon(points, r_out, r_in, rot=0.0):
    a = np.radians(rot) + np.arange(2 * points) * np.pi / points
    r = np.where(np.arange(2 * points) % 2 == 0, r_out, r_in)
    return np.stack([r * np.cos(a), r * np.sin(a)], 1)


def lancet(width, height, spring, n=24):
    """Gothic pointed (equilateral-ish) arch outline in XZ (x centred, z from 0)."""
    w = width / 2
    rad = width  # equilateral arch: radius = span
    rise = np.sqrt(rad**2 - w**2)
    pts = [(-w, 0.0), (w, 0.0), (w, spring)]
    # right arc: centre (-w, spring) from angle 0 up to apex
    a1 = np.arctan2(rise, w)  # apex angle from right-centre
    for a in np.linspace(0, a1, n)[1:]:
        pts.append((-w + rad * np.cos(a), spring + rad * np.sin(a)))
    for a in np.linspace(np.pi - a1, np.pi, n)[1:]:
        pts.append((w + rad * np.cos(a), spring + rad * np.sin(a)))
    pts = np.array(pts)
    top = pts[:, 1].max()
    if top > height:
        pts[:, 1] = np.where(
            pts[:, 1] > spring,
            spring + (pts[:, 1] - spring) * (height - spring) / (top - spring),
            pts[:, 1],
        )
    return pts
