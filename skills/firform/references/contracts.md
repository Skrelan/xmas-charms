# Essential contracts

`Design.add(id, geometry, color="#c5b358", material="PLA", quantity=1,
transform=IDENTITY, print_transform=IDENTITY, visible=True)` accepts a Trimesh or
build123d Shape. `Design.write(output, tolerance=0.05)` writes STL per part and STEP
for solids, then assembly.json. Agents can instead write the versioned manifest.
No mesh-to-editable-solid promise. Only rigid 4x4 row-major transforms are accepted;
column-vector convention, translation last column. Assembly and print matrices
independently map local coordinates. Quantity is print copies; repeated placements
need separate IDs. STL is unitless, mm by convention; GLB is meters/Y-up.

Manifest fields: schema_version=1.0, id, revision, units=mm, parts. Part fields:
id, relative geometry/source/exports paths, color RGB/RGBA, material, quantity,
transform, print_transform, visible. Optional connections reference two existing IDs,
method, intentional_intersection, clearance_mm target and notes. Assembly sequence,
constraints and intended printer profile are metadata. `schema assembly/profile`
provides authoritative JSON Schema. Unknown keys and escaping paths are errors.

`inspect` reports dimensions, bounds, volume/COM when meaningful, area, components,
triangle count. `validate` reports finite coordinates, watertight edge topology,
winding, positive volume, duplicate/degenerate faces. Self-intersections and vertex
manifoldness are unsupported. `collision` uses closed-volume Booleans; touching is
not collision. `clearance` samples vertices/centroids and returns an estimate, not
certified minimum separation. A collision-free assembly need not be assemblable.

`render` uses actual triangles: --view front/rear/left/right/top/bottom/iso/perspective/
contact, --size pixels per view, --camera elevation azimuth degrees, --wireframe,
--dimensions. `explode --distance mm` affects the preview only. `section --origin
x y z --normal x y z` cuts the actual geometry. RGBA transparency is approximate.

`export -o file.stl --part ID --space local/assembly/print` selects placement.
`export -o file.3mf` writes named, colored parts in mm; use `--part ID --space print`
for an individually oriented part. Assembly export is not a build-plate layout.
STEP requires a preserved CAD export, GLB exports the entire colored assembly.
`package -o NEW_DIRECTORY` preserves source/local geometry, bakes print transforms
into print/ STL and 3MF files, writes previews, GLB, viewer, validation/manufacturing reports and
instructions. No overwrites. Source helper modules require explicit source declarations.
Profiles passed with --profile override the built-in generic FDM PLA; manifest profile
references are not silently loaded. Profile JSON and full assumptions appear in reports.
