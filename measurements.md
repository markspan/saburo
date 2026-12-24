# Saburo: measured E220 shell / cover data (2026-11-25, Mark)

Coordinates: X along 35 mm film (across the A/B rails), Y along the A/B rails,
Z rearward from the film plane (top of inner rails A = Z 0). All in mm.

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
| Edge of the door's end lips, behind film plane (first taken for the floor there) | 36.05 | -2.1 (D2/D3 vs D1) |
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
positions.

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


Original 220 insert, right (winding) end block, caliper (2026-11-26 evening)
* Depth, back to the body's flat front edge: 37.0 (the tracing gave 38.5, so its
  paper edge sat about 1.5 in front of that edge; photos gave 38.0 to 38.4).
* Width (Y): 72.8 at most (towards the front), 70.0 at least (towards the back):
  the sides taper, as the tracing shows.
* F1, the lowest steps in front of the flat front edge (towards the lens): 4.90.
* F2, coupling gear tip in front of the flat front edge: 11.22.
* M1: a straight ruler laid lengthwise over the front, resting on the lowest
  steps of both end blocks (the parts that stand furthest out in front of the
  flat edge): 0.5 gap between ruler and pressure plate (plate free). So the
  plate face is 0.5 behind those steps.
* Tracing of the end block's outer face (insert standing on it): about 41 x 75
  with the pen line, so about 40 x 74: the body's 37 plus the steps, by 72.8.
  Rounded corners on the back side, square on the front side.
* Re-trace of the door ("lid of shell") at its open end: about 75 wide, 34 from
  rim to back; matches data/cover_outer.csv and cover_inner.csv.

Film back frame (shell), empty, from the rear; depths below the top of rail A
(i.e. towards the lens), caliper (2026-11-26)
* M2, the surfaces the insert's ends rest on: 2.0 at both ends.
* M3, the strips between the C bars and the side walls: 0.8 deep (both), 8.3
  wide on the door-hinge side (top in the photo), 6.5 on the other side.

Frame, inside, empty back with the door open (caliper and photos, 2026-12-23)
* A, the original end block's stepped front edge: 64.2 long; B, from its end to
  the block's edge on the hinge side: 4.5; C, the same on the other side: 4.0.
  Together 72.7; the block measured 72.8 before.
* D, between the frame's two long walls, beside an end wall: 62.3, "but walls
  are not exactly parallel" (Mark). The original's rollers, 60.3 outside to
  outside (R3), fit in it.
* The shell's film rollers, thin and nearly full length, are the "C bars"
  right beside the window (Mark), about 1.5 thick, each in a slot. They end
  at about |x| = 32 (photo).
* The corners between the strips and the long walls are rounded (Mark): the
  pale stripe beside the wall in the photo. Radius not measured.
* E, the strip on the hinge side: 8.0 (M3 gave 8.3). Asked for as "from the
  window's edge", but the arrow in the photo started past the roller, and
  only the strip beside the roller's slot fits the other readings: window
  42.0 + strips 8.0 and 6.5 + the slot twice = 62.3 (D) gives 2.9 per slot;
  the photo, scaled by the window, 2.6 (hinge side) and 2.9.
* Derived: long walls at y = -30.4 and 31.9, their middle 0.75 from the
  window's towards the hinge (the shell's is at 1.0, J1/J2). The photo puts
  them at -30.3 and 32.2 (+-0.7). From the side of each film roller that
  faces the window that makes 9.4 away from the hinge and 10.9 on the hinge
  side. Mark's caliper gave 11 for both, twice, but the corner's curve makes
  them hard to reach, and 42 + 2 x 11 = 64 is more than D (62.3, beside the end
  wall; the walls are not quite parallel). The photos below settle it: walls
  at -30.4 and 32.0 (+-0.3), as derived.
* F, that wall's height above the strip beside the window: 20.0. The photos
  below show both walls' tops 14.4 above the strip.
* G, 10.0: asked for as the gap from a roller's end to the end wall, but the
  arrow pointed at the end of the rounded corner. Not used.
* Photo of the original seated: its flat front edge meets the frame's outer
  edge in a straight seam; only the step (A) goes down inside.
