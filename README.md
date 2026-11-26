# Saburō v1: 135 insert for the Bronica ETR E220 back

*Saburō* (三郎) means "third son": Zenzaburō Yoshino, Bronica's founder, was one,
and this insert is the E220 shell's third film format after 120 and 220.

Parametric CadQuery model (GPL-3.0-or-later) of a manual-advance 35 mm insert
that replaces the 120/220 insert in an unmodified E220 shell. Built on the
shell and cover measurements in `measurements.md` (2026-11-25).

**Status: v1, fitted to measured geometry. A handful of values are still
assumptions (see "Still to check"). Print the fork test and one end plate
before printing the whole body.**

## How it works

| Function | Implementation |
|---|---|
| Frame | Full gate 55.8 x 35 mm, perforations exposed. The shell's own aperture is the mask. A 24 x 54 gate/mask can be added later without changing the insert. |
| Film plane | Set by the shell's inner rails A. The pressure plate (|x| <= 30.1, |y| <= 17) presses the film onto rails A only, sprung by two printed bows from a carrier bar and located by two posts, so it cannot turn. |
| Film path | Cassette (+X) -> U-turn idler roller (r 3, behind the film) -> across the gate -> U-turn capstan roller (-X) -> take-up (-X), both spools behind the pressure plate. Rollers touch the film base only. |
| Metering | The -X U-turn roller is a 4-tooth sprocket, teeth in both perforation rows (0.8 mm high), raised ~1 mm so a tooth at the bottom of the turn clears rail B. The film wraps it ~153 deg (1-2 teeth per row engaged) and drives it. A 12:39 spur pair (m0.4) turns the detent wheel once per 13 perforations: one click per frame, exactly 61.75 mm (55.8 frame + 5.95 gap), slip-free. The pressure plate is notched at the -X end in the perforation rows to clear the teeth. |
| Advance | Knob on the -X end plate -> 1:1 miter pair (12T m0.6) -> take-up spool. About 1 to 1.6 knob turns per frame. |
| Rewind | Knob on the +X end plate -> 8T pinion -> 26T crown wheel on the rewind fork. A crown wheel's teeth are radial, so the pinion sits on the crown's +X radius, the only place where they run along its axis. About 3.25 knob turns per spool turn. |
| Location in the back | End plates laid out like the original 220 insert's end frames (traced): a plug reaches 2.5 mm inside the door, and the plate, with the original frame's outline, starts 0.25 mm past the door's end edge. Nothing lies in the door's path, so it swings shut freely (checked through 45 deg, hinge on either side); its end edge lands in the step between plug and plate (light trap). The closing door clamps the insert. No lock features. |

About 22 frames per 36-exposure roll.

## Supports

Every turning part is held radially in two places and stopped axially both
ways. `python saburo.py` checks the numbers (`checks` in `out/report.json`).

| Part | Radial | Axial |
|---|---|---|
| Advance shaft | Ø4.1 reamed bore through the -X end plate and a tube up to the miter, 27.7 mm long. Play at the gear 0.05 mm (limit 0.25 module = 0.15). | Miter back face on the tube end; knob on the end plate. 0.4 mm play. |
| Rewind shaft | Ø4.1 reamed bore through the +X end plate and a boss, 10.5 mm (the cassette, lip included, must pass the boss on its way in). Play at the pinion 0.12 mm (limit 0.125). | Pinion hub on the boss; knob on the end plate. 0.4 mm play. |
| Idler, sprocket | Rods A and B in both brackets; the sprocket hub runs in the +Y bracket. | Bracket faces; the sprocket gear sits outside its bracket. |
| Take-up spool | Rod C through both side walls. | Side walls. |
| Detent wheel | Pin E in both arms of a yoke. | Yoke arms. |
| Rewind fork | Pin D in the -Y wall, tines in the spool, whose other end sits in the cradle. | Side wall; spool end. |
| Pressure plate | Two posts in the carrier: it slides but cannot turn. Notch shift at most 0.36 mm of the 0.8 mm clearance. | Bows; retainer bar. |
| Cassette | Rides on its own spool (fork and cradle); no saddles, which would over-constrain it. | Turning: the film drags the lip onto a stop bar after 3.8 deg; during rewind it meets the +X end plate after 14.5 deg. |

`python -m pytest tests` runs the fast checks (gear kinematics, bearing play,
plate rotation, rods) in a couple of seconds.

## Files

* `saburo.py`: the model. `python saburo.py` rebuilds everything, runs all
  checks, writes `out/` and exits 1 if a check fails. Its module docstring
  maps the file; every parameter is commented with its unit and purpose.
