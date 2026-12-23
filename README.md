# Saburō v2: 135 insert for the Bronica ETR E220 back

*Saburō* (三郎) means "third son": Zenzaburō Yoshino, Bronica's founder, was one,
and this insert is the E220 shell's third film format after 120 and 220.

Parametric CadQuery model (GPL-3.0-or-later) of a manual-advance 35 mm insert
that replaces the 120/220 insert in an unmodified E220 shell. Built on the
shell and cover measurements in `measurements.md` (2026-11-25).

It should also work in the standard E120 back shell: the repair manual's
exploded views list the same rear cover and connecting set for the E120 and
the E220 back, which differ in their inserts. Not tried in an E120 yet.

**Work in progress: not test-printed since the fit was corrected.** In the
first v2 print the door's hinge lip hit the end plates' hinge-side corners
and the door would not close (2026-12-17). The model now keeps the hinge
side clear along the door's whole length, and small stops place the insert
in the open back (see "Location in the back"). Neither that nor the design
review below has been printed yet. **Print the fit gauge and try it in the back
before printing the body** (see "Fit gauge").

**Status: v2, fitted to measured geometry. v2 puts the cassette and the
take-up outside the door, through its open ends, each turned by a knob on
its own axis: no gears in the drive. A handful of values are still
assumptions (see "Still to check"). Print the fork test and one end with
its housing before printing the whole body.**

## Fit in the back, 2026-12-23

What the new readings changed (`measurements.md`, "Frame, inside"):

| Found | Fixed by | Checked by |
|---|---|---|
| The frame is 62.3 mm wide inside and its hinge-side wall 20 mm high; the model had 56.8 and 8.7. It had left out the slots of the shell's film rollers, between the window and the strips. | `Shell.frame_in_w`, `Shell.frame_wall_h`, `Layout.frame_y`. The insert was already clear of the real walls. | `interference_report`, `front_report` |
| The long walls are thicker at both ends of the back: only 58.0 mm between them there (caliper, both ends). With the tabs first drawn for 62.3 mm the body was 61.3 mm wide there and would not have gone in. | `Shell.frame_end_w` and the parameters after it, `Layout.frame_end_walls`; the flanges and the ends of the side wall keep 0.8 mm clear of them. | `front_report`, `interference_report`, `tests/` |
| The corners at the feet of the walls are rounded; the flanges assumed them square. | Flanges and tabs keep clear of a 6 mm radius (`Shell.corner_r`). | `front_report` |
| In the open back nothing stopped the insert from sliding towards the hinge. | A tab on each end plate's flange, beside the end wall, 0.25 mm from the hinge-side wall (`Insert.frame_stops`); the flange's own edge stops it 0.8 mm from the other. It goes in as long as the opening is at least 57.0 mm. | `play_report` |
| The end plates' front corners, and the housings' lowest corners away from the hinge, came down where the frame may be solid: the original has only a 64.2 mm step there. | Both are cut back to the original's flat front edge beside the step (`Layout.end_room`). | `front_report` |

**Only the body has to be reprinted for this**, and the design review below
asks for that anyway.

### Fit gauge

`out/stl/fit_gauge.stl` is a slice of the body's +X end (5 cm³, no supports,
printed as it lies in the file) with the same seat, slot, flange and tabs. It
is not on the print plate. Try it in the empty back, door open:

1. Turn the back so that you look into it from the rear with the hinge on
   the right. The gauge goes in at the end nearest to you, the small hole
   towards the hinge, the frame's end wall in the slot.
2. It should drop in and stand flat by itself. If it does not, note which of
   the two sides touches.
3. Push it towards the hinge, open the dark slide and look through the
   window from the lens side against the light. The last tooth at each end of
   the comb should be level with the side of the film roller beside it. Teeth
   and gaps are 1 mm wide: they are the scale for how far it is off (0.25 mm
   towards the hinge is as designed). Push it the other way and look again:
   it should have moved by about 1 mm.
4. Close the door over it.

## Design review, 2026-12-23

A review of the whole model found faults that its checks could not see. All
are fixed, and each now has a check that fails on the old design.
**Reprint the body, the pressure plate, both bow springs and both guide
rails**; the caps, spools, rollers, gears and knobs of an earlier v2 print
still fit. The knobs have since become bigger and got arrows (see "Knobs"
below). The new rewind knob needs the new rewind shaft: an earlier one is 1 mm
too short for it.