* Order of assembly (Mark): the insert goes into the open frame first, then
  the hinged part, the door, closes over it.

Frame, thicker wall ends (photos and video of the empty back, 2026-12-23)
* The long walls are one piece (Mark), partly covered with faux leather, and
  thicker over the last few mm at both ends of the back. The insert has to go
  in between those ends; D (62.3) is the width between them, further in.
* Worked out from four photos together: camera positions and edges fitted to
  what is known (window 42.0, rails A and B, door 74.4 long, end wall).
  Without D as an input the fit gives 63.0 +-0.7 for it. A wall without the
  step misses the hinge side's edges at the far end by about 20 pixels.
* K, between the ends, right at the back's open ends: 58.0 at both (Mark,
  caliper). The photos alone gave 57.6 +-0.3 half-way up, opening by about
  0.05 per mm towards the rear. With K in the fit the faces are at
  y = -28.7 and 29.3 (+-0.2 at the +X end, +-0.5 at -X). The tracing of the
  door's open end (2026-11-25, door shut) follows the same walls: 57.2 inside
  the pen line, 58.0 with 0.4 for the pen on each side.
* They start at |x| = 30.4 at the -X end and 33.6 at the +X end (+-0.7),
  their tops are at z = 13.6, the floor between them, outside the film
  rollers, at z = -0.1 (+-0.2). Corner radius at their feet about 2.

Latches (photos and video of the back, 2026-12-23)
* Two latches hold the door shut, on the frame's long side opposite the hinge
  (-Y), where the knobs are. They stay on the frame when the door opens. The
  door's own two hooks, on its free edge, point forward, not outwards. So
  nothing outside the door's traced outline swings past the knobs.
* Worked out from three photos together, like the wall ends above: the -X
  latch runs from x = -19.5 to -40.0, the +X one from 22.3 to 44.2 (+-1).
  Both stand out to y = -40, and at their outer ends a push pad stands out
  further, to y = -41.6 (+-0.3). They reach from z = 0.5 to 7.5 (+-0.4).
* `Shell.latch_in_x` to `Shell.latch_top_z` cover both. How the pads move when
  pressed is not known.

Derived, with rail A top at z = 0 and z growing towards the rear
* The original insert stands on its lowest end-block steps at z = -2.0; its
  flat front edge is at -2.0 + 4.9 = 2.9; its back at 2.9 + 37.0 = 39.9.
* Its pressure plate, free, would be at -1.5: the rails push it back by about
  1.5 plus film and paper, which is the spring's working travel.
* So Shell.shell_top_z = 9.2 (ASSUMED) is far too cautious at the ends, and
  along the long sides the shell is open down to z = -0.8 between the C bars
  and the side walls.

Original 220 insert, rollers (caliper, 2026-11-26)
* R1, roller on the non-hinge side: 10.6 diameter. R2, roller on the hinge side: 8.0.
* R3, across both rollers, outside to outside: 60.3.
* R4: the roller tops are level with the (free) pressure plate face.
* So, centred on the insert: both rollers' outer edges at 30.15 from the centre;
  hinge-side roller from 22.15 to 30.15, the other from 19.55 to 30.15. Their
  fronts sit at about the level of the strips beside the window (0.8 in front
  of rail A): the M1/F1/M2 chain puts them 0.7 further forward, within its error.
* The door's hinge passes in front of and behind the hinge-side roller (Mark);
  the printed v1 body's hinge-side wall blocks the door there.

Original 220 insert, end-block slot (caliper, 2026-11-26)
* Each end block has a thin inner flange and the thick outer plate, with a slot
  between them (photo: data/../measure G_groove2.jpg, side view).
* G1 slot width 0.8; G2 slot depth 3.0 (how far the mating part goes in);
  G3 inner flange thickness 1.5.
* What goes into the slot (Mark): both the door's end edge and the frame's end
  wall, 0.7 thick. They form the 0.7 end wall of the back's interior; this fits
  wall_x 36.55 (inside) and cover_end_x 37.2 (outside), 0.65 apart.
* Still to measure: G4, where the frame's end wall top edge (the part that goes
  into the slot from the front) sits, measured like M2.