* `tests/`: fast checks for pytest.
* `render.py`: preview PNGs (iso view, film-path and gear-train sections,
  end plate: plug against the swinging door, plate against the original frame;
  body print plan with what needs support).
* `requirements.txt`: Python dependencies.
* `assembly_manual.py` -> `manual/saburo_assembly_manual.pdf`: picture-first
  assembly manual (A4): parts and 1:1 rod lengths, six assembly steps, film
  threading, fitting into the back.
* `drawings.py`: dimensioned technical drawings, generated from the model.
* `drawings/<part>.pdf`, `drawings/parameters.pdf` and
  `drawings/saburo_v1_drawings.pdf`: one A3 sheet per printed part (15) with
  three hidden-line views, overall dimensions, a table of every bore and boss
  (Ø, axis, position from the part datum), gear data, notes, the part's
  parameters and a title block, plus the parameter sheet (16 sheets in all).
* `data/cover_outer.csv`, `data/cover_inner.csv`: the cover's end profile,
  digitised from the pencil tracing.
* `data/frame_original.csv`: the original 220 insert's end frame outline, made
  by `tools/digitise_tracing.py` from the photo in `data/tracings/` (rulers for
  scale, paper edge as the film plane, pen offset removed).
* `measurements.md`: every measured value and how it was taken.
* `out/saburo_assembly.step`: the assembly, with the steel rods, dummy
  cassette, full take-up roll and shell/cover obstacle.
* `out/stl/*.stl`: printable parts in assembly coordinates (re-orient in the
  slicer), including `fork_test.stl`.
* `out/report.json`: parameters (with what reads each one), layout, rods and
  every check (interference, gear meshes, supports, cassette path and stops,
  door swing, one solid per part, body overhang when printed, unused parameters).

Coordinates: origin at the aperture centre on the film plane; +X along the film
towards the cassette, +Y towards the cover hinge (assumed), +Z to the rear.

## Running the scripts

Python 3.11 or newer: `python -m pip install -r requirements.txt` (CadQuery
brings OpenCASCADE). The title blocks use a Noto Sans CJK font for 三郎 if one
is installed; without it only those two glyphs are missing.

After changing a parameter in `saburo.py`, run these in order. Each one reads
the model, so its output can never disagree with it.

| Command | Writes | Time |
|---|---|---|
| `python saburo.py` | `out/stl/`, `out/saburo_assembly.step`, `out/report.json`; exit status 1 if a check fails | ~20 s |
| `python -m pytest tests` | nothing: fast numeric checks | ~3 s |
| `python render.py` | `out/preview_*.png` | ~15 s |
| `python drawings.py` | `drawings/*.pdf`; rebuilds each part once per parameter (~225 builds) on all cores | ~4 min on 2 cores |
| `python assembly_manual.py` | `manual/saburo_assembly_manual.pdf` | ~30 s |

Times are from the machine that built this version; yours will differ.

## Drawings

`python drawings.py` regenerates `drawings/` from the model, so the sheets always
match the STLs. Views are named by the side they are seen from (assembly axes),
which avoids any first/third-angle ambiguity. Each part's datum is the minimum
corner of its bounding box (red circle on the sheet); the table lists that
datum's position in the assembly. Bores and bosses are tagged H1, H2, ... in the
view that looks along their axis. Dimensions are model values; general
tolerance for printing is ±0.2 mm unless a note says otherwise.

Each part sheet also lists the parameters of `saburo.py` that set that part's
shape or position, by name (`group.field`, as in the code) and value. The
list is exact: every part is built through a recorder that notes each
parameter it reads.

Green tags P1, P2, ... in the views mark where each listed parameter acts.
They are found, not drawn by hand: `drawings.py` rebuilds the part with only
that parameter nudged (0.1 mm, 1 degree, or a few teeth) and compares it with
the original. The tag sits on the region that changed (at most two places
per parameter), in the view that shows it best; a moved face is shown
edge-on, so the view says where along the part it is. A parameter that only
moves the whole part is marked "pos" in the list. The last sheet, `parameters.pdf`, lists all 92
parameters with value, unit, meaning (the comment beside each one in
`saburo.py`) and the sheets they appear on; values read only by the
checks, the dummies or the report say "not on a part".

## Hardware

