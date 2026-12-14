"""Design-specific qualification and coupon generation. Run in the edition directory."""

import json
from pathlib import Path

import manifold3d as m
import numpy as np
import trimesh
from design import M, base, holes, mesh, names, rect, slab, stations

from cadkit.geometry import load_mesh, parts
from cadkit.inspection import inspect_mesh

items = parts(Path("assembly.json"))
parts3 = [
    M(m.Mesh(np.array(t.vertices, dtype="f"), np.array(t.faces, dtype="uint32"))) for _, t in items
]
assert all(a.status() == m.Error.NoError and len(a.decompose()) == 1 for a in parts3)
assert len(trimesh.load_scene("assembly.glb", process=False).geometry) == 6
bounds = np.array([a.bounds for _, a in items])
vols = [a.volume for _, a in items]
com = np.average([a.center_mass for _, a in items], weights=vols, axis=0)
result = dict(
    dimensions_mm=(bounds[:, 1].max(0) - bounds[:, 0].min(0)).tolist(),
    solid_uniform_com_mm=com.tolist(),
    tilt_deg_if_suspended_at_bore_midpoint=float(
        np.degrees(np.arctan2(np.linalg.norm(com[:2] - [0, 2.5]), 92 - com[2]))
    ),
    limitations="No cord mass, knot, print errors, deflection, grip or infill model. "
    "Insertion checks sample translations, no rotations. Numerical Boolean volumes.",
    paths=[],
    coupons={},
    fits={},
)


def check(a, b):
    v = abs((a ^ b).volume())
    assert v < 1e-6, v
    return v


stack = parts3[0]
for idx in [4, 2, 1, 3]:
    a = parts3[idx]
    peak = max(check(a.translate((0, -i, 0)), stack) for i in range(41))
    result["paths"].append(
        dict(part=names[idx], offset_y_mm=[-40, 0], step_mm=1, maximum_intersection_mm3=peak)
    )
    stack += a
for x in [-6, 6, 0]:
    rod = M.cylinder(42, 2.85 if x == 0 else 1.5, circular_segments=64).rotate((90, 0, 0))
    rod = rod.translate((x, 20, 92 if x == 0 else 6))
    result["paths"].append(
        dict(
            test="Straight gauge",
            x_mm=x,
            diameter_mm=5.7 if x == 0 else 3,
            overlap_mm3=check(rod, stack + parts3[5]),
        )
    )


def save(a, label):
    f = Path("calibration") / (label + ".stl")
    mesh(a).export(f)
    data = inspect_mesh(load_mesh(f))
    assert data["validation"]["valid"] and data["components"] == 1
    result["coupons"][label] = data


tongue = slab(rect(0, 10, 22, 16) - holes(), 1.5, 3)
save(tongue.rotate((-90, 0, 0)).translate((0, 0, 1.5)), "tongue")
for n, g in enumerate([0.15, 0.25, 0.35], 1):
    actual = base(g)
    if n != 2:
        save(actual, f"alternate_base_{n}")
    block = rect(0, 0, 28, 8).extrude(10) - rect(0, 0, 22 + 2 * g, 3 + 2 * g).extrude(10).translate(
        (0, 0, 2)
    )
    block -= slab(holes(), 6, 12)
    for j in range(n):
        block -= M.cylinder(2, 0.65, circular_segments=20).translate((12.5, 2 * j - 2, 9.2))
    save(block, f"socket_{n}")
    row = dict(
        per_side_mm=g,
        slot_mm=[22 + 2 * g, 3 + 2 * g],
        coupon_overlap_mm3=check(block, tongue),
        base_max_overlap_mm3=max(check(actual.translate((0, 0, -i / 2)), stack) for i in range(25)),
        base_z_offsets_mm=[-12, 0],
        step_mm=0.5,
    )
    result["fits"][n] = row
    assert all(check(actual, tongue.translate((0, y, 0))) < 1e-6 for y in stations)
print(result["dimensions_mm"], com, result["tilt_deg_if_suspended_at_bore_midpoint"])
Path("reports/fit.json").write_text(json.dumps(result, indent=2) + "\n")
