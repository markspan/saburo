# Saburo: measured E220 shell / cover data (2026-11-25, Mark)

Coordinates: X along 35 mm film (across the A/B rails), Y along the A/B rails,
Z rearward from the film plane (top of inner rails A = Z 0). All in mm. X counts
from the middle between the back's end walls, +X towards the dark slide's end;
the rails have their middle at X = -1.65 (2026-12-26, below).

| Item | Value (mm) | Method |
|---|---|---|
| Shell wall to wall (E-E), X, at rail level | 73.1 | caliper inside jaws |
| Outer rails B: outer-outer / inner-inner | 68.1 / 64.5 | caliper -> width 1.80, centre +-33.15 |
| Inner rails A: outer-outer / inner-inner | 59.7 / 55.8 | caliper -> width 1.95, centre +-28.88 |
| Gap A-B | 2.4 | derived |
| Gap B-wall | 4.15 at the dark slide's end, so 0.85 at the gears' end | caliper, 2026-12-26 (first taken as 2.5 at both) |
| Step B above A (220 film gap) | 0.10 | depth rod, both sides identical. Photos show 0.25 to 0.4: the model takes 0.4 |
| Floor beside rails (R) below film plane | 1.52 | depth rod (4.12 - 2.60) |
| Dark slide surface below film plane (G) | 3.25 | depth rod |
| Closed-cover space, dark slide to cover floor (centre) (F) | 41.4 | crushed foil: about 1 too much, see 2026-12-28 below |
| Edge of the door's end lips, behind film plane | 35.0 | caliper, 2026-12-28 (F - G - 2.1 had given 36.05) |
| -> Cover floor centre, behind film plane | 37.1 | +2.1 (D2/D3 vs D1) |
| Cover floor next to high walls, behind film plane | 40.2 (hinge) / 40.4 (far) | +3.1 / +3.3 (D4/D5 vs D1) |
| Cover floor below high-wall rim (centre) | 30.3 | E1 32.3 - 2.0 rule |
| -> High-wall rim, behind film plane | 6.8 | 37.1 - 30.3 |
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
* `data/cover_inner.csv` and `data/cover_outer.csv` count z from the edge of the
  end lip: the tracing shows the door, not how high it stands (2026-12-28).
* Outside back of cover: 5.45 behind that edge, pen line included (caliper: 5.0).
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
* Their tops are at z = 13.6, the floor between them, outside the film
  rollers, at z = -0.1 (+-0.2). Corner radius at their feet about 2. Where they
  start and stop along the film: see 2026-12-26, below.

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
  wall_x 36.55 (inside) and cover_end_x 37.2 (outside), 0.65 apart. The door's own
  length less two lips, 74.4 - 1.4, leaves 73.0 between its lips, 0.1 less than
  between the frame's walls: `Layout.lip_x` leaves room for both.
* G4, where the frame's end wall top edge (the part that goes into the slot
  from the front) sits: from the photos of 2026-12-26, below.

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

The shut door's open end (photos of 2026-12-23 and 2026-12-26, along the back
from the gears' end; both measured anew on 2026-12-27)
* The camera's place is fitted to all that is known in each photo: the door 74.4
  long, the frame's walls 58.0 apart, how far along the back each of them stands.
  Heights then hang on the frame's outer rim (z = 3.0) or on the tops of the long
  walls' ends (z = 13.6), which do not quite agree. So each photo gives two values.
* The edge of the end lip at the door's floor, z:

  | Reading | hung on the rim | on the walls' ends |
  |---|---|---|
  | photo of 2026-12-23 | 36.05 +-0.15 | 36.3 +-0.15 |
  | photo of 2026-12-26 | 34.9 +-0.15 | 35.9 +-0.2 |
  | both photos at once | 35.85 +-0.2 | 36.2 +-0.15 |

  The door's leaf springs, level with the lips, are at 35.8 +-0.3 in the video.
  The caliper says 35.0 (next section). The 36.05 that the model had until then
  was no reading of the lip: it hung on the crushed foil.
* Until 2026-12-27 this list said 36.85 to 36.9, from the first of those photos.
  That was wrong: it took the ends of the frame's walls, which gave the scale, to
  stand at the door's end. They stand 3.4 further in.
* Seen from the end the lip is 4.3 to 4.4 high, from its edge to the door's
  outside. Right behind it the door's floor is as deep as in the middle.
* The lip's edge at the sides, y at the latches' side and at the hinge's, both
  photos at once: -29.8 and 32.1 at z = 18; -28.9 and 30.8 at 22; -27.8 and 29.7 at
  26; -26.4 and 28.4 at 30; -25.1 and 27.5 at 33. The pencil tracing
  (`data/cover_inner.csv`) lies within 0.6 of that, mostly inside it.
* The hinge's pin: y = 35.1 to 36.0, z = 7.5 to 8.4. Inside the door, on that side,
  there is only a thin strip along its whole length, at y = 31.8, z = 14.8 to 16.4.

How high the shut door stands (Mark, caliper, 2026-12-28)
* The back shut and empty, at its gears' end, some 15 beside the middle. Depth rod
  from the door's outside straight down past its end to the floor outside the end
  wall (M2): 42.0. Jaws from the door's outside to the edge of its end lip: 5.
* So the door's outside is at z = 40.0, the lip's edge at 35.0 and the door's
  inside floor, 2.1 further, at 37.1. That is 1.05 nearer to the film than the model
  had them. Those heights hung on one reading of crushed foil (F). Foil that is
  not pressed quite flat reads too much, never too little.
