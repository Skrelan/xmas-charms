import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

import lib3mf
import numpy as np
import pytest
import trimesh
from test_workflows import cli

from firform import Design, Profile
from firform.geometry import export_3mf, parts
from firform.packaging import package

NS = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}


def read_model(path):
    with ZipFile(path) as archive:
        assert archive.testzip() is None
        return ET.fromstring(archive.read("3D/3dmodel.model"))


def test_3mf_assembly_and_print_files(tmp_path: Path):
    design = Design("fixture")
    transform = trimesh.transformations.translation_matrix([20, 0, 5]).tolist()
    print_transform = trimesh.transformations.translation_matrix([0, 0, 5]).tolist()
    design.add(
        "red",
        trimesh.creation.box([10, 10, 10]),
        color="#ff0000",
        material="PLA",
        transform=transform,
        print_transform=print_transform,
        quantity=2,
    )
    design.add(
        "blue",
        trimesh.creation.box([2, 4, 6]),
        color="#0000ff",
        transform=trimesh.transformations.translation_matrix([-10, 0, 3]).tolist(),
    )
    manifest = design.write(tmp_path / "design")
    output = tmp_path / "assembled.3mf"
    assert cli("export", manifest, "-o", output)[0] == 0
    # Read independently through the 3MF Consortium parser, not just ZIP/XML.
    wrapper = lib3mf.get_wrapper()
    loaded = wrapper.CreateModel()
    loaded.QueryReader("3mf").ReadFromFile(str(output))
    assert loaded.GetUnit() == lib3mf.ModelUnit.MilliMeter
    iterator = loaded.GetBuildItems()
    loaded_names = []
    while iterator.MoveNext():
        loaded_names.append(iterator.GetCurrent().GetObjectResource().GetName())
    assert set(loaded_names) == {"red", "blue"}
    model = read_model(output)
    assert model.attrib["unit"] == "millimeter"
    objects = model.findall(".//m:resources/m:object", NS)
    assert {o.attrib["name"] for o in objects} == {"red", "blue"}
    assert len(model.findall(".//m:build/m:item", NS)) == 2  # quantity is metadata
    colors = {m.attrib["displaycolor"][:7].lower() for m in model.findall(".//m:base", NS)}
    assert colors == {"#ff0000", "#0000ff"}
    red = next(o for o in objects if o.attrib["name"] == "red")
    vertices = red.findall(".//m:vertex", NS)
    xyz = np.array([[float(v.attrib[k]) for k in "xyz"] for v in vertices])
    assert xyz.min(axis=0) == pytest.approx([15, -5, 0])
    assert xyz.max(axis=0) == pytest.approx([25, 5, 10])
    assert (
        cli("export", manifest, "-o", tmp_path / "part.3mf", "--part", "red", "--space", "print")[0]
        == 0
    )
    part = read_model(tmp_path / "part.3mf")
    xyz = np.array([[float(v.attrib[k]) for k in "xyz"] for v in part.findall(".//m:vertex", NS)])
    assert xyz.min(axis=0) == pytest.approx([-5, -5, 0])
    assert cli("export", manifest, "-o", tmp_path / "missing.3mf", "--part", "missing")[0] == 2
    with pytest.raises(FileExistsError):
        export_3mf(parts(manifest), output)
    package(manifest, tmp_path / "package", Profile())
    assert len(list((tmp_path / "package/print").glob("*.3mf"))) == 2
    packaged = read_model(tmp_path / "package/print/red.3mf")
    assert len(packaged.findall(".//m:build/m:item", NS)) == 1
    assert (tmp_path / "package/assembly.3mf").is_file()


def test_3mf_input_reports_unsupported(tmp_path):
    design = Design("fixture")
    design.add("part", trimesh.creation.box())
    manifest = design.write(tmp_path / "design")
    output = tmp_path / "part.3mf"
    export_3mf(parts(manifest), output)
    code, result = cli("inspect", output)
    assert code == 2
    assert "3MF import is not supported" in result["message"]
