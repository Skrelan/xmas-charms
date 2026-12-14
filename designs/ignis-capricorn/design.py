"""Ignis Capricorn: Guardian of the Realms, the 2027 Fire Goat ornament (cadkit design).

    uv run --extra cad cadkit build designs/ignis-capricorn/design.py \\
        -o build/ignis-rN --timeout 600

Six single-colour parts, assembled standing state, mm, Z-up. See parts.py for the
geometry and ignis_lock.py for the IGNIS-70 interface standard.

Set IGNIS_PALETTE=library to use only standard library colours (white enclosure).
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import parts as P  # noqa: E402
from ignis_lib import to_trimesh  # noqa: E402

from cadkit import Design  # noqa: E402

PALETTES = {
    # metallic gold enclosure if a library has it
    "gold": {
        "enclosure": "#c9a227",
        "goat": "#f2ecdf",
        "sanctuary": "#1d1b22",
        "flame": "#c8202a",
        "arch": "#1f5fbf",
        "base": "#e0712c",
    },
    # standard library colours only: white enclosure, goat in white as well reads as
    # one family of 'porcelain' against black / red / blue / orange
    "library": {
        "enclosure": "#f4f1ea",
        "goat": "#f4f1ea",
        "sanctuary": "#1d1b22",
        "flame": "#c8202a",
        "arch": "#1f5fbf",
        "base": "#e0712c",
    },
}

ORDER = ["enclosure", "goat", "sanctuary", "flame", "arch", "base"]

C = 0.25  # nominal slip clearance, mm
CONNECTIONS = [
    {
        "parts": ["base", "enclosure"],
        "method": "gravity-seated bayonet, 3 lugs, 60 deg turn",
        "clearance_mm": 0.35,
        "notes": "0.4 radial; lugs fall 0.95 mm into 0.6 mm pockets when hung",
    },
    {"parts": ["base", "flame"], "method": "B-CORE boss r5.0 into hearth hole", "clearance_mm": C},
    {
        "parts": ["base", "sanctuary"],
        "method": "two asymmetric B-HALL bosses r2.0 into plinth holes",
        "clearance_mm": C,
        "intentional_intersection": False,
        "notes": "plinth rests on the deck (face contact)",
    },
    {
        "parts": ["sanctuary", "goat"],
        "method": "crag rests on terrace; located by arch pins",
        "clearance_mm": 0.0,
        "notes": "face contact",
    },
    {
        "parts": ["goat", "arch"],
        "method": "arch feet seat on crag pads; 3x3 pins pass through crag slots",
        "clearance_mm": C,
        "notes": "face contact at the pads",
    },
    {
        "parts": ["sanctuary", "arch"],
        "method": "arch pins in terrace sockets (S-CROWN)",
        "clearance_mm": C,
    },
    {
        "parts": ["enclosure", "arch"],
        "method": "crown funnel caps the arch finial (keeper)",
        "clearance_mm": 0.5,
    },
]


def translate(z, x=0.0, y=0.0):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m.tolist()


def arch_print():
    """Lay the arch on its plain back face (y = +2 -> bed): x' = x, y' = z - 57, z' = 2 - y."""
    return [[1, 0, 0, 0], [0, 0, 1, -57.0], [0, -1, 0, P.ARCH_Y], [0, 0, 0, 1]]


PRINT = {
    "enclosure": translate(-5.0),  # collar down, loop up
    "goat": translate(-P.CRAG_BOTTOM),  # crag flat on the bed
    "sanctuary": translate(-12.0),  # plinth down
    "flame": translate(-12.0),  # hearth down
    "arch": arch_print(),  # lying on its back face
    "base": translate(0.0),  # foot down
}


def build(output: Path) -> None:
    palette = PALETTES[os.environ.get("IGNIS_PALETTE", "gold")]
    solids = P.all_parts(detail=True, goat_step=float(os.environ.get("IGNIS_GOAT_STEP", "0.25")))
    design = Design("ignis-capricorn", revision=os.environ.get("IGNIS_REVISION", "1"))
    for name in ORDER:
        design.add(
            name,
            to_trimesh(solids[name]),
            color=palette[name],
            material="PLA",
            print_transform=PRINT[name],
        )
    manifest = design.write(output)
    data = json.loads(manifest.read_text())
    data["connections"] = CONNECTIONS
    data["assembly_sequence"] = ["base", "flame", "sanctuary", "goat", "arch", "enclosure"]
    data["printer_profile"] = "ignis-profile.json"
    data["constraints"] = {
        "interface_standard": "IGNIS-70 (see ignis_lock.py and instructions/modular_interfaces.md)",
        "palette": os.environ.get("IGNIS_PALETTE", "gold"),
        "nominal_state": "standing on a table; hanging drops base + interior 0.95 mm",
    }
    manifest.write_text(json.dumps(data, indent=2))
    (output / "ignis-profile.json").write_text(
        (Path(__file__).resolve().parent / "profile.json").read_text()
    )
