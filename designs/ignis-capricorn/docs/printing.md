# Printing guide (Ultimaker / Cura, standard PLA)

All files in `parts/` are already in print orientation: open them in Cura and they lie
correctly on the bed. Do **not** rotate them. Print one copy of each. **No supports are
needed for any part.** Use a brim only if your library's printer struggles with bed
adhesion (enclosure and base).

> Mass and time below are **heuristic estimates** (3 × 0.4 mm walls, 15 % infill,
> 4 mm³/s average flow, 1.35× overhead). No slicer was available when this package was
> made, so re-slice in Cura and write down the real numbers.

| # | File | Colour (primary / library-only) | Orientation | Bed footprint mm | Est. mass g | Est. time |
|---|---|---|---|---|---|---|
| 01 | `01_enclosure_gold.stl` | metallic gold / **white** | collar down, loop up | 70 × 70 × 94.8 h | ≈ 17 | ≈ 75–80 min |
| 02 | `02_fire_goat_white.stl` | ivory or white | crag flat on bed | 41 × 41 × 31 h | ≈ 7.5 | ≈ 35 min |
| 03 | `03_sanctuary_black.stl` | black | plinth down | 41 × 41 × 21 h | ≈ 9.4 | ≈ 45 min |
| 04 | `04_eternal_flame_red.stl` | red | hearth down | 23 × 23 × 19 h | ≈ 2.2 | ≈ 10 min |
| 05 | `05_celestial_arch_blue.stl` | blue | flat on plain back, engraving up | 34 × 55 × 4 h | ≈ 3.4 | ≈ 15 min |
| 06 | `06_universal_base_orange.stl` | orange (or terracotta / bronze) | foot down | 70 × 70 × 15.5 h | ≈ 22 | ≈ 95–100 min |
| | **Total** | | | | **≈ 61 g** | **≈ 4.6 h** |

## Recommended Cura settings (all parts)
* Material: PLA, 1.75 or 2.85 mm, whichever the library stocks. Nozzle 0.4 mm. Layer
  height 0.2 mm (0.15 mm for the goat if time allows: finer horns).
* Walls: **3 (1.2 mm)**. Top/bottom layers: 4. Infill: 15–20 % gyroid (base, sanctuary, goat).
* Supports: **off**. Adhesion: skirt (brim 5 mm for the enclosure and base if the bed is
  marginal).
* Print speed: the profile default ("Normal" / "Fine"). Cooling 100 % after the first
  layers.
* Enclosure: enable "Print thin walls"; do not use vase or spiralize mode.
* Base: the slicer will bridge two 5.5 mm rings under the deck. The default bridge
  settings are fine.

## Before the real parts: calibration (≈ 10 min + optional 2 × 25 min)
1. Print `calibration/interface_tolerance_test.stl` (plate plus pin bar, both in one file)
   on **each printer** you plan to use.
2. Snap the pin bar off the skirt. Try each square pin in the slots marked 1–4 dots
   (0.15 / 0.25 / 0.35 / 0.45 mm per side) and each round boss in the round holes.
3. Choose the tightest slot that slides in **by hand without force** and lifts out
   freely. The design uses **0.25 mm (2 dots)**. If only 3 or 4 dots fit, set
   `CLEARANCE = 0.35` (or 0.45) in `source/ignis_lock.py` and re-run `source/release.py`
   (a designer task), or print the sanctuary, goat, flame and arch on the better printer.
4. Optional: print `bayonet_test_collar.stl` and `bayonet_test_rim.stl` (25 min each) to
   rehearse the twist lock before committing to the full enclosure and base.

## Distributed printing
Parts can be printed at different libraries. The fit-critical pairs are base ↔ enclosure
(bayonet, 0.4 mm radial), base ↔ sanctuary/flame (bosses) and sanctuary ↔ arch (pins).
Printing each pair on calibrated printers is enough. Bring this guide and
`print_checklist.md`.

## Colour alternatives
* No gold available: print the enclosure **white**, so it reads as porcelain with black,
  red, blue and orange inside (`IGNIS_PALETTE=library`).
* Base: orange is primary; terracotta or bronze PLA work equally well.
* Avoid **green** for any primary part; it fights the red flame. It is acceptable for a
  future woodland module.
