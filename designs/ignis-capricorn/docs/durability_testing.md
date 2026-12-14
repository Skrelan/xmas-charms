# Durability: what is known and how to test it

## Status
**Unverified. No physical part has been printed or dropped.** Nothing in this package
shows that the ornament survives a 12.2 m (40 ft) fall. That target can only be claimed
after the protocol below passes with documented results.

| Category | Evidence |
|---|---|
| Computed (geometry) | Watertight parts; rest and assembly-path collisions; bayonet seating; envelope margins; mass and COM (solid assumption). See `reports/`. |
| Engineering estimate | Rib climb ≥ 46° (layer-friendly), ribbon section 4.6 × 2.0 mm, crown shell 2.3 mm, eye ring 3.9 mm section, 0.6 mm interior axial play. Estimated printed mass ≈ 45–50 g (heuristic, no slicer). |
| Unverified physical | Impact survival, layer adhesion, retention under shock, fatigue of the eye, real fit across printers. |

## Design features aimed at impact
* **Low mass, rounded outside.** No exterior points. The enclosure is the only part that can
  touch the ground on a side or top impact, and it spreads the load over 12 woven ribbons
  that fuse at every crossing row (redundant load paths).
* **Compliant shell.** The ribbons bow inward, the ogive bulge acts as a bumper ring, and
  thin PLA ribbons flex rather than shatter. That is a hypothesis to test, not a result.
* **Captured interior.** Every module is trapped by the next one up: no snap tabs, no
  interference fits. Worst case, parts rattle (≤ ~1.6 mm) inside an intact shell.
* **Hanging eye.** A 3.9 mm round-section ring, fused to a 45° conical crown and a 3 mm gable
  web. It carries the ~50 g ornament in tension along print layers only at its top
  arc, so this is the **most likely failure point** and gets tested first.
* **Base.** A ribbed shell with a 2.4 mm deck and six full-height fins.

## Progressive drop protocol (do this outdoors, away from people, pets and property)
Use a fully assembled ornament printed with the recommended settings (`printing.md`). Record
the printer, filament brand and colour, nozzle, layer height, wall count, infill,
orientation, mass, room temperature and the age of the print.

Drop surface: a fixed, flat, **hard surface you choose and record** (for example a
concrete paving slab on the ground). Release from rest, with no throw. Use a tape measure
for height, and video at ≥ 60 fps if possible. Never drop from balconies, windows,
stairwells or any occupied building. For heights above about 2 m, use a fixed mast or
ladder in an open outdoor area with a cleared landing zone, a helper keeping people away,
and eye protection.

| Stage | Height | Drops | Orientation per drop |
|---|---|---|---|
| 0 | Hang test | 24 h | Hang from a hook with a 100 g weight clipped to the base (≈ 3× own weight). |
| 1 | 0.5 m | 5 | base down, crown down, side ×3 (rotate 120°) |
| 2 | 1.0 m | 5 | same |
| 3 | 2.0 m | 5 | same |
| 4 | 4.0 m | 5 | same |
| 5 | 8.0 m | 5 | same |
| 6 | 12.2 m | 5 | same |

After each drop, inspect and log: cracks (photograph them), whether any part
detached, whether the bayonet is still locked, eye integrity (hang it again with the
100 g load for 1 minute), and fit (disassemble and reassemble).

**Pass a stage** only if all 5 drops show no fracture, no part leaves the enclosure, and
the eye holds the load. Stop at the first failed stage. Redesign the failed feature
(usually by thickening it 0.4–0.8 mm or rounding the stress raiser), reprint, and restart
from stage 1. Test at least 3 ornaments before stating any height, and report the
lowest passing height.

Expected weak points to watch: (1) the eye ring and web, (2) ribbon crossings near the
collar, (3) arch pins at the terrace, (4) goat horn coils, (5) collar ledges.
