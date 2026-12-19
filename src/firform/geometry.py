"""Small adapters; upstream modeling APIs remain directly available."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import trimesh

from .contracts import Assembly, Part, load_assembly, safe_path, write_json


def as_mesh(
    geometry: Any, tolerance: float = 0.05, angular_tolerance: float = 0.1
) -> trimesh.Trimesh:
    if isinstance(geometry, trimesh.Trimesh):
        return geometry.copy()
    if hasattr(geometry, "tessellate"):
        vertices, triangles = geometry.tessellate(tolerance, angular_tolerance)
        return trimesh.Trimesh([tuple(v) for v in vertices], triangles, process=False)
    raise TypeError("expected trimesh.Trimesh or build123d Shape; use upstream APIs to model")


def load_mesh(path: Path) -> trimesh.Trimesh:
    if path.suffix.lower() == ".3mf":
        raise ValueError("3MF import is not supported; use STL or a FirForm assembly manifest")
    if path.suffix.lower() in {".step", ".stp"}:
        from build123d import import_step

        return as_mesh(import_step(str(path)))
    mesh = trimesh.load(path, force="mesh", process=False)
    if not isinstance(mesh, trimesh.Trimesh) or not len(mesh.faces):
        raise ValueError(f"no triangle geometry in {path}")
    # STL stores disconnected facet vertices. Weld identical coordinates only;
    # do not fix winding, delete faces, or heal holes.
    mesh.merge_vertices()
    return mesh


class Design:
    """Author a package from arbitrary upstream geometry. Output must be a new directory."""

    def __init__(self, id: str, revision: str = "1"):
        self.id, self.revision = id, revision
        self._parts: list[tuple[Part, Any]] = []

    def add(self, id: str, geometry: Any, **metadata: Any) -> None:
        part = Part(id=id, geometry=f"parts/{id}.stl", **metadata)
        if any(p.id == id for p, _ in self._parts):
            raise ValueError(f"duplicate part id: {id}")
        self._parts.append((part, geometry))

    def write(self, output: str | Path, tolerance: float = 0.05) -> Path:
        output = Path(output)
        assembly = Assembly(id=self.id, revision=self.revision, parts=[p for p, _ in self._parts])
        # Validate all geometry before creating the output.
        meshes = [as_mesh(g, tolerance) for _, g in self._parts]
        for mesh in meshes:
            if not len(mesh.faces) or not np.isfinite(mesh.vertices).all():
                raise ValueError("cannot export empty geometry or invalid coordinates")
        output.mkdir(parents=True, exist_ok=False)
        (output / "parts").mkdir()
        for (part, geometry), mesh in zip(self._parts, meshes, strict=True):
            mesh.export(output / part.geometry)
            if not isinstance(geometry, trimesh.Trimesh):
                from build123d import export_step

                step = f"parts/{part.id}.step"
                export_step(geometry, str(output / step))
                part.exports["step"] = step
        write_json(output / "assembly.json", assembly.model_dump())
        return output / "assembly.json"


def parts(path: Path, space: str = "assembly") -> list[tuple[Part, trimesh.Trimesh]]:
    if path.suffix.lower() != ".json":
        return [(Part(id=path.stem, geometry=path.name), load_mesh(path))]
    assembly = load_assembly(path)
    result = []
    for part in assembly.parts:
        mesh = load_mesh(safe_path(path.parent, part.geometry))
        mesh.apply_transform(part.print_transform if space == "print" else part.transform)
        result.append((part, mesh))
    return result


def scene(path: Path, explode: float = 0) -> trimesh.Scene:
    items = parts(path)
    center = np.mean([mesh.bounds.mean(axis=0) for _, mesh in items], axis=0)
    result = trimesh.Scene()
    result.units = "mm"
    for index, (part, mesh) in enumerate(items):
        if not part.visible:
            continue
        direction = mesh.bounds.mean(axis=0) - center
        if np.linalg.norm(direction) < 1e-8:
            direction = np.eye(3)[index % 3]
        mesh.apply_translation(direction / np.linalg.norm(direction) * explode)
        mesh.visual.face_colors = list(bytes.fromhex(part.color[1:])) + (
            [255] if len(part.color) == 7 else []
        )
        result.add_geometry(mesh, node_name=part.id, geom_name=part.id)
    return result


def export_glb(path: Path, output: Path, explode: float = 0) -> None:
    model = scene(path, explode)
    # glTF is meters, Y-up. Convert from canonical mm Z-up at the boundary.
    model.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
    model.apply_scale(0.001)
    with output.open("xb") as stream:
        stream.write(model.export(file_type="glb"))


def export_3mf(items: list[tuple[Part, trimesh.Trimesh]], output: Path) -> None:
    """Write named, colored mesh objects in millimeters using lib3mf.

    Meshes must already be in the desired coordinate space. Quantity represents
    print copies in the manifest and is not expanded into overlapping build items.
    """
    import lib3mf

    if not items:
        raise ValueError("no parts selected for 3MF export")
    wrapper = lib3mf.get_wrapper()
    model = wrapper.CreateModel()
    model.SetUnit(lib3mf.ModelUnit.MilliMeter)
    materials = model.AddBaseMaterialGroup()
    for part, mesh in items:
        if not len(mesh.faces) or not np.isfinite(mesh.vertices).all():
            raise ValueError(f"part {part.id} has empty geometry or nonfinite coordinates")
        obj = model.AddMeshObject()
        obj.SetName(part.id)
        vertices = []
        for vertex in mesh.vertices:
            position = lib3mf.Position()
            position.Coordinates[:] = vertex.tolist()
            vertices.append(position)
        triangles = []
        for face in mesh.faces:
            triangle = lib3mf.Triangle()
            triangle.Indices[:] = face.tolist()
            triangles.append(triangle)
        obj.SetGeometry(vertices, triangles)
        rgba = list(bytes.fromhex(part.color[1:]))
        if len(rgba) == 3:
            rgba.append(255)
        material_index = materials.AddMaterial(part.material, wrapper.RGBAToColor(*rgba))
        obj.SetObjectLevelProperty(materials.GetResourceID(), material_index)
        model.AddBuildItem(obj, wrapper.GetIdentityTransform())
    data = model.QueryWriter("3mf").WriteToBuffer()
    with output.open("xb") as stream:
        stream.write(bytes(data))
