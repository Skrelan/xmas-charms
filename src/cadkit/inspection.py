"""Deterministic triangle mesh measurements and narrowly scoped checks."""

from __future__ import annotations

from itertools import combinations
from pathlib import Path

import numpy as np
import trimesh

from .contracts import load_assembly
from .geometry import parts


def validate_mesh(mesh: trimesh.Trimesh) -> dict:
    finite = bool(np.isfinite(mesh.vertices).all())
    if not finite:
        return {"valid": False, "finite_coordinates": False, "errors": ["nonfinite coordinates"]}
    if not len(mesh.faces):
        return {"valid": False, "finite_coordinates": True, "errors": ["empty mesh"]}
    counts = np.bincount(mesh.edges_unique_inverse)
    degenerate = int(np.count_nonzero(mesh.area_faces <= 1e-12))
    duplicate = len(mesh.faces) - len(np.unique(np.sort(mesh.faces, axis=1), axis=0))
    watertight = bool(mesh.is_watertight)
    winding = bool(mesh.is_winding_consistent)
    positive = bool(mesh.volume > 0)
    return {
        "valid": watertight and winding and positive and degenerate == 0 and duplicate == 0,
        "finite_coordinates": finite,
        "watertight": watertight,
        "edge_manifold": bool(np.all(counts == 2)),
        "boundary_edges": int(np.count_nonzero(counts == 1)),
        "nonmanifold_edges": int(np.count_nonzero(counts > 2)),
        "consistent_winding": winding,
        "positive_signed_volume": positive,
        "degenerate_faces": degenerate,
        "duplicate_faces": int(duplicate),
        "unsupported": [
            "self_intersection",
            "vertex_manifoldness",
            "structural_safety",
            "printability",
        ],
    }


def inspect_mesh(mesh: trimesh.Trimesh) -> dict:
    checks = validate_mesh(mesh)
    if not checks["finite_coordinates"] or not len(mesh.faces):
        return {"vertices": len(mesh.vertices), "faces": len(mesh.faces), "validation": checks}
    solid = checks.get("watertight") and checks.get("consistent_winding")
    return {
        "units": "mm",
        "bounds_mm": mesh.bounds.tolist(),
        "dimensions_mm": mesh.extents.tolist(),
        "vertices": len(mesh.vertices),
        "faces": len(mesh.faces),
        "components": len(
            trimesh.graph.connected_components(
                mesh.face_adjacency, nodes=np.arange(len(mesh.faces)), engine="scipy"
            )
        ),
        "area_mm2": float(mesh.area),
        "volume_mm3": float(abs(mesh.volume)) if solid else None,
        "center_of_mass_mm": mesh.center_mass.tolist() if solid else None,
        "assumptions": [
            "uniform density for center of mass",
            "volume from oriented mesh triangles",
        ],
        "validation": checks,
    }


def inspect(path: Path, validation_only: bool = False) -> dict:
    reports = {
        p.id: validate_mesh(m) if validation_only else inspect_mesh(m) for p, m in parts(path)
    }
    valid = all(
        r["valid"] if validation_only else r["validation"]["valid"] for r in reports.values()
    )
    return {"schema_version": "1.0", "valid": valid, "parts": reports}


def collision(path: Path, tolerance_mm3: float = 1e-6) -> dict:
    items = parts(path)
    intentional = set()
    if path.suffix == ".json":
        intentional = {
            frozenset(c.parts)
            for c in load_assembly(path).connections
            if c.intentional_intersection
        }
    reports = []
    for (pa, a), (pb, b) in combinations(items, 2):
        record = {"parts": [pa.id, pb.id], "intentional": frozenset((pa.id, pb.id)) in intentional}
        if not validate_mesh(a)["valid"] or not validate_mesh(b)["valid"]:
            record.update(
                status="unsupported", reason="Boolean collision requires valid closed volumes"
            )
        elif np.any(np.minimum(a.bounds[1], b.bounds[1]) < np.maximum(a.bounds[0], b.bounds[0])):
            record.update(status="verified", intersects=False, intersection_mm3=0.0)
        else:
            overlap = trimesh.boolean.intersection([a, b], engine="manifold")
            volume = float(abs(overlap.volume))
            record.update(
                status="verified", intersects=volume > tolerance_mm3, intersection_mm3=volume
            )
        reports.append(record)
    return {
        "schema_version": "1.0",
        "tolerance_mm3": tolerance_mm3,
        "pairs": reports,
        "limitations": [
            "volume intersections only; touching surfaces are not collisions",
            "Manifold uses finite precision",
            "assembly sequence unverified",
        ],
    }


def clearance(path: Path) -> dict:
    reports = []
    for (pa, a), (pb, b) in combinations(parts(path), 2):
        # Deterministic sample-to-triangle distances. Not an exact surface minimum:
        # an edge-edge minimum can fall between samples.
        samples_a = np.vstack([a.vertices, a.triangles_center])
        samples_b = np.vstack([b.vertices, b.triangles_center])
        _, da, _ = trimesh.proximity.closest_point(b, samples_a)
        _, db, _ = trimesh.proximity.closest_point(a, samples_b)
        reports.append(
            {
                "parts": [pa.id, pb.id],
                "sampled_surface_distance_mm": float(min(da.min(), db.min())),
                "status": "estimate",
                "is_minimum_clearance_guarantee": False,
            }
        )
    return {
        "schema_version": "1.0",
        "pairs": reports,
        "method": "vertices and face centroids to nearest triangles, both directions",
        "limitations": [
            "upper bound on surface distance; may miss edge-edge minima",
            "containment and penetration require collision command",
            "does not certify specified mating clearances",
        ],
    }
