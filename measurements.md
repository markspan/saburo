# Saburo: measured E220 shell / cover data (2026-11-25, Mark)

Coordinates: X along 35 mm film (across the A/B rails), Y along the A/B rails,
Z rearward from the film plane (top of inner rails A = Z 0).

| Item | Value (mm) | Method |
|---|---|---|
| Shell wall to wall (E-E), X, at rail level | 73.1 | caliper inside jaws |
| Outer rails B: outer-outer / inner-inner | 68.1 / 64.5 | caliper -> width 1.80, centre +-33.15 |
| Inner rails A: outer-outer / inner-inner | 59.7 / 55.8 | caliper -> width 1.95, centre +-28.88 |
| Gap A-B | 2.4 | derived |
| Gap B-wall | 2.5 | derived |
| Step B above A (220 film gap) | 0.10 | depth rod, both sides identical |
| Floor beside rails (R) below film plane | 1.52 | depth rod (4.12 - 2.60) |
| Dark slide surface below film plane (G) | 3.25 | depth rod |
| Closed-cover space, dark slide to cover floor (centre) (F) | 41.4 | crushed foil |
| -> Cover floor centre, behind film plane | 38.15 | F - G |
| Cover floor next to high walls, behind film plane | 41.3 (hinge) / 41.45 (far) | +3.1 / +3.3 (D4/D5 vs D1) |
| Cover floor near open X ends, behind film plane | 36.05 | -2.1 (D2/D3 vs D1) |
| Cover floor below high-wall rim (centre) | 30.3 | E1 32.3 - 2.0 rule |
| -> High-wall rim, behind film plane | 7.85 | 38.15 - 30.3 |
| Inside width between high walls at rim (Y) | 61.0 | caliper inside jaws |
| Inside width between high walls at floor (Y) (W2) | 58.44 | caliper inside jaws |
| Cover tunnel length, end to end (X), outside | 74.4 | top and bottom identical |
| Whole back across insert end frames (X) | 91.4 | caliper |
| C bar to C bar, inner edges (Y) (H) | 42.0 | caliper |
| Lower C bar to shell outer edge (J1, latch side) | 15 | caliper |
| Upper C bar to shell outer edge (J2, hinge side) | 17 | caliper |
| -> Shell outer Y | 74.0 | sum; cover outer 75.0 from tracing |
| -> Aperture centre offset from shell centre | 1.0 toward latch (J1) side | (J2-J1)/2 |

Notes
* Cover is a U-channel open at both X ends, hinged along X (it is the door); the
  insert end frames cap the ends. (Earlier note: "a groove that receives the
  cover's end edge". A hinged door cannot enter a groove with an outer lip; the
  original frame, traced 2026-11-26, has none: see below.)
* 220 pressure plate: one pressed sheet, dimpled field, smooth strips at the X ends
  riding on the B rails.

Still open: insert locating/locking features, insert seating/locking features, camera wind shaft and F-release
positions, 35 mm cassette spindle end.

Cover end profile (tracing, 2026-11-25)
* Digitised from photo of pencil tracing (out/../measure/cover_profile.png).
* Outside back of cover: 41.7 behind film plane; inside floor at the open end 36.05.
* Inside width at the mouth 61.3 (caliper 61.0). Inside corners chamfered near the
  open ends: ~46 wide at the floor right at the end (58.44 mid-length).
* (Superseded by the end frame tracing below: the frame is smaller than the
  cover's outer trace, not 1 mm larger.)

Shell interface decisions (2026-11-25)
* Insert is located only by the cover tunnel and end-frame grooves; the shell's door
  clamps it. No lock features needed on the insert.
* The 220 insert's wind gear passes through a slot in a recessed pocket in the shell
  frame (outboard of the rails) into the camera body. Manual-advance insert has no
  gear. Mark will cover that slot with tape when using the 135 insert.

Original 220 insert end frame (tracing, 2026-11-26)
* Insert stood on its end frame, pressure plate face on the paper edge, outline
  traced in ballpoint; photo with two steel rulers: data/tracings/original_end_frame.jpg.
* Digitised by tools/digitise_tracing.py -> data/frame_original.csv (z, y_min,
  y_max; y about the frame centre). Scale from the rulers' 50/100 mm marks
  (15.78 px/mm along z, 15.66 along y); pen offset 0.4 mm removed (ASSUMED).
* Outline: 72.2 wide, back face 38.5 behind the film plane, rounded back corners,
  sides taper slightly towards the back. A U open towards the shell; the leg ends
  are flat at z ~5.9 (one leg) and ~7.4 (the other), where it sits on the shell.
* The second, inner line on the tracing is the insert body inside the frame,
  about 3 mm inside the cover's inner trace.
* Insert body thickness, caliper across the body: 37.0 (not the frame).
* Door sheet thickness at its open ends: 0.7 (caliper).

