"""Build the complete Ignis Capricorn manufacturing package into a NEW directory.

    uv run --extra cad python designs/ignis-capricorn/release.py build/ignis-capricorn-2027-rN

cadkit build -> cadkit package -> named print STLs, previews, cross-section, viewer,
GLB, motion/fit checks, calibration coupons, part estimates, reports, instructions.
Deterministic. Nothing talks to a printer. No slicer was available, so print times
and masses are labelled heuristic estimates.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import calibration  # noqa: E402
import checks  # noqa: E402
import parts as P  # noqa: E402
from ignis_lib import to_trimesh  # noqa: E402

from cadkit.contracts import Profile, write_json  # noqa: E402
from cadkit.execution import build  # noqa: E402
from cadkit.geometry import parts as load_parts  # noqa: E402
from cadkit.inspection import collision, inspect, inspect_mesh, validate_mesh  # noqa: E402
from cadkit.manufacturing import analyze, orient  # noqa: E402
from cadkit.packaging import package  # noqa: E402
from cadkit.visualization import render, section, viewer  # noqa: E402

NAMES = {
    "enclosure": "01_enclosure_gold",
    "goat": "02_fire_goat_white",
    "sanctuary": "03_sanctuary_black",
    "flame": "04_eternal_flame_red",
    "arch": "05_celestial_arch_blue",
    "base": "06_universal_base_orange",
}

# Heuristic print estimate (NOT a slicer result).
ASSUME = {
    "density_g_cm3": 1.24,
    "perimeter_shell_mm": 1.2,  # 3 x 0.4 mm walls; top/bottom skins treated the same
    "infill_fraction": 0.15,
    "volumetric_flow_mm3_s": 4.0,  # conservative average incl. slow outer walls
    "overhead_factor": 1.35,  # travel, retraction, layer changes
}

ORIENTATION = {
    "enclosure": (
        "Upright: collar flat on the bed, eye up. Ribbons climb >= 46 deg; crown funnel "
        "and eye roof are 45 deg; the eye hole is teardrop-topped. No supports."
    ),
    "goat": (
        "Upright: crag underside flat on the bed. Horn coils fuse to skull, neck and "
        "cheek; the rock spine supports the belly. Supports: none expected; inspect the "
        "inner top of each horn coil (small 5 mm arch) in the slicer preview."
    ),
    "sanctuary": (
        "Upright: plinth flat on the bed. Pointed arches, 45 deg corbel and 45 deg vault. "
        "No supports."
    ),
    "flame": "Upright: hearth flat on the bed. Tongues lean <= 35 deg. No supports.",
    "arch": (
        "Flat on its plain back face (pins lie flush on the bed). Engraving faces up. No supports."
    ),
    "base": (
        "Upright: foot on the bed. Underside cavity uses 45 deg slopes and two 5.5 mm "
        "bridged strips between six fins; lug undersides are 45 deg cones. No supports."
    ),
}


def estimate(mesh):
    volume, area = float(mesh.volume), float(mesh.area)
    shell = min(volume, area * ASSUME["perimeter_shell_mm"])
    printed = shell + ASSUME["infill_fraction"] * (volume - shell)
    minutes = printed / ASSUME["volumetric_flow_mm3_s"] / 60 * ASSUME["overhead_factor"]
    return {
        "solid_volume_mm3": round(volume, 1),
        "surface_area_mm2": round(area, 1),
        "solid_mass_g": round(volume * ASSUME["density_g_cm3"] / 1000, 2),
        "estimated_printed_mass_g": round(printed * ASSUME["density_g_cm3"] / 1000, 2),
        "rough_print_minutes": int(round(minutes)),
    }


def vertex_clearance(manifest: Path):
    """Fast pairwise clearance estimate: nearest vertex-to-vertex distance (KD-tree).

    An upper bound on the true surface distance (it can miss face interiors and edges).
    cadkit's own sampled clearance was skipped: on the ~390k-triangle goat it ran for
    over 10 minutes single-threaded. Exact contact distances come from the Boolean
    first-contact tests in motion_and_fit_checks.
    """
    from itertools import combinations

    from scipy.spatial import cKDTree

    loaded = list(load_parts(manifest, space="assembly"))
    out = []
    for (pa, a), (pb, b) in combinations(loaded, 2):
        d, _ = cKDTree(b.vertices).query(a.vertices, k=1)
        out.append({"parts": [pa.id, pb.id], "min_vertex_distance_mm": round(float(d.min()), 3)})
    return {
        "method": "nearest vertex-to-vertex distance, both meshes at export resolution",
        "status": "estimate (upper bound on surface distance)",
        "pairs": out,
    }


def hidden(manifest: Path, out: Path, hide=("enclosure",), explode=None):
    data = json.loads(manifest.read_text())
    for p in data["parts"]:
        p["visible"] = p["id"] not in hide
    out.write_text(json.dumps(data, indent=2))
    return out


def exploded_manifest(manifest: Path, out: Path):
    """Vertical exploded layout along the assembly sequence (preview only)."""
    lift = {"base": 0, "flame": 16, "sanctuary": 36, "goat": 60, "arch": 92, "enclosure": 150}
    data = json.loads(manifest.read_text())
    for p in data["parts"]:
        m = np.array(p["transform"], float)
        m[2, 3] += lift[p["id"]]
        p["transform"] = m.tolist()
    out.write_text(json.dumps(data, indent=2))
    return out


def main(out: Path):
    out = Path(out)
    if out.exists():
        raise SystemExit(f"refusing to overwrite {out}")
    out.mkdir(parents=True)
    work = out / "_work"
    os.environ.setdefault("IGNIS_GOAT_STEP", "0.25")
    build(HERE / "design.py", work / "build", timeout=900)
    manifest = work / "build" / "assembly.json"
    profile = Profile.model_validate_json((HERE / "profile.json").read_text())
    pkg = package(manifest, work / "cadkit-package", profile)

    # ---------------------------------------------------------------- parts
    (out / "parts").mkdir()
    (out / "parts_assembled_frame").mkdir()
    estimates = {}
    for part, mesh in load_parts(manifest, space="print"):
        mesh.export(out / "parts" / f"{NAMES[part.id]}.stl")
        estimates[part.id] = estimate(mesh)
    for part, mesh in load_parts(manifest, space="assembly"):
        mesh.export(out / "parts_assembled_frame" / f"{NAMES[part.id]}.stl")
    root = json.loads(manifest.read_text())
    for part in root["parts"]:
        part["geometry"] = f"parts_assembled_frame/{NAMES[part['id']]}.stl"
        part.pop("source", None)
        part["exports"] = {}
    root["printer_profile"] = "profile.json"
    (out / "assembly.json").write_text(json.dumps(root, indent=2))
    shutil.copy(work / "build" / "ignis-profile.json", out / "profile.json")
    shutil.copy(HERE / "design.py", out / "design.py")
    (out / "source").mkdir()
    for f in (
        "design.py",
        "parts.py",
        "goat.py",
        "ignis_lib.py",
        "ignis_lock.py",
        "checks.py",
        "calibration.py",
        "concepts.py",
        "release.py",
        "profile.json",
    ):
        shutil.copy(HERE / f, out / "source" / f)
    glb = next((work / "cadkit-package").glob("*.glb"))
    shutil.copy(glb, out / "assembly.glb")
    viewer(manifest, out / "viewer.html")
    # a viewer-local manifest that points at the assembled-frame part files
    print(
        "STEP: not exported. All parts are mesh-derived (implicit surfaces, sweeps, Manifold "
        "Booleans); cadkit only writes STEP for preserved build123d solids."
    )

    # ---------------------------------------------------------------- previews
    prev = out / "previews"
    prev.mkdir()
    render(manifest, prev / "assembled.png", view="perspective", size=1100, camera=(12, -70))
    render(manifest, prev / "front.png", view="front", size=1000)
    render(manifest, prev / "side.png", view="left", size=1000)
    render(manifest, prev / "rear.png", view="rear", size=1000)
    render(manifest, prev / "top.png", view="top", size=1000)
    render(manifest, prev / "isometric.png", view="iso", size=1000)
    render(manifest, prev / "contact.png", view="contact", size=520)
    inner = hidden(manifest, work / "build" / "interior.json")
    render(inner, prev / "interior_front.png", view="front", size=1000)
    render(
        inner, prev / "interior_perspective.png", view="perspective", size=1000, camera=(15, -60)
    )
    exp = exploded_manifest(manifest, work / "build" / "exploded.json")
    render(exp, prev / "exploded.png", view="perspective", size=1100, camera=(8, -65))
    sec = section(
        manifest, prev / "cross_section.png", origin=[0.0, 0.0, 0.0], normal=[1.0, 0.0, 0.0]
    )
    sec_goat = section(
        manifest,
        prev / "cross_section_goat_plane.png",
        origin=[0.0, -10.0, 0.0],
        normal=[0.0, 1.0, 0.0],
    )

    # ---------------------------------------------------------------- calibration
    (out / "calibration").mkdir()
    cal_reports = {}
    for name, solid in calibration.all_coupons().items():
        mesh = to_trimesh(solid)
        mesh.export(out / "calibration" / f"{name}.stl")
        cal_reports[name] = {
            "validation": validate_mesh(mesh),
            "inspection": inspect_mesh(mesh),
            "estimate": estimate(mesh),
        }

    # ---------------------------------------------------------------- reports
    rep = out / "reports"
    rep.mkdir()
    write_json(
        rep / "geometry_validation.json",
        {
            "assembly": inspect(manifest, validation_only=True),
            "inspection": inspect(manifest),
            "calibration": cal_reports,
        },
    )
    motion = checks.run(manifest)
    write_json(
        rep / "assembly_validation.json",
        {
            "cadkit_collision": collision(manifest),
            "vertex_distance_estimate": vertex_clearance(manifest),
            "motion_and_fit_checks": motion,
            "cross_sections": {"x0_plane": sec, "goat_plane_y-10": sec_goat},
        },
    )
    total = {
        k: round(sum(e[k] for e in estimates.values()), 2)
        for k in ("solid_mass_g", "estimated_printed_mass_g")
    }
    total["rough_print_minutes"] = sum(e["rough_print_minutes"] for e in estimates.values())
    write_json(
        rep / "manufacturing_analysis.json",
        {
            "cadkit_analyze": analyze(manifest, profile),
            "cadkit_orient": orient(manifest, profile),
            "print_orientation": ORIENTATION,
            "heuristic_estimates": {
                "assumptions": ASSUME,
                "per_part": estimates,
                "total": total,
                "note": "Not slicer output. No slicer (CuraEngine/PrusaSlicer) was installed. "
                "Re-slice in Cura at each library and record real values.",
            },
            "rib_min_climb_deg": P.rib_climb_angles(),
            "unsupported": [
                "minimum wall thickness measurement",
                "real slicing / support generation",
                "print time and filament from a slicer",
                "strength, impact and fatigue",
                "self-intersection (Manifold-generated geometry is manifold by construction)",
            ],
        },
    )
    write_json(rep / "package_summary.json", pkg)

    # ---------------------------------------------------------------- docs
    docs = HERE / "docs"
    for f in docs.glob("*.md"):
        dest = (
            out
            / (
                "instructions"
                if f.stem
                in {
                    "printing",
                    "assembly",
                    "cleaning",
                    "durability_testing",
                    "modular_interfaces",
                    "print_checklist",
                }
                else "reports"
            )
            / f.name
        )
        dest.parent.mkdir(exist_ok=True)
        shutil.copy(f, dest)
    if (HERE / "README.md").exists():
        shutil.copy(HERE / "README.md", out / "README.md")
    # concepts
    for c in ("arcane-sanctum", "hidden-kingdom", "celestial-guardian"):
        d = out / "concepts" / c
        d.mkdir(parents=True)
        shutil.copy(HERE / "concepts" / c / "design.py", d / "design.py")
        cb = work / "concepts" / c
        build(HERE / "concepts" / c / "design.py", cb, timeout=900)
        render(
            cb / "assembly.json",
            d / "perspective.png",
            view="perspective",
            size=800,
            camera=(12, -70),
        )
        render(cb / "assembly.json", d / "contact.png", view="contact", size=360)
        for part, mesh in load_parts(cb / "assembly.json", space="assembly"):
            (d / "draft_parts").mkdir(exist_ok=True)
            mesh.export(d / "draft_parts" / f"{part.id}.stl")
    print(
        json.dumps(
            {
                "output": str(out),
                "estimates_total": total,
                "sequence_feasible": motion["assembly_sequence_feasible"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
