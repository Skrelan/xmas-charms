# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

`firform` is a Python 3.12 / uv package (CC0 license — preserve it) for building, inspecting, rendering and packaging 3D designs (including multi-part 3D-print packages). Geometry is in millimeters, right-handed Z-up. `AGENTS.md` has the same ground rules; `docs/development-status.md` must be updated when capabilities or limitations change.

## Commands

```bash
uv sync --locked --extra cad          # install (build123d is in the optional `cad` extra)
uv run firform doctor                  # report available tools
uv run --extra cad pytest             # full tests (required before handoff)
uv run --extra cad pytest tests/test_core.py::test_name   # single test
uv run ruff check .                   # lint (required before handoff)
uv run ruff format --check .          # format check (also run in CI)
```

Try the pipeline: `uv run firform build examples/assembly.py -o build/assembly`, then `inspect`, `validate`, `package build/assembly/assembly.json -o build/manufacturing`. Output directories are never overwritten — use a fresh `-o` path each run.

## Architecture

Flat package in `src/firform/`; modules expose typed functions and `cli.py` is a simple argparse dispatcher (no plugin system). Full detail in `docs/architecture.md`, `docs/tool-contracts.md`, `docs/limitations.md`.

- `contracts.py` — strict Pydantic v2 assembly/profile contracts; JSON schemas exported to `schemas/`, manufacturing profiles live in `profiles/`.
- `geometry.py` — adapts Trimesh meshes and build123d solids. Solids keep STEP alongside STL; arbitrary meshes are never treated as CAD solids.
- `execution.py` / `worker.py` — `firform build` runs a user design script's `build(output)` in a subprocess (arg list, no shell, timeout, bounded log tail). Exports to a staging dir, verifies, then publishes by rename; failed builds publish nothing. This is arbitrary code execution, **not a sandbox**.
- `inspection.py`, `manufacturing.py` — measurements, topology checks, and profile-driven heuristics (build fit, mass, overhang, orientation, layout, collision, sampled clearance).
- `visualization.py` — headless Matplotlib Agg renders plus an offline canvas viewer (`assets/viewer.html`); `packaging.py` composes everything into the print package (per-part STL, previews, viewer, GLB, reports).

Conventions that span files:
- Transforms are row-major 4×4, `p_world = M @ [x,y,z,1]`; scale/reflection rejected. Assembly and print matrices are independent per part. STL is mm/unitless; GLB converts to meters Y-up.
- Never silently repair input geometry (STL import only welds coincident vertices). Reports must state unsupported checks and estimation assumptions explicitly (e.g. wall thickness is unsupported). Keep outputs deterministic.

## Other directories

`examples/` (designs used in tests/README), `skills/agentic-cad` (portable agent skill, symlinked into `.claude/skills` or `.agents/skills`), `evals/` (benchmark protocol), `designs/` (user designs, untracked).
