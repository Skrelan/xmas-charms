# Voyager R4 · Turning ship

Hold the bottom ring of the egg and roll the scalloped wheel underneath it with
your thumb. The wheel and black ship turn together while the blue waves stay
fixed inside eight gold spirals. This hanging model is hand driven. A knot under
the wheel can interfere with tabletop use.

Try the **Turn wheel + ship** slider in turn.html. Drag elsewhere to orbit the
camera. Use previews/order.png for the separated parts, previews/pivot.png
for a section through the cord passages, and turn.mp4 for the intended motion.
The standard viewer.html and GLB show the static assembly. These visualizations
omit cord and assume ideal motion.

## Print a fit test first

Use PLA at 100% scale in mm. Start with a 0.4 mm nozzle, 0.2 mm layers and
three walls. Print coupons/pin.stl on the wheel printer and the three rings on the
sea printer. The marked gaps are radial, per side. Start with 0.35 mm. The pin
should rotate easily by hand without catching or noticeable rocking. Test the
0.25 and 0.45 mm options too. The coupons are short samples, so also test the
actual wheel in the full sleeve before tying the ship. If needed, change
CLEARANCE in turn.py and rebuild. Never force a binding axle.

Print one of each file in print/ as oriented. The ship is unchanged from R3.
The new sea, wheel and ribbon cage form the R4 assembly.

| STL | PLA | Bed contact | Solid g | Area past 45° in mm² |
|---|---|---|---:|---:|
| wheel | Gold or white | Scalloped face | 3.29 | 0.00 |
| sea | Blue | Flat tabs and base | 7.74 | 154.08 |
| ship | Black | Keel | 5.10 | 22.72 |
| ribbons | Gold or white | Circular foot | 11.33 | 6.02 |

Inspect layers in the slicer with supports off first. Check the wave curls,
lower edges of sails, pennant and ribbon convergence. Restrict any required
supports to reachable areas. Keep supports out of the bore and cord holes.
Stop if the preview shows floating starts or inaccessible supports. The
overhang screen does not measure support volume. No slicer time or support-free
print is verified. The rendered metallic finish is illustrative.

## Assemble without glue

Use three pieces of thin braided cord, initially 0.8–1 mm, and a hanging loop.

1. Slide the gold axle upward through the blue sleeve. Keep the wheel below
   the waves. Align the two holes in the shaft with the holes in the black hull.
2. Pass the ends of one cord down through the deck on either side of the
   center mast. Seat the hull on the shaft and pass the ends through the two
   axle holes. Hold the shaft flush with the sleeve top and tie the ends snugly
   beneath the wheel. The cord connects only the black ship and gold wheel.
   Keep loose ends away from the sleeve. The ship should rotate with the wheel.
3. Lower the ribbon cage over the ship. Align the rim holes with the two
   blue tabs. Use a separate cord through each pair and around the outside edge.
   Double knot below the tabs. Neither tie should touch the wheel.
4. Turn the wheel slowly in both directions above a padded surface. Stop for
   rubbing, slipping, loose knots or cracking. Check that the ship stays attached
   when gently inverted. Hang only after these checks using the top eye.

Untie in reverse order. Brush dust out of the open spirals and wave curls,
wipe the shaft and sleeve dry and inspect for wear before each season.

## Engineering notes and handoff

The assembled model is 102.2 mm tall. Estimated solid mass is 27.46 g at
1.24 g/cm³, excluding cord. The moving joint takes this version above the
100 mm and 25 g preferences. The 11.8 mm shaft runs in a 12.5 mm bore with
0.5 mm axial play. A single tie couples the ship to the shaft. The design
relies on cord tension and face friction, so physical slip is possible.

fit.json covers 72 angles at each end of axial play. No sampled overlap
exceeded 0.000001 mm³. It also checks centered vertical assembly paths and
straight cord probes. No tilt, actual cord knots, backlash, friction, bending,
wear or printer errors are modeled. Test retention and 100 turns on a print
before impact trials. Minimum wall and strength checks are unsupported.

The 40–50 ft target is untested. Use a controlled, enclosed remote release
fixture with fragment containment and an exclusion zone. Keep everyone clear
of the fall and rebound area. Record surface, orientation, specimen, settings,
mass and tie type. Begin at 0.3, 1 and 2 m. After every trial inspect for
separation, cracks, whitening, loose knots, shaft binding or loss of hanging
function. Stop on any failure. Reserve elevated trials for a qualified facility,
progressing through 4, 8, 12.19 and 15.24 m. Use fresh samples for repeated
wheel, side and eye impacts. Never drop from a balcony or public structure.

## Build from cadkit

    uv run --extra cad python designs/voyager/release_turn.py build/new-turn
    uv run --extra cad --with mitsuba==3.9.1 python designs/voyager/studio.py build/new-turn/kit portrait
    uv run --extra cad --with mitsuba==3.9.1 python designs/voyager/studio.py build/new-turn/kit motion
    ffmpeg -framerate 12 -i build/new-turn/kit/frames/%03d.png -vf crop=350:440 -pix_fmt yuv420p build/new-turn/kit/turn.mp4

Only the first command is needed for geometry and the interactive viewer.
The other commands produce optional shaded media. The mesh workflow does
not provide native STEP solids.
