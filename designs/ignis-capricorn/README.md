# Ignis Capricorn — Guardian of the Realms (Fire Goat 2027)

A six-piece, six-colour, support-free FDM Christmas ornament for the 2027 Year of the Fire
Goat. A white spiral-horned ram stands on a mountain crag atop a black gothic observatory
pavilion. Inside the pavilion a red brazier fire burns, framed by pointed arches. Behind the
ram rises a blue lancet arch whose rose window holds a pierced eight-point star and a
crescent moon. Twelve gold ribbons enclose the whole scene, wound in an over/under weave
on a self-supporting ogive, and lock onto an orange starred base with a gravity-seated
bayonet.

Design name: **Ignis Capricorn**. Collection standard: **IGNIS-70**. All sources live in
`designs/ignis-capricorn/`.

| Item | Value | Status |
|---|---|---|
| Assembled size | 70.0 × 70.0 × 99.85 mm | computed |
| Parts / colours | 6 / 6 single-colour prints | — |
| Supports | none needed (by construction; see reports) | computed + engineering estimate |
| Estimated printed mass | ≈ 61 g (solid-material 65.5 g) | heuristic, no slicer |
| Estimated print time | ≈ 4.6 h total; base ≈ 100 min, enclosure ≈ 80 min | heuristic, no slicer |
| Assembly | tool-free, no glue, no snap tabs; 6 vertical drops + one 60° twist | computed (rigid sim) |
| Drop survival (12.2 m) | **not claimed** | unverified, see protocol |

## Files
* `design.py`: cadkit build script (six parts, colours, print transforms, connections).
* `parts.py`: generators for the enclosure, base, sanctuary, flame, zodiac crag and arch.
* `goat.py`: the Fire Goat signed-distance sculpture (log-spiral horns, fused for strength).
* `ignis_lock.py`: the IGNIS-70 interface standard (bayonet, bosses, pins, keeper).
* `ignis_lib.py`: mesh, sweep, ribbon and level-set helpers (collection-specific).
* `checks.py`: assembly-path, bayonet, capture, envelope and COM checks on exported STLs.
* `calibration.py`: tolerance coupons. `concepts.py` + `concepts/*`: the three directions.
* `release.py`: builds the full manufacturing package into a new directory.
* `docs/`: printing, checklist, assembly, cleaning, durability testing, interfaces,
  design evaluation.
* `HANDOFF.md`: state, decisions, known gaps and next steps.

## Reproduce
```bash
uv sync --locked --extra cad
uv run --extra cad python designs/ignis-capricorn/release.py build/ignis-capricorn-2027-rN
uv run --extra cad python designs/ignis-capricorn/checks.py build/<rev>/_work/build/assembly.json out.json
IGNIS_PALETTE=library uv run --extra cad cadkit build designs/ignis-capricorn/design.py -o build/ignis-white-rN --timeout 900
```
Outputs are never overwritten; use a fresh `-o` path.

## Package layout (release output)
```
assembly.json  assembly.glb  viewer.html  design.py  profile.json  README.md
parts/                    01_enclosure_gold.stl … 06_universal_base_orange.stl (print-oriented)
parts_assembled_frame/    same parts in assembly coordinates (used by assembly.json)
calibration/              interface_tolerance_test.stl, bayonet_test_collar.stl, bayonet_test_rim.stl
previews/                 assembled, front, side, rear, top, isometric, exploded, cross_section, interior_*
reports/                  geometry_validation.json, manufacturing_analysis.json, assembly_validation.json,
                          design_evaluation.md, package_summary.json
instructions/             printing.md, print_checklist.md, assembly.md, cleaning.md,
                          durability_testing.md, modular_interfaces.md
concepts/                 arcane-sanctum (selected), hidden-kingdom, celestial-guardian (+ renders)
source/                   all Python needed to regenerate
```
**STEP is not provided.** Every part is mesh-derived (implicit surfaces, sweeps and Manifold
Booleans), and cadkit only exports STEP for preserved build123d solids. Meshes are never
promoted to CAD solids.

License: CC0, as for the repository.
