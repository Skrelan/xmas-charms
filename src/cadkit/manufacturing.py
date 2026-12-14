"""Profile-based, explicitly limited FDM analysis."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import trimesh

from .contracts import Profile, load_assembly
from .geometry import parts
from .inspection import inspect_mesh

UNSUPPORTED = [
    "minimum_wall_thickness",
    "thin_feature_detection",
    "bridging",
    "trapped_support",
    "cleaning_accessibility",
    "drop_durability",
    "print_duration",
    "assembly_motion",
]


def overhang(mesh: trimesh.Trimesh, angle: float) -> float:
    floor = mesh.bounds[0, 2]
    # Angle from vertical wall toward horizontal underside; bed-contact faces excluded.
    selected = (mesh.face_normals[:, 2] < -np.sin(np.radians(angle))) & (
        mesh.triangles[:, :, 2].max(axis=1) > floor + 1e-5
    )
    return float(mesh.area_faces[selected].sum())


def analyze(path: Path, profile: Profile) -> dict:
    reports, total = {}, 0.0
    unknown_mass = False
    items = parts(path, "print")
    manifest = load_assembly(path) if path.suffix == ".json" else None
    warnings = []
    quantity = sum(p.quantity for p, _ in items)
    if profile.max_parts and quantity > profile.max_parts:
        warnings.append("part quantity exceeds profile max_parts")
    if profile.max_colors and len({p.color for p, _ in items}) > profile.max_colors:
        warnings.append("color count exceeds profile max_colors")
    if manifest:
        for connection in manifest.connections:
            if connection.method == "adhesive" and not profile.adhesives_allowed:
                warnings.append("adhesive connection conflicts with profile")
            if (
                profile.allowed_joining_methods
                and connection.method not in profile.allowed_joining_methods
            ):
                warnings.append(f"joining method outside profile: {connection.method}")
    for part, mesh in items:
        measurement = inspect_mesh(mesh)
        valid = measurement["validation"]["valid"]
        volume = measurement.get("volume_mm3") if valid else None
        mass = volume * profile.density_g_cm3 / 1000 if volume is not None else None
        if mass is not None:
            total += mass * part.quantity
        else:
            unknown_mass = True
        fits = bool(np.all(mesh.extents <= np.asarray(profile.build_volume_mm) + 1e-6))
        reports[part.id] = {
            "build_volume_fits_after_translation": fits,
            "solid_material_mass_g_estimate": mass,
            "material_matches_profile": part.material == profile.material,
            "quantity": part.quantity,
            "overhang_area_mm2_estimate": overhang(mesh, profile.overhang_angle_deg)
            if valid
            else None,
            "warnings": ([] if fits else ["exceeds build volume"])
            + ([] if valid else ["invalid geometry; mass and overhang unavailable"]),
        }
    if profile.max_dimensions_mm:
        assembly_meshes = [m for _, m in parts(path)]
        bounds = np.array([m.bounds for m in assembly_meshes])
        extents = bounds[:, 1].max(axis=0) - bounds[:, 0].min(axis=0)
        if np.any(extents > np.asarray(profile.max_dimensions_mm)):
            warnings.append("assembled dimensions exceed profile")
    if profile.max_weight_g and not unknown_mass and total > profile.max_weight_g:
        warnings.append("solid material mass estimate exceeds profile max_weight_g")
    return {
        "schema_version": "1.0",
        "profile": profile.model_dump(),
        "parts": reports,
        "total_solid_mass_g_estimate": None if unknown_mass else total,
        "warnings": warnings,
        "unsupported": UNSUPPORTED,
        "assumptions": [
            "profile density, uniform solid fill; no infill, supports or purge model",
            "overhang from downward face normals excluding bed-contact faces",
            "overhang area is not support volume or slicer output",
            "build fit uses print-space axis-aligned bounds after translation",
            "quantities are print copies, not additional assembly instances",
            "durability and cleaning targets require physical acceptance tests",
        ],
    }


def orient(path: Path, profile: Profile) -> dict:
    reports = {}
    candidates = [
        (0, [1, 0, 0]),
        (90, [1, 0, 0]),
        (180, [1, 0, 0]),
        (270, [1, 0, 0]),
        (90, [0, 1, 0]),
        (270, [0, 1, 0]),
    ]
    for part, mesh in parts(path, "print"):
        options = []
        for angle, axis in candidates:
            transform = trimesh.transformations.rotation_matrix(np.radians(angle), axis)
            rotated = mesh.copy()
            rotated.apply_transform(transform)
            transform[:3, 3] = -rotated.bounds[0]
            options.append(
                {
                    "additional_print_transform": transform.tolist(),
                    "fits": bool(np.all(rotated.extents <= profile.build_volume_mm)),
                    "overhang_area_mm2_estimate": overhang(rotated, profile.overhang_angle_deg),
                    "height_mm": float(rotated.extents[2]),
                }
            )
        reports[part.id] = sorted(
            options, key=lambda o: (not o["fits"], o["overhang_area_mm2_estimate"], o["height_mm"])
        )
    return {
        "schema_version": "1.0",
        "profile": profile.id,
        "parts": reports,
        "limitations": ["six axis orientations only; support and stability not simulated"],
    }


def layout(path: Path, profile: Profile, gap: float = 5) -> dict:
    x = y = row_height = 0.0
    placements = []
    width, depth, height = profile.build_volume_mm
    for part, mesh in parts(path, "print"):
        w, d, h = mesh.extents
        if w > width or d > depth or h > height:
            raise ValueError(f"part {part.id} exceeds build volume")
        for copy in range(part.quantity):
            if x + w > width:
                x, y, row_height = 0.0, y + row_height + gap, 0.0
            if y + d > depth:
                raise ValueError(
                    "parts do not fit one plate with this shelf layout; use multiple batches"
                )
            translation = np.array([x, y, 0]) - mesh.bounds[0]
            matrix = np.asarray(part.print_transform).copy()
            matrix[:3, 3] += translation
            placements.append(
                {"part": part.id, "copy": copy + 1, "print_transform": matrix.tolist()}
            )
            x += w + gap
            row_height = max(row_height, d)
    return {
        "schema_version": "1.0",
        "profile": profile.id,
        "gap_mm": gap,
        "placements": placements,
        "method": "axis-aligned shelf packing; no rotation or brim allowance",
    }
