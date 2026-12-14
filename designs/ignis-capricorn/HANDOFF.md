# Handoff — Ignis Capricorn (Fire Goat 2027)

Status 2026-12-14: complete six-part manufacturing package generated with cadkit and
validated computationally. **Not yet printed, sliced or drop-tested.**

Latest package: `build/ignis-capricorn-2027-r4/` (see the release log). Built by
`release.py`. Name chosen to avoid colliding with the parallel `designs/fire-goat-2027`
effort.

## Revision trail (all in build/, never overwritten)
| Rev | Change | Why |
|---|---|---|
| goat1–3 | SDF ram: rings → log-spiral horns fused to skull, neck and cheek; throat/beard fused | toy-like "headphone" horns, free-hanging beard |
| r1 | first six-part assembly: spiral tube cage, gothic tower, flame ring | baseline |
| r2 | boss/hole depth fix; Fibonacci 5 + 8 lattice; six-pier pavilion; rose window | 4.3 mm³ collision; read as a birdcage |
| r3 | woven ribbon enclosure (computed over/under weave); slim rock spine | still birdcage-like; goat sat on a "pillow" |
| r4 | lancet-curve arch with molding | arch read as a pentagon "house" |
| r5 | goat scale 0.94, lowered 2.6 mm, nearly in profile; arch air-gap slab | checks: horns 1.9 mm outside the twist envelope; rock touched the arch |
| release r3/r4 | ribbed shell base (35 → 22 g solid) | mass |

## Key decisions
* **Concept A (Arcane Sanctum) selected** over B (jali dome hides the goat, heaviest,
  hard to clean) and C (horizontal orbit rings need supports, goat small).
* **Composition chosen by the physics of the shell.** To print support-free, every
  enclosure ribbon must climb at ≥ 45°, so the dome can't taper faster than 45°. That
  envelope (`parts.inner_envelope`) dictates the goat's size and position. The arch
  silhouette is derived from it.
* **One vertical capture chain** instead of snap fits: crown funnel → arch finial → pads →
  terrace → base, with the flame under the vault.
* **Gravity-seated bayonet** instead of a flexure detent. Flexures were rejected: horizontal
  cantilevers would print as unsupported overhangs, and the brief asks to avoid snap tabs.
* **Pegs on the base, holes in the modules**, so every part prints from a flat face.

## Known gaps and honest deviations
* **Mass ≈ 61 g printed (heuristic) vs 25–35 g preferred.** Thinner ribbons and walls would
  undercut the 3–4 mm structural target. Reduction paths, in order of value: (1) ribbons
  4.6 × 2.0 → 4.0 × 1.8 (≈ −3 g); (2) base outer foot 2.4 → 1.6 mm walls (≈ −4 g);
  (3) hollow sanctuary canopy ring with a 45° internal void (≈ −3 g); (4) shorter collar
  (≈ −1.5 g).
* **Print time:** base ≈ 100 min and enclosure ≈ 80 min (heuristic) exceed 60 min. Try a
  0.28 mm layer for the base, which has no fine detail.
* **No slicer** on this machine, so overhangs, bridges and time are unverified in a real
  slicer. Load the STLs in Cura.
* **No STEP**: all geometry is mesh-derived.
* **Axial rattle:** the interior can lift 0.6 mm (standing) to about 1.55 mm (hanging)
  before the crown funnel stops it. A compliant crescent at the arch finial could take
  this to zero in a future revision.
* Rest contact faces (arch pads, crag/terrace, plinth/deck) are face-to-face by design.
  cadkit reports them as touching, not colliding.
* `cadkit clearance` is a sampled estimate; the twist envelope margins in
  `checks.py` are the controlling numbers.

## Next steps
1. Slice all six parts in Cura (Ultimaker profile) and record real time and mass.
2. Print the tolerance coupon on two different library printers, and adjust `CLEARANCE`.
3. Print one full set, assemble, then run `docs/durability_testing.md` stages 0–3.
4. If mass matters more than the 3–4 mm structure target, apply reduction paths 1–3 and
   re-run `release.py`, which re-runs every check.
5. Future modules: follow `docs/modular_interfaces.md` and re-run `checks.py`.
