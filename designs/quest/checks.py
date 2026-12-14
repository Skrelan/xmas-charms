"""Motion and fit checks for Quest, using exact Manifold Booleans on the design solids.

These checks rotate and translate rigid solids. They do not model printer error,
friction, wear, flexure bending or impact loads. Results go to motion.json.

Usage: uv run --extra cad python designs/quest/checks.py KIND OUTPUT.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import quest as q  # noqa: E402
from quest import ql  # noqa: E402

EPS = 1e-3  # mm^3; overlaps below this are numerical noise


def overlap(a, b):
    return float((a ^ b).volume())


def spin_sweep(cage, sea, ship, step=5):
    """Rotate the ship a full turn about Z; record any overlap with cage or sea."""
    worst = {"cage": 0.0, "sea": 0.0}
    for angle in np.arange(0, 360, step):
        turned = ship.rotate((0, 0, float(angle)))
        worst["cage"] = max(worst["cage"], overlap(turned, cage))
        worst["sea"] = max(worst["sea"], overlap(turned, sea))
    return {
        "step_deg": step,
        "max_overlap_mm3": worst,
        "free_full_turn": all(v < EPS for v in worst.values()),
    }


def radial_margins(cage, ship):
    """Smallest horizontal gap between the ship's swept radius and the cage, by height."""
    sm, cm = q.to_trimesh(ship), q.to_trimesh(cage)
    # Stop below the crown funnel: above it the mast is inside its own bearing.
    zs = np.arange(sm.bounds[0, 2] + 0.5, sm.bounds[1, 2] - 12.0, 0.5)
    worst = (np.inf, None)
    for z in zs:
        s = sm.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        c = cm.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if s is None or c is None:
            continue
        reach = np.hypot(*s.vertices[:, :2].T).max()
        rc = np.hypot(*c.vertices[:, :2].T)
        outside = rc[rc > reach - 1e-6]
        # cage material nearest the axis that is still outside the ship's reach
        if len(outside):
            gap = outside.min() - reach
            if gap < worst[0]:
                worst = (float(gap), float(z))
    return {
        "min_gap_mm": worst[0],
        "at_z_mm": worst[1],
        "note": "horizontal gap from swept ship radius to cage section; sections sampled"
        " every 0.5 mm. The crown bearing, where the pin enters the cup, is"
        " checked separately by the lift and spin checks.",
    }


def lift(cage, sea, ship):
    """How far the ship can rise off its pivot before it touches the cage."""
    for dz in np.arange(0.1, 4.01, 0.1):
        if overlap(ship.translate((0, 0, float(dz))), cage) > EPS:
            return {
                "lift_to_contact_mm": round(float(dz) - 0.1, 2),
                "pivot_engagement_mm": round(q.SOCKET_TOP + q.SOCKET_R - float(dz), 2),
            }
    return {"lift_to_contact_mm": None, "warning": "ship can lift more than 4 mm"}


def twist_lock(cage, sea):
    """Insert the base straight up, then turn to lock, without flexure bumps."""
    plug = q.ql.plug(flexures=False)
    path = []
    for dz in np.arange(-12, 0.01, 0.5):
        path.append(overlap(plug.translate((0, 0, float(dz))), cage))
    turn = [
        overlap(plug.rotate((0, 0, float(a))), cage) for a in np.arange(0, ql.LOCK_DEG + 0.1, 1)
    ]
    over = overlap(plug.rotate((0, 0, ql.LOCK_DEG + 2)), cage)
    locked = plug.rotate((0, 0, ql.LOCK_DEG))
    drop = next(
        (
            round(float(d), 2)
            for d in np.arange(0.05, 3, 0.05)
            if overlap(locked.translate((0, 0, -float(d))), cage) > EPS
        ),
        None,
    )
    return {
        "insertion_max_overlap_mm3": max(path),
        "turn_max_overlap_mm3": max(turn),
        "stop_engaged_at_deg": ql.LOCK_DEG + 2,
        "stop_overlap_mm3": over,
        "locked_axial_play_mm": drop,
        "insertable_and_turnable": max(path) < EPS and max(turn) < EPS and over > EPS,
    }


def run(kind):
    s = q.solids(kind)
    cage, sea, ship = s["cage"], s["sea"], s["ship"]
    return {
        "kind": kind,
        "rest_overlap_mm3": {
            "cage_ship": overlap(cage, ship),
            "sea_ship": overlap(sea, ship),
            "cage_sea_with_flexure_preload": overlap(cage, sea),
            "cage_sea_without_flexures": overlap(
                cage, q.ql.plug(flexures=False).rotate((0, 0, ql.LOCK_DEG))
            ),
        },
        "spin": spin_sweep(cage, sea, ship),
        "radial_margin": radial_margins(cage, ship),
        "lift": lift(cage, sea, ship),
        "twist_lock": twist_lock(cage, sea),
        "insertion_reach": {
            "ship_max_radius_mm": float(np.hypot(*q.to_trimesh(ship).vertices[:, :2].T).max()),
            "collar_ledge_radius_mm": ql.LEDGE_R,
        },
        "limitations": [
            "rigid bodies only",
            "no tolerance stack-up or printer error",
            "no friction, wear or impact model",
            "flexure bumps excluded from lock path",
        ],
    }


if __name__ == "__main__":
    result = run(sys.argv[1])
    Path(sys.argv[2]).write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))
