# Voyager R5 · Astrolabe

Hold the wide rim and turn the scalloped dial. The ship and six gold flutes
rotate together behind a fixed blue basket and ivory crown. Four pairs of
twisting ribs frame the ship. The crown carries 64 compass marks and four
pierced points. The galleon has raised sail seams, a compass rose and stern
windows. The R5 joint sits at the egg's widest point. Use all four R5 parts.

Open turn.html and drag **Turn wheel + ship**. Use portrait.png, galleon.png
and turn.mp4 to inspect the shaded CAD. See previews/order.png for assembly
and previews/pivot.png for the spindle section. The static viewer.html and
GLB show the assembled geometry. The generic exploded view uses part centers.
Cords are omitted. Lighting and metallic appearance are illustrative.

## Fit trial and printing

Use PLA with a provisional 0.4 mm nozzle, 0.2 mm layers and three perimeters.
Use the print/ files at 100% in mm. The sea is already inverted for printing.
Start with coupons/pin.stl on the wheel printer and the three ring coupons
on the sea printer. Try the 0.35 mm radial gap first. Compare 0.25 and
0.45 mm. A good fit turns freely without rocking. If necessary adjust the
CLEARANCE constant in a local copy of turn.py and rebuild. Do not scale the
parts independently. Check again with the full sleeve before tying the ship.

| File | PLA | On the bed | Solid g | Area beyond 45° in mm² |
|---|---|---|---:|---:|
| wheel.stl | Gold or orange | Scalloped dial | 7.08 | 0.00 |
| sea.stl | Blue | Wide rim, spokes and sleeve | 10.70 | 0.06 |
| ship.stl | Black | Flat keel | 5.11 | 80.32 |
| ribbons.stl | Ivory or white | Compass rim | 6.46 | 2.44 |

Start with supports off in the slicer. Inspect the ship first, especially
spars, raised seams, flag, stays, relief and stern. Look for missing lines or
islands. Try local supports only where removal is accessible. Keep the sleeve,
cord holes and spindle clear. Avoid automatic support filling the lattice.
If the preview shows gaps or unreachable support, revise before printing.
Use a brim if necessary for the crown. Overhang area is a screening estimate.
No slicing, physical print or timing has been verified.

## Assembly and care

1. Stand the blue basket wide side up. Feed the gold shaft upward through
   the narrow opening and bearing. The top of the shaft should sit flush
   with the spokes when the dial is 0.5 mm below the basket.
2. Pass the ends of a thin braided cord (try 0.8–1 mm) down the two deck
   holes either side of the center mast. Thread each end down its matching
   shaft hole. Seat the hull and tie snugly underneath the dial. Do not loop
   the cord around a blue spoke. Confirm the ship moves with the wheel.
3. Lower the crown straight over the ship. Align the opposing tab holes in
   the two wide rims. Wrap a separate tie through each hole pair around the
   outer edge and double knot away from the ship. Check both ties for slip.
4. Hold the rim above padding and slowly turn the dial both ways. Stop for
   sticking, scraping, a slipping ship or any loose part. Check retention
   when gently inverted before adding hanging cord through the top eye.
   Intended for hanging. The knot underneath can disturb tabletop stability.

Undo the ties in reverse order for cleaning. Use a dry soft brush on the
lattice and sails, then wipe the axle and bore. Inspect the small stays,
cords, rim tabs, eye, shaft and bearing for wear before reuse.

## Evidence and limits

The envelope is approximately 67.4 × 67.4 × 101.6 mm. Solid PLA mass at
1.24 g/cm³ is 29.34 g before cords. This exceeds the initial mass and height
preferences. The deep basket, long axle and ornamental dial add material.
There is no native STEP solid for this procedural mesh revision.

Nominal shaft diameter 11.8 mm, bore 12.5 mm, axial play 0.5 mm. Keel
bores are 7 mm apart. The two rim ties are at 20° and 200° on a 28.6 mm
radius. See fit.json for 72 centered rotations at both ends of axial play,
1 mm assembly path samples and cord probes. No tested volume interference
exceeded 0.000001 mm³. This excludes actual string paths, knots, tilt, wear,
print variation, friction, continuous clearance and impact. The cord and
face friction transmit torque. Test for slipping and rubbing over 100 turns.
Minimum thickness and strength have not been certified.

The 40–50 ft drop target remains untested. Use a remotely released enclosed
fixture with fragment containment and a barricaded exclusion zone. Keep
people clear of the drop and rebound area. Log printer, settings, PLA, ties,
mass, height, surface and orientation. Start at 0.3, 1 and 2 m. After each
test check for cracks, whitening, loose knots, binding, separation and hanging
function. Stop at any failure. Reserve higher drops for a qualified facility.
Progress to 4, 8, 12.19 and 15.24 m, using fresh specimens for repeated
wheel, rim, side and eye impacts. Document every failure. Never use a balcony.

## Rebuild from cadkit

    uv run --extra cad python designs/voyager/release_turn.py build/new-egg --astrolabe
    uv run --extra cad --with mitsuba==3.9.1 python designs/voyager/studio.py build/new-egg/kit portrait
    uv run --extra cad --with mitsuba==3.9.1 python designs/voyager/studio.py build/new-egg/kit detail
    uv run --extra cad --with mitsuba==3.9.1 python designs/voyager/studio.py build/new-egg/kit motion
    ffmpeg -framerate 12 -i build/new-egg/kit/frames/%03d.png -pix_fmt yuv420p build/new-egg/kit/turn.mp4

Only the first command is needed for CAD, tests of the nominal fit and the
interactive viewer. The remaining commands generate optional shaded previews.
