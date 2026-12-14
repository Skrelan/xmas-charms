import json
import subprocess
import sys
from pathlib import Path

import pytest
import trimesh
from PIL import Image

from firform import Design, Profile
from firform.execution import build
from firform.geometry import load_mesh
from firform.inspection import inspect
from firform.packaging import package
from firform.visualization import render, section, viewer

ROOT = Path(__file__).resolve().parents[1]


def cli(*arguments):
    result = subprocess.run(
        [sys.executable, "-c", "from firform.cli import main; main()", *map(str, arguments)],
        capture_output=True,
        text=True,
        timeout=120,
    )
    return result.returncode, json.loads(result.stdout)


@pytest.mark.parametrize("example", ["solid", "mathematical_mesh", "assembly"])
def test_build_workflow(tmp_path, example):
    if example == "solid":
        pytest.importorskip("build123d")
    report = build(ROOT / "examples" / f"{example}.py", tmp_path / example)
    path = Path(report["assembly"])
    assert inspect(path, True)["valid"]
    render(path, tmp_path / f"{example}.png", size=128)
    assert Image.open(tmp_path / f"{example}.png").size == (128, 128)
    if example == "solid":
        mesh = load_mesh(path.parent / "parts/plate.stl")
        assert mesh.extents == pytest.approx([30, 20, 8])
        assert (path.parent / "parts/plate.step").stat().st_size > 100
        assert load_mesh(path.parent / "parts/plate.step").volume == pytest.approx(
            mesh.volume, rel=0.01
        )
    if example == "assembly":
        packaged = package(path, tmp_path / "package", Profile())
        assert packaged["geometry_valid"]
        assert inspect(tmp_path / "package/assembly.json", True)["valid"]
        assert len(list((tmp_path / "package/print").glob("*.stl"))) == 3
        assert all(
            m.bounds[0, 2] == pytest.approx(0)
            for m in map(load_mesh, (tmp_path / "package/print").glob("*.stl"))
        )
        assert (tmp_path / "package/design.py").is_file()
        assert trimesh.load(tmp_path / "package/assembly.glb").geometry.keys() == {
            "base",
            "column",
            "cap",
        }
        assert Image.open(tmp_path / "package/previews/orthographic.png").size == (960, 640)
        with pytest.raises(FileExistsError):
            package(path, tmp_path / "package", Profile())


def test_execution_failures(tmp_path):
    for code, exception, message in [
        ("raise RuntimeError('useful failure')", RuntimeError, "useful failure"),
        ("x = 2", RuntimeError, "must define build"),
        ("import time\ndef build(output): time.sleep(10)", TimeoutError, "exceeded"),
        ("def build(output): output.mkdir()", FileNotFoundError, "assembly.json"),
    ]:
        script = tmp_path / "design.py"
        script.write_text(code)
        with pytest.raises(exception, match=message):
            build(script, tmp_path / "output", timeout=0.5 if exception is TimeoutError else 10)
        assert not (tmp_path / "output").exists()


def test_render_section_and_viewer(tmp_path):
    design = Design("cube")
    design.add("cube", trimesh.creation.box([10, 10, 10]), color="#ff000080")
    path = design.write(tmp_path / "cube")
    render(path, tmp_path / "contact.png", view="contact", size=128, dimensions=True)
    assert Image.open(tmp_path / "contact.png").size == (384, 256)
    render(path, tmp_path / "explode.png", size=128, explode=10, wireframe=True, camera=(20, 30))
    report = section(path, tmp_path / "section.png", [0, 0, 0], [0, 0, 1])
    assert report["polylines"] == 1
    viewer(path, tmp_path / "viewer.html")
    html = (tmp_path / "viewer.html").read_text()
    assert "__MODEL_DATA__" not in html
    assert "https://" not in html
    with pytest.raises(ValueError):
        section(path, tmp_path / "bad.png", [0, 0, 0], [0, 0, 0])


def test_cli(tmp_path):
    assert cli("doctor")[0] == 0
    assert cli("schema", "assembly")[1]["properties"]["units"]["const"] == "mm"
    assert cli("validate", tmp_path / "missing.stl")[0] == 2
    design = Design("cube")
    design.add("cube", trimesh.creation.box([10, 10, 10]))
    path = design.write(tmp_path / "cube")
    assert cli("validate", path)[0] == 0
    assert cli("assembly", "validate", path)[1]["manifest_valid"]
    assert cli("export", path, "-o", tmp_path / "cube.stl")[0] == 0
    assert cli("export", path, "-o", tmp_path / "cube.stl")[0] == 2
    assert cli("export", path, "-o", tmp_path / "cube.3mf")[0] == 2
    assert (
        cli(
            "slice",
            tmp_path / "cube.stl",
            "-o",
            tmp_path / "x.gcode",
            "--config",
            tmp_path / "missing.ini",
            "--engine",
            "no-such-slicer",
        )[0]
        == 3
    )
    assert cli("render", path, "-o", tmp_path / "bad.png", "--size", 10000)[0] == 2


def test_invalid_validation_exit(tmp_path):
    mesh = trimesh.creation.box()
    mesh.update_faces(range(10))
    mesh.export(tmp_path / "open.stl")
    code, report = cli("validate", tmp_path / "open.stl")
    assert code == 1
    assert not report["valid"]


def test_viewer_rotation_group(tmp_path):
    design = Design("rotor")
    for name in ["axle", "base"]:
        design.add(name, trimesh.creation.box([2, 2, 2]))
    path = design.write(tmp_path / "rotor")
    out = tmp_path / "turn.html"
    viewer(path, out, rotate_z=("axle",))
    model = json.loads(out.read_text().split("const model=")[1].split(";")[0])
    assert [part["id"] for part in model if part["rotates"]] == ["axle"]
    with pytest.raises(ValueError, match="unknown rotating part"):
        viewer(path, tmp_path / "invalid.html", rotate_z=("missing",))
