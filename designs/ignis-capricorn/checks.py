"""Assembly-motion and fit checks for Ignis Capricorn, on the exported part STLs.

    uv run --extra cad python designs/ignis-capricorn/checks.py BUILD/assembly.json OUT.json

Rigid-body Manifold Booleans only. Not modelled: printer error, tolerance stack-up,
friction, elastic deflection, wear, impact. Overlaps below EPS are numerical noise.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import manifold3d
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ignis_lock as lk  # noqa: E402
import parts as P  # noqa: E402

from cadkit.geometry import parts as load_parts  # noqa: E402

EPS = 1e-3  # mm^3


def manifold(mesh):
    m = manifold3d.Manifold(
        manifold3d.Mesh(np.asarray(mesh.vertices, np.float32), np.asarray(mesh.faces, np.uint32))
    )
    if m.status() != manifold3d.Error.NoError:
        raise ValueError(m.status())
    return m


def overlap(a, b):
    return float((a ^ b).volume())


def sweep(moving, fixed, dz_values, rot=0.0):
    worst = 0.0
    for dz in dz_values:
        mv = moving.rotate((0, 0, rot)).translate((0, 0, float(dz)))
        worst = max(worst, *(overlap(mv, f) for f in fixed))
    return worst


def first_contact(moving, fixed, direction, limit=6.0, step=0.05):
    for d in np.arange(step, limit + step, step):
        mv = moving.translate(tuple(float(v) * d for v in direction))
        if any(overlap(mv, f) > EPS for f in fixed):
            return round(float(d) - step, 2)
    return None


def envelope_margin(mesh, name):
    """Smallest gap between a part's swept radius and the enclosure's rotation-safe
    inner envelope (sampled every 0.5 mm of height)."""
    v = mesh.vertices
    r = np.hypot(v[:, 0], v[:, 1])
    worst = (np.inf, None)
    for z in np.arange(v[:, 2].min(), v[:, 2].max() + 0.5, 0.5):
        sel = np.abs(v[:, 2] - z) < 0.35
        if not sel.any():
            continue
        gap = float(P.inner_envelope(z) - r[sel].max())
        if gap < worst[0]:
            worst = (gap, float(z))
    return {"part": name, "min_gap_mm": round(worst[0], 2), "at_z_mm": round(worst[1], 1)}


def run(manifest):
    meshes = {part.id: mesh for part, mesh in load_parts(Path(manifest), space="assembly")}
    S = {k: manifold(m) for k, m in meshes.items()}
    enc, base, hall, flame, goat, arch = (
        S[k] for k in ("enclosure", "base", "sanctuary", "flame", "goat", "arch")
    )
    report = {
        "method": "rigid Manifold Booleans on exported STL geometry, mm and mm^3",
        "eps_mm3": EPS,
    }

    # --- rest state
    names = list(S)
    rest = {}
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            rest[f"{a}|{b}"] = round(overlap(S[a], S[b]), 4)
    report["rest_overlap_mm3"] = rest

    # --- assembly sequence (each part lowered straight down from 40 mm above)
    lower = np.arange(40.0, -0.01, -0.5)
    seq = {
        "1_flame_onto_base": sweep(flame, [base], lower),
        "2_sanctuary_over_flame": sweep(hall, [base, flame], lower),
        "3_goat_onto_terrace": sweep(goat, [base, flame, hall], lower),
        "4_arch_pins_through_crag": sweep(arch, [base, flame, hall, goat], lower),
    }
    interior = [base, flame, hall, goat, arch]
    # enclosure: lowered at the unlocked angle (+LOCK_DEG relative), then turned home
    seq["5_enclosure_lowered_unlocked"] = sweep(
        enc, interior, np.arange(60.0, -0.01, -0.5), rot=lk.LOCK_DEG
    )
    turn = [
        max(overlap(enc.rotate((0, 0, float(a))), f) for f in interior)
        for a in np.arange(lk.LOCK_DEG, -0.01, -1.0)
    ]
    seq["6_enclosure_twist_home"] = max(turn)
    report["assembly_sequence_max_overlap_mm3"] = {k: round(v, 4) for k, v in seq.items()}
    report["assembly_sequence_feasible"] = all(v < EPS for v in seq.values())
    over = overlap(enc.rotate((0, 0, -3.0)), base)
    report["twist_stop_engages_past_home_mm3"] = round(over, 3)

    # --- bayonet behaviour
    # nominal seat is LEDGE_DROP + POCKET; sample 0.05 mm short of it so coplanar
    # contact on the faceted cones is not counted as interference
    seat = lk.LEDGE_DROP + lk.POCKET
    hang = base.translate((0, 0, -(seat - 0.05)))
    hang_ok = overlap(hang, enc) < EPS and overlap(base.translate((0, 0, -(seat + 0.1))), enc) > EPS
    drop_more = first_contact(base, [enc], (0, 0, -1), limit=3.0)
    turn_when_hanging = max(overlap(hang.rotate((0, 0, float(a))), enc) for a in (-4, 4))
    report["bayonet"] = {
        "standing_to_hanging_drop_mm": drop_more,
        "hanging_seat_overlap_mm3": round(overlap(hang, enc), 4),
        "hanging_seated": hang_ok,
        "overlap_if_turned_4deg_while_hanging_mm3": round(turn_when_hanging, 3),
        "locked_against_rotation_when_hanging": turn_when_hanging > EPS,
        "base_lift_to_contact_standing_mm": first_contact(base, [enc], (0, 0, 1), limit=3.0),
    }

    # --- captured interior stack: how far each module can rise before it is stopped
    report["interior_axial_play_mm"] = {
        "arch_rise_to_crown_funnel": first_contact(arch, [enc], (0, 0, 1)),
        "goat_rise_to_arch_feet": first_contact(goat, [arch], (0, 0, 1)),
        "sanctuary_rise_to_goat": first_contact(hall, [goat], (0, 0, 1)),
        "flame_rise_to_sanctuary_vault": first_contact(flame, [hall], (0, 0, 1)),
        "note": "standing state; when hanging the base and interior drop a further 0.95 mm "
        "relative to the crown, so the arch-to-funnel gap grows by that amount",
    }
    lateral = {}
    for name, part, others in (
        ("goat", goat, [arch]),
        ("sanctuary", hall, [base]),
        ("flame", flame, [base]),
        ("arch", arch, [hall]),
    ):
        lateral[name] = {
            d: first_contact(part, others, v, limit=3.0)
            for d, v in (
                ("+x", (1, 0, 0)),
                ("-x", (-1, 0, 0)),
                ("+y", (0, 1, 0)),
                ("-y", (0, -1, 0)),
            )
        }
    report["lateral_play_to_contact_mm"] = lateral

    # --- rotation-safe envelope margins and sampled clearances
    report["envelope_margin"] = [
        envelope_margin(meshes[k], k) for k in ("goat", "arch", "sanctuary", "flame")
    ]

    # --- mass properties and hanging attitude (uniform solid density, PLA 1.24 g/cm3)
    total_m, moment = 0.0, np.zeros(3)
    for k, m in meshes.items():
        mass = m.volume * 1.24e-3
        total_m += mass
        moment += mass * m.center_mass
    com = moment / total_m
    eye = np.array([0.0, 0.0, float(meshes["enclosure"].bounds[1, 2]) - 4.8])
    tilt = float(np.degrees(np.arctan2(np.hypot(com[0], com[1]), eye[2] - com[2])))
    report["mass_properties_solid_assumption"] = {
        "total_solid_mass_g": round(total_m, 1),
        "centre_of_mass_mm": [round(float(c), 2) for c in com],
        "hanging_eye_centre_mm": [round(float(c), 2) for c in eye],
        "hanging_tilt_deg": round(tilt, 2),
        "note": "solid-material assumption; printed parts with infill shift the COM slightly",
    }
    report["rib_min_climb_deg"] = P.rib_climb_angles()
    report["limitations"] = [
        "rigid bodies, nominal geometry: no printer error or tolerance stack-up",
        "no friction, elastic deflection, wear, impact or fatigue model",
        "straight-down insertion paths only; hand assembly may tilt parts",
        "first-contact distances sampled at 0.05 mm",
    ]
    return report


if __name__ == "__main__":
    result = run(sys.argv[1])
    Path(sys.argv[2]).write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))
