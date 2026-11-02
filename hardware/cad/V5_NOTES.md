# CANIS v5 body (first pass, NOT print-verified)

`canis_v5.scad` is `canis_v4.scad` reworked around the mainboard in `hardware/pcb/`. One deck, no shelf, no Pi, no breadboard. It reuses the v4 shell, dispenser, chute, lid and castor spacer, so the printed dispenser and castor you already have still fit (their interfaces are unchanged).

Render a part: `openscad -o out.stl -D 'part="deck"' canis_v5.scad` (parts: `deck`, `shell_print`, `sensor_plate`, `n20_bracket`, `assembly`, `fitcheck`, `fitcheck2`). `stl_v5/` holds the exported STLs.

## What changed from v4

| Item | v5 |
|---|---|
| Mainboard | 4 posts, 92 x 82 hole pattern, board centre at x = 10, 22 mm above the deck. USB end faces +y (left); the board's sensor headers face the front |
| Batteries | 4xAA and 2xAA holders in two open-sided trays under the PCB, slid in from the sides |
| Motors | new `n20_bracket` (print 2) hangs under the deck; deck bolt row moved inboard to y = ±64.5 |
| Wheels | 43 mm, `track` = deck_w + wheel_t + 6 (wheel centre to centre) |
| Camera | ESP32-CAM pocket on the sensor plate, lens through the old PIR position; PIR and Pi camera removed |
| Shell | USB slot in the +y wall; wheel arches follow the new axle height |
| Removed | Pi cradle, shelf and its posts, buck mount, power-bank strap slots, AA front cradle |

## Checks run (OpenSCAD 2021.01)

- `fitcheck` (shell vs everything inside it): empty, so nothing pokes through the shell.
- `fitcheck2` pairs: only coplanar touching faces (dispenser on deck, castor on deck) and the plate-to-shell boss contact that was already there in v4.
- `print_check.py`: shell results are identical to v4's (which sliced clean). The deck needs build-plate supports under the skirt, same as v4.

## MEASURE THESE before printing anything

These are guesses in the SCAD (marked `CONFIRM`). A wrong value means a wasted print.

1. **Wheel width** (`wheel_t = 19`) and the N20 shaft length. `track` and the motor position depend on it. After printing, set `CANIS_WHEEL_BASE_MM` in `canis_config.h` to the new `track` (currently 190 mm) and `CANIS_WHEEL_DIAMETER_MM` to 43.
2. **Castor height** (`castor_h = 20.5`): mounting plate to floor. The spacer length is computed from it. Ground clearance is 29.5 mm below the deck underside.
3. **N20 motor size** (`n20_w` 12.2, `n20_h` 10.2, `n20_l` 25, including gearbox).
4. **4xAA and 2xAA holder sizes** (`AA4`, `AA2`), including the wire exit and any switch.
5. **ESP32-CAM board** (`ecam_w`, `ecam_l`, lens offset `ecam_lens`) and how far the lens module stands off the board.
6. **DevKit USB connector height and position** for the USB slot in the +y wall of the shell. The connector is about 38 mm inside the wall, so check a cable can reach it, or plan to lift the shell off.
7. **The mainboard footprint itself** (see `hardware/pcb/README.md`): DevKit row spacing and so on.

## Print order

Print the cheapest parts first: `n20_bracket` x2 and `sensor_plate`, check that the motor and the ESP32-CAM sit in them, then the deck, then the shell (the shell is the 4+ hour print).
