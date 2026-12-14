# Direct upstream modeling

Solid CAD script:

```python
from pathlib import Path
from build123d import Box, Cylinder
from firform import Design


def build(output: Path) -> None:
    plate = Box(30, 20, 8) - Cylinder(3, 12)
    design = Design("perforated-plate")
    design.add("plate", plate, color="#ccaa55")
    design.write(output)
```

Mathematical mesh script (an ellipsoid; arbitrary vertices/faces are also accepted):

```python
from pathlib import Path
import numpy as np
import trimesh
from firform import Design


def build(output: Path) -> None:
    mesh = trimesh.creation.icosphere(subdivisions=3)
    mesh.vertices = np.asarray(mesh.vertices) * [10, 14, 18]
    design = Design("ellipsoid")
    design.add("surface", mesh, color="#448899")
    design.write(output)
```

Use the full upstream APIs for sweeps, lofts, fillets, implicit fields and organic
meshes. External Blender modeling can export triangles/STL for ingestion; firform does
not launch Blender. Avoid lossless mesh-to-solid assumptions. Choose tessellation
resolution intentionally, inspect silhouettes, and retain editable source.

For original creative objects, translate references into broad design vocabulary:
nautical rigging, gothic tracery, flowing biomorphic ribs, geometric star patterns.
Develop original silhouettes and details instead of reproducing distinctive protected
characters, logos, props or commercial merchandise. FirForm does not determine legal
compliance or certify originality.
