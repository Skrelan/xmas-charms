"""The Fire Goat: an implicit (signed-distance) sculpture.

Animal frame: head toward +X, Z up, hooves near z = 4 above the crag base (z = 0).
Every slender feature is fused for strength and support-free printing:

* Horns follow a widening logarithmic spiral (ram-like, 0.78 turn) with a conical
  lateral offset. Each horn is fused at three places: skull, neck and cheek, so no
  horn tip is free. Transverse annulation ridges follow a sine on arc length.
* Legs are short and thick (r >= 1.9 mm) and stand in a rock outcrop that also rises
  under the belly and rump, so the torso never prints as an unsupported ceiling.
* The goat's beard runs down into the chest and supports the chin.
"""

from __future__ import annotations

import numpy as np
from ignis_lib import level_set, sd_capsule, sd_ellipsoid, sd_polyline, smax, smin

HEAD_PIVOT = np.array([8.0, 0.0, 22.0])


def horn_path(side: float, samples: int = 140):
    """Centre line and radius of one horn; side = +1 (left, +Y) or -1.

    A logarithmic spiral rho = rho0 * exp(-k * phi) about an axis beside the ear. It
    sweeps 1.3 turns, so the tightening inner turn nests against the outer turn and
    fuses to it: the tip is never free. The lateral offset flares outward then holds.
    """
    u = np.linspace(0.0, 1.0, samples)
    centre = np.array([10.6, 26.6])
    phi0, sweep = np.radians(72.0), np.radians(470.0)
    rho0, rho1 = 5.6, 1.7
    k = np.log(rho0 / rho1) / sweep
    phi = phi0 + sweep * u
    rho = rho0 * np.exp(-k * sweep * u)
    x = centre[0] + rho * np.cos(phi)
    z = centre[1] + rho * np.sin(phi)
    y = side * (2.1 + 4.6 * (1 - (1 - np.clip(u * 1.6, 0, 1)) ** 2) + 0.5 * u)
    radius = 2.75 * (1 - 0.62 * u**0.85)
    pts = np.stack([x, y, z], 1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    radius = radius * (1 + 0.075 * np.cos(2 * np.pi * s / 1.25) * (1 - 0.7 * u))
    return pts, radius


def _turn(p, deg):
    """Rotate points about the vertical axis through HEAD_PIVOT by -deg (inverse map)."""
    a = np.radians(-deg)
    c, s = np.cos(a), np.sin(a)
    q = p.copy()
    dx, dy = p[..., 0] - HEAD_PIVOT[0], p[..., 1] - HEAD_PIVOT[1]
    q[..., 0] = HEAD_PIVOT[0] + c * dx - s * dy
    q[..., 1] = HEAD_PIVOT[1] + s * dx + c * dy
    return q


def head_field(h):
    """Head, horns and beard in the (turned) head frame."""
    d = sd_ellipsoid(h, (13.0, 0, 29.0), (3.9, 3.05, 3.35))  # cranium
    d = smin(d, sd_capsule(h, (14.0, 0, 28.6), (19.6, 0, 24.9), 2.55, 1.45), 1.5)  # long face
    d = smin(d, sd_capsule(h, (18.3, 0, 24.3), (16.9, 0, 20.9), 1.45, 0.95), 1.3)  # beard
    d = smin(d, sd_capsule(h, (16.4, 0, 23.6), (12.6, 0, 19.0), 2.1, 3.4), 1.6)  # throat to chest
    for side in (1.0, -1.0):
        pts, rad = horn_path(side)
        d = smin(d, sd_polyline(h, pts, rad), 0.8)
        d = smax(d, -sd_ellipsoid(h, (15.6, side * 2.55, 28.6), (0.95, 0.6, 0.45)), 0.3)  # eye
        d = smax(d, -sd_ellipsoid(h, (20.9, side * 0.65, 25.0), (0.5, 0.35, 0.6)), 0.2)  # nostril
        # brow ridge keeps a stern, non-cartoon expression
        d = smin(
            d, sd_capsule(h, (14.2, side * 2.2, 30.2), (16.4, side * 2.0, 29.3), 0.75, 0.5), 0.5
        )
    return d


def animal_field(p, head_turn=0.0):
    """Goat body distance field in the animal frame (head toward +X)."""
    d = sd_ellipsoid(p, (0.0, 0, 19.2), (10.8, 5.2, 5.6))  # barrel
    d = smin(d, sd_ellipsoid(p, (6.4, 0, 19.2), (6.0, 5.0, 7.2)), 2.6)  # deep chest
    d = smin(d, sd_ellipsoid(p, (-7.2, 0, 19.8), (6.0, 5.4, 6.0)), 2.6)  # haunch
    neck_top = _turn(np.array([12.0, 0, 27.2]), -head_turn)
    d = smin(d, sd_capsule(p, (7.6, 0, 21.0), neck_top, 4.3, 3.1), 2.2)  # neck
    d = smin(d, head_field(_turn(p, head_turn)), 1.2)
    d = smin(d, sd_ellipsoid(p, (-12.6, 0, 23.2), (1.5, 1.25, 2.4)), 1.2)  # tail stub
    for side in (1.0, -1.0):
        y = 2.9 * side
        d = smin(d, sd_capsule(p, (6.4, y, 16.0), (7.6, y * 1.03, 6.5), 2.5, 1.95), 1.2)  # foreleg
        d = smin(d, sd_capsule(p, (-7.0, y, 16.5), (-9.6, y, 11.0), 2.7, 2.1), 1.2)  # thigh
        d = smin(d, sd_capsule(p, (-9.6, y, 11.0), (-8.4, y * 1.03, 6.0), 2.1, 1.9), 0.8)  # cannon
    return d


def outcrop_field(p):
    """Mountain crag in the animal frame: rises under the belly and holds every hoof."""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    # a low crag with two ledges for the hooves and a slim spine that rises to the belly,
    # so the legs read clearly yet the torso never prints as an unsupported ceiling
    rock = sd_ellipsoid(p, (0.0, 0.0, 2.4), (15.5, 7.4, 3.6))
    rock = smin(rock, sd_ellipsoid(p, (8.2, 0.4, 3.4), (5.4, 5.6, 3.4)), 1.6)  # fore ledge
    rock = smin(rock, sd_ellipsoid(p, (-8.8, -0.3, 3.0), (5.6, 5.8, 3.2)), 1.6)
    spine = sd_ellipsoid(p, (-0.6, 0.0, 8.6), (6.8, 2.3, 7.0))
    rock = smin(rock, spine, 2.2)
    # stratified ledges (terraced, sedimentary) with a slow lateral wander
    t = z / 2.2 + 0.25 * np.sin(0.45 * x + 0.3 * y)
    terrace = 0.45 * (np.abs((t % 1.0) - 0.5) - 0.25)
    return rock + terrace


def field(p, yaw_deg=0.0, lift=0.0, head_turn=-22.0, scale=1.0):
    """Goat + outcrop, crag frame; ``scale`` resizes the sculpture about its base."""
    if scale != 1.0:
        return scale * field(p / scale, yaw_deg, lift / scale, head_turn)
    a = np.radians(-yaw_deg)
    c, s = np.cos(a), np.sin(a)
    q = p.copy()
    q[..., 0] = c * p[..., 0] - s * p[..., 1]
    q[..., 1] = s * p[..., 0] + c * p[..., 1]
    q[..., 2] = p[..., 2] - lift
    body = animal_field(q, head_turn)
    rock = outcrop_field(q)
    return smin(body, rock, 1.6)


def solid(yaw_deg=0.0, lift=0.0, step=0.25, clip=None):
    """Mesh the goat. ``clip(p)`` may return an extra field to intersect (crag frame)."""

    def f(p):
        d = field(p, yaw_deg, lift)
        if clip is not None:
            d = np.maximum(d, clip(p))
        return d

    return level_set(f, (-21, -14, -1), (22, 14, 36 + lift), step)
