# QuestLock QL48 · shared ornament interface

Source: `questlock.py` (`collar()`, `plug()`, coupons, `SPEC`). Millimetres, Z up,
collar bottom face at z = 0, angles counter-clockwise from +X seen from above.

Any enclosure built on `collar()` accepts any scenic base built on `plug()`. Print a
cage once; swap the world inside.

## How it works

1. The base rises straight up into the collar. Three lugs pass through three gaps.
   The third gap and lug are narrower (52° / 44° against 68° / 60°), so the base
   only enters one way round.
2. Turn the base 59° counter-clockwise (seen from above; clockwise when you look at
   the underside). Two stops in the channel end the turn.
3. The lugs now sit over the three ledges. Lug undersides and ledge tops are matching
   45° cones: the joint self-centres and every surface prints without support.
4. Two flexure beams in the flange carry 0.6 mm bumps that drop into 0.4 mm dimples
   in the collar's underside. The 0.2 mm difference bends the beams, which pull the
   cones together. You feel a click at the end of the turn.

Nothing relies on an interference fit, so parts from different printers still mate.

| Feature | Value |
|---|---|
| Collar outer radius / height | 30.0 / 9.2 |
| Ledge bore radius (all scenery must pass) | 24.0 (keep scenery inside 23.6) |
| Gap and channel radius | 27.0 |
| Ledge cone | z = 1.1 at r = 24.0, rising 45° outward |
| Channel top, then 45° roof | z = 6.2 |
| Gap centres / widths | 0°, 120°, 240° / 68°, 68°, 52° |
| Lock turn, stops | 59°; stops at 209–215° and 321–327° |
| Flange | z −3.2 to 0, r 30, 1.4 mm chamfer underneath |
| Nominal clearance | 0.4 radial, 0.4 axial (vertical) |
| Lug widths | 60°, 60°, 44° |
| Flexures | 1.6 mm beams over 31.5°, bumps at 94.5° and 274.5° (before turning), r 28.4 |

Rigid-body checks (`designs/quest/checks.py`): the plug inserts from 12 mm below and
turns 0–59° with zero overlap; a further 2° hits the stops; locked axial play is
0.4 mm before the flexure preload. Printer error and friction are not modelled.

## Tolerance coupons

The release kit's `coupons/` folder has two tiers. Times are rough geometric estimates
(see `estimates.json` assumptions), not slicer output.

| File | What it checks | Rough time |
|---|---|---|
| `questlock-sector-collar.stl` | 140° slice of the collar: one gap, one ledge | ~14 min |
| `questlock-sector-plug-r0.2…0.5.stl` | 70° slice of the plug with one lug | ~8 min each |
| `questlock-collar.stl` | complete collar | ~36 min |
| `questlock-plug-r0.2…0.5.stl` | complete plug with both flexures | ~38 min each |

Notches on each plug rim count tenths of a millimetre of radial clearance. All use
0.4 mm axial clearance.

1. Print the sector collar on the printer that will make the cage, and the four
   sector plugs on the printer that will make the base. Record printer, nozzle,
   filament, slicer and settings.
2. Drop each sector plug into the gap and slide it along the channel until it sits
   over the ledge. Choose the tightest that slides with light finger pressure,
   without scraping, and does not rock once over the ledge.
3. Confirm the choice with the full collar and the matching full plug: it must
   insert, turn the full 59°, click into both detents, and stay put when shaken.
4. Reject a fit if the beam whitens or cracks, a bump shaves plastic, or the base
   can be turned back without a deliberate twist. Recheck after 24 hours; PLA creeps
   under preload.
5. Pass the chosen value as `radial=` to `plug()` and rebuild the base. Never scale
   STLs to adjust fit.

## Rules for new designs

- Enclosure: union `collar()` at the origin; ribs or walls may fuse into its top
  face but must stay outside r = 24 below z = 9.2 and out of the channel.
- Base: union `plug()`; keep everything above the flange inside r = 23.6, or it will
  not pass the ledges.
- Do not change the numbers in `questlock.py` for one design. Change them only with
  new coupons, a new interface name, and a note here: old and new parts would not mate.