| Found | Fixed by | Checked by |
|---|---|---|
| With the take-up empty, the film scraped along the -X end plate's flange, emulsion side, over its full width (0.14 mm into it). | The flange leaves the film's width open until the film has come 0.3 mm inside it (`Layout.film_past_flange_z`). | `film_report`: the film itself, take-up empty to full, against every part |
| The film was creased over the pressure plate's square ends where it turns off rails A to the rollers. | 0.5 mm chamfers (`Mech.plate_lead`), which also lead the leader in. | `film_report` |
| The 0.8 mm bow springs pressed the film with 11 to 16 N (about 14 N at the advance knob's rim), were strained past 2 %, where PETG creeps, and could bow the plate by 0.1 to 0.3 mm. | 0.5 mm strips: 2.7 to 3.9 N, 1.4 %. Two ribs on the plate's back: bow under 0.03 mm. | `spring_report` |
| The sprocket could not be put in: it has to tilt 8 degrees to pass the second bracket, and its hub's bore stopped it at 6.6. | The bore bears over 1.2 mm in the middle and opens in cones to both faces: 11 degrees. | `support_report` |
| The pawl beam touched the side of the detent wheel's gear (no gap), and clicked with only 0.14 N, lost in the film's drag. | Beam 0.3 mm clear of the gear, 1.2 x 2 mm: 0.8 N. | `turning_report`, `spring_report` |
| The two sprocket brackets hung from the flange by their top 1.6 mm. | The flange comes down behind them over their whole height, 6 times the section. | `tests/` |

Forces are calculated for PETG (E 2100 N/mm²), not measured: read them as
"about".

## How it works

| Function | Implementation |
|---|---|
| Frame | Panoramic 55.8 x 24.5 mm: across, the shell's whole opening (rail A to rail A); up and down, two guide rails glued to the pressure plate's long edges. Each rail is an L round the film's edge: its flange guides the edge (0.15 mm play), its lip runs 0.3 mm in front of the film and masks the perforations (0.2 mm inside their inner edges). The plate is behind the film, so it cannot mask by itself; the rails reach round. Without the rails: full gate 55.8 x 35, perforations exposed. |
| Film plane | Set by the shell's inner rails A. The pressure plate (|x| <= 30.1, |y| <= 17.65) presses the film onto rails A only, sprung by two printed bow springs (0.5 mm thick, 2.7 to 3.9 N together) from a carrier bar and located by two posts, so it cannot turn. Two ribs along its back, through the posts, keep the springs from bowing it; its ends are chamfered where the film turns off rails A to the rollers. The bow springs are flat strips, printed flat (layers along them): each is bent up and its ends glued flat into two 0.6 mm grooves in the plate's back, each end against its groove's outer end. A strip 1.8 mm longer than the room between those ends stands up in place, the way a clamped strip buckles, to 0.6 mm past the carrier bar. |
| Film path | Cassette (+X) -> down off its lip -> capstan sprocket (+X, behind the film) -> across the gate -> idler roller (-X, r 3, behind the film) -> up onto the take-up core (-X). Rollers touch the film base only. 135 film is wound emulsion-in, so it leaves the lip with its emulsion towards the cassette's axis; with the cassette behind the film plane that means it comes off the cassette's inner side, downwards, and turns 18 deg at the lip towards the sprocket. |
| Spools | Both outside the door: the door is a tunnel open at both ends, and a cassette passes through its end opening, clear of the door as it swings either way. Each spool sits in a housing on its end plate, its axis at \|x\| = 41.25: as far in as a full bearing round its crank shaft allows outside the slot, i.e. outside the door's end. The cassette (axis 22.75 behind rail A) sticks out 11 mm past the original back's end, the take-up (axis 19.2) 9.9 mm; 112 mm overall against the original's 91.4. Past the back's ends the housings stay above the dark-slide handle (4.5 behind rail A). |
| Metering | The +X roller is a 4-tooth sprocket, teeth in both perforation rows (0.8 mm high), raised ~1 mm so a tooth at the bottom of the turn clears rail B. The film comes down to it from the lip and wraps it 110 deg (1-2 teeth per row engaged) and drives it. (At the -X end, on the way to the take-up, the wrap could only be 80 to 100 deg, under the 90 deg tooth pitch at the start of a roll.) A 12:39 spur pair (m0.4) on the -Y side turns the detent wheel once per 13 perforations: one click per frame, exactly 61.75 mm (55.8 frame + 5.95 gap), slip-free. The pressure plate is notched at the +X end in the perforation rows to clear the teeth. |
| Advance | Knob straight on the take-up spool's axis, above the back's -Y side: its shaft runs in a reamed boss on the take-up housing's -Y wall and is glued into the spool. About 1.3 to 2 knob turns per frame. |
| Rewind | Knob straight on the cassette's axis: its shaft runs in a reamed boss on the cassette housing's -Y wall, and two tines on its end engage the cassette spool's long end. Pull the knob out 3.5 mm and the tines leave the spool: the cassette lifts out. |
| Knobs | Both Ø17 x 7 mm, on the back's -Y side, behind its two latches. The rim has 30 round flutes for grip; a ring and an arrow are cut into the outer face. Seen from outside, the advance knob's arrow points anticlockwise (winds the film on) and the rewind knob's clockwise (winds it back). A neck as wide as the bearing's boss holds the rim 1.8 mm off the door, clear of its leather; beyond the door's end a fingertip fits behind the rim, to pull the rewind knob out. The advance knob's rim stays 3.2 mm behind the push pad of the latch beside it, the rewind knob's 6.8 mm, so both latches can still be pressed; that limits `Mech.knob_r` to 9.2. |
| Housings and caps | Each housing is a cradle under its spool (with a 90 deg V bottom, so the body prints without support) with walls at -Y and +Y. A cap fills the opening above the spool: it rests on a 45 deg chamfered step halfway up (light has to turn twice to get past it), and its inner end reaches through the slot's plane under the door's end lip, so the closed door holds it down and it comes off only with the door open. Light can reach the film only through the cap's fit and the slot, as at the end plates. |
| Location in the back | At each end of the back a 0.7 mm wall closes the interior: the frame's end wall up to 3.0 mm behind rail A, the door's end lip above it. Each end plate straddles that wall like the original 220 insert's end blocks, shaped after the end block Mark drew in SolidCraft over the original (2026-12-02): a 1.0 mm inner flange inside it (x 35.5 to 36.5), the wall in a 1.0 mm slot (36.5 to 37.5; original 0.8, widened to print), a core through the opening, and the outer plate outside (37.5 to 43.5; inner faces 75 mm apart). The flange is Mark's outline kept inside the door's sheet as it swings and clear of the rollers and film; the core and plate are his as drawn. The outer plate stands on the shell's end surfaces (M2, 2.0 mm in front of rail A) on a 1.5 mm seat along the wall and is 0.5 mm clear of them elsewhere; beside the step that goes into the frame's end its front corners stay above the original's flat front edge. Across the film the thicker ends of the frame's long walls place it, 58.0 mm apart: a tab on each flange beside the end wall comes to 0.25 mm of the hinge-side one, the flange's edge to 0.8 mm of the other, so the insert is in place before the door closes over it; the closed door leaves it about 0.5 mm in all. The door's lip swings into the slot in its own plane, so nothing is in its way (checked through 45 deg, hinge on either side); the slot is the light trap and locates the insert along X. On the hinge side (+Y), along the door's whole length, nothing passes the inner edge of the original's hinge-side roller (checked against a no-go block). Kept open only between the original's legs (|x| < 24), the end plates came 0.31 mm from the door near the hinge, and the printed insert stopped the door there (2026-12-17); now the nearest point is over 7 mm away. The closing door clamps the insert. No lock features. |

About 22 frames per 36-exposure roll.

Model checks (`python saburo.py`) include: the film touches only the sprocket,
idler, pressure plate and take-up spool, empty to full, and stays 0.2 mm off
the rest (`film_report`); nothing rubs on a turning part (`turning_report`);
the springs' forces and strains and the plate's flatness (`spring_report`); no
part meets another, the shell, the door (its traced outside included), the
hinge's room, the dark-slide handle or the latches and the fingers on them; the
whole door (traced outside, tunnel and end lips) swings open 45 deg about its
hinge past every part, the rods, the cassette and a full take-up roll
(`door_report`); the insert stands on the back's frame only by its end plates'
seats, 94 mm² each on M2, the pressure plate a film's thickness off rails A and
everything else at least 0.2 mm off the frame (`front_report`) and the frame's
walls stop it across the film, with the door open and shut (`play_report`); the
cassette drops in from above with the cap off and the rewind knob pulled out,
and turns only 5.4 deg (advance) and 3.5 deg (rewind) before it is stopped; the
gears mesh; every part prints without support except where listed.

The door is hinged near its front edge, so as it opens its far wall swings
in over the insert's top corners, up to 5 mm at the rear plane. The side
walls therefore lean in towards the top, following what the door leaves
free with the hinge on either side (`Insert.side_wall_band`).

## Supports

Every turning part is held radially in two places and stopped axially both
ways. `python saburo.py` checks the numbers (`checks` in `out/report.json`).

| Part | Radial | Axial |
|---|---|---|
| Crank shafts | Ø4.1 reamed bore through a boss on each housing's -Y wall, 7.2 mm long (no gears ride on them: the bore only keeps the knob square). | Advance: the spool's +Y stub in its blind hole, the knob on the boss. Rewind: the knob on the boss; pulled out, the collar on the wall. 0.2 mm play each. |
| Idler, sprocket | Rods A and B in both brackets; the sprocket hub runs in the -Y bracket, on a 1.2 mm land that leaves it room to tilt in. | Bracket faces; the sprocket gear sits outside its bracket. |
| Take-up spool | The advance knob's shaft (glued into its -Y end) in the boss; its +Y stub in a blind hole in the housing's +Y wall. | +Y wall; the knob on the boss. |
| Detent wheel | Pin C in both arms of a yoke. | Yoke arms. |
| Pressure plate | Two posts in the carrier: it slides but cannot turn. Notch shift at most 0.36 mm of the 0.8 mm clearance. | Bows; retainer bar. |
| Cassette | Rides on its own spool: the rewind tines at -Y, its short hub in a pocket in the housing's +Y wall. No saddles, which would over-constrain it. | Turning: during advance the film drags the lip onto the +X end plate's flange after 5.4 deg; during rewind the lip meets a stop bar under its outer face after 3.5 deg. |

`python -m pytest tests` runs the fast checks (gear kinematics, bearings,
the springs against known solutions, the film past the flange,
the spools and knobs clear of the door, the knobs clear of the latches and
their arrows pointing the right way, the cassette through the door's end
opening, the lip, plate rotation, rods, loading rule, the parameter sheets
and their tags, the STL export) in about half a minute.

## Files

* `saburo.py`: the model. `python saburo.py` rebuilds everything, runs all
  checks, writes `out/` and exits 1 if a check fails. Its module docstring
  maps the file; every parameter is commented with its unit and purpose.
* `mechanics.py`: forces and strains of the printed springs (bow springs,
  pressure plate, pawl) as plain formulas, used by `spring_report`.
* `tests/`: fast checks for pytest.
* `render.py`: preview PNGs (iso view, film-path and detent-gear sections,
  hinge-side section with the room the hinge needs; end plate: inner flange
  against the swinging door, core in the slot with the end wall and the
  door's lip, outer plate against the original frame; body print plan with
  what needs support).
* `requirements.txt`: Python dependencies.
* `assembly_manual.py` -> `manual/saburo_assembly_manual.pdf`: picture-first
  assembly manual (A4): parts and 1:1 rod lengths, seven assembly steps,
  loading, fitting into the back.
* `drawings.py`: dimensioned technical drawings, generated from the model.
* `drawings/<part>.pdf`, `drawings/parameters.pdf` and
  `drawings/saburo_v2_drawings.pdf`: one A3 sheet per printed part (16) and
  one for the fork test, each with three hidden-line views, overall
  dimensions, a table of every bore and boss (Ø, axis, position from the part
  datum), gear data, notes, the part's parameters and a title block, plus two
  parameter sheets (19 sheets in all).
* `data/cover_outer.csv`, `data/cover_inner.csv`: the cover's end profile,
  digitised from the pencil tracing.
* `data/frame_original.csv`: the original 220 insert's end frame outline, made
  by `tools/digitise_tracing.py` from the photo in `data/tracings/` (rulers for
  scale, paper edge as the film plane, pen offset removed).
* `data/end_block_plate.csv`, `end_block_core.csv`, `end_block_flange.csv`:
  the three layers of the end block Mark drew in SolidCraft (`Bronica
  Trace.sc`, 2026-12-02), as (y, z) outlines in this model's frame. Made by
  `python tools/import_endblock.py "<path to Bronica Trace.sc>"`, which reads
  the design file's B-rep directly (no SolidCraft needed) and prints the
  layers' X positions.
* `measurements.md`: every measured value and how it was taken.
* `out/saburo_assembly.step`: the assembly, with the steel rods, dummy
  cassette, full take-up roll, shell/cover obstacle, and the room for the
  hinge, the dark-slide handle and the latches.
* `saburo_body.step`: the body alone, for CAD.
* `out/stl/*.stl`: printable parts, each already turned to its print pose and
  set on the bed (lowest point z = 0, centred on x = y = 0): load and slice.
  Includes the test pieces `fork_test.stl` and `fit_gauge.stl`. The STEP assembly keeps every part in place.
* `out/saburo_assembled.stl`: the insert put together, every printed part and
  the three steel rods at their final places, in the coordinates below. To
  look at in any STL viewer, not to print. The back, the cassette and the
  film are left out so that the parts stay visible; the STEP assembly has them.
* `out/saburo_plate.stl`: all parts in one file, laid out on one 220 x 220 mm
  bed, packed as small as the packer finds (now 99 x 205 mm; parts may be
  turned 90 degrees on the bed), 6 mm apart for a brim and centred. The two
  bow springs lie just above the pressure plate, 3 mm apart. Load it as one
  object and slice. Most slicers can split it into
  objects ("split to objects") to give the body its own settings.
* `out/report.json`: parameters (with what reads each one), layout, rods and
  every check (interference, gear meshes, supports, springs, film path,
  running gaps, cassette path and stops, door swing, one solid per part, body overhang when printed, unused parameters).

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
| `python saburo.py` | `out/stl/`, `out/saburo_plate.stl`, `out/saburo_assembled.stl`, `out/saburo_assembly.step`, `saburo_body.step`, `out/report.json`; exit status 1 if a check fails | ~1 min |
| `python -m pytest tests` | nothing: checks the numbers and single parts | ~30 s |
| `python render.py` | `out/preview_*.png` | ~25 s |
| `python drawings.py` | `drawings/*.pdf`; rebuilds each part once per parameter (~420 builds) on all cores | ~11 min on 4 cores |
| `python assembly_manual.py` | `manual/saburo_assembly_manual.pdf` | ~1 min |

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

Green tags P1, P2, ... in the views mark where each listed parameter acts. They
are found, not drawn by hand: `drawings.py` rebuilds the part with only that
parameter nudged (0.1 mm, 1 degree, or a few teeth), moves it back if it moved
as a whole, and compares it with the original. The tag sits on the region that
changed (at most two places per parameter), in the view that shows it best; a
moved face is shown edge-on, so the view says where along the part it is. A
parameter that only moves the whole part is marked "pos" in the list. The last
sheets, `parameters.pdf`, list every parameter with value, unit, meaning (the
comment beside each one in `saburo.py`) and the sheets it appears on; values
read only by the checks, the dummies or the report say "not on a part".

## Hardware

| Item | Qty | Use |
|---|---|---|
| 2 mm steel rod | A 44, B 45.5, C 7.5 mm | A idler roller, B capstan sprocket, C detent wheel pin (lengths from the model, drawn 1:1 in the manual) |
| 4.1 mm drill | | Ream the two crank bearings after printing |
| Cyanoacrylate | | Advance knob's shaft in the take-up spool, rewind knob on its shaft's D-flat, capstan gear on its hub, retainer bar on the plate posts. Each rod at one end only: A in one bracket, B in the bracket without the hub, C in the yoke arm on the film side. Never where a part turns. |
| Light-seal foam or felt, 1 mm | | Optional: a strip on each cap's chamfered step, if a test roll shows a leak there |
| Black flock or matte paint | | Inside of the body around the gate |
| White paint or wax crayon | | Optional: rub it into the knobs' arrows and wipe the face clean, so that they show up on the black |

## Printing

* PETG with a 0.2 mm nozzle, 0.08 to 0.12 mm layers for gears, rollers and the
  fork. Resin works better for the small gears (m0.4 and m0.5).
* Body: matte black, **rear down**: the end plates', housings' and side
  walls' backs share one flat rear plane (z 37.7) that goes on the bed, and
  everything grows up from it towards the film side. The housings' rooms
  have 90 deg V bottoms and the caps' steps 45 deg chamfers, so they print
  as they are. Support is needed only under the detent yoke arms and pawl
  beam, the tips of the four roller brackets and the side walls' feet near
  the ends: about 220 mm² in all. `out/preview_print.png` shows where;
  `python saburo.py` fails if a change adds more than 350 mm².
* Every STL comes in its print pose (`PRINT_POSE` in `saburo.py`; `python
  saburo.py` lists each with its flat area on the bed and what overhangs):
  flat parts flat, round parts standing on an end, the pressure plate's
  film face on the bed. Support where listed here, nowhere else:

| Part | Pose | Support |
|---|---|---|
| body | rear plane down | yoke arms, pawl beam, bracket tips, wall feet (above) |
| caps | rear face down (flush with the rear plane) | none (the 1 mm tongue under the door lip overhangs 1 mm) |
| pressure plate | film face down | none (the bow springs are separate parts) |
| guide rail (2x) | lying on the lip's front face | none: the 0.8 mm hook overhangs 0.8 |
| bow spring (2x) | a flat strip, flat on the bed, 5 layers of 0.1 mm: its thickness sets the force (with its cube) | none |
| take-up spool | standing on its narrow -Y end; a 50 deg cone up to the core | none: a 1.2 mm bridge at the leader slot's end |
| rewind shaft | standing on its tines (brim) | none: the collar is a 50 deg cone |
| knobs | outer face down (the advance knob's shaft up) | none: the arrow, the ring and the face's edge slope at 50 deg |
| others | as written | none |

* The rollers, the take-up spool and the rewind shaft stand 19 to 48 mm
  tall on 10 to 26 mm²: print them with a brim.
* Ream both crank bearings with a 4.1 mm drill from the outside.
* Pressure plate: the face must be flat to within ~0.05 mm; use a smooth bed.
* Print `fork_test.stl` first and try it in a real cassette (see below).

## Using it

* Set the body to multiple exposure, so the crank only cocks the shutter.
* Cover the shell's wind-gear slot with black tape while this insert is in use
  (the 220 insert's gear normally fills it).
* Loading, with the least film lost (door open, both caps off):
  1. Pull the rewind knob out (3.5 mm). Drop the cassette into the +X
     housing, lip down and inwards, long spool end towards the knob; push the
     knob in so its tines enter the spool.
  2. Turn the take-up slot towards you with the advance knob. Film down past
     the sprocket, then push the leader along the channel between the
     pressure plate and its guide rails (in from the +X end, out at -X), round
     the idler roller, tongue into the take-up spool's slot (1.2 mm wide, 32 mm long, so a
     straight-cut end fits too). Wind one turn: the first turn of film wraps
     over the slot's mouth and holds it. Keep the film off the sprocket
     teeth for now.
  3. Turn the sprocket by hand until it clicks, then back exactly one full
     turn (4 teeth). Backwards is fine: the V-notch lets the bump out
     either way.
  4. Seat both perforation rows on the teeth without turning the sprocket.
     Put both caps on, close the door (it holds the caps down).
  5. Wind 2 clicks (the first after 4 perforations, the second 13 later).
     The next frame is the first clean one.

  Why: the sprocket and detent wheel only turn with the film, so the click
  falls wherever the wheel stood when the film went on; left to chance that
  costs up to one more frame (61.75 mm). Everything outside the cassette is
  fogged while loading, and fresh film must then travel 70.9 mm (cassette
  mouth, round the sprocket, across the window) before a whole frame of it is
  in the window. Set as above, 2 clicks move it 80.75 mm: 9.9 mm to spare for
  the few mm the cassette's lips may let fog (`Layout.fog_run`,
  `Layout.loading`). If the first frame of a test roll shows fog at its
  edge, turn the sprocket back two turns instead of one.
* Unloading: rewind with the rewind knob until the leader leaves the take-up,
  open the door, take the cassette cap off, pull the rewind knob out and lift
  the cassette out.
* After that, one click = one frame: stop at the click (it is a detent, not
  a stop; you can wind past it).

## Still to check (values marked ASSUMED or MEASURE in `saburo.py`)

1. Spool end bore and crossbar: print `fork_test.stl`, push it into the long
   end of a cassette spool, adjust `Film.spindle_bore_r` and the slot width.
2. Cassette lip: modelled as running on from the shell's tangent until it is
   3.8 mm beyond the shell (`Film.mouth_depth`), 3 mm thick. Its real shape
   sets where the film leaves it and how far the cassette turns before its
   stops: check that a real cassette drops in, lies with its lip pointing
   down at the sprocket and stops within a few degrees each way.
3. Which end has the dark-slide handle: the model keeps both housings above
   4.5 mm behind rail A past the back's ends, so either works.
4. The knobs stand on the back's -Y side (assumed to be the top, opposite the
   hinge), their outer faces 43.8 mm from the middle of the film window: 2 mm
   further out than the latches' push pads. With a prism finder on, check that
   nothing on the camera reaches back over them. The latches themselves are
   known from photos only (`Shell.latch_in_x` and the three after it): check
   that both can be pressed with the insert in and the door closed.
