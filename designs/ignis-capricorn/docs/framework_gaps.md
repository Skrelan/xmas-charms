# cadkit capability gaps met while building Ignis Capricorn

The shared framework (`src/cadkit`) was **not modified**. Each gap got the smallest
project-local workaround.

| Gap | Impact | Workaround used here |
|---|---|---|
| No slicer installed (`cadkit doctor`: CuraEngine / PrusaSlicer absent); `slice` supports only PrusaSlicer | No real print time, filament use or support preview | Heuristic estimate in `release.py`, clearly labelled; users re-slice in Cura |
| `cadkit clearance` is single-threaded nearest-triangle sampling | Ran > 10 min on the 390k-triangle goat and was stopped | KD-tree vertex distances (labelled estimate) plus exact Boolean first-contact tests in `checks.py` |
| `Design` cannot author `connections`, `assembly_sequence` or `constraints` | Manifest metadata had to be patched | `design.py` rewrites `assembly.json` after `Design.write` (schema-valid fields) |
| `package` writes `profile.json` and refuses existing names | A build that ships its own `profile.json` cannot be packaged | Design ships `ignis-profile.json` |
| No assembly-motion solver | Insertion paths and the twist lock are unchecked by cadkit | `checks.py` sweeps rigid Manifold Booleans along each path |
| No wall-thickness / thin-feature measurement | Minimum thickness unsupported | Thicknesses set by construction (ribbons 2.0, shells ≥ 2.3, deck 2.4); reported as design values |
| STEP only for build123d solids | Mesh-derived parts get no STEP | Documented; no mesh-to-solid promotion |
| `render` has no part-hiding or explode-by-sequence option | Interior and exploded previews | Temporary manifests with `visible: false` or shifted transforms |
| manifold3d: subtracting an empty Manifold returns an empty result | A clockwise polygon silently erased the enclosure eye | Polygons wound CCW; parts' bounding boxes checked |
| Level-set output can contain coincident "pinch" vertices that merge in float32 STL | Watertightness lost on export | `ignis_lib.to_trimesh` separates copies by 0.2 µm (own geometry only, not user-input repair) |
