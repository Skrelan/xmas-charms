# Dependency review

The locked macOS arm64 Python 3.12 environment was exercised locally. build123d
0.10.0 (Apache-2.0, OpenCascade bindings) provides solids, tessellation and STEP;
its installed metadata limits Python to <3.14. Trimesh 4.12.2 (MIT) handles meshes,
STL, GLB and topology. Manifold3D 3.5.5 (Apache-2.0) implements mesh Booleans.
NumPy and SciPy (BSD family), NetworkX (BSD), Rtree (MIT), Pydantic (MIT), Matplotlib
(PSF-based license) and Pillow (MIT-CMU) provide numerical, schema and rendering
facilities. Binary distributions can contain additional licensed components; inspect
installed distribution notices when redistributing. Upstream APIs and activity were
reviewed at [build123d](https://github.com/build123d/build123d),
[Trimesh](https://trimesh.org/) and [Manifold](https://pypi.org/project/manifold3d/).
lib3mf 2.5.0 (BSD-2-Clause) provides 3MF writing; its locked wheels cover macOS,
Linux x86-64, and Windows x86-64, not Linux arm64. The existing repository LICENSE is CC0; it has not been changed. MIT or Apache-2.0
would be reasonable options if the owner chooses a conventional software license,
subject to third-party notice obligations; no relicensing decision has been made.

The portable skill follows the [Agent Skills specification](https://agentskills.io/specification),
[Codex skill locations](https://learn.chatgpt.com/docs/build-skills), and
[Claude Code skill locations](https://code.claude.com/docs/en/skills).
