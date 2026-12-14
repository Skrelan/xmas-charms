# Ember Orrery · Guardian of the Realms, 2027

A six-color Fire Goat in a scalloped observatory. Twelve raised flutes mark each horn, a crescent crowns the arch, and turning the piece around reveals the sanctuary’s pierced rose window. The portrait is a sculpted relief bust. Its flat back gives the horns a continuous printing surface.

**Prototype R6 · CC0 · millimeters · Z up.** Open [the offline viewer](viewer.html) in a browser or load [the colored GLB](assembly.glb). Rotate by dragging, use the checkboxes to isolate parts and the slider to separate the layers. The canvas uses approximate depth sorting. The [close view](previews/assembled.png) and [exploded view](previews/exploded.png) use depth-buffered triangles.

1. Take [this checklist](instructions/printing.md) to the library. Test the fit first.
2. Print one of each STL in [parts](parts/), substituting only the base if calibration requires it. Each file already lies on its print face. Use a separate length of flexible cord to lock the stack and another to hang it.
3. Follow [assembly](instructions/assembly.md), [care](instructions/cleaning.md) and [testing](instructions/durability_testing.md). Keep the prototype on a low surface until retention and hanging have been physically tested.

The assembled envelope is 71.63 × 30 × 98.70 mm. Solid PLA at 1.24 g/cm³ gives 36.45 g excluding cord. Fit, time, supports and impact performance await prints. No installed slicer was detected. The mesh pipeline has no preserved CAD solid for STEP. Edit [design.py](design.py) for geometry or see [the interface drawing in words](instructions/modular_interfaces.md) and [decision record](reports/design_evaluation.md).

## Source checkout

Git keeps the scripts, instructions and evaluation. The viewer, models, figures and JSON reports linked above are generated locally. To populate them in a clean checkout, run the following from this directory with Python 3.12. Use a fresh output name if build/r6 or build/release already exists.

```sh
uv run --extra cad cadkit build design.py -o build/r6
uv run --extra cad cadkit package build/r6/assembly.json -o build/release
cp -R build/release/parts .
cp build/release/assembly.json build/release/assembly.glb build/release/profile.json .
mkdir -p calibration reports previews
cp build/release/validation.json reports/geometry_validation.json
cp build/release/manufacturing.json reports/manufacturing_analysis.json
cp build/release/collisions.json reports/assembly_validation.json
for cmd in inspect orient layout clearance; do
    uv run --extra cad cadkit "$cmd" assembly.json > "reports/$cmd.json"
done
uv run --extra cad python verify.py
uv run --extra cad python lighting.py
uv run --extra cad python portrait.py .
uv run --extra cad cadkit section assembly.json --origin 6 0 0 --normal 1 0 0 -o previews/cross_section.png
uv run --extra cad python studies.py
```

## Build a new revision

Use Python 3.12. Run from this directory with fresh output names.

```sh
uv run --extra cad cadkit build design.py -o build/next
uv run --extra cad cadkit validate build/next/assembly.json
uv run --extra cad cadkit package build/next/assembly.json -o build/next-package
uv run --extra cad python portrait.py build/next
```

The generated assembly uses bed-oriented local parts and rigid assembly transforms. For a new edition copy the scripts into a fresh release directory with the generated parts, manifest and GLB. Create calibration/ and reports/ there. Run verify.py to generate the coupons, alternate bases and motion report, then lighting.py to customize cadkit's viewer. Check every assertion and renew cadkit reports after any geometry change. portrait.py uses VTK from the CAD extra and needs a graphics context. studies.py regenerates only the early studies in a fresh directory. Historical sketches and revisions are for inspection only. R1–3 include rejected geometry. R4 established fit, R5 refined protection and the rear window, R6 bakes print orientation into the files. Archived design.py.txt files are Python source snapshots.
