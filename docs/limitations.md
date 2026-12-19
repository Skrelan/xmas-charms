# Numerical and practical limitations

- Validation means finite coordinates, closed edge topology, consistent winding,
  positive signed volume and no detected degenerate/duplicate triangles. It does not
  check self-intersection, vertex manifoldness or mechanical safety. Disconnected
  closed shells can pass topology checks. Negative-volume cavities need careful
  upstream modeling; component interpretation is not an assembly-motion analysis.
- Bounds, volume, mass and area use tessellated geometry. Center of mass assumes
  uniform density; mass assumes solid fill at the selected profile density, without
  infill, shell settings, supports, adhesion or purge. Materials must be reviewed;
  one profile density applies to all parts and mismatches are reported.
- Collision uses Manifold triangle Booleans (finite precision). Intersection volumes
  over 1e-6 mm³ are flagged; touching faces and tiny overlaps below that threshold
  are not. Intentional intersections require explicit connection metadata. No
  collision result proves a feasible assembly sequence. Boolean failures are errors.
- Clearance is a sampled surface-distance estimate (vertices and face centroids to
  nearest triangles in both directions). It is an upper bound on surface distance,
  can miss edge-edge minima, and is not a minimum-clearance guarantee. It does not
  infer penetration or containment; run collision separately.
- Overhang estimates sum downward triangle area exceeding the profile threshold,
  measured from vertical, excluding faces wholly on the lowest Z plane (1e-5 mm).
  They do not model bridging, supports, internal accessibility or actual slicing.
- Orientation considers six axis-aligned rotations, sorted by fit, overhang area,
  then height. It does not optimize bed adhesion, strength, stability or finish.
- Layout uses conservative bounding-box shelf packing in input order, quantities
  and fixed gap, one plate, without rotation, brim or skirt. A failure does not prove
  that a more sophisticated packing is impossible. Layout never edits the manifest.
- Headless rendering uses Matplotlib triangle depth sorting, so intersecting surfaces
  and transparency can be imperfect. The canvas viewer uses painter sorting and
  orthographic projection; large meshes can be slow. No decimation is performed.
  Material appearance is an RGBA preview, not a filament/lighting simulation.
- GLB follows meters/Y-up, while STL is unitless and assumed mm. 3MF exports use mm
  and named colored mesh objects. 3MF import, slicer-specific settings and real slicer
  interoperability are unverified. Mesh-derived formats do not retain CAD editability.
  STEP requires preserved solid CAD exports. Repair and comparison are not implemented.
- The PrusaSlicer command adapter requires a real binary and explicit INI. No slicer
  was present during development; its real execution remains unverified. Core tests
  exercise missing-engine behavior. No fabricated time or support estimate is returned.
- Profile preferences for wall thickness, fragile/hanging features, cleaning,
  durability and print duration are recorded objectives; they are unsupported checks.
  Two-meter drop survival is a physical test target, never a computational guarantee.
- Trusted design code can read/write files, spawn processes and access the network.
  Timeout and staging are reliability measures, not security boundaries. POSIX child
  groups are killed on timeout; Windows terminates only the direct process.
- Filesystem output checks protect normal local workflows, not hostile concurrent
  filesystem mutation. Package artifacts must use distinct paths and must not alias
  generated report names. Source helper modules are not discovered automatically.
- macOS arm64 is the only locally tested platform. CI configuration is supplied, but
  remote CI has not run. There have been no physical prints or human usability tests.
