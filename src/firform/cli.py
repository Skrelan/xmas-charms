"""Unified JSON CLI. stdout is one JSON document; exit codes are stable."""

from __future__ import annotations

import argparse
import importlib.metadata
import importlib.util
import json
import math
import platform
import shutil
import sys
import webbrowser
from pathlib import Path

import numpy as np

from .contracts import Assembly, Profile, load_assembly, safe_path
from .execution import build, run_process
from .geometry import export_3mf, export_glb, parts
from .inspection import clearance, collision, inspect
from .manufacturing import analyze, layout, orient


def positive(text: str) -> float:
    value = float(text)
    if not math.isfinite(value) or value <= 0:
        raise argparse.ArgumentTypeError("must be finite and positive")
    return value


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="firform", description=__doc__)
    commands = root.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor")
    schema = commands.add_parser("schema")
    schema.add_argument("kind", choices=["assembly", "profile"])
    builder = commands.add_parser("build", help="Execute trusted Python; NOT a sandbox")
    builder.add_argument("script", type=Path)
    builder.add_argument("-o", "--output", type=Path, required=True)
    builder.add_argument("--timeout", type=positive, default=120)
    for name in [
        "inspect",
        "validate",
        "collision",
        "clearance",
        "analyze",
        "orient",
        "layout",
        "render",
        "explode",
        "view",
        "section",
        "export",
        "package",
        "slice",
    ]:
        command = commands.add_parser(name)
        command.add_argument("input", type=Path)
        if name in {"render", "explode", "view", "section", "export", "package", "slice"}:
            command.add_argument("-o", "--output", type=Path, required=True)
        if name in {"analyze", "orient", "layout", "package"}:
            command.add_argument("--profile", type=Path)
        if name == "layout":
            command.add_argument("--gap", type=positive, default=5)
        if name in {"render", "explode"}:
            command.add_argument(
                "--view",
                choices=[
                    "front",
                    "rear",
                    "left",
                    "right",
                    "top",
                    "bottom",
                    "iso",
                    "perspective",
                    "contact",
                ],
                default="iso",
            )
            command.add_argument("--size", type=int, default=768, help="pixels per view, 64..4096")
            command.add_argument("--distance", type=positive, default=10)
            command.add_argument("--wireframe", action="store_true")
            command.add_argument("--dimensions", action="store_true")
            command.add_argument("--camera", nargs=2, type=float, metavar=("ELEVATION", "AZIMUTH"))
        if name == "view":
            command.add_argument(
                "--open", action="store_true", help="Open the generated offline HTML"
            )
        if name == "section":
            command.add_argument("--origin", type=float, nargs=3, default=[0, 0, 0])
            command.add_argument("--normal", type=float, nargs=3, default=[0, 0, 1])
        if name == "export":
            command.add_argument("--part", help="Part id required for multi-part STL/STEP exports")
            command.add_argument("--space", choices=["local", "assembly", "print"], default=None)
        if name == "slice":
            command.add_argument(
                "--engine", default="prusa-slicer", help="PrusaSlicer CLI executable"
            )
            command.add_argument(
                "--config", type=Path, required=True, help="Real PrusaSlicer INI config"
            )
            command.add_argument("--timeout", type=positive, default=300)
    assembly = commands.add_parser("assembly")
    assembly.add_argument("action", choices=["inspect", "validate"])
    assembly.add_argument("input", type=Path)
    return root


def doctor() -> dict:
    engines = {}
    for module, package in [
        ("numpy", "numpy"),
        ("trimesh", "trimesh"),
        ("matplotlib", "matplotlib"),
        ("manifold3d", "manifold3d"),
        ("build123d", "build123d"),
        ("rtree", "rtree"),
    ]:
        installed = importlib.util.find_spec(module) is not None
        engines[module] = {
            "installed": installed,
            "version": importlib.metadata.version(package) if installed else None,
        }
    return {
        "schema_version": "1.0",
        "python": platform.python_version(),
        "platform": platform.platform(),
        "architecture": platform.machine(),
        "engines": engines,
        "slicers": {
            name: shutil.which(name) for name in ["prusa-slicer", "PrusaSlicer", "CuraEngine"]
        },
        "capabilities": {
            "mesh": True,
            "solid": engines["build123d"]["installed"],
            "headless_render": True,
            "offline_viewer": True,
        },
        "note": "installed versions are detected; doctor does not certify engine health",
    }


