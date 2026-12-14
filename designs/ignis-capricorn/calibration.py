"""Tolerance calibration coupons for the IGNIS-70 interfaces (print these first).

* interface_tolerance_test.stl: socket plate + pin bar (two bodies, print together,
  ~10 min). The plate has four square arch-pin slots and four round boss holes at
  0.15 / 0.25 / 0.35 / 0.45 mm per-side clearance, marked with 1-4 dots. The bar has
  four 3.0 mm square pins and four r 2.0 bosses exactly as on the real parts.
* bayonet_test_collar.stl + bayonet_test_rim.stl: the real enclosure collar and a
  ring cut from the real base (lugs and rim), to rehearse the twist lock (~25 min each).
"""

from __future__ import annotations

import ignis_lock as lk
import numpy as np
import parts as P
from ignis_lib import cyl, union
from manifold3d import CrossSection as CS
from manifold3d import Manifold as M

CLEARANCES = (0.15, 0.25, 0.35, 0.45)


def tolerance_coupon() -> M:
    plate = M.cube((66.0, 20.0, 5.0)).translate((-33.0, -10.0, 0.0))
    cuts = []
    for i, c in enumerate(CLEARANCES):
        x = -24.0 + 16.0 * i
        w = lk.PIN + 2 * c
        cuts.append(M.cube((w, w, 10.0), True).translate((x - 3.6, 3.2, 3.0)))  # through slot
        cuts.append(
            cyl(lk.HALL_PEG_R + c, 4.2, 1.0, n=96).translate((x + 3.6, 3.2, 0))
        )  # blind hole
        for k in range(i + 1):  # 1-4 identification dots
            cuts.append(cyl(0.5, 1.0, 4.4, n=24).translate((x - 3.0 + 2.0 * k, -6.5, 0)))
    plate = plate - union(cuts)
    bar = M.cube((66.0, 9.0, 3.0)).translate((-33.0, 14.0, 0.0))
    items = [bar]
    for i in range(4):
        x = -24.0 + 16.0 * i
        items.append(
            M.cube((lk.PIN, lk.PIN, 4.5)).translate((x - 3.6 - lk.PIN / 2, 18.5 - lk.PIN / 2, 3.0))
        )
        items.append(cyl(lk.HALL_PEG_R, 3.5, 3.0, n=96).translate((x + 3.6, 18.5, 0)))
    return plate + union(items)


def bayonet_collar() -> M:
    return lk.collar(outer_detail=True).translate((0, 0, -lk.SHOULDER_Z))


def bayonet_rim() -> M:
    ring = P.base(detail=False) ^ cyl(40, lk.Z_DECK + 0.01, -0.01)
    ring = ring - cyl(25.0, 40, -5)
    return ring


def all_coupons():
    return {
        "interface_tolerance_test": tolerance_coupon(),
        "bayonet_test_collar": bayonet_collar(),
        "bayonet_test_rim": bayonet_rim(),
    }


if __name__ == "__main__":
    for k, v in all_coupons().items():
        print(k, round(v.volume(), 1), len(v.decompose()), np.round(v.bounding_box(), 1))
    _ = CS