End blocks from Mark's SolidCraft design (Bronica Trace.sc, 2026-12-02)
* Mark traced the original's end block in SolidCraft over Saburo's body STL
  (print pose, 2026-11-27) and built one end block, mirrored for the other
  end. Imported by tools/import_endblock.py into data/end_block_*.csv.
* X stack: inner flange 35.5-36.5 (1.0; the original's is 1.5, G3), slot
  36.5-37.5 (1.0, end wall 36.55-37.25 inside it), outer plate 37.5-43.5
  (inner faces 75 apart), seat 37.5-39.0 on M2, relief 0.5 beyond.
* Outlines (this model's frame): plate y -35.10..37.41, z -2.0..37.7; core
  y -22.10..24.41, z 3.0..24.7; flange y -34.10..36.41, z -3.5..36.2.
* The model keeps the plate and core as drawn; the flange is cut to the
  door's inside as it swings (our door model: the tunnel, about 61 wide
  behind the end lip), to above the M3 strips, and clear of the rollers,
  sprocket, capstan gear and film; it is carried on to the rear plane so
  it prints on the bed.

Door's open ends and the dark slide (photo and Mark, 2026-12-03)
* Looking along the back with the insert out, the door is a tunnel open at
  both ends: a 135 cassette fits through its end opening (photo). The model
  checks that the cassette's section where it crosses the door's end lies
  inside what the door leaves free while it swings either way.
* Nothing on the shell intrudes more than 8 mm in from the door's side walls
  near the ends (the metal parts seen inside at one end), and past the back's
  ends the dark-slide handle stays below 4.5 mm behind rail A
  (`Shell.dark_slide_top_z`).

Door's open end, looking along the back (photo, 2026-12-23)
* Scaled by what is known (door 74.4 long, rails A and B, the walls above); each
  reading +-0.3, taken at the near end (x = -37.2).
* The edge of the end lip at the door's floor: z = 36.85 to 36.9, where the
  caliper gave 36.05 (table above). Right behind it the floor is as deep as in
  the middle. The model keeps the caliper's value for what must stay clear and
  takes the edge up to 0.85 further out where light must not get past
  (`Shell.cover_lip_out`).
* The lip's edge at the sides, y at the latches' side and at the hinge's:
  -30.75 and 32.9 at z = 14.5; -30.3 and 32.1 at 18.6; -29.3 and 31.1 at 23.4;
  -28.6 and 30.2 at 25.5; -27.3 and 29.1 at 30.0; -26.0 and 28.1 at 32.8;
  -25.6 and 27.8 at 34.2. The pencil tracing (`data/cover_inner.csv`) runs
  0.84 inside that all round.
* The hinge's pin: y = 36.3, z = 8.4. Inside the door, on that side, there is
  only a thin strip along its whole length, at y = 31.8, z = 14.8 to 16.4.

Door's leaf springs (photos and video, 2026-12-23)
* On the door's floor, near each open end, lies one bowed strip across the
  door: |x| = 28.4 to 34.3, feet at about y = -22 and 22, the flat top of the
  bow in the middle, at z = 35.8 with the door shut on nothing (+-0.3).
* Their force is not measured. For steel strips of that size it comes to about
  4 to 16 N per mm.

Frame, outside its end walls (photos, 2026-12-23)
* At the gear's end a small post: x = -43 to -44, y = 24 to 25.6, about 5 high.
* At the dark-slide handle's end a leaf spring: x about 41, y = -21 to 27, 1 to
  2 high.
* Both heights are guesses from the photos, and neither is in the model yet.

35 mm cassette (2026-12-24)
* Source for the model: ISO 1007:1979, millimetre columns only. It gives the
  largest and the smallest size of the cassette over its end caps, its length
  on both sides of the film's middle, the long spool end, the hole and the bar
  in the flat end, and the lip (`Film` in `saburo.py`).
* One real cassette, Agfacolor XRG 200 (Mark, caliper): long spool end 11.0
  across; drum 24.4; the lip stays inside the square round the drum; 28 across
  the diagonal, over drum and lip. All of that agrees with the standard.
