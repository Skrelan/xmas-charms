# cadkit

Cadkit helps engineers create and inspect 3D models with Python. Use it to check
model dimensions, make images, inspect assemblies, and prepare separate parts for
3D printing. You can write designs yourself or use a coding agent such as Codex or
Claude Code. No AI account or API key is needed to run cadkit.

```mermaid
flowchart LR
    A[Write a Python design] --> B[Build 3D parts]
    B --> C[Inspect and view]
    C --> D{Need changes?}
    D -->|Yes| A
    D -->|No| E[Create a print package]
    E --> F[Review and slice for your printer]
```

## 1. Set up

You need a terminal, a copy of this repository, and [uv](https://docs.astral.sh/uv/getting-started/installation/),
a Python environment manager. Follow the linked instructions to install uv for your
system. Then open a terminal in the repository folder and run:

```bash
uv sync --locked --extra cad
uv run cadkit doctor
```

The first command installs Python 3.12 and the project's dependencies if needed.
The second reports which tools are available. Installation needs internet access;
normal cadkit commands work locally.

## 2. Try an example

This example builds three separate colored parts, checks them, and creates a package:

```bash
uv run cadkit build examples/assembly.py -o build/assembly
uv run cadkit inspect build/assembly/assembly.json
uv run cadkit validate build/assembly/assembly.json
uv run cadkit package build/assembly/assembly.json -o build/manufacturing
```

Look in `build/manufacturing/` for:

- `print/`: one STL file for each part, ready to review in a slicer.
- `previews/`: images of the assembled and exploded model.
- `viewer.html`: an offline interactive view. Open it in your browser to rotate,
  zoom, pan, and show or hide parts.
- `instructions.md`, `validation.json`, and `manufacturing.json`: part information,
  checks, estimates, and their assumptions.
- `assembly.glb`: a colored 3D model for compatible viewers.

Each command prints a compact JSON report in the terminal. A successful build or
validation does not guarantee a successful print. Choose a **new output folder** each
time: cadkit avoids overwriting existing files. For example, replace `build/assembly`
with `build/assembly2` and use that path in the following commands.

## 3. Make your own design

Create a file called `my_design.py`:

```python
from pathlib import Path
import trimesh
from cadkit import Design


def build(output: Path) -> None:
    design = Design("my-design")
    box = trimesh.creation.box([20, 30, 5])  # width, depth, height in mm
    design.add("body", box, color="#336699")
    design.write(output)
```

Build it and make a picture:

```bash
uv run cadkit build my_design.py -o build/my-design
uv run cadkit render build/my-design/assembly.json -o build/my-design.png
uv run cadkit view build/my-design/assembly.json -o build/my-viewer.html --open
```

You can use [Trimesh](https://trimesh.org/) and NumPy for meshes and mathematical
shapes, or [build123d](https://build123d.readthedocs.io/) for precise CAD solids.
See `examples/mathematical_mesh.py` and `examples/solid.py` for complete examples.
Dimensions are in millimeters; the Z axis points up. For a multi-part design, add
parts individually and specify their assembly and print positions. See the
[tool contracts](docs/tool-contracts.md) for details.

## Use with a coding agent

The optional skill gives Codex or Claude Code a short guide to cadkit. In this
repository, create the link for the agent you use:

**Codex:**

```bash
mkdir -p .agents/skills
ln -s ../../skills/agentic-cad .agents/skills/agentic-cad
```

**Claude Code:**

```bash
mkdir -p .claude/skills
ln -s ../../skills/agentic-cad .claude/skills/agentic-cad
```

Skip the link command if that link already exists. Restart or reload the agent
session, then invoke `$agentic-cad` in Codex or `/agentic-cad` in Claude Code.
Agent discovery has not yet been independently tested. For use in another project,
link its skill folder to this repository's `skills/agentic-cad` directory and install
cadkit in that project's Python environment.

## Before printing

Review the reports and use a slicer configured for your own printer and material.
Cadkit can estimate build-volume fit, solid-material mass, and overhang area, but it
does not currently verify wall thickness, structural strength, cleaning access, or
assembly motion. The slicer integration has not been tested with a real slicer.
Physical printing, assembly, and durability have not yet been verified. STL files
have no reliable unit or color metadata; treat dimensions as millimeters and use the
package instructions for material and color.

Only run design scripts you trust. `cadkit build` executes Python with your user
permissions; it is not a security sandbox.

## More information

- [Commands and Python API](docs/tool-contracts.md)
- [Current status and next steps](docs/development-status.md)
- [Limitations and assumptions](docs/limitations.md)
- [Architecture](docs/architecture.md) and [dependency review](docs/dependencies.md)
- [Agent evaluation prompts](evals/README.md)

To run the development checks: `uv run pytest -q`, `uv run ruff check .`, and
`uv run ruff format --check .`. This repository uses the existing [CC0 license](LICENSE).
