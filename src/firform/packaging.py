"""Manufacturing packages preserve local geometry and separate print transforms."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from .contracts import Profile, load_assembly, safe_path, write_json
from .geometry import export_3mf, export_glb, parts
from .inspection import collision, inspect
from .manufacturing import analyze
from .visualization import render, viewer


def package(path: Path, output: Path, profile: Profile) -> dict:
    path, output = path.resolve(), output.resolve()
    assembly = load_assembly(path)
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".firform-package-", dir=output.parent) as temporary:
        stage = Path(temporary) / "package"
        stage.mkdir()
        # Copy only declared artifacts; never recursively include unrelated user files.
        for part in assembly.parts:
            for relative in [part.geometry, part.source, *part.exports.values()]:
                if relative:
                    src, dst = safe_path(path.parent, relative), safe_path(stage, relative)
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    if not dst.exists():
                        shutil.copy2(src, dst)
        if assembly.printer_profile:
            relative = assembly.printer_profile
            dst = safe_path(stage, relative)
            dst.parent.mkdir(parents=True, exist_ok=True)
            if not dst.exists():
                shutil.copy2(safe_path(path.parent, relative), dst)
        if (path.parent / "design.py").is_file() and not (stage / "design.py").exists():
            shutil.copy2(path.parent / "design.py", stage / "design.py")
        validation = inspect(path, validation_only=True)
        assembly.validation_status = "geometry_checked" if validation["valid"] else "failed"
        write_json(stage / "assembly.json", assembly.model_dump())
        write_json(stage / "validation.json", validation)
        write_json(stage / "manufacturing.json", analyze(path, profile))
        write_json(stage / "collisions.json", collision(path))
        write_json(stage / "profile.json", profile.model_dump())
        (stage / "print").mkdir()
        for part, mesh in parts(path, "print"):
            mesh.export(stage / "print" / f"{part.id}.stl")
            export_3mf([(part, mesh)], stage / "print" / f"{part.id}.3mf")
        export_3mf(parts(path), stage / "assembly.3mf")
        export_glb(path, stage / "assembly.glb")
        render(path, stage / "previews" / "assembled.png", size=512, dimensions=True)
        render(path, stage / "previews" / "exploded.png", size=512, explode=10)
        render(path, stage / "previews" / "orthographic.png", view="contact", size=320)
        viewer(path, stage / "viewer.html")
        instructions = [
            f"# {assembly.id} · revision {assembly.revision}",
            "",
            "Units: mm. Print each part from either STL or 3MF in print/; STL is unitless.",
            "Print-space transforms are baked into print/ files; do not apply them twice.",
            "assembly.3mf is an assembled preview; parts may overlap on the build plate.",
            "parts/ preserves part-local geometry. assembly.json preserves placements.",
            "",
        ]
        for part in assembly.parts:
            instructions.append(
                f"- {part.id}: {part.quantity} copy/copies, {part.material}, color {part.color}"
            )
        if assembly.assembly_sequence:
            instructions += [
                "",
                "Supplied assembly order: " + ", ".join(assembly.assembly_sequence),
            ]
        instructions += [
            "",
            "Review validation.json, collisions.json and manufacturing.json before slicing.",
            "Geometry checks do not certify printability, assembly, cleaning or durability.",
            "Mass assumes solid material. Physical tests remain required.",
            "No printer submission was performed. Source Python must be trusted before running.",
        ]
        (stage / "instructions.md").write_text("\n".join(instructions) + "\n")
        load_assembly(stage / "assembly.json")
        inspect(stage / "assembly.json", validation_only=True)
        stage.rename(output)
    return {
        "schema_version": "1.0",
        "output": str(output),
        "geometry_valid": validation["valid"],
        "physical_acceptance": "unverified",
    }