5. `Shell.hinge_free_half_x` (37.2): the hinge side is kept open along the
   door's whole length. At 24 (between the original's legs, from a photo)
   the printed insert stopped the door near the hinge.
6. `Shell.cover_end_chamfer_len` (4.0): how far the cover's inner corner
   chamfers run in from its open ends.
7. Y extent of rails A and B (`Shell.rail_half_len`, assumed 24): the roller
   brackets pass over rail B with 0.5 mm clearance.
8. Hinge side: confirm the bump on the traced outline is the hinge (sets +Y,
   `Shell.hinge_side`; the pin in the end photo agrees). The body and caps
   clear the door with the hinge on either side, but the knobs stand over
   the door's end on -Y: with the hinge on -Y the door would meet them after
   7 deg. Hinge axis assumed at |y| 37.5 from the cover centre, z 9.0
   (`Shell.hinge_y`, `Shell.hinge_z`).
9. Door's end lip: modelled as the 0.7 mm wall from the traced opening out to
   the door's inside further along (the tunnel). The end plates' inner flange
   grows 3 mm past the opening only where the door's inside leaves room
   while it swings; check on the test print that the flange slides behind
   the lip, and that the caps' tongues pass under it.
10. The outer plate's seat (`Mech.end_seat_w`, 1.5 mm along the end wall) and
    relief (`Mech.end_relief`, 0.5 mm): the original stands on its lowest steps
    and has others 0.5 mm higher; where exactly those steps are was not
    measured. If the plate rocks, or meets a raised part of the shell's end
    surfaces, adjust these two.