| Item | Qty | Use |
|---|---|---|
| 2 mm steel rod | A 41, B 42.5, C 59.5, D 4.5, E 7.5 mm | A idler roller, B capstan sprocket, C take-up spool, D rewind fork pin, E detent wheel pin (lengths from the model, drawn 1:1 in the manual) |
| 4.1 mm drill | | Ream the two knob-shaft bearings after printing |
| Cyanoacrylate | | Knobs on the D-flats, capstan gear on its hub, retainer bar on the plate posts. Each rod at one end only: A in one bracket, B in the bracket without the hub, C in one side wall, D in the side wall, E in the yoke arm on the film side. Never where a part turns. |
| Black flock or matte paint | | Inside of the body around the gate |

## Printing

* PETG with a 0.2 mm nozzle, 0.08 to 0.12 mm layers for gears, rollers and the
  fork. Resin works better for the small gears (m0.4 and m0.5).
* Body: matte black, **rear down**: the end plates' and side walls' backs share
  one flat rear plane (z 37.7) that goes on the bed, and everything grows up
  from it towards the film side. Support is needed only under the cassette
  lip stop bar (a 2.5 mm strip across the middle, 25 to 28 mm up), the detent
  yoke arms and the tips of the four roller brackets: about 265 mm² in all,
  where standing on an end plate needed support filling the whole inside.
  `out/preview_print.png` shows where; `python saburo.py` fails if a change
  adds more than 350 mm².
* Knob shafts standing. Ream both knob-shaft bearings with a 4.1 mm drill from
  the outside: the bore fit sets the gear play.
* Pressure plate: face-down on a smooth bed; the bows are arches and need no
  support. The face must be flat to within ~0.05 mm.
* Print `fork_test.stl` first and try it in a real cassette (see below).

## Using it

* Set the body to multiple exposure, so the crank only cocks the shutter.
* Cover the shell's wind-gear slot with black tape while this insert is in use
  (the 220 insert's gear normally fills it).
* Advance until the detent clicks once.

## Still to check (values marked ASSUMED or MEASURE in `saburo.py`)

1. Spool end bore and crossbar: print `fork_test.stl`, push it into the long
   end of a cassette spool, adjust `Film.spindle_bore_r` and the slot width.
2. `Shell.shell_top_z` (9.2): height where the end plates sit on the shell's
   X-end walls. The original's end frame reaches to about z 7.5 (tracing), so
   the real seat is probably lower: measure the shell end wall's top above
   rail A. If it is lower, the insert stands that much too high.
3. `Shell.cover_end_chamfer_len` (4.0): how far the cover's inner corner
   chamfers run in from its open ends.
4. C bars and their corner brackets: height above rail A. The capstan gear and
   detent wheel pass close to them at |y| 20.7 to 23.4.
5. Y extent of rails A and B (`Shell.rail_half_len`, assumed 24): the roller
   brackets pass over rail B with 0.5 mm clearance.
6. Hinge side: confirm the bump on the traced outline is the hinge (sets +Y).
   The door-swing check tries both sides, with the hinge axis assumed at
   |y| 37.5 from the cover centre, z 9.0 (`Shell.hinge_y`, `Shell.hinge_z`).
8. Door's open ends: modelled as plain 0.7 mm sheet following the inside
   trace. If there is a fold or flange at the very end, the plug may need
   trimming.
7. Cassette lip: the stop bar sits 0.5 mm ahead of where the lip meets the
   shell (lip modelled 8 mm wide, 3.8 mm deep, full length). Check that a real
   cassette drops in and stops within a few degrees.

## Known risks

* **Emulsion contact with the shell rails.** The film runs across the shell's
  rails, so every frame's picture area slides over rail A during advance. The
  planned 24 x 54 gate (thin plate in the aperture with its own edge rails,
  0.05 mm proud of rail A) removes this.
* **Tight U-turns.** The film bends at r = 3 mm at both ends. This is tighter
  than a typical take-up core; expect some curl on frames left sitting on a
  roller for a long time.
* **Small sprocket teeth** (0.8 mm): print the sprocket in resin, or PETG with
  a 0.2 mm nozzle. Don't force the advance knob past the click.
* **Rewind pinion play** is the tightest margin (0.12 of 0.125 mm). It needs
  the reamed bore: each extra 0.05 mm of clearance adds 0.12 mm at the pinion.
* **Light trap at the door's ends.** As on the original, the door's end edge
  meets the plate face across a 0.25 mm gap, then a single bend into the
  plug's step. If the test print leaks, a strip of light-seal foam on the
  plate face where the door edge lands closes it.
* **Straight crown teeth.** A crown wheel with straight radial teeth is fine for
  a hand-turned rewind, not for force. Turn the rewind knob gently.
