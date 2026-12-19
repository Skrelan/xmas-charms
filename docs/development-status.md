# Development status and handoff

3MF support: `firform export ... -o file.3mf` writes named colored mesh objects in
mm. `firform package` writes assembled and per-part print-space 3MF alongside STL.
Tests inspect archive structure, units, colors, positions and part counts; lib3mf
reads its own output. Full suite: 22 passed on macOS arm64; four existing Trimesh
warnings. Focused `ruff check src/firform tests` passed; repository-wide Ruff has
existing import-order failures in `designs/`.
real slicer interoperability, 3MF input, printer settings and physical prints remain
unverified. Run `uv run --extra cad pytest -q` and `uv run ruff check .`.
The lib3mf 2.5 wheels in the lock do not cover Linux arm64.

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

2026-12-14 · Voyager R2 in designs/voyager/egg.py supersedes the flat study.
Cadkit now sorts triangles across parts in a shared Matplotlib collection so the
ship can show through the cage. Average-depth sorting remains approximate for
long or intersecting triangles. Use the GLB for rotation. The egg uses mesh
geometry with no native STEP export. Its local cord and lift probes are nominal
rigid geometry checks. Slicing, printing, retention and impact remain unverified.

Voyager R3 (Swell) moves the three-part interface to the foot. Build with
`uv run --extra cad python designs/voyager/release_swell.py NEW_FOLDER`.
The optional studio.py uses Mitsuba 3.9.1 to light the actual cadkit meshes,
adding cast shadows and approximate metallic highlights absent in the default
renderer. This is a material illustration, not a filament appearance prediction.
See SWELL.md for assembly, print risks and testing. R2 parts are incompatible.

Voyager R4 in designs/voyager/turn.py adds eight paired spirals and a turning
ship. See designs/voyager/TURN.md for fit and physical checks. The local
release_turn.py routine checks centered rigid rotation at 5° intervals at
two lift positions. It cannot establish friction, tolerance stack-up, retention
or durability. The generic viewer now accepts an optional rotate_z tuple of
part IDs for a common rotation about the assembly Z axis. The slider is a
kinematic preview only. The packaged turn.html uses it for the ship and wheel.

Voyager R5 (Astrolabe) in designs/voyager/astrolabe.py restores the open
basket and equatorial joint. The thumbwheel now turns both the ship and an
openwork spindle. Use release_turn.py with --astrolabe to export the kit.
The release check adds sampled vertical spindle insertion and rejects detected
interference in the motion samples, lift paths or straight threading probes.
Details and test limits are in designs/voyager/ASTROLABE.md. No physical
print, cord, drop or long-term wear results are available.

Quest r2 (designs/quest) is a separate Voyager-theme design. It is a three-part
ornament: a Fibonacci 5×8 laid-rope cage, a fractal spiral sea, and a galleon that
spins on a point pivot and crown bearing. It introduces QuestLock QL48
(designs/interface), a shared twist-lock with 45° cone seats, keyed gaps, end stops,
flexure detents, and full and sector tolerance coupons. Build the kit with
`uv run --extra cad python designs/quest/release.py NEW_FOLDER`. Rigid-body checks
cover a full ship turn, lock insertion and turn, and lift limits; meshes validate.
Printing, fit on library printers, spin friction and drop durability are unverified.
Gaps found along the way are listed in docs/capability-gaps.md.
Quest r3 reworks only the galleon (braced square sails with yards, jib, staysails,
spanker, laid-rope topmast, longer hull) so it reads as a ship from every side; the
same rigid-body checks pass. Release now builds r3.