11. Where the thicker ends of the frame's long walls stand across the film
    (`Shell.frame_end_hinge_y`): the width between them is measured (58.0),
    their place beside the window comes from photos, to about 0.2 mm at one
    end and 0.5 at the other. An error there moves the picture by as much;
    it does not keep the insert from going in. The fit gauge's comb shows it.
12. The rounded corners between the frame's strips and long walls
    (`Shell.corner_r`): the radius is not measured, 6 mm is taken to be on
    the safe side. Lay an AAA battery (10.5 mm) in the corner: if it touches
    strip and wall, the radius is under 5.3 mm and everything clears. The
    shell's film rollers beside the window are taken to stand no higher than
    rail B; the roller brackets pass over them with 0.5 mm.
13. The springs' forces (`spring_report`): lay the plate, film side down, on
    a kitchen scale and push the carrier 0.35 to 0.6 mm onto the springs. It
    should read about 270 to 400 g; change `Mech.bow_t` if it is far off
    (10 % thicker presses a third harder).

## Known risks

* **Emulsion contact with the shell rails.** The film runs across the shell's
  rails, so every frame's picture area slides over rail A during advance. A
  gate in the shell's aperture with its own edge rails, 0.05 mm proud of rail
  A, would remove this; the guide rails on the plate do not.
