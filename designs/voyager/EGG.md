# The Voyager · Egg R2 · print trial

See previews/stack.png for the correct assembly spacing and viewer.html for rotation.
The generic exploded.png moves two parts together. The cords are supplied separately.
Use the print/ STLs at 100% in mm, one each. Keep the supplied orientations.

| PLA | File | Bed contact | Solid estimate |
|---|---|---|---|
| Blue | tide.stl | Wide circular rim, foot up | 8.16 g |
| Black | galleon.stl | Hull and ring down, sails up | 7.56 g |
| White or gold | crown.stl | Wide rim down, eye up | 6.11 g |

## Trial print and fit

Use 0.4 mm nozzle and 0.2 mm layers as starting assumptions. Try three perimeters.
Start with supports off in the preview. Check for floating islands at the blue foot,
sail edges, convergence of the white ribs and the peaked eye. Check cooling on the
narrow tips and add a removable outer brim only if adhesion needs it. If the slicer
shows gaps or unsupported starts, stop and revise before printing. No slicer or
library machine profile was available to verify the toolpaths or time.

Print coupon C on each printer and stack the three tabs. Pass doubled 1.2 mm
braided cord through the holes. A through D offer nominal diameters 2.8, 3.1,
3.3 and 3.6 mm, or 0.2 to 0.6 mm radial allowance against a round 2.4 mm gauge.
Actual cord compresses. If C binds, test a thinner cord or adjust the bore in
lace() and rebuild all parts. Avoid scaling individual parts. The interface uses
66 mm outside diameter rings, each 2.4 mm tall, and opposing 3.3 mm holes on a
28.6 mm radius at 20 and 200 degrees in assembled coordinates.

## Assembly and care

1. Turn the blue basket foot down. Lay the black ring on it with sails upright.
2. Lower the white cage over the ship. Rotate the rings until both sets of holes line up.
3. At each hole, thread a separate short length of braided cord through all three
   tabs. Bring the ends around the outside of the rim and tie each snugly with
   a double knot. Do not bend the tabs. Tug gently over a padded surface to
   check for slipping, gaps or rocking. Add a separate hanging loop through the
   nominal 5.6 mm eye. Do not hang if any joint moves or cracks.
4. Untie both lashings to remove the ship. Brush off dust with a soft dry brush.
   Inspect the eye, mast roots, base, ties and rib joints before reuse. Replace
   cracked parts or worn cord.

## Evidence and limits

About 66 mm across and 99 mm high. Solid PLA estimate 21.82 g at 1.24 g/cm³
excluding cord. All three meshes validated, with no detected volume interference.
Adjacent bands touch. See fit.json for sampled lifts and cord probes. Overhang
area beyond 45 degrees was zero for blue and black and about 0.52 mm² for
white. That does not guarantee support-free printing. The 4.16 mm upper ribs,
3.08 mm lower ribs, 3.1 mm masts and 1.8 mm nominal sail sheets are design
inputs. Minimum wall thickness, layer adhesion and impact strength are unverified.
The eye and open sides remain vulnerable to edge strikes. Black ports have
pitched roofs to avoid long flat bridges.

## Physical test plan

Use a controlled enclosed impact fixture with fragment containment, remote release
and a barricaded exclusion zone. Keep people and property out of the drop path
and rebound area. Follow the facility operator's procedures. See the
[OSHA falling-object exclusion guidance](https://www.osha.gov/laws-regs/regulations/standardnumber/1926/1926.501)
at 1926.501(c)(3). Never drop from a balcony, ladder or public structure.
Reserve elevated testing for a qualified drop-test facility.

Record specimen ID, printer, filament, settings, actual mass, tie type, surface
and orientation. Start at 0.3, 1 and 2 m in containment. Stop at any fracture,
whitening, split layer, slipping tie, detached part or failed reassembly.
Only after passing, have the facility progress through 4, 8, 12.19 and 15.24 m.
Include foot, side, seam and eye impacts. Photograph after each test, check
retention and hanging function over padding and repeat target heights on fresh
samples. Report all failures and the exact surface tested. No drop has been performed.

## Handoff

Run uv run --extra cad python designs/voyager/egg.py NEW_DIRECTORY in cadkit.
The flat study was retired. The six-rib spiral obscured the sails. The four-rib
wide twist crossed the central mast. The selected four-rib version shifts the
opening to the broadside and trades some side protection for visibility and access.
The blue crossed lattice represents currents. This revision uses procedural meshes,
so native STEP solids are unavailable. Next verify the coupon and slice the crown
before committing to a full print.
