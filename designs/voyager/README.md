# Voyager · R5 Astrolabe

Turn the scalloped wheel beneath the blue basket to rotate the ship and spindle
inside the ivory crown. The [print and assembly guide](ASTROLABE.md) covers
the four parts, cord attachments, fit coupons and physical tests still needed.

From the repository root, choose a fresh output directory and run

```sh
uv run --extra cad python designs/voyager/release_turn.py build/voyager-r5 --astrolabe
```

Open `build/voyager-r5/kit/turn.html` for the interactive model.
Use the four STLs in `kit/print/` for slicing. Their print orientations are
already applied. The files in `kit/parts/` use the assembly's local coordinates.
Generated kits stay under the ignored `build/` directory.

## Design history

- R1 explored flat porthole, storm and compass silhouettes in `voyager.py`.
- [R2](EGG.md) introduced the open egg and lattice basket.
- [R3](SWELL.md) moved the frame joint to the foot.
- [R4](TURN.md) introduced the thumbwheel. Omitting `--astrolabe` builds R4.
- [R5](ASTROLABE.md) combines the rotating mechanism with the equatorial joint.
  Keep parts from each revision together.