* **Threading the channel.** With the guide rails on, the film can't be laid
  onto the plate from the front: its leader has to be pushed 55 mm along the
  channel between plate and rails (0.43 mm deep, flared to 0.83 mm at both
  ends). A leader cut square with
  rounded corners goes in most easily.
* **Film bends.** The film turns 18 deg as it leaves the cassette's lip and
  wraps the sprocket (r 3) and the idler (r 3) at the ends of the gate; frames
  left sitting on a roller for a long time may curl.
* **Small sprocket teeth** (0.8 mm): print the sprocket in resin, or PETG with
  a 0.2 mm nozzle. Don't force the advance knob past the click.
* **Sprocket wrap.** 110 deg over a 90 deg tooth pitch: always at least one
  tooth per row engaged, but fewer than v1's 153 deg. If a test roll shows
  uneven spacing, a guide that presses the film onto the sprocket is the fix.
* **Light trap at the ends.** As on the original, the back's end wall (frame
  wall below, door lip above) sits in a slot in each end plate, with 0.05 mm
  inside and 0.25 mm outside (the original has 0.05 each side). In front of the
  rollers, sprocket and capstan gear (up to 8 mm behind rail A) there is no
  room for the inner flange, so there the trap is the slot's outer side and
  one bend over the frame wall's top. Each cap's fit is a 0.1 mm gap with a
  45 deg step. If the test print leaks, light-seal foam or felt in the slot
  or on the step closes it.
