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
| Film plane | Set by the shell's inner rails A. The pressure plate (|x| <= 30.1, |y| <= 17) presses the film onto rails A only, sprung by two printed bows from a carrier bar. |
| Film path | Cassette (+X) -> U-turn idler roller (r 3, behind the film) -> across the gate -> U-turn capstan roller (-X) -> take-up (-X), both spools behind the pressure plate. Rollers touch the film base only. |
| Metering | The -X U-turn roller is a 4-tooth sprocket, teeth in both perforation rows (0.8 mm high), raised ~1 mm so a tooth at the bottom of the turn clears rail B. The film wraps it ~153 deg (1-2 teeth per row engaged) and drives it. A 12:39 spur pair (m0.4) turns the detent wheel once per 13 perforations: one click per frame, exactly 61.75 mm (55.8 frame + 5.95 gap), slip-free. The pressure plate is notched at the -X end in the perforation rows to clear the teeth. |
| Advance | Knob on the -X end plate -> 1:1 miter pair (12T m0.6) -> take-up spool. About 1 to 1.6 knob turns per frame. |
| Rewind | Knob on the +X end plate -> 8T pinion -> 26T crown wheel on the rewind fork. About 3.25 knob turns per spool turn. |
| Location in the back | End plates copy the cover's outer outline + 1 mm and carry a groove for the cover's end edge (light trap). The insert slides into the tunnel; the closing door clamps it. No lock features. |

About 22 frames per 36-exposure roll.

## Files

* `saburo.py`: the model. `python saburo.py` rebuilds everything, runs the
  fit checks and writes `out/`.
* `render.py`: preview PNGs.
* `assembly_manual.py` -> `manual/saburo_assembly_manual.pdf`: picture-first
  assembly manual (A4): parts and 1:1 rod lengths, six assembly steps, film
  threading, fitting into the back.
* `drawings.py`: dimensioned technical drawings, generated from the model.
* `drawings/<part>.pdf` and `drawings/saburo_v1_drawings.pdf`: one A3 sheet per
  printed part (15 sheets) with three hidden-line views, overall dimensions,
  a table of every bore and boss (Ø, axis, position from the part datum),
  gear data, notes and a title block.
* `data/cover_outer.csv`, `data/cover_inner.csv`: the cover's end profile,
  digitised from the pencil tracing.
* `measurements.md`: every measured value and how it was taken.
* `out/saburo_assembly.step`: the assembly, with dummy cassette, full take-up
  roll and shell/cover obstacle.
* `out/stl/*.stl`: printable parts in assembly coordinates (re-orient in the
  slicer), including `fork_test.stl`.
* `out/report.json`: parameters, layout and pairwise interference volumes.

Coordinates: origin at the aperture centre on the film plane; +X along the film
towards the cassette, +Y towards the cover hinge (assumed), +Z to the rear.

## Drawings

`python drawings.py` regenerates `drawings/` from the model, so the sheets always
match the STLs. Views are named by the side they are seen from (assembly axes),
which avoids any first/third-angle ambiguity. Each part's datum is the minimum
corner of its bounding box (red circle on the sheet); the table lists that
datum's position in the assembly. Bores and bosses are tagged H1, H2, ... in the
view that looks along their axis. Dimensions are model values; general
tolerance for printing is ±0.2 mm unless a note says otherwise.

## Hardware

| Item | Qty | Use |
|---|---|---|
| 2 mm steel rod | A 41, B 43, C 60, D 4.5, E 5 mm | A idler roller, B capstan roller, C take-up spool, D rewind fork pin, E detent wheel pin (lengths from the model, drawn 1:1 in the manual) |
| Cyanoacrylate | | Knobs on the D-flat shafts, capstan gear on its hub, retaining washer on the plate post, fork pin in the wall |
| Black flock or matte paint | | Inside of the body around the gate |

## Printing

* PETG with a 0.2 mm nozzle, 0.08 to 0.12 mm layers for gears, rollers and the
  fork. Resin works better for the small gears (m0.45 and m0.5).
* Body: matte black, standing on one end plate, supports in the groove only.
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
   X-end walls.
3. `Shell.cover_end_chamfer_len` (4.0): how far the cover's inner corner
   chamfers run in from its open ends.
4. C bars and their corner brackets: height above rail A. The capstan gear and
   detent wheel pass close to them at |y| 20.7 to 23.4.
5. Y extent of rails A and B (`Shell.rail_half_len`, assumed 24): the roller
   brackets pass over rail B with 0.5 mm clearance.
6. Hinge side: confirm the bump on the traced outline is the hinge (sets +Y).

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
