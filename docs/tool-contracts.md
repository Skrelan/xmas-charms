# Tool and Python contracts (v1.0)

Every successful command writes one compact JSON document to stdout. Runtime failures
also produce JSON. Argument-parser usage errors go to stderr. Exit codes: 0 completed
operation (analysis may contain warnings), 1 detected geometric validation failure or
unintended collision, 2 invalid input/runtime failure, 3 missing optional dependency
or unsupported engine/check. `--help` documents final command signatures. Commands
write only explicit output paths and refuse replacement. No dependency installation
happens inside firform.

| Command | Input → result |
| --- | --- |
| `doctor` | Installed engine versions, platform and slicer paths; not a health certification |
| `schema assembly\|profile` | JSON Schema for the current typed contract |
| `build SCRIPT -o DIRECTORY [--timeout 120]` | Trusted `build(Path)` → new directory with assembly.json; bounded log tail |
| `inspect INPUT` | Assembly JSON or mesh/STEP → per-part mm bounds, area, volume, COM, complexity, components |
| `validate INPUT` | Same input → explicit topology checks, aggregate pass and unsupported checks |
| `assembly inspect\|validate MANIFEST` | Metadata or schema + per-part geometric checks; no connection solver |
| `render INPUT -o PNG` | Model triangles → PNG; `--view front/rear/left/right/top/bottom/iso/perspective/contact` |
| `explode INPUT -o PNG` | Preview only; `--distance 10` mm outward from centroid; no geometry edits |
| `view INPUT -o HTML [--open]` | Self-contained offline HTML; rotate/zoom/pan, visibility, explosion, wireframe |
| `section INPUT -o PNG --origin X Y Z --normal X Y Z` | Plane intersection polylines, projected in mm |
| `collision INPUT` | Pairwise closed-volume intersections; 1e-6 mm³ threshold; intentional metadata respected |
| `clearance INPUT` | Sampled surface-distance estimates; not certified clearances |
| `analyze INPUT [--profile JSON]` | Fit, solid material mass, overhang estimates, preferences/warnings, unsupported list |
| `orient INPUT [--profile JSON]` | Six candidate rotations and scores per part; additional transform acts after existing print transform |
| `layout INPUT [--profile JSON] [--gap 5]` | Proposed complete print transforms for each quantity; no model mutation |
| `export INPUT -o STL/3MF/STEP/GLB` | `--part ID` for multi-part STL/STEP; `--space local/assembly/print` for STL/3MF |
| `package MANIFEST -o DIRECTORY [--profile JSON]` | Manifest, declared geometry/source, per-part print STL and 3MF, assembled 3MF, previews, GLB, offline viewer and reports |
| `slice PRINT_STL -o GCODE --config INI [--engine prusa-slicer] [--timeout 300]` | Real PrusaSlicer execution when installed; otherwise unsupported; never submits to printer |

Render flags: `--size 768` pixels per view (64..4096), `--camera ELEVATION AZIMUTH`
in degrees, `--wireframe`, `--dimensions`. Contact sheets use 3 columns × 2 rows.
Part visibility and RGBA colors come from the manifest; hidden parts remain physical
parts for analysis. Color is hex RGB or RGBA; transparency is approximate.

## Python API

`from firform import Design, as_mesh, Assembly, Part, Connection, Profile`.
`Design(id, revision="1")`; `add(id, geometry, **part_metadata)` accepts upstream
`trimesh.Trimesh` or build123d Shape. `write(output, tolerance=0.05) -> Path` requires
a new directory. Geometry uses upstream APIs directly, e.g. `Box(20,20,4) - Cylinder(2,8)`
or `trimesh.Trimesh(vertices, faces, process=False)`.

Scripts define `build(output: pathlib.Path) -> None` and write `output/assembly.json`.
FirForm invokes this function in a child process with the script directory as working
directory and import path. `output` does not yet exist. `Design.write` handles it.
Scripts can also write the documented manifest directly. Script stdout/stderr becomes
a capped log tail, not CLI stdout. Use sibling modules freely, but package them as
declared source files if source portability is needed. `design.py` is retained by build.

Other public tools: `geometry.parts(path, space="assembly")`, `geometry.load_mesh`,
`geometry.export_glb`, `geometry.export_3mf`, `inspection.inspect(path, validation_only=False)`,
`visualization.render`, `visualization.section`, `visualization.viewer`,
`manufacturing.analyze/orient/layout`, `packaging.package`. Their type annotations
and defaults define the Python signatures; CLI wraps the same functions.

## Manifest

Generate the full schema with `firform schema assembly`. Unknown keys are errors.
Top-level: `schema_version:"1.0"`, `id`, `revision`, `units:"mm"`, `parts`, optional
`connections`, `printer_profile` (relative JSON path), `assembly_sequence`, `constraints`,
`validation_status` (unverified/failed/geometry_checked). Status is metadata; validation
always recomputes checks, never trusts an authored status field.

Each part: unique safe `id`, relative `geometry`, optional `source`, `exports` map,
`color`, `material`, positive `quantity`, rigid row-major `transform` and
`print_transform`, `visible`. Each relative path must resolve within the artifact
root; traversal, absolute paths and escaping symlinks are rejected. Connections
reference two distinct existing IDs and record a free-form `method`, optional
`intentional_intersection`, `clearance_mm` target and notes. Connection constraints
are metadata, not automatically certified. Quantities do not introduce assembly
instances. Add a separate part record/transform for each placed instance.

3MF export defaults to assembly space for a manifest, or local space when a part is selected.
`--space print` applies print transforms, but multiple parts may overlap; use separate
per-part files for separate print jobs. 3MF includes millimeter units, named parts and
base material colors. Quantity is not expanded, and printer/slicer settings are absent.
3MF input is not implemented.

Package `parts/` remains part-local. Package `print/` STL and 3MF files have print transforms
baked in. Each quantity prints that file repeatedly. GLB is assembled and converts to
meters/Y-up. Reports use mm and include the full effective profile and assumptions.
`geometry_checked` only records the narrow topology checks. No repair is implicit.

Profile selection is explicit via `--profile`; omission uses built-in generic FDM PLA.
An authored manifest's `printer_profile` is a preserved reference, not silently loaded.
Full JSON Schemas are checked in under `schemas/`; regenerate after contract changes.
