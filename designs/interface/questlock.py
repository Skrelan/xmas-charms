"""QuestLock QL48: shared twist-lock between an enclosure collar and a scenic base.

Millimetres, right-handed Z-up. The collar's bottom face is z = 0 and angles are
counter-clockwise from +X seen from above.

The base plug rises from below. Its three lugs pass through three gaps in the collar,
then the base turns LOCK_DEG counter-clockwise until two lugs reach the stops. The
lugs now sit over the ledges. Lug undersides and ledge tops are matching 45 degree
cones, so the joint self-centres and every lug prints without support. Two flexure
beams in the base flange carry bumps that drop into dimples in the collar's underside,
pulling the cones together. Nothing relies on an interference fit.

Any enclosure that calls ``collar()`` accepts any base that calls ``plug()``.
"""

from __future__ import annotations

import numpy as np
from manifold3d import CrossSection as CS
from manifold3d import Manifold as M
from manifold3d import OpType

NAME = "QuestLock QL48"
SEG = 160

COLLAR_OUTER = 30.0
COLLAR_TOP = 9.2
LEDGE_R = 24.0  # bore through the ledges; scenery must pass this
GAP_R = 27.0  # gap and channel radius
LEDGE_Z = 1.1  # ledge cone height at LEDGE_R; it rises 45 degrees outward
CHANNEL_TOP = 6.2  # 45 degree roof from GAP_R down to LEDGE_R above this
GAP_CENTERS = (0.0, 120.0, 240.0)
GAP_WIDTHS = (68.0, 68.0, 52.0)  # the narrow third gap keys the base
LOCK_DEG = 59.0
STOPS = ((209.0, 215.0), (321.0, 327.0))
DIMPLE_R = 28.4
BUMP_ANGLES = (94.5, 274.5)  # in the base frame before turning

FLANGE_BOTTOM = -3.2
RADIAL_CLEARANCE = 0.4
AXIAL_CLEARANCE = 0.4  # vertical gap between lug and ledge cones
LUG_WIDTHS = (60.0, 60.0, 44.0)
LUG_TOP_ABOVE = 1.4  # lug thickness above the cone at its outer edge
BOSS_TOP = 6.0


def cyl(r, h, z=0.0, n=SEG):
    return M.cylinder(h, r, r, n).translate((0, 0, z))


def union(items):
    return M.batch_boolean(list(items), OpType.Add)


def wedge(a0, a1, z0=-50.0, z1=50.0, r=80.0):
    """Angular wedge prism a0..a1 degrees for limiting a revolved profile."""
    steps = abs(a1 - a0) / (360 / SEG)
    count = int(round(steps)) + 1 if abs(steps - round(steps)) < 1e-9 else int(steps) + 2
    angles = np.radians(np.linspace(a0, a1, max(3, count)))
    pts = [(0.0, 0.0)] + [(r * np.cos(a), r * np.sin(a)) for a in angles]
    return CS([pts]).extrude(z1 - z0).translate((0, 0, z0))


def revolve(points):
    return M.revolve(CS([points]), SEG)


def ledge_profile():
    top_at_gap = LEDGE_Z + (GAP_R - LEDGE_R)
    return revolve(
        [(LEDGE_R, 0), (GAP_R + 0.6, 0), (GAP_R + 0.6, top_at_gap + 0.6), (LEDGE_R, LEDGE_Z)]
    )


def collar():
    """Female collar solid, z 0..COLLAR_TOP. Enclosure ribs fuse into its top."""
    body = cyl(COLLAR_OUTER, COLLAR_TOP)
    body -= revolve(
        [
            (0, -1),
            (GAP_R, -1),
            (GAP_R, CHANNEL_TOP),
            (LEDGE_R, CHANNEL_TOP + GAP_R - LEDGE_R),
            (LEDGE_R, COLLAR_TOP + 1),
            (0, COLLAR_TOP + 1),
        ]
    )
    ring = ledge_profile()
    pieces = [body]
    for i, (center, width) in enumerate(zip(GAP_CENTERS, GAP_WIDTHS, strict=True)):
        nxt = (i + 1) % 3
        start = center + width / 2
        end = GAP_CENTERS[nxt] - GAP_WIDTHS[nxt] / 2 + (360 if nxt == 0 else 0)
        pieces.append(ring ^ wedge(start, end))
    stop = revolve(
        [
            (LEDGE_R, 0),
            (GAP_R + 0.6, 0),
            (GAP_R + 0.6, CHANNEL_TOP + 0.6),
            (LEDGE_R, CHANNEL_TOP + 0.6),
        ]
    )
    pieces += [stop ^ wedge(a0, a1) for a0, a1 in STOPS]
    body = union(pieces)
    for a in BUMP_ANGLES:
        a = np.radians(a + LOCK_DEG)
        body -= M.sphere(1.0, 32).translate((DIMPLE_R * np.cos(a), DIMPLE_R * np.sin(a), -0.6))
    body -= revolve([(COLLAR_OUTER - 0.8, -1), (COLLAR_OUTER + 1, -1), (COLLAR_OUTER + 1, 1.8)])
    return body


def lug_profile(radial, axial):
    """Lug cross-section: underside parallel to the ledge cone, flat top."""
    boss_r = LEDGE_R - radial
    lug_r = GAP_R - radial

    def under(r):
        return LEDGE_Z + (r - LEDGE_R) + axial

    top = under(lug_r) + LUG_TOP_ABOVE
    inner = boss_r - 0.6
    return revolve([(inner, under(inner)), (lug_r, under(lug_r)), (lug_r, top), (inner, top)])


