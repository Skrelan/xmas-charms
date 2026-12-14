from pathlib import Path

import numpy as np
import pytest
import trimesh
from pydantic import ValidationError

from firform import Assembly, Design, Part, Profile, as_mesh
from firform.contracts import load_assembly, safe_path, write_json
from firform.geometry import export_glb, load_mesh, parts
from firform.inspection import clearance, collision, inspect_mesh, validate_mesh
from firform.manufacturing import analyze, layout, orient


def fixture(tmp_path: Path, separation: float = 15) -> Path:
    design = Design("fixture")
    design.add("a", trimesh.creation.box([10, 10, 10]))
    transform = np.eye(4)
    transform[0, 3] = separation
    design.add(
        "b",
        trimesh.creation.box([10, 10, 10]),
        transform=transform.tolist(),
        print_transform=trimesh.transformations.translation_matrix([0, 0, 5]).tolist(),
    )
    return design.write(tmp_path / "design")


def test_cube_measurements():
    report = inspect_mesh(trimesh.creation.box([10, 20, 30]))
    assert report["dimensions_mm"] == pytest.approx([10, 20, 30])
    assert report["volume_mm3"] == pytest.approx(6000)
    assert report["area_mm2"] == pytest.approx(2200)
    assert report["components"] == 1
    assert report["validation"]["valid"]


def test_sphere_and_components():
    sphere = trimesh.creation.icosphere(subdivisions=3, radius=5)
    assert sphere.extents == pytest.approx([10, 10, 10])
    assert sphere.volume == pytest.approx(4 / 3 * np.pi * 125, rel=0.01)
    other = sphere.copy()
    other.apply_translation([20, 0, 0])
    assert inspect_mesh(trimesh.util.concatenate([sphere, other]))["components"] == 2


def test_invalid_meshes():
    cube = trimesh.creation.box()
    cube.update_faces(np.arange(len(cube.faces) - 1))
    assert not validate_mesh(cube)["watertight"]
    assert inspect_mesh(cube)["volume_mm3"] is None
    invalid = trimesh.Trimesh([[np.nan, 0, 0], [1, 0, 0], [0, 1, 0]], [[0, 1, 2]], process=False)
    assert not validate_mesh(invalid)["finite_coordinates"]
    degenerate = trimesh.Trimesh([[0, 0, 0], [1, 0, 0], [2, 0, 0]], [[0, 1, 2]], process=False)
    assert validate_mesh(degenerate)["degenerate_faces"] == 1
    duplicate = trimesh.creation.box()
    duplicate.faces = np.vstack([duplicate.faces, duplicate.faces[0]])
    assert validate_mesh(duplicate)["duplicate_faces"] == 1


def test_schema_and_paths(tmp_path):
    with pytest.raises(ValidationError):
        Assembly(id="bad", units="cm", parts=[Part(id="ok", geometry="x.stl")])
    with pytest.raises(ValidationError):
        Assembly(id="bad", parts=[Part(id="a", geometry="a"), Part(id="a", geometry="b")])
    with pytest.raises(ValidationError):
        Part(id="../escape", geometry="a")
    with pytest.raises(ValidationError):
        Part(id="scaled", geometry="a", transform=np.diag([2, 2, 2, 1]).tolist())
    with pytest.raises(ValidationError):
        Profile(nozzle_mm=0)
    with pytest.raises(ValueError):
        safe_path(tmp_path, "../escape")
    (tmp_path / "link").symlink_to(tmp_path.parent)
    with pytest.raises(ValueError):
        safe_path(tmp_path, "link/escape")
    path = tmp_path / "bad.json"
    write_json(path, Assembly(id="bad", parts=[Part(id="a", geometry="../x")]).model_dump())
    with pytest.raises(ValueError):
        load_assembly(path)


def test_roundtrip_transforms_and_glb(tmp_path):
    path = fixture(tmp_path)
    local = load_mesh(path.parent / "parts/a.stl")
    assert validate_mesh(local)["valid"]
    assert local.volume == pytest.approx(1000)
    items = parts(path)
    assert items[1][1].bounds.mean(axis=0) == pytest.approx([15, 0, 0])
    print_items = parts(path, "print")
    assert print_items[1][1].bounds[0, 2] == pytest.approx(0)
    output = tmp_path / "assembly.glb"
    export_glb(path, output)
    model = trimesh.load(output)
    assert set(model.geometry) == {"a", "b"}
    assert model.extents == pytest.approx([0.025, 0.010, 0.010], rel=1e-5)
    with pytest.raises(FileExistsError):
        export_glb(path, output)


@pytest.mark.parametrize("distance,expected", [(15, False), (5, True), (10, False)])
def test_collisions(tmp_path, distance, expected):
    report = collision(fixture(tmp_path, distance))
    assert report["pairs"][0]["intersects"] is expected
    assert report["pairs"][0]["intersection_mm3"] == pytest.approx(500 if expected else 0)


def test_clearance(tmp_path):
    report = clearance(fixture(tmp_path))
    assert report["pairs"][0]["sampled_surface_distance_mm"] == pytest.approx(5)
    assert not report["pairs"][0]["is_minimum_clearance_guarantee"]


def test_manufacturing(tmp_path):
    path = fixture(tmp_path)
    report = analyze(path, Profile(build_volume_mm=(9, 9, 9), max_weight_g=1))
    assert not report["parts"]["a"]["build_volume_fits_after_translation"]
    assert report["total_solid_mass_g_estimate"] == pytest.approx(2.48)
    assert "minimum_wall_thickness" in report["unsupported"]
    assert report["warnings"]
    options = orient(path, Profile())
    assert len(options["parts"]["a"]) == 6
    assert options["parts"]["a"][0]["overhang_area_mm2_estimate"] == pytest.approx(0)
    packed = layout(path, Profile(build_volume_mm=(25, 10, 10)), gap=5)
    positions = [np.array(p["print_transform"])[:3, 3] for p in packed["placements"]]
    assert positions[1][0] - positions[0][0] == pytest.approx(15)
    with pytest.raises(ValueError):
        layout(path, Profile(build_volume_mm=(10, 10, 10)), gap=5)


def test_overhang_fixture(tmp_path):
    # Floating underside above the base is flagged; bed-contact base is excluded.
    base = trimesh.creation.box([2, 2, 10])
    base.apply_translation([0, 0, 5])
    cap = trimesh.creation.box([20, 20, 2])
    cap.apply_translation([0, 0, 11])
    mesh = trimesh.boolean.union([base, cap], engine="manifold")
    design = Design("overhang")
    design.add("t", mesh)
    path = design.write(tmp_path / "overhang")
    assert analyze(path, Profile())["parts"]["t"]["overhang_area_mm2_estimate"] == pytest.approx(
        396
    )


def test_design_protects_outputs(tmp_path):
    design = Design("empty")
    with pytest.raises(ValidationError):
        design.write(tmp_path / "empty")
    design.add("a", trimesh.creation.box())
    with pytest.raises(ValueError):
        design.add("a", trimesh.creation.box())
    design.write(tmp_path / "new")
    with pytest.raises(FileExistsError):
        design.write(tmp_path / "new")
    with pytest.raises(TypeError):
        as_mesh(object())