* **Caps held by the door.** Each cap is held down at its inner end by the
  door's end lip and rests on its step; its outer end is held only by its
  fit. If one lifts there, a strip of tape over it is enough.
* **Size.** 112 mm long against the original's 91.4: the spools stand out
  11 and 10 mm past the back's ends.

## Lessons from Bronica's own 135 back

Bronica's repair instructions for the ETRS film back 135 N/W (exploded views
and repair notes, 1983 to 1984) confirm Saburo's layout and name its weak spots:

* The original also turns the film around a gate roller in a holder next to
  the pressure plate, and the pressure plate belongs to the frame the film is
  threaded through, as in Saburo.
* Picture overlap was its main fault: a slipping wind clutch, and sprocket
  shafts whose staking in the sprocket gear came loose. Saburo's equivalent is
  the capstan gear glued on the sprocket hub: glue it well and check it cannot
  slip before loading film (the Ø3 hub around the Ø2 rod leaves no room for a
  key).
* Streaks on the film came from a gate roller that did not turn: check that
  both rollers spin freely on their rods.
* Light leaked around the sprocket chamber; Bronica coated it black. Keep the
  inside around the gate and the end plate faces matte black.
* Play in the rewind shaft made it miss the cassette spool: hence the reamed
  bearings and the fork test.