def plug(top=BOSS_TOP, radial=RADIAL_CLEARANCE, axial=AXIAL_CLEARANCE, flexures=True):
    """Male plug from FLANGE_BOTTOM up to ``top``. Scenery is added above it."""
    flange = revolve(
        [
            (0, FLANGE_BOTTOM),
            (COLLAR_OUTER - 1.4, FLANGE_BOTTOM),
            (COLLAR_OUTER, FLANGE_BOTTOM + 1.4),
            (COLLAR_OUTER, 0),
            (0, 0),
        ]
    )
    ring = lug_profile(radial, axial)
    pieces = [flange, cyl(LEDGE_R - radial, top + 0.01, -0.01)]
    for center, width in zip(GAP_CENTERS, LUG_WIDTHS, strict=True):
        pieces.append(ring ^ wedge(center - width / 2, center + width / 2))
    body = union(pieces)
    if flexures:
        for a in BUMP_ANGLES:
            body = flexure(body, a)
    return body


def sector(r_in, r_out, a0, a1, z0, z1):
    return (cyl(r_out, z1 - z0, z0) - cyl(r_in, z1 - z0 + 2, z0 - 1)) ^ wedge(a0, a1)


def flexure(body, bump_angle):
    """Cantilever beam printed on the bed at the flange rim, with a bump post.

    The relief above the beam opens upward and is hidden by the collar after assembly,
    so nothing overhangs while printing. The beam bends downward in assembly.
    """
    # Angles are multiples of 360/SEG so cut faces meet the polygonal flange at vertices.
    free = bump_angle + 4.5
    anchor = free - 31.5
    # Cuts overlap slightly so no two cut faces are coplanar (avoids sliver triangles).
    body -= sector(26.6, COLLAR_OUTER + 1, anchor, free + 2.25, -1.6, 1)  # relief above beam
    body -= sector(26.0, 26.8, anchor - 2.25, free + 4.5, FLANGE_BOTTOM - 1, 1)  # inner slit
    body -= sector(25.9, COLLAR_OUTER + 1, free, free + 4.5, FLANGE_BOTTOM - 1, 1)  # end slit
    a = np.radians(bump_angle)
    x, y = DIMPLE_R * np.cos(a), DIMPLE_R * np.sin(a)
    post = cyl(1.0, 1.4, -1.7, 32).translate((x, y, 0))
    return body + post + M.sphere(1.0, 32).translate((x, y, -0.4))


def coupon_collar():
    """The complete female interface on its own: the cage's collar without the cage."""
    return collar()


def coupon_plug(radial, axial):
    """Minimal printed plug with flexures; rim notches count tenths of radial clearance."""
    body = plug(top=BOSS_TOP, radial=radial, axial=axial)
    body -= cyl(LEDGE_R - radial - 2.4, 20, -10)  # open centre: 2.4 mm boss wall
    for i in range(int(round(radial * 10))):
        a = 180 + 7 * i
        notch = M.cube((2.4, 1.2, 1.6), True).translate((COLLAR_OUTER, 0, FLANGE_BOTTOM + 0.8))
        body -= notch.rotate((0, 0, a))
    return body


SPEC = {
    "name": NAME,
    "units": "mm",
    "frame": "collar bottom face z=0, Z up, angles counter-clockwise from +X seen from above",
    "collar": {
        "outer_radius": COLLAR_OUTER,
        "height": COLLAR_TOP,
        "ledge_inner_radius": LEDGE_R,
        "gap_and_channel_radius": GAP_R,
        "ledge_top": f"45 degree cone, z={LEDGE_Z} at r={LEDGE_R} rising outward",
        "channel_top_z": CHANNEL_TOP,
        "roof": "45 degree chamfer from gap radius to ledge radius",
        "gap_centers_deg": GAP_CENTERS,
        "gap_widths_deg": GAP_WIDTHS,
        "stops_deg": STOPS,
        "dimples": {
            "radius_position": DIMPLE_R,
            "angles_deg": [a + LOCK_DEG for a in BUMP_ANGLES],
            "sphere_radius": 1.0,
            "depth": 0.4,
        },
    },
    "plug": {
        "flange": {"bottom_z": FLANGE_BOTTOM, "top_z": 0, "outer_radius": COLLAR_OUTER},
        "boss_radius": "LEDGE_R - radial clearance",
        "lug_outer_radius": "GAP_R - radial clearance",
        "lug_underside": "45 degree cone parallel to ledge, offset by axial clearance",
        "lug_widths_deg": LUG_WIDTHS,
        "lug_centers_deg_before_turn": GAP_CENTERS,
        "nominal_radial_clearance": RADIAL_CLEARANCE,
        "nominal_axial_clearance": AXIAL_CLEARANCE,
        "flexures": {
            "bump_angles_deg_before_turn": BUMP_ANGLES,
            "beam_thickness": 1.6,
            "beam_arc_deg": 32,
            "bump_height_above_flange": 0.6,
            "preload": 0.2,
        },
        "scenery_rule": "everything above the flange must fit inside r < LEDGE_R - 0.4",
    },
    "operation": f"insert straight up, turn {LOCK_DEG} degrees counter-clockwise seen from above",
}


def coupon_sector_collar():
    """Fast fit check: one gap and the following ledge (a 140 degree slice of the collar)."""
    return collar() ^ wedge(-40.0, 100.0)


def coupon_sector_plug(radial, axial=AXIAL_CLEARANCE):
    """Matching 70 degree slice of the plug with one full lug. Rest it in the gap, then
    slide it 59 degrees along the channel until it sits over the ledge."""
    return coupon_plug(radial, axial) ^ wedge(-35.0, 35.0)
