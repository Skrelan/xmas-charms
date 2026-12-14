---
name: agentic-cad
description: Design and inspect original printable objects with local cadkit tools, including solid CAD, mathematical meshes, colored assemblies and manufacturing packages. Use when authoring physical geometry with Python.
compatibility: Python 3.12, uv, installed cadkit; optional build123d extra for solid CAD.
---

Write geometry directly with build123d, NumPy or Trimesh. Cadkit supplies deterministic
build, inspect, render, validate and packaging tools; no model calls or design templates.

A script defines `build(output: pathlib.Path) -> None`. Create `Design("identity")`,
`design.add("part-id", upstream_geometry, color="#336699")`, then `design.write(output)`.
All dimensions are mm, right-handed Z-up. See [contracts](references/contracts.md)
for transforms, multi-part metadata and exact tool behavior. For original geometry
examples, read [modeling](references/modeling.md) only when needed.

Typical local loop (use a fresh output path per revision):

```bash
cadkit doctor
cadkit build design.py -o build/rev1 --timeout 120
cadkit inspect build/rev1/assembly.json
cadkit render build/rev1/assembly.json -o build/rev1/contact.png --view contact --size 320
cadkit validate build/rev1/assembly.json
cadkit analyze build/rev1/assembly.json --profile profiles/generic-fdm-pla.json
cadkit package build/rev1/assembly.json -o build/package1
```

Inspect actual model previews and revise geometry as needed. Multi-color parts print
independently; design the joins yourself. `cadkit view INPUT -o viewer.html --open`
provides offline rotation, pan, zoom and visibility. `--help` exposes each command;
`cadkit schema assembly` returns the manifest schema.

Build runs arbitrary trusted Python with process permissions, not a sandbox. Nothing
is silently repaired. Exit 0 means operation complete, 1 failed geometry/collision,
2 invalid input/runtime error, 3 unavailable dependency/check. Analysis warnings can
occur at exit 0. Reports explicitly list unsupported checks. Read
[manufacturing guidance](references/manufacturing.md) when selecting fit, support,
cleaning or durability targets. Mesh validity is not proof of printability or strength.