Bronica's own 135 N and 135 W inserts share one housing of their own, built for
horizontal transport; they do not fit a 120/220 housing, which is built for
vertical roll-film transport. Saburo puts horizontal transport into the E220
housing, so it borrows the 135 W insert's ideas (side plates carrying the
spools, a flat front frame round the pressure plate, a cassette dropping into
a U-notch, the spools outside the film chamber) but none of its dimensions.

The repair manual for the E120/E220 back itself (ETRSi "Film Back-Ei") shows
the insert Saburo replaces and the shell it sits in:

* Its insert is a central frame joining two end blocks, with two long rollers
  and the spools on axles that run between the end blocks, and the pressure
  plate sprung on the frame by an X-shaped leaf spring. With 120 film running
  along Y, everything that turns lies along X and the end blocks hold it.
  Saburo runs 35 mm film along X, so its rollers lie along Y and hang from the
  end plates on brackets: that is why they reach past the end plates' flat
  edge where the original's frame has none.
* Light: Bronica allows no gap over 0.3 mm between the shell and the rear
  cover. Saburo's door gap at the end plates is 0.25 mm. Photos of an original
  E120 insert show a felt pad on the end block's corner where the door edge
  lands: the same place Saburo's end plates may need a strip of felt or foam.
* Rails and plate (bronica-etr.com, "Using 220 inserts for 120 film"): the
  inner rails (A) carry the film and set the film plane; the pressure plate
  rests on the outer rails (B), so the B-to-A step sets the film gap (the 220
  plate has two 3 mm wide depressions where it meets rail B, to sit closer).
  An X-shaped leaf spring under the plate pushes it against rail B. Saburo's
  plate presses 35 mm film straight onto rail A and does not use rail B; the
  measured 0.1 mm step (`Shell.outer_rail_step`) only matters for the film
  crossing the rails.
* The film plane is set by rails A and the thickness of what lies between film
  and plate: 120 film has backing paper there, 135 film has none. Saburo's
  plate therefore sits only the film's 0.13 mm behind rail A
  (`Layout.plate_z0`), not where a 120 plate would sit.
* In a healthy insert the plate stands just above the counter rollers and
  drops below them when pushed. Bronica-etr.com's tension test: 75 gsm paper
  (about 0.1 mm a sheet) between plate and a flat surface: one sheet slides
  freely, two drag slightly, three need the plate pushed down. Worth repeating
  on Saburo's plate with one and two sheets against film's 0.13 mm.
* Frame spacing in the original is set by the counter roller turning, not by
  the take-up spool, as with Saburo's capstan.
* The rear cover is meant to touch the insert when it closes, so the door holds
  the insert down. Saburo's rear plane stops 0.45 mm short of the door, and
  the pressure plate's bow springs push the insert back until its caps meet
  the door's end lips, 0.25 mm; to be checked on the test print together
  with the end plates' seat on the shell (`Mech.end_seat_w`, `Mech.end_relief`).
