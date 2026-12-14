# Capability gaps found while designing ornaments

Recorded during Quest (designs/quest) so they are fixed once in firform, not worked
around in every design. Most important first.

1. **No slicer on the design machine.** `firform doctor` finds neither CuraEngine nor
   PrusaSlicer. The library printers are Ultimakers (Cura), but firform only has a
   PrusaSlicer adapter, and that has never been run against a real slicer. So there
   are no real print times, filament use or support maps. Quest's `estimates.json` uses a
   labelled geometric estimate instead. Needed: a CuraEngine adapter with an explicit
   machine definition, and a report that states the slicer version and settings.
2. **No wall-thickness or thin-feature measurement.** Quest's thicknesses hold by
   construction (tube radii, sail thickness) but are not measured on the output
   mesh. Needed: a thickness check (for example, inward ray casting or medial-axis
   sampling) that reports a distribution and locations, with adversarial fixtures.
3. **Overhang screen cannot tell texture from structure.** Laid-rope ribs (0.15 mm
   lobes) raised the cage's screened area from 154 to 786 mm² with no real support
   need. Needed: an overhang report that ignores features below a height or area
   threshold tied to line width, or reports connected overhang regions with heights.
4. **Mesh-only designs get no STEP.** firform exports STEP only for build123d solids.
   Procedural Manifold geometry ships as STL/GLB. Converting meshes to faceted STEP
   would add a file without adding editability; the gap is documented, not hidden.
5. **Motion is outside the manifest.** Spin axes, lock paths and lift limits live in
   design-specific scripts (`designs/quest/checks.py`). Needed: a manifest field for
   kinematic joints (axis, range, part) consumed by the viewer and a generic sweep
   check. The viewer's `rotate_z` option exists only in the Python API, not the CLI.
6. **Float32 STL slivers.** Manifold Boolean output can contain coincident vertices
   and needle triangles that fail firform validation after STL's float32 rounding.
   Quest welds, then calls Manifold `simplify` at 1e-5 or 1e-4 mm only if needed, and
   rejects any change in watertightness or volume (`quest.to_trimesh`). Needed: one
   shared, documented export helper in firform so designs do not each carry their own.
7. **No impact or strength analysis.** Drop durability can only be established
   physically. A simple beam or FEA screen for slender members across layer lines
   would help rank weak points before printing, but it would not replace drop tests.
8. **No photoreal render in the core.** firform's Matplotlib renders are honest but
   flat for black parts. The optional Mitsuba script in designs/voyager is
   design-specific.
