"""Voyager R4. Revolving ship with a captive, cord-coupled thumbwheel."""

import sys
from pathlib import Path

from swell import KEEL, PROFILE, cage, cylinder, mesh, pierce, sea, ship

from cadkit import Design
from cadkit.contracts import Connection, load_assembly, write_json
from cadkit.inspection import collision, inspect
from cadkit.manufacturing import analyze
from cadkit.visualization import render

RADIUS = 5.9
CLEARANCE = 0.35
HEIGHT = 16
ENDPLAY = 0.5
RIM = 3.2
PATTERN = dict(phase=-19, twist=2.30, count=4, pair=15, width=4.15, extra=0.125)


def socket(gap=CLEARANCE):
    # The socket takes the weight of the ship at the top face.
    support = cylinder(8.1, HEIGHT, 0, 64)
    return sea(bearing=support) - cylinder(RADIUS + gap, HEIGHT + 2, -1, 64)


def wheel():
    # Axle and hull clamp together. Neither cord crosses a stationary surface.
    knob = cylinder(10.4, RIM, 0, 96)
    for a in range(0, 360, 30):
        notch = cylinder(1.9, RIM + 2, -1, 24).translate((11.5, 0, 0))
        knob -= notch.rotate((0, 0, a))
    axle = knob + cylinder(RADIUS, HEIGHT + ENDPLAY + 0.5, RIM - 0.5, 64)
    return pierce(axle, KEEL, 1.18)


def model(out, pattern=PATTERN):
    design = Design("voyager-turn", "4")
    for name, solid, color, z in [
        ("wheel", wheel(), "#edaf43", 0),
        ("sea", socket(), "#1272ba", RIM + ENDPLAY),
        ("ship", ship(), "#292734", RIM + ENDPLAY + HEIGHT),
        ("ribbons", cage(**pattern), "#edaf43", RIM + ENDPLAY + 2.4),
    ]:
        m = mesh(solid)
        if not m.is_volume or m.body_count != 1:
            raise ValueError(name)
        design.add(
            name, m, color=color, transform=[[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, z], [0, 0, 0, 1]]
        )
    p = design.write(out)
    a = load_assembly(p)
    a.assembly_sequence = ["sea", "wheel", "ship", "ribbons"]
    a.connections = [
        Connection(
            parts=("wheel", "sea"),
            method="journal",
            clearance_mm=CLEARANCE,
            notes="Nominal radial gap. Z-axis rotation at origin.",
        ),
        Connection(parts=("ship", "wheel"), method="cord"),
        Connection(parts=("sea", "ribbons"), method="cord"),
    ]
    p.unlink()
    write_json(p, a.model_dump())
    return p


if __name__ == "__main__":
    out = Path(sys.argv[1])
    p = model(out)
    print(inspect(p, True)["valid"])
    report = analyze(p, PROFILE)
    print(
        report["total_solid_mass_g_estimate"],
        [v["overhang_area_mm2_estimate"] for v in report["parts"].values()],
    )
    print([v.get("intersection_mm3") for v in collision(p)["pairs"]])
    render(p, out / "view.png", camera=(7, -94), size=770)
