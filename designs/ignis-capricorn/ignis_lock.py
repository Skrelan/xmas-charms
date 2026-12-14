"""IGNIS-70 interface standard for the Ignis Capricorn collection.

Millimetres, right-handed Z-up, assembly frame. z = 0 is the table; the base deck
is Z_DECK. Angles are counter-clockwise from +X seen from above. Nominal geometry
is the *standing* state (enclosure collar resting on the base shoulder).

1. Gravity-seated bayonet (enclosure <-> base)
   Three lugs on the base rim drop through three full-height slots in the enclosure
   collar. Turning the base 60 degrees counter-clockwise (or the enclosure clockwise)
   carries the lugs over three ledges until they touch a stop. Picking the ornament up
   by its loop lets the base drop 0.95 mm, seating each lug in a 0.6 mm pocket, so it
   cannot turn while hanging. Lug undersides and ledge tops are 45-degree cones:
   self-centring and support-free. No flexures, no interference fit.

2. Module sockets (all keyed, all slip fits with the clearance below)
   * B-CORE   base centre boss r 5.0 x 3.5 high, for the fire / scenic core module.
   * B-HALL   two r 2.0 x 3.5 bosses at radius 14.8 (angles 30 and 190: asymmetric,
              so a sanctuary can only seat facing front), for architecture modules.
     Modules carry matching holes in their flat undersides (boss + CLEARANCE).
   * S-CROWN  two 3.0 x 3.0 arch pin slots at x = +/-14.9 on y = -1..2, 4.5 mm deep
              below Z_TERRACE; the zodiac crag carries matching through-slots.
   * Keeper   the crown's 45-degree funnel caps the arch finial on the axis, so the
              whole interior stack is captured by the closed enclosure.
"""

from __future__ import annotations

import numpy as np
from ignis_lib import cyl, revolve, union, wedge
from manifold3d import CrossSection as CS
from manifold3d import Manifold as M

NAME = "IGNIS-70"
SEG = 192

CLEARANCE = 0.25  # radial / per-side slip-fit clearance (tune with the calibration coupon)

# ---- stack heights
Z_DECK = 12.0
Z_TERRACE = 33.0
Z_PAD = 35.5  # arch feet seat on the zodiac crag pads

# ---- bayonet
R_FOOT = 35.0
R_RIM = 30.0
SHOULDER_Z = 5.0
COLLAR_TOP = 14.5
LEDGE_R = 30.4  # ledge inner radius (0.4 radial clearance to the rim)
LUG_R = 32.6
CHANNEL_R = 33.0
LUG_Z0 = 7.4  # lug underside height at r = R_RIM (cone rises 45 deg outward)
LUG_TOP = 11.6
LUG_HALF = 23.0  # degrees
LOCK_DEG = 60.0
LUGS = (90.0, 210.0, 330.0)  # locked lug centres (one lug at the rear)
SLOT_HALF = 27.0  # insertion slot half-width (degrees), centred at LUGS - LOCK_DEG
LEDGE_DROP = 0.35  # standing-state vertical gap between lug cone and ledge cone
POCKET = 0.6  # pocket depth below the ledge cone
STOP = (24.5, 30.5)  # stop block, degrees after each lug centre
SEAM_CHAMFER = 0.6

# ---- sockets
CORE_BOSS_R = 5.0
CORE_BOSS_H = 3.5
HALL_PEG_R = 2.0
HALL_PEG_RADIUS = 14.8
HALL_PEG_ANGLES = (30.0, 190.0)
HALL_PEG_LEN = 3.5
OCULUS_R = 5.0
PIN_X = 14.9
PIN = 3.0  # arch pin cross-section (x by y)
PIN_Y = (-1.0, 2.0)  # flush with the arch's back face (print bed)
PIN_SOCKET_DEPTH = 4.5  # below Z_TERRACE


def cone_z(r):
    """Lug underside cone height (standing state)."""
    return LUG_Z0 + (np.asarray(r) - R_RIM)


# ------------------------------------------------------------------ base side
def lugs() -> M:
    prof = [
        (R_RIM - 0.4, cone_z(R_RIM - 0.4)),
        (LUG_R, cone_z(LUG_R)),
        (LUG_R, LUG_TOP),
        (R_RIM - 0.4, LUG_TOP),
    ]
    one = revolve(prof, SEG, 2 * LUG_HALF).rotate((0, 0, -LUG_HALF))
    return union([one.rotate((0, 0, a)) for a in LUGS])


def _boss(r, h, x=0.0, y=0.0, chamfer=0.5):
    body = cyl(r, h - chamfer, Z_DECK - 0.01)
    top = cyl(r, chamfer, Z_DECK + h - chamfer - 0.01, r2=r - chamfer)
    return (body + top).translate((x, y, 0))


def base_bosses() -> M:
    """Locating bosses on the base deck (printed upright, so they need no support)."""
    items = [_boss(CORE_BOSS_R, CORE_BOSS_H)]
    for a in HALL_PEG_ANGLES:
        x, y = HALL_PEG_RADIUS * np.cos(np.radians(a)), HALL_PEG_RADIUS * np.sin(np.radians(a))
        items.append(_boss(HALL_PEG_R, HALL_PEG_LEN, x, y))
    return union(items)


