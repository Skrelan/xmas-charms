# IGNIS-70 modular interface standard

Source of truth: `source/ignis_lock.py`. Millimetres, Z-up, angles counter-clockwise from
+X seen from above, and the front of the ornament faces −Y. z = 0 is the table. All values
are nominal; `CLEARANCE` (default 0.25 mm per side) should be tuned with the calibration
coupon.

## Stack heights
| Name | z (mm) | Meaning |
|---|---|---|
| `SHOULDER_Z` | 5.0 | Base shoulder, where the enclosure collar rests (standing) |
| `Z_DECK` | 12.0 | Base deck, the seating plane for all core modules |
| `Z_TERRACE` | 33.0 | Top of an architecture module, the seat for a zodiac crag |
| `Z_PAD` | 35.5 | Arch foot pads on the zodiac crag |
| Crown funnel apex | 86.55 | Arch or keeper finial must stay ≥ 0.5 below the 45° funnel `z = 86.55 − r` |

## 1. Enclosure ↔ base: gravity-seated bayonet
* Base rim r 30.0. Three lugs, 46° wide, at 90 / 210 / 330° when locked, reaching r 32.6,
  undersides a 45° cone `z = 7.4 + (r − 30)`, top z 11.6.
* Collar inner r 30.4 (ledges), channel r 33.0, outer r 35.0, z 5.0–14.5. Insertion slots
  are 54° wide at lug angle − 60°. Stops sit 24.5–30.5° after each locked lug centre.
* Ledge cone sits 0.35 below the lug cone. Pockets (lug width + 3°) are a further 0.6 deep.
* Lock: lower the enclosure through the slots, then turn it **clockwise** 60°. Hanging
  drops the base 0.95 mm into the pockets, which blocks rotation.
* **Any future enclosure** must call `ignis_lock.collar()` and keep everything inside
  `parts.inner_envelope(z)`, or publish its own envelope.

## 2. Base deck bosses (module holes go in the module)
| Boss | Position | Size | Purpose |
|---|---|---|---|
| B-CORE | centre | r 5.0 × 3.5 high, 0.5 chamfer | Fire or scenic core (hearth, ship keel, …) |
| B-HALL | r 14.8 at 30° and 190° | r 2.0 × 3.5 high | Architecture module; the asymmetric pair forces the front to face −Y |

Module holes: boss radius + `CLEARANCE`, depth ≥ boss height + 1.0, with a 0.4–0.5 lead-in
chamfer. A core module must stay inside r 11.8 below z 24.5 and inside the pavilion vault
cone above it, or define its own clearance against its own architecture.

## 3. Terrace and crown sockets (S-CROWN)
* Two 3.0 × 3.0 mm square pins at x = ±14.9, y −1.0…+2.0 (flush with the arch's back face),
  socket depth 4.5 below `Z_TERRACE`, socket 3.5 × 3.5 with a lead-in chamfer.
* A zodiac crag (r ≤ 20.3) sits on the terrace with matching through-slots and flat pads
  (±2.6 mm) at `Z_PAD` around each pin.
* A celestial arch stands on the pads, lies in the plane |y| ≤ 2.0, and its finial is
  captured by the crown funnel.

## Compatibility rules for new modules
1. Print flat-bottomed with no supports; holes, not pegs, on undersides.
2. Stay inside the rotation-safe envelope (`parts.inner_envelope`) with ≥ 1.5 mm margin,
   so the bayonet twist can never touch your module.
3. Keep the capture chain: whatever is on top must reach within 0.5–1.0 mm of the crown
   funnel, so the enclosure holds the stack down.
4. Re-run `checks.py` on the new assembly. It simulates every insertion and the twist.

## Example future modules (not modelled)
Rajput palace (`concepts/hidden-kingdom` shows a chhatri draft) · desert outpost · woodland
sanctuary · sailing ship on the B-CORE boss · Slavic stone portal as an arch · next year's
zodiac animal on a new crag (2028: Earth Monkey).
