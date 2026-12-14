# Assembly — Ignis Capricorn (tool-free, no glue)

Print the calibration coupons first (see `printing.md`). Remove any brim and elephant's-foot
flash on each part's bottom edge with a fingernail or the flat of a deburring tool, which
is optional. No sanding, drilling or glue is needed.

## Order (each step is a straight, vertical drop)

| Step | Part | Action | What locates it |
|---|---|---|---|
| 1 | **06 Base** (orange) | Stand it foot-down on the table. | — |
| 2 | **04 Eternal Flame** (red) | Lower the hearth onto the centre boss. | B-CORE boss (r 5.0) |
| 3 | **03 Sanctuary** (black) | Turn it until the two holes in its plinth meet the two deck bosses, then lower it over the flame. It only fits one way, with a pointed arch facing front. | Two asymmetric B-HALL bosses |
| 4 | **02 Fire Goat** (white) | Set the crag on the terrace with the goat facing front. Line up the two square slots in the crag with the square sockets in the terrace below. | Arch pins (next step) |
| 5 | **05 Celestial Arch** (blue) | With the engraved face toward the front, push both square pins down through the crag slots into the terrace sockets until the feet sit on the crag pads. | S-CROWN pins and pads |
| 6 | **01 Enclosure** (gold or white) | Lower it straight over everything until it sits on the orange shoulder. Turn it slowly until it drops a few mm: the three slots have met the three lugs. Then turn the **enclosure clockwise** (seen from above) about 60° until it stops. | Bayonet slots, ledges, stops |

Lift the ornament by its loop. The base and interior drop about 1 mm and the lugs settle
into their pockets. In this hanging position it cannot unscrew.

The checks in `reports/assembly_validation.json` simulate this exact sequence with rigid
solids: all six motions are collision-free, and the enclosure clears the interior during
the twist.

## Disassembly
Stand it on the table and press the enclosure down onto the base. That lifts the lugs out
of their pockets. Turn the enclosure **anticlockwise** about 60°, lift it off, then lift
out the arch, goat, sanctuary and flame in that order.

## How the interior is held
Nothing is glued or snapped. The crown's 45° funnel sits 0.5–0.6 mm above the arch finial.
The arch feet press the crag onto the terrace, the terrace stack sits on the base, and the
flame tips sit under the pavilion vault. Every part is captured, so it can shift by less
than about 1.6 mm but cannot fall out. Physical retention under impact is **unverified**;
see `durability_testing.md`.