def module_holes(core=False, hall=False) -> M:
    """Holes in a module's flat underside that receive the base bosses (with clearance)."""
    items = []
    if core:
        items.append(cyl(CORE_BOSS_R + CLEARANCE, CORE_BOSS_H + 1.6, Z_DECK - 1))
        items.append(
            cyl(CORE_BOSS_R + CLEARANCE + 0.5, 0.5, Z_DECK - 0.01, r2=CORE_BOSS_R + CLEARANCE)
        )
    if hall:
        for a in HALL_PEG_ANGLES:
            x, y = HALL_PEG_RADIUS * np.cos(np.radians(a)), HALL_PEG_RADIUS * np.sin(np.radians(a))
            items.append(
                cyl(HALL_PEG_R + CLEARANCE, HALL_PEG_LEN + 1.6, Z_DECK - 1).translate((x, y, 0))
            )
            items.append(
                cyl(
                    HALL_PEG_R + CLEARANCE + 0.4, 0.4, Z_DECK - 0.01, r2=HALL_PEG_R + CLEARANCE
                ).translate((x, y, 0))
            )
    return union(items)


# ------------------------------------------------------------------ enclosure side
def collar(outer_detail=True) -> M:
    """Enclosure collar ring with ledges, pockets, slots and stops."""
    body = revolve(
        [
            (LEDGE_R, SHOULDER_Z),
            (R_FOOT - SEAM_CHAMFER, SHOULDER_Z),
            (R_FOOT, SHOULDER_Z + SEAM_CHAMFER),
            (R_FOOT, COLLAR_TOP - 1.2),
            (R_FOOT - 1.2, COLLAR_TOP),
            (LEDGE_R + 0.2, COLLAR_TOP),
            (LEDGE_R, COLLAR_TOP - 0.2),
        ],
        SEG,
    )
    # channel above the ledge cone (lugs travel here)
    ledge_top = cone_z(LEDGE_R) - LEDGE_DROP
    channel = revolve(
        [
            (LEDGE_R - 1, ledge_top - 1),
            (CHANNEL_R, ledge_top + (CHANNEL_R - LEDGE_R)),
            (CHANNEL_R, COLLAR_TOP + 1),
            (LEDGE_R - 1, COLLAR_TOP + 1),
        ],
        SEG,
    )
    pockets = []
    slots = []
    stops = []
    for a in LUGS:
        half = LUG_HALF + 1.5
        pocket = channel.translate((0, 0, -POCKET)) ^ wedge(a - half, a + half)
        pockets.append(pocket)
        s0 = a - LOCK_DEG
        slots.append(
            cyl(CHANNEL_R, COLLAR_TOP + 2, SHOULDER_Z - 1, n=SEG)
            ^ wedge(s0 - SLOT_HALF, s0 + SLOT_HALF)
        )
        stops.append(
            (
                cyl(CHANNEL_R + 0.5, COLLAR_TOP - SHOULDER_Z, SHOULDER_Z, n=SEG)
                - cyl(LEDGE_R, 30, 0, n=SEG)
            )
            ^ wedge(a + STOP[0], a + STOP[1])
        )
    ring = body - channel - union(pockets) - union(slots)
    ring = ring + union(stops)
    if outer_detail:
        # blind arcade: twenty recessed pointed arches around the collar (0.7 mm deep)
        arcade = []
        for i in range(20):
            ang = i * 18.0 + 9.0
            half, spring, apex = 2.1, 3.4, 6.2
            rho = (half**2 + (apex - spring) ** 2) / (2 * half)
            xc = half - rho
            top = np.arctan2(apex - spring, -xc)
            right = [
                (xc + rho * np.cos(t), spring + rho * np.sin(t)) for t in np.linspace(0, top, 16)
            ]
            outline = (
                [(-half, 0.0), (half, 0.0)] + right + [(-x, z) for x, z in reversed(right)][1:]
            )
            prism = (
                M.extrude(CS([outline]), 3.0)
                .rotate((90, 0, 0))
                .translate((0, -(R_FOOT - 0.7), SHOULDER_Z + 1.9))
            )
            arcade.append(prism.rotate((0, 0, ang - 270.0)))
        ring = ring - union(arcade)
    return ring


# ------------------------------------------------------------------ module pins
def arch_pin(x) -> M:
    """One arch foot pin (part of the arch) with a 0.5 mm chamfered tip."""
    bottom = Z_TERRACE - PIN_SOCKET_DEPTH + 0.5
    depth = PIN_Y[1] - PIN_Y[0]
    sq = CS.square((PIN, depth)).translate((x - PIN / 2, PIN_Y[0]))
    body = M.extrude(sq, Z_PAD - bottom - 0.5 + 0.2).translate((0, 0, bottom + 0.5))
    small = CS.square((PIN - 1.0, depth - 1.0)).translate((x - PIN / 2 + 0.5, PIN_Y[0] + 0.5))
    tip = M.batch_hull(
        [
            M.extrude(small, 0.01).translate((0, 0, bottom)),
            M.extrude(sq, 0.01).translate((0, 0, bottom + 0.5)),
        ]
    )
    return body + tip


def pin_socket(x, top, depth) -> M:
    """Rectangular socket for an arch pin, with 0.4 mm lead-in chamfer."""
    w = PIN + 2 * CLEARANCE
    d = PIN_Y[1] - PIN_Y[0] + 2 * CLEARANCE
    sq = CS.square((w, d)).translate((x - w / 2, PIN_Y[0] - CLEARANCE))
    hole = M.extrude(sq, depth + 1).translate((0, 0, top - depth))
    lead = M.batch_hull(
        [
            M.extrude(sq, 0.01).translate((0, 0, top - 0.4)),
            M.extrude(
                CS.square((w + 0.8, d + 0.8)).translate(
                    (x - w / 2 - 0.4, PIN_Y[0] - CLEARANCE - 0.4)
                ),
                0.01,
            ).translate((0, 0, top + 0.01)),
        ]
    )
    return hole + lead
