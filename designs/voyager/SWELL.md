# Voyager R3 · Swell

Open studio.png for a shaded CAD view, viewer.html for rotation, and
previews/order.png for the assembly sequence. The generic exploded view uses
part centers and does not show the actual insertion route. Cord is omitted.
The foot interface replaces the R2 equatorial rings. Do not mix revisions.

## Trial print

Print one of each file in print/ separately at 100% in millimeters. Use PLA
with the supplied flat faces on the bed. Start with a 0.4 mm nozzle, 0.2 mm
layers and three walls. Gold is a simulated finish. White PLA is the fallback.

| Part | PLA | Solid g | Area past 45° in mm² | Inspect in layer preview |
|---|---|---:|---:|---|
| ribbons | Gold or white | 11.24 | 5.98 | Rib convergence and eye |
| ship | Black | 5.10 | 22.72 | Sail roots and pennant |
| sea | Blue | 8.30 | 154.08 | Spiral ledges and crest tips |

At 98.5 mm tall and 64.8 mm wide, the model uses an estimated 24.63 g at
1.24 g/cm³ before cord or print aids. No slicer time, toolpath, actual weight
or physical strength measurement is available. Overhang area is a surface
screen, not required support volume. Review layers with supports disabled first.
If needed, paint local supports only where reachable from the outside. Stop if
the slicer shows unsupported islands or fills the cage with inaccessible support.
Try the sea first. Its raised curls cost more cleanup risk than R2's lattice.
Check bed adhesion on the frame and stability as the long ribbons converge.

## Fit and assembly

Print the coupon pair and stack them. From smallest to largest the diameters
are 2.1, 2.36, 2.9 and 3.2 mm. Try 0.8–1 mm braided cord on the actual
printers. Verify the middle two sizes pass easily before printing the set.
The frame seat has a nominal 47.2 mm opening. Two 2.9 mm bores on a
52.8 mm pitch circle at 34° and 214° match the blue ears. The two keel bores
are 2.36 mm across, 7 mm apart. Keep the insert centered during assembly.

1. Pass the two ends of a short cord down through the deck holes, one on
   each side of the central mast. Route the loop around the mast base.
   Thread the ends through the blue pedestal, lower the hull and tie underneath.
2. Lower the gold frame straight over the ship and waves. Align the two
   rim holes with the blue ears. Pass a separate tie through each pair,
   wrap around the outside of the rim and double knot under the ear.
3. Tug gently over a cushion. Reject movement, cracked tabs or slipping knots.
   Add a hanging cord through the 5.6 mm eye. This is a hanging ornament.
   The knots underneath can make it rock when stood upright.
4. Untie in reverse order to replace parts or dry-brush the curls and hull.
   Inspect ties, mast roots, foot tabs and eye before each season.

The 1 mm lift samples and straight cord probes in fit.json showed no significant
interference. These checks exclude real knots and dimensional variation.
Thin sail edges, the exposed flag, open frame, layer bonds and small tabs
remain impact risks. No minimum wall or physical fit certification is implied.

## Drop qualification still required

Use an enclosed, remotely operated drop fixture with fragment containment
and a barricaded exclusion zone. Keep everyone clear of the fall and rebound
area. Reserve elevated trials for a qualified facility. Never use a balcony.
Record printer, filament, cord, settings, specimen mass, surface and orientation.
Progress through 0.3, 1 and 2 m first. Inspect after each release. Stop for
cracks, whitening, loose joints, separated layers or failure to hang securely.
Only after passing, have the facility progress through 4, 8, 12.19 and 15.24 m
on documented surfaces. Repeat on fresh samples with foot, eye and side
impacts. Record photos and every failure. No drop survival claim has been tested.

## Rebuild from the cadkit repository

    uv run --extra cad python designs/voyager/release_swell.py build/new-swell
    uv run --extra cad --with mitsuba==3.9.1 python designs/voyager/studio.py build/new-swell/kit -96 960 96

The second command is optional. Materials and lighting are illustrative.
The procedural mesh source uses helpers from egg.py. No native STEP solid
exists for this revision. Confirm the cord routing and print the sea next.