def export(args: argparse.Namespace) -> dict:
    suffix = args.output.suffix.lower()
    if args.output.exists():
        raise FileExistsError(args.output)
    if suffix == ".glb":
        if args.space not in (None, "local") or args.part:
            raise ValueError("GLB exports the entire assembly; omit --space and --part")
        export_glb(args.input, args.output)
    elif suffix == ".3mf":
        # The manifest's default is an assembled view; single parts default local.
        space = args.space or ("local" if args.part else "assembly")
        items = parts(args.input, "print" if space == "print" else "assembly")
        if args.part:
            items = [(part, mesh) for part, mesh in items if part.id == args.part]
            if not items:
                raise ValueError(f"unknown part: {args.part}")
        if space == "local":
            for part, mesh in items:
                mesh.apply_transform(np.linalg.inv(part.transform))
        export_3mf(items, args.output)
    elif suffix == ".stl":
        space = "print" if args.space == "print" else "assembly"
        items = parts(args.input, space)
        if args.part:
            items = [(p, m) for p, m in items if p.id == args.part]
        if len(items) != 1:
            raise ValueError(
                "select exactly one part with --part; use package for independent part exports"
            )
        part, mesh = items[0]
        if args.space in (None, "local"):
            mesh.apply_transform(np.linalg.inv(part.transform))
        with args.output.open("xb") as stream:
            stream.write(mesh.export(file_type="stl"))
    elif suffix in {".step", ".stp"}:
        if args.space not in (None, "local"):
            raise ValueError("STEP export preserves source CAD in local space; omit --space")
        assembly = load_assembly(args.input)
        selected = [p for p in assembly.parts if not args.part or p.id == args.part]
        if len(selected) != 1 or "step" not in selected[0].exports:
            raise ValueError(
                "select one CAD part with a preserved STEP export; mesh-to-solid is unsupported"
            )
        with args.output.open("xb") as stream:
            stream.write(safe_path(args.input.parent, selected[0].exports["step"]).read_bytes())
    else:
        raise ValueError("supported exports: .stl, .3mf, .step/.stp (preserved CAD), .glb")
    return {"schema_version": "1.0", "output": str(args.output), "format": suffix[1:]}


def dispatch(args: argparse.Namespace) -> tuple[dict, int]:
    command = args.command
    if command == "doctor":
        return doctor(), 0
    if command == "schema":
        return (Assembly if args.kind == "assembly" else Profile).model_json_schema(), 0
    if command == "build":
        return build(args.script, args.output, args.timeout), 0
    if command == "assembly":
        assembly = load_assembly(args.input)
        if args.action == "inspect":
            return assembly.model_dump(), 0
        report = inspect(args.input, validation_only=True)
        report["manifest_valid"] = True
        report["unsupported"] = ["mating_constraints", "assembly_sequence_feasibility"]
        return report, 0 if report["valid"] else 1
    if command in {"inspect", "validate"}:
        report = inspect(args.input, validation_only=command == "validate")
        return report, 1 if command == "validate" and not report["valid"] else 0
    if command == "collision":
        report = collision(args.input)
        if any(p["status"] == "unsupported" for p in report["pairs"]):
            return report, 3
        return report, int(
            any(p.get("intersects") and not p["intentional"] for p in report["pairs"])
        )
    if command == "clearance":
        return clearance(args.input), 0
    if command in {"analyze", "orient", "layout", "package"}:
        profile = (
            Profile.model_validate_json(args.profile.read_text()) if args.profile else Profile()
        )
        if command == "analyze":
            return analyze(args.input, profile), 0
        if command == "orient":
            return orient(args.input, profile), 0
        if command == "layout":
            return layout(args.input, profile, args.gap), 0
        from .packaging import package

        report = package(args.input, args.output, profile)
        return report, 0 if report["geometry_valid"] else 1
    if command in {"render", "explode", "view", "section"}:
        from .visualization import render, section, viewer

        if command == "view":
            viewer(args.input, args.output)
            if args.open:
                webbrowser.open(args.output.resolve().as_uri())
        elif command == "section":
            if not np.isfinite([args.origin, args.normal]).all():
                raise ValueError("origin and normal must be finite")
            return section(args.input, args.output, args.origin, args.normal), 0
        else:
            if not 64 <= args.size <= 4096:
                raise ValueError("size must be 64..4096 pixels per view")
            if args.camera and not np.isfinite(args.camera).all():
                raise ValueError("camera angles must be finite")
            render(
                args.input,
                args.output,
                args.view,
                args.size,
                args.distance if command == "explode" else 0,
                args.wireframe,
                tuple(args.camera) if args.camera else None,
                args.dimensions,
            )
        return {"schema_version": "1.0", "output": str(args.output)}, 0
    if command == "export":
        return export(args), 0
    if command == "slice":
        executable = shutil.which(args.engine)
        if executable is None:
            return {"status": "unsupported", "reason": "PrusaSlicer CLI not installed"}, 3
        if args.input.suffix.lower() != ".stl":
            raise ValueError("slice accepts a single print-space STL; export or package first")
        if not args.input.is_file() or not args.config.is_file():
            raise ValueError("input STL and slicer config must exist")
        if args.output.exists():
            raise FileExistsError(args.output)
        result = run_process(
            [
                executable,
                "--load",
                str(args.config.resolve()),
                "--export-gcode",
                "--output",
                str(args.output.resolve()),
                str(args.input.resolve()),
            ],
            args.timeout,
        )
        if not args.output.is_file() or args.output.stat().st_size == 0:
            raise RuntimeError("slicer exited successfully but did not produce G-code")
        return {"status": "slicer_output", "output": str(args.output), **result}, 0
    raise ValueError(f"unknown command: {command}")


def main() -> None:
    args = parser().parse_args()
    try:
        report, code = dispatch(args)
    except ModuleNotFoundError as error:
        report, code = (
            {
                "error": "missing_dependency",
                "message": str(error),
                "hint": "install the documented optional extra, e.g. uv sync --extra cad",
            },
            3,
        )
    except Exception as error:
        report, code = {"error": type(error).__name__, "message": str(error)}, 2
    print(json.dumps(report, allow_nan=False, separators=(",", ":")))
    sys.exit(code)
