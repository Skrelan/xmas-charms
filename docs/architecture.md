# Architecture

`contracts.py` owns strict Pydantic v2 assembly/profile contracts and JSON Schema
exports. `geometry.py` adapts Trimesh and tessellatable build123d shapes. Solids retain
STEP alongside STL; arbitrary meshes are never claimed to be editable CAD solids.
The Python `Design` convenience API only writes parts/metadata; agents use complete
upstream modeling APIs without restrictions.

`execution.py` calls a small worker in a subprocess using an argument list, not a
shell. A design exports to a staging directory; readable manifests and geometry are
verified before publication by rename. Failed builds retain the original inputs and
publish no final directory. Execution uses the invoking environment, allows script
sibling imports, captures a bounded log tail and applies a wall-clock timeout. It is
arbitrary code execution, not isolation. Auxiliary Python files are not automatically
packaged; authors should declare needed source artifacts or retain their source repo.

`inspection.py` measures triangle geometry and checks topology. `manufacturing.py`
implements profile-driven heuristics. `visualization.py` uses Matplotlib Agg for
headless triangle rendering and a small offline canvas viewer; no desktop CAD or GPU
is needed. `packaging.py` composes these capabilities and preserves local and print
representations separately. CLI dispatch is intentionally simple; modules expose
usable typed functions rather than a plugin system before one is needed.

No VTK, Blender, FCL, Gmsh or CalculiX runtime is required. Blender users can export
mesh data into Trimesh or STL; native Blender execution is not integrated. Manifold
provides actual volume Booleans. Rtree powers deterministic sample-to-triangle
proximity. Matplotlib avoids larger renderer dependencies, with documented depth
and performance limitations. A future renderer can consume the same scene and manifest.

Rigid transforms are row-major 4×4 matrices applied to column homogeneous vectors:
`p_world = M @ [x,y,z,1]`. Translation is the final column. Scale and reflection are
rejected. Assembly and print matrices independently map part-local coordinates.
Bounds include invisible physical parts; rendering honors visibility and RGBA color.
STL uses mm by convention; GLB output converts mm Z-up into meters Y-up. Standard
camera front looks from −Y with +Z up; right looks from +X.

CAD tessellation uses 0.05 mm linear and 0.1 radian angular tolerance by default;
`Design.write(tolerance=...)` and `as_mesh(..., angular_tolerance=...)` expose controls.
STL imports weld coincident vertices using Trimesh's merge precision (~1e-8 mm);
faces and winding are retained. This reconstructs STL topology, not defect repair.
No arbitrary input is silently healed. Numeric results reflect tessellation and
floating-point accuracy, not analytical proof or physical tolerances.

Profile schemas reserve design objectives; only implemented checks produce numbers.
The renderer and external-process helper are extension seams for future engines,
slicers and engineering tools. No speculative engine registry is necessary yet.
