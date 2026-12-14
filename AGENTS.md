# Working on firform
Use Python 3.12 and uv. Preserve the existing CC0 license. Geometry is in millimeters,
right-handed Z-up coordinates. Keep tools deterministic and reports explicit about
unsupported checks and estimation assumptions. Never silently repair input geometry.
Run `uv run --extra cad pytest` and `uv run ruff check .` before handing off changes.
Update docs/development-status.md when capabilities or limitations change.
