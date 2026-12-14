"""Build the complete Quest manufacturing kit into a NEW directory.

    uv run --extra cad python designs/quest/release.py build/quest/r3/release

Steps: firform build -> firform package -> extra renders, spin viewer, motion checks,
QuestLock and pivot test coupons, part estimates, documentation copies.
Everything is deterministic. Nothing here talks to a printer or slicer.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import checks  # noqa: E402
import quest as q  # noqa: E402
from quest import ql  # noqa: E402

from firform.contracts import Profile, load_assembly, write_json  # noqa: E402
from firform.execution import build  # noqa: E402
from firform.packaging import package  # noqa: E402
from firform.visualization import render, section, viewer  # noqa: E402

SCRIPT = HERE / "r3" / "quest_r3.py"
KIND = "phyllotaxis"

# Assumptions for the rough estimates below. None of these come from a slicer.
ASSUME = {
    "density_g_cm3": 1.24,
    "perimeter_shell_mm": 1.2,  # three 0.4 mm walls; top/bottom skins treated the same
    "infill_fraction": 0.15,
    "volumetric_flow_mm3_s": 4.0,  # conservative average for PLA, 0.4 mm nozzle, 0.2 mm layers
    "overhead_factor": 1.35,  # travel, retraction, layer changes, slow outer walls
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
        "rough_print_minutes": round(minutes),
    }


ORIENTATION = {
    "cage": "Upright: collar flat on the bed, hanging eye up. Every rib climbs at 47-52 degrees "
    "above horizontal; the crown funnel and cup roof are 45 degree cones. No supports.",
    "sea": "Upright: flange flat on the bed, pivot pin up. The underside tent cavity has 45 degree "
    "roofs and the flexure reliefs open upward. No supports.",
    "ship": "Upright: keel flat on the bed, mainmast up. The lowest sail widens at 38 degrees from "
    "vertical, the bowsprit rises at 50 degrees, the keel socket has a 45 degree roof. "
    "No supports. Use a brim if the 13 x 6 mm keel footprint does not hold.",
}


def manifest_variant(kit: Path, name: str, moves: dict, turn_ship: float = 0, hide=()):
    a = load_assembly(kit / "assembly.json")
    for part in a.parts:
        m = np.array(part.transform)
        if part.id == "ship" and turn_ship:
            c, s = np.cos(np.radians(turn_ship)), np.sin(np.radians(turn_ship))
            m = np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]) @ m
        m[2, 3] += moves.get(part.id, 0)
        part.transform = m.tolist()
        part.visible = part.id not in hide
    path = kit / f"{name}.json"
    write_json(path, a.model_dump())
    return path


def coupons(folder: Path):
    folder.mkdir()
    q.to_trimesh(ql.coupon_collar()).export(folder / "questlock-collar.stl")
    q.to_trimesh(ql.coupon_sector_collar()).export(folder / "questlock-sector-collar.stl")
    for radial in (0.2, 0.3, 0.4, 0.5):
        q.to_trimesh(ql.coupon_sector_plug(radial)).export(
            folder / f"questlock-sector-plug-r{radial:.1f}.stl"
        )
    for radial in (0.2, 0.3, 0.4, 0.5):
        q.to_trimesh(ql.coupon_plug(radial, 0.4)).export(
            folder / f"questlock-plug-r{radial:.1f}.stl"
        )
    # Pivot coupon: the real pin on a small disc, and the real keel socket in a spinner
    # with two arms to flick. Prints in minutes; tells you if the ship will spin.
    apex = 4.4 + 2.0 + q.SOCKET_TOP + q.SOCKET_R  # spinner floats 2 mm above the flare
    cone_h = q.PIVOT_R / np.tan(np.radians(33))
    pin = q.revolve(
        [
            (0, 0),
            (9.0, 0),
            (9.0, 2.4),
            (q.PIVOT_R + 2.0, 2.4),
            (q.PIVOT_R, 4.4),
            (q.PIVOT_R, apex - cone_h),
            (0, apex),
        ],
        64,
    )
    q.to_trimesh(pin).export(folder / "pivot-pin.stl")
    spinner = q.ql.cyl(6.0, 12.0, 0, 64)
    for a in (0, 180):
        spinner += q.ql.M.cube((14, 3, 3)).translate((0, -1.5, 9)).rotate((0, 0, a))
    spinner -= q.revolve(
        [(0, -1), (q.SOCKET_R, -1), (q.SOCKET_R, q.SOCKET_TOP), (0, q.SOCKET_TOP + q.SOCKET_R)], 64
    )
    q.to_trimesh(spinner).export(folder / "pivot-spinner.stl")


def main(out: Path):
    if out.exists():
        raise FileExistsError(out)
    final, out = out, out.with_name(out.name + ".partial")
    if out.exists():
        shutil.rmtree(out)  # leftover from an interrupted run of this script
    out.mkdir(parents=True)
    profile = Profile.model_validate_json((HERE / "profile.json").read_text())
    build(SCRIPT, out / "source", timeout=600)
    kit = out / "kit"
    package(out / "source" / "assembly.json", kit, profile)
    assembly = kit / "assembly.json"
    previews = kit / "previews"
    render(assembly, previews / "hero.png", camera=(18, -60), size=1400)
    render(
        manifest_variant(kit, "turned", {}, turn_ship=110),
        previews / "hero-ship-turned.png",
        camera=(18, -60),
        size=1400,
    )
    render(assembly, previews / "orthographic-large.png", view="contact", size=520)
    render(
        manifest_variant(kit, "exploded-axial", {"sea": -62, "ship": -36}),
        previews / "exploded-axial.png",
        camera=(12, -60),
        size=1400,
    )
    render(
        manifest_variant(kit, "interior", {}, hide=("cage",)),
        previews / "interior.png",
        camera=(24, -40),
        size=1400,
    )
    section(assembly, previews / "section-xz.png", [0, 0, 0], [0, 1, 0])
    section(assembly, previews / "section-lock-z4.png", [0, 0, 4.0], [0, 0, 1])
    viewer(assembly, kit / "viewer-spin.html", rotate_z=("ship",))
    write_json(kit / "motion.json", checks.run(KIND))
    coupons(kit / "coupons")
    from firform.geometry import parts

    write_json(
        kit / "estimates.json",
        {
            "assumptions": ASSUME,
            "note": "Rough geometric estimates, not slicer output. Ribs are thinner than two "
            "shells, so the cage prints essentially solid.",
            "parts": {
                p.id: {**estimate(m), "color": p.color, "orientation": ORIENTATION[p.id]}
                for p, m in parts(assembly, "print")
            },
        },
    )
    write_json(kit / "questlock-spec.json", ql.SPEC)
    for doc in (HERE / "README.md", HERE.parent / "interface" / "QUESTLOCK.md"):
        if doc.exists():
            shutil.copy2(doc, kit / doc.name)
    out.rename(final)
    print(json.dumps({"kit": str(final / "kit")}, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
