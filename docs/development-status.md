# Development status and handoff

2026-12-13. Working prototype; initial release is not declared complete.

Milestones 0 and 1: foundation, contracts, optional build123d CAD, arbitrary Trimesh,
STL/STEP, inspection and validation implemented and automated workflows passed on
macOS arm64/Python 3.12. Milestones 2–3: actual geometry headless previews, offline
viewer, colored GLB and three-part independent STL packaging implemented; automated
artifact checks passed, but interactive viewer behavior has not yet been manually
verified in a browser. Milestone 4 is partial: build fit, solid mass, overhang,
orientations, shelf layout, collisions and sampled clearance are implemented; wall
thickness and other advanced checks are unsupported. The PrusaSlicer adapter has not
been exercised against a real slicer. Milestone 5 is partial: shared portable skill,
installation guidance, CI configuration, examples and benchmark protocol are present;
agent discovery and remote CI have not been independently exercised.

Verification: `.venv/bin/pytest -q`: 19 passed, four Trimesh zero-volume runtime
warnings; `.venv/bin/ruff check .` and `.venv/bin/ruff format --check .` passed.
Install dependencies with `uv sync --locked --extra cad`, then run `uv run pytest -q`,
`uv run ruff check .`, and `uv run ruff format --check .`. README contains complete
build/render/package demonstration commands. On this restricted machine uv required
an external writable cache and approved network installation; normal installations
should use the documented default command.

Decisions: preserve existing CC0 license; use Pydantic contracts, Trimesh, Manifold,
Matplotlib Agg and optional build123d. Scripts execute with user permissions. STL is
unitless with mm convention; GLB uses meters/Y-up. No repair is implicit. See
architecture.md and limitations.md for numerical assumptions and unsupported checks.

Next: manually verify viewer interactions; exercise actual PrusaSlicer with explicit
profile; validate installation and tests on Linux/Windows; implement trustworthy wall
thickness only with adversarial fixtures; run actual prints, assembly, cleaning and
physical durability tests; execute paired agent benchmarks. Investigate upstream
Trimesh warnings on empty/touching Boolean results. No remote push has been performed.

Quest r2 (designs/quest) is a separate Voyager-theme design. It is a three-part
ornament: a Fibonacci 5×8 laid-rope cage, a fractal spiral sea, and a galleon that
spins on a point pivot and crown bearing. It introduces QuestLock QL48
(designs/interface), a shared twist-lock with 45° cone seats, keyed gaps, end stops,
flexure detents, and full and sector tolerance coupons. Build the kit with
`uv run --extra cad python designs/quest/release.py NEW_FOLDER`. Rigid-body checks
cover a full ship turn, lock insertion and turn, and lift limits; meshes validate.
Printing, fit on library printers, spin friction and drop durability are unverified.
Gaps found along the way are listed in docs/capability-gaps.md.
