# Design evaluation — Ignis Capricorn

## 1. Concepts explored (actual 3D geometry, `concepts/`)
All three share the IGNIS-70 base and the same goat sculpture, so they compare fairly.

| Criterion (1–5) | A · Arcane Sanctum | B · Hidden Kingdom | C · Celestial Guardian |
|---|---|---|---|
| Artistic quality | 4: layered colour, gothic rose and woven shell | 4: jali dome is gorgeous in isolation | 3: reads as a globe or birdcage |
| Originality | 4 | 3: jali domes are familiar | 3 |
| Composition / goat visibility | **5**: goat framed by the arch, fire framed by the pavilion | **1**: dome hides the goat completely | 3: goat small on the planet |
| Geometric sophistication | 5: computed weave, constant-climb spirals, SDF sculpture | 4: phyllotactic star piercing | 3 |
| Durability potential | 4: redundant ribbon net, captured stack | 4: continuous shell, but heavy | 2: thin rings, horizontal spans |
| Manufacturing simplicity | 5: no supports by construction | 3: 2 mm shell with many piercings, long print | **1**: horizontal orbit rings need supports |
| Weight | 3: ≈ 61 g est. | 2: enclosure alone 23 cm³ | 3 |
| Assembly | 4: 6 drops + 1 twist | 4 | 4 |
| Cleanability | 4: 12–20 mm openings | 2: 5 mm star holes trap dust | 4 |
| Modularity | 5: IGNIS-70 terrace / core / arch slots | 3 | 3 |
| **Total** | **43** | **30** | **29** |

**Selected: A.** B's jali vocabulary survives as the eight-point stars on the base deck, the
pavilion rose and the arch, and as a future Rajput-palace module. C's planetary idea
survives as the crescent and lunar phases on the arch.

## 2. Critical self-review during iteration
* r1 looked like a **birdcage**, the arch read as two blue sticks, and the fire was hidden.
  Fixed with a woven ribbon shell, a rose window, and a six-pier pavilion that puts an
  arch on the front axis.
* The goat's first horns were plain rings ("headphones"). They are now 1.3-turn logarithmic
  spirals with annulation ridges and fused tips. The goat once sat on a pillow of rock;
  now a slim spine leaves the legs visible.
* The arch silhouette was a pentagon "house". It is now a two-centred lancet with a molded
  edge, clipped by the enclosure envelope only at the finial.
* Mechanical checks found that the horns broke the twist envelope by 1.9 mm and that the
  rock touched the arch. The goat was rescaled and repositioned until all checks passed.

## 3. Remaining aesthetic weaknesses (honest)
* From some angles the gold ribbons still cross the goat; the goat is best seen from the
  front-left three-quarter view.
* Headless Matplotlib renders cannot show material sheen. Real gold or silk PLA will read
  very differently from these flat colours. Judge from a print.
* The goat's surface detail (annulations, eyes, beard) is near the 0.4 mm nozzle limit and
  will soften in print. Use 0.12–0.15 mm layers for the goat if the library allows.
* The base is visually plain from the side (the collar covers it), and its underside is
  utilitarian.

## 4. What is computed vs estimated vs unverified
* **Computed** (reports): watertight topology of all parts; zero rest-state
  interference (only designed face contacts); collision-free insertion of each module;
  collision-free 60° twist; bayonet seat and anti-rotation when hanging; interior axial
  play; lateral slip; rotation-safe envelope margins; solid-assumption mass and COM;
  hanging tilt; rib climb angles; overhang area (cadkit analyze).
* **Engineering estimates**: printed mass and time (heuristic formula, no slicer), support-free
  printability (by geometric construction, not slicer-verified), stiffness and impact
  behaviour.
* **Unverified**: real fit across printers (use the coupon), slicing, strength, impact
  survival at any height (`durability_testing.md`), fatigue of the hanging eye, and
  long-term creep.

See `reports/assembly_validation.json`, `reports/manufacturing_analysis.json` and
`reports/geometry_validation.json` for the numbers.
