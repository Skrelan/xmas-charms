# Manufacturing feedback

Use a profile based on the actual printer/material and user objectives. Generic FDM
PLA defaults are starting assumptions, not public-library printer specifications.
Run `analyze`, `orient`, `layout`, then a real slicer when installed. `slice` requires
an explicit real PrusaSlicer INI and never submits jobs to printers.

Mass assumes homogeneous solid material, excluding infill, support and purge. Bounds
fit permits translation into the build volume. Overhang area uses downward face
normals and excludes lowest-plane faces, not bridging/support simulation. Orientation
tests six axis rotations; layout uses bounding-box shelf packing. Neither optimizes
strength or bed adhesion. Read unsupported fields before making recommendations.

Minimum walls, thin projections, trapped supports, accessibility, structural strength,
assembly motions and print time are not currently computed. Reinforce hanging features,
allow access for cleaning/support removal, minimize fragile projections, and design
replaceable parts as appropriate to the request. Verify joins with clearance samples,
collision checks and physical fit coupons; clearance is an estimate. Two-meter drop
survival requires a physical acceptance test with stated material, orientation,
process and impact surface. Explain trade-offs and remaining physical tests honestly.