* What speaks for it: the original's end blocks, which close the back beside the
  door, have their backs at z = 39.9 (F1 and the depth of 37.0), level with the
  door's outside.
* What leaves some doubt: in the photos that lip is 4.3 to 4.4 high, from its edge
  to the door's outside, not 5, and its edge lies between 34.9 and 36.3. The door
  has a raised frame on its outside, some 0.7 high, from y = -22 to 12. If the
  caliper lay on that for both readings, or for neither, they are right together.
  If only the jaws did, the lip's edge is at 35.7.
* The model takes 35.0 (`Shell.cover_lip_z`), and with it moves all that was
  measured on the door itself: floor, rim, leaf springs and both tracings. The
  insert has to fit under a door that stands so low. It also has to work under one
  that stands where the foil had it: felt and springs reach that far
  (`Shell.cover_lip_out`).
* Still to be read, to be sure of it, both clear of the door's outside: with the
  door shut, from the edge of that lip down to the top of the frame's end wall
  below it; with the door open, from there down to the floor outside. The two
  together should come to 37.0. The insert fits from 36.6 on, up to 38.1.

Door's leaf springs (photos and video, 2026-12-23)
* On the door's floor, near each open end, lies one bowed strip across the
  door: |x| = 28.4 to 34.3, feet at about y = -22 and 22, the flat top of the
  bow in the middle, at z = 35.8 with the door shut on nothing (+-0.3). Mark,
  2026-12-26: as good as level with the end lips, less than a paper's thickness
  below them. So the model takes the lips' own height (`Shell.door_spring_z`).
* Their force is not measured. For steel strips of that size it comes to about
  4 to 16 N per mm.

The back's two ends (Mark, caliper and photos of the empty back, 2026-12-26)
* The rails are not midway between the end walls. From rail B to the end wall at
  the dark slide's end: 4.15 (caliper). With the rows above that puts the middle
  of rails and window 1.65 from the middle between the end walls, towards the
  gears, and leaves 0.85 at their end. The photos had shown the same, 0.4 off.
* Photos: the camera's place worked out from what is known (rails, window, end
  walls, door). Readings +-0.3 along and across the film, +-0.2 in height, unless
  given.
* Rails A end at |y| = 20.6, rails B at 22.3.
* The end walls' tops: z = 2.1 to 2.5. In the corners, beside the long walls,
  they rise to z = 5.0, between y = -28.0 and -29.8, and between 28.9 and 30.15. The
  one at the gears' end has a cut-out from y = -5.8 to 4.7, for the original's
  gears. How deep that is does not show.
* The long walls' thicker ends reach from |x| = 31.4 (gears' end) and 33.0 (dark
  slide's end) to 33.8 and 34.3. Past those the corner is open as far as the end
  wall and 3.8 deep, with a rib at about z = 5 along its outer side.
* On that rib the back has foam of its own, in all four corners: at the latches'
  side from z = 5.0 to 8.9. It ends at |x| = 36.2 to 36.8, a little deeper than the
  end wall's outer face. At the hinge the bent leaf of the door's hinge does the
  same. The shut door's ends start above that: at z = 9.1 on the latches' side and
  9.8 on the hinge's. The original insert presses the edge of its inner flange
  into that foam: there it is 1.5 thick and reaches |y| = 31.6 to 32.5, higher up 33.9.
* Outside the end wall at the dark slide's end: the floor (M2) up to x = 39.1
  (+-0.2), then in a slot a leaf spring on its edge. It holds the pin that keeps
  the dark slide's holder in place, and stands at most 2 above the floor (Mark):
  z = 0. Then a rim from x = 40.0 to 41.2, its top at z = 2.0 to 2.4, and the handle
  from there to 48.7: its top at z = -1.3, a raised strip from x = 45.9 on.
* Outside the end wall at the gears' end: the floor (M2) up to |x| = 47.3, then a
  rim. Against that rim a post, 3.8 across, its middle at |x| = 45.2, y = 25.1.
  Post and rim are level, 5 above the floor (Mark): z = 3.0. In the floor the slot
  for the gears (|x| = 43.2 to 45.8, y = -8.4 to 6.7) and three round marks, 28.75
  apart, at |x| = 39.1.
* One corner of the back has a sloping wall: at the gears' end, on the latches'
  side ("sprocket side, top": Mark). Its face is at y = -35.0, its top at z = 9.4
  beside the end wall, and 0.63 lower for every mm outwards. The hinge side is
  flat.
* The door's end lips low at the sides, from the photo of the gears' end with the
  door shut: y = -31.8 at z = 9.1, -31.0 at 11.8, -30.4 at 18.7 on the latches'
  side; 33.1 at 10.3, 33.0 at 14.2, 32.1 at 19.2 on the hinge's. The pencil
  tracing has the frame's wall ends there, which stand in front of the lips.

35 mm cassette (2026-12-24)
* Source for the model: ISO 1007:1979, millimetre columns only. It gives the
  largest and the smallest size of the cassette over its end caps, its length
  on both sides of the film's middle, the long spool end, the hole and the bar
  in the flat end, and the lip (`Film` in `saburo.py`).
* One real cassette, Agfacolor XRG 200 (Mark, caliper): long spool end 11.0
  across; drum 24.4; the lip stays inside the square round the drum; 28 across
  the diagonal, over drum and lip. All of that agrees with the standard.
