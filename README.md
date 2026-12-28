# Saburō v2: 135 insert for the Bronica ETR E220 back

*Saburō* (三郎) means "third son": Zenzaburō Yoshino, Bronica's founder, was one,
and this insert is the E220 shell's third film format after 120 and 220.

Parametric CadQuery model (GPL-3.0-or-later) of a manual-advance 35 mm insert
that replaces the 120/220 insert in an unmodified E220 shell. Built on the
shell and cover measurements in `measurements.md`.

It should also work in the standard E120 back shell: the repair manual's
exploded views list the same rear cover and connecting set for the E120 and
the E220 back, which differ in their inserts. Not tried in an E120 yet.

**Work in progress: not test-printed since the fit was corrected.** In the
first v2 print the door's hinge lip hit the end plates' hinge-side corners
and the door would not close (2026-12-17). The model now keeps the hinge
side clear along the door's whole length, and small stops place the insert
in the open back (see "Location in the back"). Neither that nor the design
reviews below have been printed yet. **Print the fit gauge and try it in the
back before printing the body** (see "Fit gauge").

**Status: v2, fitted to measured geometry. v2 puts the cassette and the
take-up outside the door, through its open ends, each turned by a knob on a
steel shaft on its own axis: no gears in the drive. It takes every 135
cassette that ISO 1007 allows, and strips of felt keep the daylight out. A
handful of values are still assumptions (see "Still to check").**

**To build one**, follow `manual/saburo_build_manual.pdf`: every step in
colour, from the print plate to the first picture. The short version, in black
and white, is `manual/saburo_assembly_manual.pdf`.

## The shut door stands lower, 2026-12-28

How high the shut door stands over the insert hung on one reading of crushed
foil. Mark took two readings with the caliper on the shut, empty back instead:
42.0 mm from the door's outside to the frame's floor, and 5 mm from there to the
edge of its end lip (`measurements.md`, "How high the shut door stands").

| Found | Fixed by | Checked by |
|---|---|---|
| The door stands about 1 mm nearer to the film than the model had it: the edge of its end lips at 35.0 mm behind the film plane, not 36.05, and its inside floor at 37.1, not 38.15. The insert reached back to 37.7. It would have kept the door from shutting by 0.6 mm. | The insert is 1.05 mm lower: its rear plane is at 36.65. In the model the whole door hangs on that one reading now (`Shell.cover_lip_z`): floor, rim, springs and tracings move with it. | all of `python saburo.py`; `tests/test_layout.py` |
| That is one reading, and photos of the lip put it up to 1.3 mm higher. | The insert works under a door that stands where the foil had it as well: there the felt still laps the lips, and the door's springs still press on the caps (`Shell.cover_lip_out`). The fit gauge tells which it is. | `seal_report`, `lid_report`, `light_report` |
| With the rear plane lower, the cassette's room came too close under the groove for the door's lip. Of the tongue that holds the two halves of the cassette's cap together less than 0.5 mm would have been left. | The cassette lies 0.2 mm lower, and a small fillet fills the groove's outer corner, where the lip never comes (`Mech.cassette_z`, `Mech.door_lip_fillet`). The tongue is 0.8 mm thick. | `cassette_report`, `lip_report`, `tests/test_layout.py` |
| More light came in beside the cassette's cap. Traced with ten times the usual number of rays between walls as smooth as glass, film showed it after four minutes, not after most of an hour as before. It crept past the painted edge of the cap into the gap beside its lid, and out of that in sight of the film. | The lids are 7 mm thick instead of 4.5, and so is what stands beside them: the gap is that much longer. And the steps in the body that the caps lie on get matt black paint too, not only the caps' own. Now it takes most of a day. | `light_report`, `tests/test_felt.py` |

Changed: the body, both caps and the fit gauge, and the lengths of the four
side strips of felt. The carrier of the pressure plate differs by 0.1 mm.

## Room for the door's end lips, 2026-12-27

At both open ends of the door a thin edge is turned inwards: its end lip. With
the door shut it stands in a groove that runs across the cap and the end plate
beside it. Mark asked whether it does not reach further into the caps than that
groove allows. It could have. So every reading there is of that lip was looked
at again, and both photos of the shut back were measured anew
(`measurements.md`, "The shut door's open end"). The heights in this section are
still those of a door that stands 1.05 mm higher: see the section above.

| Found | Fixed by | Checked by |
|---|---|---|
| The lips stand out 2.1 mm from the door's inside floor, and their grooves were only 1.9 mm deep. There was room for them just because that floor stays 0.45 mm off the insert: 0.25 mm, by the caliper. But how high the shut door stands is known to about 1 mm only. The readings put the lips' edge between 34.9 and 36.3 mm behind the film plane, and the grooves ended within that, at 35.8. | The grooves are 3.1 mm deep, about as deep as the original insert's slots (3.0). By the caliper they leave the lips 1.45 mm, by the lowest reading 0.3, and 1.0 with the insert pushed all the way against the door's floor (`Shell.cover_lip_in`). | `lip_report`; `interference_report` and `door_report`, with the lips as low as they may be |
| Along the film the lips had hardly any room either. The door is 74.4 mm long and its lips are 0.7 thick, so they stand 73.0 mm apart, and so did the inner faces of the two slots. The lips would have rubbed on them all the way down, and over a print that came out a tenth of a millimetre too long the door would not have shut. The fit gauge cannot show that: it is one end only. | Where the lips come the slots are 0.2 mm wider on their inside. That leaves a lip 0.2 mm there and 0.25 on the other side, and a bevel of 0.3 mm on the inner edge leads it in (`Mech.door_lip_gap`, `Mech.door_lip_lead`). Beside the frame's end walls, 73.1 mm apart, the slots stay as they were in the first print, which went in. | `lip_report`, `tests/test_layout.py` |
| The fit gauge ended 12 mm behind the film plane. So it said nothing about the grooves, nor about the height of the door's floor. | It goes on to the insert's rear plane and has the groove all across: the door has to shut over it (see "Fit gauge"). | `gauge_report` |
| To compare the light with the old and the new grooves it was traced with ten times the usual number of rays. The grooves make no difference. But between walls as smooth as glass the film showed the light after 5 to 10 minutes, with both, and not after the half hour that the check used to give. It came in beside the cassette's cap: along its bare edge, and through the cut in the felt there. That edge gets matt black paint (step 9 of both manuals), and felt is matt too, but the check took both to be as glossy as the print. | It takes them for matt, whatever the print is like (`Insert.paint_zone`). Traced with as many rays, that leaves half an hour or more, and it is why the paint is no luxury. | `light_report`; `tests/test_light.py`, `tests/test_felt.py` |
| Should the door's own springs be too weak to hold the insert on its seats, it can now go back as far as the door's floor. There the bow springs would have pressed with less than the insert weighs. | They are pressed in 0.65 mm instead of 0.6. That leaves 1.5 N there, and gives 3.9 N on the seats (`Mech.bow_preload`). | `spring_report` |
| The two photos put the door's hinge up to 0.9 mm lower than the model did. About a lower hinge the far side of the opening door comes further in over the insert. | The hinge is where that is worst (`Shell.hinge_z`), and the insert's rear corner on the latches' side is cut back up to 0.5 mm more. | `door_report`, `tests/test_layout.py` |

Changed: the body, both caps and the fit gauge. The bow springs, their carrier
and the pressure plate differ by less than 0.1 mm, less than a printer can tell.

## Plain caps, 2026-12-26

The arms that both caps had got a day earlier looked convoluted and fragile to
Mark. So each thing that keeps light out round the caps was taken away in turn,
and the light traced again. The arms turned out to bring nothing. Each cap is a
plain plug again, which rests on a step.

| Found | Fixed by | Checked by |
|---|---|---|
| The arms, 2 to 2.5 mm thin and up to 16 mm long, were there to carry the felt along the back's rear edge, so that it never had to be cut. A cut beside a cap does no harm: the cap's step lies right behind it. The weakest joint of all was one under the arms. | No arms, and no grooves for them in the body. The strip goes over body and cap in one piece and is cut once, along the cap. From then on the cap takes its own piece along (`Insert.seal_pieces`). | `light_report`, `tests/test_felt.py` |
| It is the step that keeps light out beside a cap, and only while the cap lies on it. | It is 1.5 mm wide instead of 1.0, and all of it carries: the cap lies on the slope and slides to the middle by itself. So there can be 0.2 mm of room at its sides instead of 0.1, and it needs less trimming (`Insert.drop_opening`). | `light_report`, with both caps 0.1 mm off their steps; `tests/test_felt.py` |
| On that step the take-up's cap is dark enough without felt round it. | Left out, and its groove with it. | `light_report` |
| Without its arms the take-up's cap could slide along the film, towards the gate. | A shoulder on both sides of its lid, as the cassette's cap had (`Layout.lid_shoulder_x`). | `hold_report` |

Can the felt beside the caps go too, so that the groove for the door's lip does
the work alone? No. Beside the take-up's cap only a thin rim of the door reaches
into that groove. Without the felt there the film shows light within a second
between glossy walls, and within half a minute even between matt ones. So that
felt stays, on the body, for good.

Changed: the body, both caps and the felt's cutting list (see "Hardware"). The
fit gauge and all other parts stayed as they were.

## Thin walls and loose parts, 2026-12-26

The question whether the edge that the insert stands on could be wider (yes)
led to two new checks, for walls too thin to print and for parts that nothing
holds. They found more, most of it there since the first v2.

| Found | Fixed by | Checked by |
|---|---|---|
| At the dark slide's end the insert stood on an edge only 0.6 mm wide: the recess for the felt took off the rest. | The felt lies higher there: a strip 2 mm wide, right under the end plate's core (`Layout.seal_front_z`). The foot below it keeps its full 1.1 mm, all the room there is beside the leaf spring, and stands on 68 mm² instead of 37. | `wall_report`: no wall is less than two printed lines wide |
| The bow springs push the pressure plate's carrier to the rear, and next to nothing held it there. Its ends stopped level with the side walls, short of the pockets in them; only at one end did it meet a sliver of the wall, which leans in. And 2.5 mm thick it bent, which took a third off the springs' force. | It is 5.5 mm thick, and at each end a nose clicks into a window in the side wall (`Insert.plate_carrier`, `Insert.carrier_windows`). | `hold_report`: moved 1 mm any way, every part meets another. `spring_report` counts what the carrier gives way |
| The end of the sprocket that carries its gear was a tube with a wall of 0.43 mm round rod B, and only glue kept the gear from turning on it. | Rod B ends inside the sprocket. What is beyond, in the bracket and the gear, is solid, with a flat for the gear (`Layout.capstan_bore_y`). | `wall_report`, `tests/test_layout.py` |
| The arms that hold the click wheel's pin were 0.4 mm thin round it. | They are 1.0 mm there. | `wall_report` |
| Where light on its way in crossed a second opening behind the first, the light check stopped it there. So it saw too little of what comes through the joints in the felt. | It goes on through (`DarkBox`). The felt of 2026-12-25 still passes, with 40 minutes between glossy walls instead of an hour or more. (The times in the older tables below are from before this.) | `tests/test_light.py` |

Changed: the body, the carrier, the pressure plate (its posts are 3 mm longer),
the sprocket and its small gear. Rod B is 40.5 mm long, not 47, and the felt has
a new cutting list (see "Hardware"). The fit gauge, both caps and all other
parts stayed as they were.

## The back's two ends, 2026-12-26

A caliper reading, answers and photos of the empty back (`measurements.md`,
"The back's two ends") showed that its ends are not alike, and that the film
rails do not lie midway between them. **The body of 2026-12-25 does not go into
the back.** This one is made for what is there.

| Found | Fixed by | Checked by |
|---|---|---|
| Beside the film rails 4.15 mm is left at the dark slide's end and 0.85 at the gears' end. The model had 2.5 at both, so the guide rails on the pressure plate came down on a film rail. | The plate and all that goes with it moved 1.65 mm towards the gears' end (`Shell.rails_x`, `Layout.off_rails`). The plate is alike at both ends now: it goes in either way round. | `support_report`, `tests/test_back.py` |
| Outside the end walls the frame is no flat floor. At the dark slide's end there are a rim, which the end plate landed on, and the leaf spring that holds the pin of the slide's holder. At the gears' end there are a post, 5 mm high, and in one corner a sloping wall. | The end plates and the housings leave each of them room, 0.5 mm or more all round (`Layout.end_front`, `Insert.frame_end_room`). The seat beside the leaf spring is 1.1 mm wide instead of 1.5. | `interference_report`, `front_report`, `tests/test_back.py` |
| The thicker ends of the frame's long walls, which place the insert, are only 1.3 to 2.4 mm long. After them comes an open corner, up to the end wall. The tabs against the hinge-side wall stood in those corners, where they stop nothing, and the side wall that stops the insert the other way was 0.3 to 0.6 mm thick. | The tabs reach in to where the walls are thick, and the side wall is 1.6 mm thick there (`Insert.frame_stops`). | `play_report`, `tests/test_layout.py` |
| In those corners the back is open beside the door. It shuts them with foam of its own, which lies deeper than the insert's felt reached. | Four pads of felt, each on a small step under a side strip, lift the strips into that foam (`Layout.seal_pads`). | `seal_report`, `light_report` |
| The door's leaf springs are level with its end lips: a little nearer than the photos showed. | The pockets for them in the caps' lids are 0.45 mm deep, not 0.7. | `lid_report` |
| On its way in the sprocket brushed past the lower edge of its second bracket. | It tilts 10 degrees instead of 8.7, still less than the 11.3 that its bearing allows (`Layout.hub_tilt_deg`). | `Assembly.blocked_ways` |

Changed: the body, both caps, the pressure plate, its two guide rails and the
fit gauge. The teeth of the small gear and of the click wheel stand at another
angle, which makes no difference. The other parts are those of 2026-12-24. The
felt has a new cutting list (see "Hardware").

## Stepped caps, 2026-12-25

The arms described here are gone again (see "Plain caps"). Traced with the light
check of today, the cut that they were made to avoid is no worse than any other
joint in the felt.

| Found | Fixed by | Checked by |
|---|---|---|
| The felt along the back's rear edge went over end plate and cap in one piece. To load a film it had to be cut through beside the cap. A cut that stands 0.2 mm open lets light in: at the cassette's end it shows after about five minutes between glossy walls, after about a day between matt ones. | Each cap has two arms that lie in the end plate's rear edge, right across the back, and carry that strip in one piece. It comes off with the cap. Going in, the cap presses it on the ends of the body's strips (`Insert.cap_arms`, `Insert.seal_pieces`). | `tests/test_felt.py` |
| The light check took the felt for one closed ring, so it did not see those cuts. | It leaves every joint in the felt 0.2 mm open, and knows the ways in round the caps' arms. It follows four times as many rays: between glossy walls the answer used to hang on a few lucky ones. | `light_report` |
| The STEP file listed the felt apart from the parts it sticks on. | Each piece hangs under the part that carries it: hide a cap in a viewer, and its felt goes too. | `tests/test_felt.py` |
| In the short manual some numbers pointed just beside their part, and one covered what another pointed at. On the body's drawing a tag did the same. | A number points at what can be seen of its part. Numbers and tags keep clear of each other and of what the others point at. | `tests/test_assembly.py`, `tests/test_drawings.py` |

The body and both caps changed; the other parts are those of 2026-12-24. The
strips of felt have new lengths (see "Hardware").

## Cassette, steel shafts and light seals, 2026-12-24

| Found | Fixed by | Checked by |
|---|---|---|
| A real cassette did not fit. The model's was up to 6 mm too short, and its long spool end pointed at the knob instead of the hinge. | The cassette is now the one in ISO 1007:1979, the largest and the smallest that the standard allows (`Film`). Its room, the pocket for its long spool end, the fork that rewinds it and the stops for its lip suit both. | `cassette_report`: both drop in, lie clear and are stopped after a few degrees |
| The rewind shaft's tines were made for a guessed spool. The standard gives a hole of at least 9.2 mm with a bar across it. | A printed fork with its slot over that bar. The rewind knob pulls out 9.2 mm to free the cassette. | `support_report` |
| The knobs' shafts were printed standing up: 4 mm thick, and weakest between their layers. | Both are plain 4 mm steel rods now, glued into the knob at one end and into the spool or the fork at the other. | `support_report` |
| Daylight came in round the door's ends and beside the caps. Followed through the model of 2026-12-23, it showed on ISO 400 film in open shade in less than a thousandth of a second at the take-up's end, and in a tenth of a second at the cassette's. | 1 mm black felt at both ends and round the take-up's cap; walls beside the spools that reach the door's lip; closer caps. | `light_report` follows daylight in through the built parts, `seal_report` measures the felt's width against the back |
| The door has two leaf springs on its floor that the model did not know. They would have met the caps. | The caps' lids carry them, and so the shut door holds caps and insert down. | `lid_report` |
| Small arms stood on the walls with sharp inside corners, which double the stress there, and the caps' square corners could jam. | Rounds (`Mech.root_r`, `Mech.cap_corner_r`). | |
| Two arrows in the assembly manual pointed the wrong way: from the rear, the body is in the way of the idler roller and the click wheel. | Both manuals now take their steps from `assembly.py`, which follows every part along its way past the parts that are there by then. | `Assembly.blocked_ways`: neither manual gets made if a part would meet something |

**Print the whole plate again** (`out/saburo_plate.stl`). Of an earlier v2 print
only the retainer bar and the click wheel would still fit. New in "Hardware": a
4 mm steel rod and the felt.

## Fit in the back, 2026-12-23

What the new readings changed (`measurements.md`, "Frame, inside"):

| Found | Fixed by | Checked by |
|---|---|---|
| The frame is 62.3 mm wide inside and its hinge-side wall 20 mm high; the model had 56.8 and 8.7. It had left out the slots of the shell's film rollers, between the window and the strips. | `Shell.frame_in_w`, `Shell.frame_wall_h`, `Layout.frame_y`. The insert was already clear of the real walls. | `interference_report`, `front_report` |
| The long walls are thicker at both ends of the back: only 58.0 mm between them there (caliper, both ends). With the tabs first drawn for 62.3 mm the body was 61.3 mm wide there and would not have gone in. | `Shell.frame_end_w` and the parameters after it, `Layout.frame_end_walls`; the flanges and the ends of the side wall keep 0.8 mm clear of them. | `front_report`, `interference_report`, `tests/` |
| The corners at the feet of the walls are rounded; the flanges assumed them square. | Flanges and tabs keep clear of a 6 mm radius (`Shell.corner_r`). | `front_report` |
| In the open back nothing stopped the insert from sliding towards the hinge. | A tab on each end plate's flange, beside the end wall, 0.25 mm from the hinge-side wall (`Insert.frame_stops`); the flange's own edge stops it 0.8 mm from the other. It goes in as long as the opening is at least 57.0 mm. | `play_report` |
| The end plates' front corners, and the housings' lowest corners away from the hinge, came down where the frame may be solid: the original has only a 64.2 mm step there. | Both are cut back to the original's flat front edge beside the step (`Layout.end_room`). | `front_report` |

### Fit gauge

`out/stl/fit_gauge.stl` is a slice of the insert's +X end, from its seat to its
rear plane (12.5 cm³, no supports, printed as it lies in the file). It has the
same seat, slot, flange, side walls and tabs, and all across it the groove for
the door's end lip. It is not on the print plate. Try it in the empty back,
door open:

1. Turn the back so that you look into it from the rear with the hinge on
   the right. The gauge goes in at the end nearest to you, where the dark
   slide's handle is: the small hole towards the hinge, the frame's end wall in
   the slot.
2. It should drop in and stand flat by itself, just clear of the leaf spring
   behind the end wall. If it does not, note what touches, and on which side.
3. Push it towards the hinge, open the dark slide and look through the
   window from the lens side against the light. The last tooth at each end of
   the comb should be level with the side of the film roller beside it. Teeth
   and gaps are 1 mm wide: they are the scale for how far it is off (0.25 mm
   towards the hinge is as designed). Push it the other way and look again:
   it should have moved by about 1 mm.
4. Close the door over it, slowly. It has to shut and latch as easily as over
   the empty back. If it does not, note where it stops, and whether the gauge
   stops it beside the hinge, beside the latches or only in the last millimetre.
5. How much room is left you can measure: press a crumb of kitchen foil or
   Blu-Tack into the groove, and another on the rear face beside it, shut the
   door, open it, and measure how thick they are. The model says 1.0 mm in the
   groove and 0.45 mm on the rear face. If the door stands higher than its one
   caliper reading says, both are more, by as much: up to 1 mm more is fine.
   Nothing on the rear face is too little.

## Design review, 2026-12-23

A review of the whole model found faults that its checks could not see. All
are fixed, and each now has a check that fails on the old design.

| Found | Fixed by | Checked by |
|---|---|---|
| With the take-up empty, the film scraped along the -X end plate's flange, emulsion side, over its full width (0.14 mm into it). | The flange leaves the film's width open until the film has come 0.3 mm inside it (`Layout.film_past_flange_z`). | `film_report`: the film itself, take-up empty to full, against every part |
| The film was creased over the pressure plate's square ends where it turns off rails A to the rollers. | 0.5 mm chamfers (`Mech.plate_lead`), which also lead the leader in. | `film_report` |
| The 0.8 mm bow springs pressed the film with 11 to 16 N (about 14 N at the advance knob's rim), were strained past 2 %, where PETG creeps, and could bow the plate by 0.1 to 0.3 mm. | 0.5 mm strips: 2.5 to 3.7 N, 1.4 %. Two ribs on the plate's back: bow under 0.03 mm. | `spring_report` |
| The sprocket could not be put in: it has to tilt 8 degrees to pass the second bracket, and its hub's bore stopped it at 6.6. | The bore bears over 1.2 mm in the middle and opens in cones to both faces: 11 degrees. | `support_report` |
| The pawl beam touched the side of the detent wheel's gear (no gap), and clicked with only 0.14 N, lost in the film's drag. | Beam 0.3 mm clear of the gear, 1.3 x 1.5 mm: 0.8 N. | `turning_report`, `spring_report` |
| The two sprocket brackets hung from the flange by their top 1.6 mm. | The flange comes down behind them over their whole height, 6 times the section. | `tests/` |

Forces are calculated for PETG (E 2100 N/mm²), not measured: read them as
"about".

## How it works

| Function | Implementation |
|---|---|
| Frame | Panoramic 55.8 x 25 mm: across, the shell's whole opening (rail A to rail A); up and down, two guide rails glued to the pressure plate's long edges. Each rail is an L round the film's edge: its flange guides the edge (0.15 mm play), its lip runs 0.3 mm in front of the film and masks the perforations (0.2 mm inside their inner edges). The plate is behind the film, so it cannot mask by itself; the rails reach round. Without the rails: full gate 55.8 x 35, perforations exposed. |
| Film plane | Set by the shell's inner rails A. The pressure plate (59.1 x 35.3 mm, about the rails' middle, 1.65 mm from the insert's towards the take-up) presses the film onto rails A only, sprung by two printed bow springs (0.5 mm thick, 1.5 to 3.9 N together) from a carrier bar and located by two posts, so it cannot turn. The carrier goes across the insert from side wall to side wall and has a nose at each end that clicks into a window there: hook in the end at the hinge first, then press the other. Two ribs along its back, through the posts, keep the springs from bowing it; its ends are chamfered where the film turns off rails A to the rollers. The bow springs are flat strips, printed flat (layers along them): each is bent up and its ends glued flat into two 0.6 mm grooves in the plate's back, each end against its groove's outer end. A strip 1.8 mm longer than the room between those ends stands up in place, the way a clamped strip buckles, to 0.65 mm past the carrier bar. |
| Film path | Cassette (+X) -> down off its lip -> capstan sprocket (+X, behind the film) -> across the gate -> idler roller (-X, r 3, behind the film) -> up onto the take-up core (-X). Rollers touch the film base only. 135 film is wound emulsion-in, so it leaves the lip with its emulsion towards the cassette's axis; with the cassette behind the film plane that means it comes off the cassette's inner side, downwards, and turns 5 to 13 deg at the lip towards the sprocket (23 at most, with the lip against its stop). |
| Cassette | Any 135 cassette within ISO 1007:1979: 24.9 to 25.3 mm over its end caps, its long spool end up to 26.6 mm from the middle and 11.4 mm thick. That end points to the hinge, the flat end to the knob. |
| Spools | Both outside the door: the door is a tunnel open at both ends, and a cassette passes through its end opening, clear of the door as it swings either way. Each spool sits in a housing on its end plate, as far in as fits outside the slot, i.e. outside the door's end: the take-up's axis at \|x\| = 41.25, 19.2 behind rail A, because of the bearing round its shaft; the cassette's at 44.4 and 22.3, because of the pocket for its long spool end. The cassette's housing sticks out 14.3 mm past the original back's end, the take-up's 9.9 mm; 115.5 mm overall against the original's 91.4. Past the back's ends the housings stay above the dark-slide handle (4.5 behind rail A). |
| Metering | The +X roller is a 4-tooth sprocket, teeth in both perforation rows (0.8 mm high), raised 1.4 mm so a tooth at the bottom of the turn clears rail B. The film comes down to it from the lip, wraps it 83 to 91 deg and drives it. Its teeth hold the film over 134 deg (125 at least), more than the 90 deg from one to the next: there is always one in each row. A 12:39 spur pair (m0.4) on the -Y side, the small gear on a flat on the sprocket's end, turns the detent wheel once per 13 perforations: one click per frame, exactly 61.75 mm (55.8 frame + 5.95 gap), slip-free. The pressure plate ends 2 mm short of the teeth. |
| Advance | Knob straight on the take-up spool's axis, above the back's -Y side. Both are glued on one 4 mm steel shaft, which runs in a reamed boss on the housing's -Y wall and, past the spool, in the +Y wall. About 0.9 to 1.2 knob turns per frame. |
| Rewind | Knob straight on the cassette's axis: its 4 mm steel shaft runs in a reamed boss on the housing's -Y wall and carries a printed fork, whose slot drops over the bar in the spool's flat end. Pull the knob out 9.2 mm and the fork leaves the spool: the cassette lifts out. |
| Knobs | Both Ø17 x 7 mm, on the back's -Y side, behind its two latches. The rim has 30 round flutes for grip; a ring and an arrow are cut into the outer face. Seen from outside, the advance knob's arrow points anticlockwise (winds the film on) and the rewind knob's clockwise (winds it back). A neck as wide as the bearing's boss holds the rim 1.8 mm off the door, clear of its leather; beyond the door's end a fingertip fits behind the rim, to pull the rewind knob out. The advance knob's rim stays 3.2 mm behind the push pad of the latch beside it, the rewind knob's 6.8 mm, so both latches can still be pressed; that limits `Mech.knob_r` to 9.2. |
| Housings and caps | Each housing is a cradle under its spool (with a 90 deg V bottom, so the body prints without support) with walls at -Y and +Y. A cap closes the opening above the spool: a plain plug that rests all round on a step, 1.5 mm wide and sloping at 45 deg. On that slope it slides to the middle by itself, with 0.2 mm of room at its sides, and light has to turn twice to get past it. Its lid reaches in under the door and carries the leaf spring that stands on the door's floor there: the shut door holds the cap down, and it comes off only with the door open. A shoulder on both sides of the lid keeps the cap in its place along the film. |
| Light seals | Strips of 1 mm black felt in a shallow recess round each end plate and its cap, in a closed ring against the end of the back: the frame's end wall at the front, the frame's walls and the door at the sides, the door's end lip at the rear. Those at the sides and the front stick on the body, the front one in between the side ones: light in a joint there has to go round a corner to get out of it. (With the front strip under the side ones a joint would look straight at the film.) The strip at the rear goes on before those, over body and cap in one piece, and is cut once, straight down along the cap's edges. From then on the cap takes its own piece along, and no felt is cut to load a film. Behind that cut lies the cap's step. In its four corners, just outside the door's ends, the back is open. It shuts them with black foam of its own, up to 1 mm deeper than its end face: a pad under each side strip lifts the felt into that foam. So the back's foam is part of the seal, as it is with the original insert. Everywhere else light has to bounce through a narrow gap. Followed in through the built parts, with every joint in the felt 0.2 mm open and both caps 0.1 mm off their steps, daylight in open shade needs hours to show on ISO 400 film between dull black walls, and half an hour or more between walls as smooth as glass. That counts on the matt black paint on the caps' edges and steps (`Insert.paint_zone`). With those left as glossy as the rest, the film shows the light after 5 to 10 minutes: it creeps in beside the cassette's cap, along its bare edge and through the cut in the felt there. With the felt forgotten it takes less than a second. |
| Location in the back | At each end of the back a 0.7 mm wall closes the interior: the frame's end wall up to 2.5 mm behind rail A (5 in its corners), the door's end lip above it. Each end plate straddles that wall like the original 220 insert's end blocks, shaped after the end block Mark drew in SolidCraft over the original (2026-12-02): a 1.0 mm inner flange inside it (x 35.5 to 36.5), the wall in a 1.0 mm slot (36.5 to 37.5; original 0.8, widened to print), a core through the opening, and the outer plate outside (37.5 to 43.5; inner faces 75 mm apart). The flange is Mark's outline kept inside the door's sheet as it swings and clear of the rollers and film; the core and plate are his as drawn. The outer plate stands on the frame's floor outside the wall (M2, 2.0 mm in front of rail A) on a seat along the wall, 1.5 mm wide at the gears' end and 1.1 at the dark slide's, and is clear of all else there: at the dark slide's end of the leaf spring that holds the pin of the slide's holder and of a rim, at the gears' end of a post and, on the latches' side, of a sloping wall. Beside the step that goes into the frame's end its front corners stay above the original's flat front edge. Across the film the thicker ends of the frame's long walls place it, 58.0 mm apart: a tab at each end comes to 0.25 mm of the hinge-side one, the side wall to 0.8 mm of the other, so the insert is in place before the door closes over it; the closed door leaves it about 0.5 mm in all. The door's lip swings into the slot in its own plane, so nothing is in its way (checked through 45 deg). It stands out 2.1 mm from the door's floor, and the slot takes it 3.1 mm deep (the original's: 3.0). For it the slot is 1.2 mm wide, with a small bevel on its inner edge that leads it in: the door's two lips stand 73.0 mm apart, the body's inner faces there 72.6. The slot locates the insert along X. On the hinge side (+Y) nothing passes the inner edge of the original's hinge-side roller for \|x\| < 29.5, and nothing y = 28.5 nearer the ends, where the wall round the cassette needs the room (checked against no-go blocks). The photo of the door's open end shows nothing there before y = 31.8. In the first print the end plates came 0.31 mm from the door near the hinge and stopped it (2026-12-17). The closing door clamps the insert. No lock features. |

About 22 frames per 36-exposure roll.

Model checks (`python saburo.py`) include: the film touches only the sprocket,
idler, pressure plate and take-up spool, empty to full, and stays 0.2 mm off
the rest (`film_report`); nothing rubs on a turning part (`turning_report`);
the springs' forces and strains and the plate's flatness (`spring_report`); no
part meets another, the shell, the door (its traced outside included), the
hinge's room, the dark-slide handle or the latches and the fingers on them; the
whole door (traced outside, tunnel and end lips) swings open 45 deg about its
hinge past every part, the rods, the cassette and a full take-up roll
(`door_report`), and its end lips stay clear of the floor of their grooves even
with the insert pushed against the door (`lip_report`); the insert stands on the back's frame only by its end plates'
seats, 56 and 68 mm² on M2, with the pressure plate a film's thickness off rails
A (`front_report`), and the frame's walls stop it across the film, with the
door open and shut (`play_report`); the largest and the smallest cassette drop
in from above with the cap off and the rewind knob pulled out, and turn no more
than 8 deg (advance) and 5 deg (rewind) before they are stopped, the lip 0.7 mm
or more off the sprocket's teeth (`cassette_report`); the felt lies at least
0.7 mm wide against the back all
round (`seal_report`), and daylight does not get to the film, not even with
every joint in the felt 0.2 mm open and both caps 0.1 mm off their steps
(`light_report`); the gears mesh; every part
is held where it is, whichever way it is pushed, but for those that come out to
load a film (`hold_report`); no wall is thinner than two printed lines
(`wall_report`); every part prints without support except where listed.

The door is hinged near its front edge, so as it opens its far wall swings
in over the insert's top corners, up to 5 mm at the rear plane. The side
wall on the latches' side therefore leans in towards the top, following what the
door leaves free (`Insert.side_wall_band`).

## Supports

Every turning part is held radially in two places and stopped axially both
ways. `python saburo.py` checks the numbers (`checks` in `out/report.json`).

| Part | Radial | Axial |
|---|---|---|
| Knob shafts (rods D, E) | Ø4.1 reamed bore through a boss on each housing's -Y wall, 7.4 mm long (no gears ride on them: it only keeps the knob square). The advance shaft's end also runs 3 mm deep in the housing's +Y wall. | Advance: the spool against the +Y wall, the knob on the boss. Rewind: the knob on the boss; pulled out, the fork on the end of its bore. 0.2 mm play each. |
| Idler | Rod A in both brackets. | Bracket faces. |
| Sprocket | At +Y on rod B, which is glued in the bracket there and ends inside the sprocket; at -Y its own solid hub runs in the bracket, on a 1.2 mm land that leaves it room to tilt in. | Bracket faces; the sprocket gear sits outside its bracket. |
| Take-up spool | Glued on the advance shaft. | +Y wall; the knob on the boss. |
| Detent wheel | Pin C in both arms of a yoke. | Yoke arms. |
| Pressure plate | Two posts in the carrier: it slides but cannot turn. Its guide rails go in between the film rails A, and the carrier gives way 0.35 mm along the film: the plate lies 0.8 mm or more on each rail. The carrier's ends lie in windows in both side walls. | Bows; retainer bar. The carrier: a nose at each end, behind the edge of its window. |
| Cassette | Rides on its own spool: the rewind fork in its flat end at -Y, its long end in a pocket in the housing's +Y wall. No saddles, which would over-constrain it. | Turning: during advance the film drags the lip against the +X end plate's core, after 1 deg (the largest cassette) to 8 deg (the smallest); during rewind the lip meets a stop bar under its outer face, after 3 to 5 deg. |

`python -m pytest tests` runs the fast checks: gear kinematics, bearings and
rods, the springs and the light tracing against known solutions, the back's two
ends and the room for what stands there, the film past the flange, the spools
and knobs clear of the door and the latches, the arrows on the knobs, both ISO
cassettes, the loading rule, the felt on the body and on the caps, every step of
the manuals and its arrows, the colour pictures, what the drawings measure and
tag, and the STL and STEP export. The checks for thin walls and loose parts are
tried on the faults that they once found.

## Files

* `saburo.py`: the model. `python saburo.py` rebuilds everything, runs all
  checks, writes `out/` and exits 1 if a check fails. Its module docstring
  maps the file; every parameter is commented with its unit and purpose.
* `mechanics.py`: forces and strains of the printed springs (bow springs,
  pressure plate, pawl) as plain formulas, used by `spring_report`.
* `light.py`: follows daylight through the gaps of a closed box to the film
  in it, by ray tracing; used by `light_report`.
* `assembly.py`: the steps that put the insert together, for both manuals:
  which parts, the way each comes in, where the glue goes. It checks that
  nothing stands in the way, and works out the arrows from the parts.
* `build_manual.py` -> `manual/saburo_build_manual.pdf`: the colour build
  manual (A4, 17 pages): print, cut and drill, then every step with the parts
  it needs, close-ups of what is small, the felt, loading a film, fitting
  into the back.
* `pictures.py`: the colour pictures in it, ray traced from the model's own
  parts and outlined like a drawing.
* `assembly_manual.py` -> `manual/saburo_assembly_manual.pdf`: the short
  manual in black and white (A4, 13 pages): parts, rods and felt at 1:1, eight
  assembly steps, the felt, loading, fitting into the back.
* `tests/`: fast checks for pytest.
* `render.py`: preview PNGs (iso view, film-path and detent-gear sections,
  hinge-side section with the room the hinge needs; end plate: inner flange
  against the swinging door, core in the slot with the end wall and the
  door's lip, outer plate against the original frame; body print plan with
  what needs support).
* `requirements.txt`: Python dependencies.
* `drawings.py`: dimensioned technical drawings, generated from the model.
* `drawings/<part>.pdf`, `drawings/hardware.pdf`, `drawings/parameters.pdf` and
  `drawings/saburo_v2_drawings.pdf`: one A3 sheet per printed part (16), each
  with three hidden-line views, a few measurements, a table of every bore and
  boss (Ø, axis, position from the part datum), gear data, notes, the
  parameters that shape the part most and a title block; one sheet with the
  steel rods and the felt; three that list every parameter (20 sheets in all).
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
* `out/saburo_assembly.step`: the assembly, with the steel rods, the felt,
  the largest cassette, a full take-up roll, shell/cover obstacle, the door's
  springs, and the room for the hinge, the dark-slide handle and the latches.
  The body and the caps are groups, each with its own felt: `cap_takeup` holds
  the cap and the piece of the rear strip that it takes along.
* `saburo_body.step`: the body alone, for CAD.
* `out/stl/*.stl`: printable parts, each already turned to its print pose and
  set on the bed (lowest point z = 0, centred on x = y = 0): load and slice.
  Includes the test piece `fit_gauge.stl`. The STEP assembly keeps every part
  in place.
* `out/saburo_assembled.stl`: the insert put together, every printed part, the
  five steel rods and the felt at their final places, in the coordinates below. To
  look at in any STL viewer, not to print. The back, the cassette and the
  film are left out so that the parts stay visible; the STEP assembly has them.
* `out/saburo_plate.stl`: all parts in one file, laid out on one 220 x 220 mm
  bed, packed as small as the packer finds (now 129 x 168 mm; parts may be
  turned 90 degrees on the bed), 6 mm apart for a brim and centred. The two
  bow springs lie just above the pressure plate, 3 mm apart. Load it as one
  object and slice. Most slicers can split it into
  objects ("split to objects") to give the body its own settings.
* `out/report.json`: parameters (with what reads each one), layout, rods, felt
  and every check (interference, gear meshes, supports, springs, film path,
  running gaps, what holds each part, cassette path and stops, door swing,
  seals and light, one solid per part, thin walls, body overhang when printed,
  unused parameters).

Coordinates: +X along the film towards the cassette and the dark slide's handle,
+Y towards the cover's hinge, +Z to the rear. x = 0 is midway between the back's
two end walls, y = 0 the middle of the film window, z = 0 the film plane. The
film rails and the window have their middle at x = -1.65.

## Running the scripts

Python 3.11 or newer: `python -m pip install -r requirements.txt` (CadQuery
brings OpenCASCADE). The title blocks use a Noto Sans CJK font for 三郎 if one
is installed; without it only those two glyphs are missing.

After changing a parameter in `saburo.py`, run these in order. Each one reads
the model, so its output can never disagree with it.

| Command | Writes | Time |
|---|---|---|
| `python saburo.py` | `out/stl/`, `out/saburo_plate.stl`, `out/saburo_assembled.stl`, `out/saburo_assembly.step`, `saburo_body.step`, `out/report.json`; exit status 1 if a check fails | ~3 min |
| `python -m pytest tests` | nothing: checks the numbers, single parts, the steps of the manuals and how the drawings and pictures are made | ~3 min |
| `python render.py` | `out/preview_*.png` | ~40 s |
| `python drawings.py` | `drawings/*.pdf`; rebuilds each part once per parameter (543 builds) on all cores | 11 to 19 min on 4 cores |
| `python assembly_manual.py` | `manual/saburo_assembly_manual.pdf` | ~2 min |
| `python build_manual.py` | `manual/saburo_build_manual.pdf`; takes its 83 pictures on all cores. `python build_manual.py 60` makes a quick draft | ~5 min on 4 cores |

Times are from the machine that built this version; yours will differ.

## Drawings

`python drawings.py` regenerates `drawings/` from the model, so the sheets always
match the STLs. Views are named by the side they are seen from (assembly axes),
which avoids any first/third-angle ambiguity. Each part's datum is the minimum
corner of its bounding box (red circle on the sheet); the table lists that
datum's position in the assembly. Bores and bosses are tagged H1, H2, ... in the
view that looks along their axis. Dimensions are model values; general
tolerance for printing is ±0.2 mm unless a note says otherwise.

The sheets give few measurements, and none twice: along each axis of a part
its overall size and at most four positions, those of its largest faces, in
one view only. What else you need is in the STEP file. Round faces, which the
model builds from narrow facets, are drawn without lines between those.

Each part sheet also names the parameters of `saburo.py` that change the part
most, at most eight, by name (`group.field`, as in the code) and value. They
are found, not chosen by hand: every part is built through a recorder that
notes each parameter it reads, and rebuilt with each of those nudged in turn
(0.1 mm, 1 degree, or a few teeth) and compared with the original. Green tags
P1, P2, ... in the views mark where one acts, if that is at one place; the tag
sits on the region that changed, in the view that shows it best. A parameter
that only moves the whole part is marked "pos".

The last sheets, `parameters.pdf`, list every parameter with value, unit,
meaning (the comment beside each one in `saburo.py`) and the sheets of all
parts that it shapes; values read only by the checks, the dummies or the
report say "not on a part".

## Hardware

| Item | Qty | Use |
|---|---|---|
| 2 mm steel rod | A 45.5, B 40.5, C 7.5 mm | A idler roller, B capstan sprocket, C click wheel (lengths from the model, drawn 1:1 in the manuals) |
| 4 mm steel rod | D 63.5, E 26.5 mm | D advance knob and take-up spool, E rewind knob and fork. Plain round rod, cut square, its ends deburred |
| Black felt, 1 mm, self-adhesive | 4 pads of 5 x 5, strips of 2 x 69 (2), 5 x 38 (2), 5 x 35 (2), 5 x 59 and 2 x 59 mm | The light seals, in the order they go on (drawn 1:1 in the manuals). The pads on the four small steps. The 2 x 69 along the rear edge, over body and cap, cut once along the cap's edges. The side strips from there down over the pads, the longer two at the gears' end, trimmed level with the end plate's edge (at its front corners the frame has no room for felt). Between those the front strips, the wide one at the gears' end |
| 2 mm and 4.1 mm drill | | 2 mm: clean the axles' holes. 4.1 mm: ream both knob-shaft bearings, the spool, the fork and both knobs |
| Thin superglue | | Rod D in the advance knob and the spool, rod E in the rewind knob and the fork, capstan gear on its hub (flat on flat), rails and springs on the pressure plate, retainer bar on its posts. Rods A, B and C at one end only: A in one bracket, B in the bracket without the hub, C in the yoke arm on the film side. Never where a part turns. |
| Matt black paint | | The inside of the body round the gate, the edges and steps of both caps, and in the body the edges and steps that these lie on: light creeps in along shiny ones |
| White paint or wax crayon | | Optional: rub it into the knobs' arrows and wipe the face clean, so that they show up on the black |

## Printing

* PETG with a 0.2 mm nozzle, 0.08 to 0.12 mm layers for gears, rollers and the
  fork. Resin works better for the small gears (m0.4 and m0.5). The usual 0.4 mm
  nozzle will do for the body and the rest: no wall there is thinner than two of
  its lines.
* Body: matte black, **rear down**: the end plates', housings' and side
  walls' backs share one flat rear plane (z 36.65) that goes on the bed, and
  everything grows up from it towards the film side. The housings' rooms
  have 90 deg V bottoms and the steps for the caps slope at 45 deg, so they print
  as they are; over the two windows for the carrier go short bridges. Support is
  needed only under the detent yoke arms and pawl beam and the tips of the four
  roller brackets. `out/preview_print.png` shows where: 338 mm² with
  every small ledge and bridge counted in; `python saburo.py` fails if a
  change makes that more than 350 mm².
* Length: at its front the body is 73.0 mm long over the inner faces of its two
  slots, and goes in between end walls that stand 73.1 mm apart. Measure the
  print there. If it is longer, sand those faces, with a strip of fine
  sandpaper in the slot.
* The first layers spread a little on the bed, at the rear edges of the caps and
  of the openings they go in. If a cap does not drop in by its own weight and lie
  flush, trim those edges, or clean the step under it. Do that before the felt
  goes on.
* Every STL comes in its print pose (`PRINT_POSE` in `saburo.py`; `python
  saburo.py` lists each with its flat area on the bed and what overhangs):
  flat parts flat, round parts standing on an end, the pressure plate's
  film face on the bed. Support where listed here, nowhere else:

| Part | Pose | Support |
|---|---|---|
| body | rear plane down | yoke arms, pawl beam, bracket tips (above) |
| caps | rear face down (flush with the rear plane) | none: the pocket for the door's spring is 0.45 mm deep, its roof a bridge |
| pressure plate | film face down | none (the bow springs are separate parts) |
| guide rail (2x) | lying on the lip's front face | none: the 0.8 mm hook overhangs 0.8 |
| bow spring (2x) | a flat strip, flat on the bed, 5 layers of 0.1 mm: its thickness sets the force (with its cube) | none |
| take-up spool | standing on an end | none: a 1.2 mm bridge at the leader slot's end |
| rewind fork | standing on its back, the tines up | none |
| knobs | outer face down | none: the arrow, the ring and the face's edge slope at 50 deg |
| others | as written | none |

* The two rollers stand 40 and 45 mm tall on 24 mm²: print them with a brim.
* Ream both knob-shaft bearings with a 4.1 mm drill from the outside, and the
  holes in the spool, the fork and both knobs.
* Pressure plate: the face must be flat to within ~0.05 mm; use a smooth bed.

## Using it

* Set the body to multiple exposure, so the crank only cocks the shutter.
* Cover the shell's wind-gear slot with black tape while this insert is in use
  (the 220 insert's gear normally fills it).
* Loading, with the least film lost (both caps off; with the insert on the
  table, or in the back with the door open):
  1. Pull the rewind knob out (9.2 mm). Drop the cassette into the +X
     housing, lip down and inwards, long spool end towards the hinge. Push the
     knob in, turning it until the fork drops over the bar in the spool.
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
     Put both caps on, each with its piece of felt, and close the door: it holds
     them down.
  5. Wind 2 clicks (the first after 4 perforations, the second 13 later).
     The next frame is the first clean one.

  Why: the sprocket and detent wheel only turn with the film, so the click
  falls wherever the wheel stood when the film went on; left to chance that
  costs up to one more frame (61.75 mm). Everything outside the cassette is
  fogged while loading, and fresh film must then travel 75.8 mm (cassette
  mouth, round the sprocket, across the window) before a whole frame of it is
  in the window. Set as above, 2 clicks move it 80.75 mm: 5.0 mm to spare for
  the few mm the cassette's lips may let fog (`Layout.fog_run`,
  `Layout.loading`). If the first frame of a test roll shows fog at its
  edge, turn the sprocket back two turns instead of one.
* Unloading: rewind with the rewind knob until the leader leaves the take-up,
  open the door, take the cassette's cap off by the inner edge of its lid, pull
  the rewind knob out and lift the cassette out.
* After that, one click = one frame: stop at the click (it is a detent, not
  a stop; you can wind past it).

## Still to check (values marked ASSUMED or MEASURE in `saburo.py`)

1. What stands outside the back's end walls: the post, the leaf spring, the two
   rims and the sloping wall. How high they are Mark measured or saw, where they
   are comes from photos, to 0.3 mm; the insert leaves 0.5 mm or more all round.
   Check that the body stands flat on both its seats, and with it in place that
   the dark slide's holder still comes off and locks.
2. The cassette: its sizes are those of ISO 1007:1979, and one real cassette
   lies within them (drum 24.4, long spool end 11.0 mm across). The standard
   does not say how long the lip is along the cassette (`Film.lip_half_len`,
   20 taken; the real one: 18). Check that a cassette drops in, lies with its
   lip pointing down at the sprocket and stops within a few degrees each way.
3. The back's own foam in its four corners, beside the door's ends
   (`Shell.corner_foam_x`, from photos): the pads lift the felt at least 0.4 mm
   into it. Old foam goes hard or crumbles; then replace it, for the original
   insert too. A test without film: a small light in the shut back, the dark
   slide in, in a dark room. If a corner shows light, put another pad under the
   side strip there.
4. The knobs stand on the back's -Y side (assumed to be the top, opposite the
   hinge), their outer faces 43.8 mm from the middle of the film window: 2 mm
   further out than the latches' push pads. With a prism finder on, check that
   nothing on the camera reaches back over them. The latches themselves are
   known from photos only (`Shell.latch_in_x` and the three after it): check
   that both can be pressed with the insert in and the door closed.
5. `Shell.hinge_free_half_x` (29.5) and `Shell.hinge_end_y` (28.5): how much
   of the hinge side is kept open. Nearer the ends than 29.5 the photo of the
   door's end shows nothing before y = 31.8, and the wall round the cassette
   ends at 28.2. The first print stopped the door near the hinge, so close
   the door over the first body slowly.
6. How high the shut door stands over the back (`Shell.cover_lip_z`). By the
   caliper the edge of its end lips is 35.0 mm behind the film plane, and its
   inside floor at 37.1. Two photos put that edge between 34.9 and 36.3. The
   insert's rear plane comes to 0.45 mm of the floor. It would meet a door that
   stands half a millimetre lower still; up to 1.05 mm higher is fine. Two more
   readings settle it (`measurements.md`), and so does the fit gauge. The
   door's two leaf springs are level with its lips (Mark), but their force is
   known only by estimate: 5 to 20 N on each cap. If the door shuts too hard,
   make `Mech.lid_press` smaller.
7. How far rails B stand above rails A (`Shell.outer_rail_step`): the depth rod
   gave 0.1 mm, photos show 0.25 to 0.4. The sprocket, the idler roller and their
   brackets leave room for 0.4, with 0.2 mm or more to spare.
8. The door's hinge axis comes from its pin in two photos of the shut back.
   They leave it 0.8 mm across the film and 0.9 in height (`Shell.hinge_y`,
   `Shell.hinge_z`). The body and the caps clear the swinging door wherever in
   there it is.
9. Door's end lip: modelled as the 0.7 mm wall from the traced opening out to
   the door's inside further along (the tunnel). The end plates' inner flange
   grows 3 mm past the opening only where the door's inside leaves room
   while it swings; check on the test print that the flange slides behind
   the lip.
10. Where the film rails lie along the film (`Shell.rails_x`): one reading of
    4.15 mm between rail B and the end wall at the dark slide's end. The guide
    rails on the pressure plate go in between the rails A and place it. If the
    reading is up to 0.8 mm off they still go in; past that the plate stays up.
11. Where the thicker ends of the frame's long walls stand across the film
    (`Shell.frame_end_hinge_y`): the width between them is measured (58.0),
    their place beside the window comes from photos, to about 0.2 mm at one
    end and 0.5 at the other. An error there moves the picture by as much;
    it does not keep the insert from going in. The fit gauge's comb shows it.
12. The rounded corners between the frame's strips and long walls
    (`Shell.corner_r`): the radius is not measured, 6 mm is taken to be on
    the safe side. Lay an AAA battery (10.5 mm) in the corner: if it touches
    strip and wall, the radius is under 5.3 mm and everything clears. The
    shell's film rollers beside the window, and the small metal plates that hold
    their ends, are taken to stand no higher than rail B: 120 film has to run
    over them. The roller brackets pass 0.3 mm above that.
13. The springs' forces (`spring_report`): lay the plate, film side down, on
    a kitchen scale and push the carrier 0.2 to 0.65 mm onto the springs. It
    should read about 150 to 400 g; change `Mech.bow_t` if it is far off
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
* **Film bends.** The film turns 5 to 22 deg as it leaves the cassette's lip and
  wraps the sprocket (r 3) and the idler (r 3) at the ends of the gate; frames
  left sitting on a roller for a long time may curl.
* **Small sprocket teeth** (0.8 mm): print the sprocket in resin, or PETG with
  a 0.2 mm nozzle. Don't force the advance knob past the click.
* **Sprocket wrap.** The film wraps the sprocket 83 to 91 deg (v1: 153). Its teeth
  hold the film over 125 deg at least, and stand 90 deg apart: always one tooth per
  row engaged, but often no more. If a test roll shows
  uneven spacing, a guide that presses the film onto the sprocket is the fix.
* **Light.** The felt does the work: without it film would show the light within
  a second. It has to meet itself at every corner, and the back's end all round.
  Leave out a side strip, the front one at the dark slide's end or the ends beside
  the take-up's cap, and between glossy walls the film shows it within a second;
  without the piece on the cassette's cap within a minute. The others just make
  sure: the trace finds little or no more light without them. A joint that stands
  open 0.2 mm does no harm, if the front strips lie in between the side ones; nor
  does a cap that stands 0.1 mm up. The rest is up to dull walls: print matt
  black, and paint the edges and steps of the caps and of their openings in the
  body. Do not skip that paint. Beside the cassette's cap, between walls as
  smooth as glass, film shows the light after some ten minutes without it,
  after half an hour with the caps alone painted, and after most of a day with
  both. The trace knows the shapes of the model, not the warp and the seams of a
  print: put a test roll in the sun before you trust it.
* **Caps held by the door.** Each cap is held down by the door's leaf spring on
  its lid; its outer end only by its fit. If that stands up, trim the cap's edges
  or clean its step until it lies flush.
* **Rewind knob.** Nothing but friction keeps it pushed in. If it slides out the
  fork leaves the spool: push it back in, turning, before you rewind.
* **Size.** 115.5 mm long against the original's 91.4: the spools stand out
  14 and 10 mm past the back's ends.

## Lessons from Bronica's own 135 back

Bronica's repair instructions for the ETRS film back 135 N/W (exploded views
and repair notes, 1983 to 1984) confirm Saburo's layout and name its weak spots:

* The original also turns the film around a gate roller in a holder next to
  the pressure plate, and the pressure plate belongs to the frame the film is
  threaded through, as in Saburo.
* Picture overlap was its main fault: a slipping wind clutch, and sprocket
  shafts whose staking in the sprocket gear came loose. Saburo's equivalent is
  the capstan gear on the sprocket's hub: a flat keeps it from slipping, glue
  keeps it on. Check that it sits fast before loading film.
* Streaks on the film came from a gate roller that did not turn: check that
  both rollers spin freely on their rods.
* Light leaked around the sprocket chamber; Bronica coated it black. Keep the
  inside around the gate and the end plate faces matte black.
* Play in the rewind shaft made it miss the cassette spool: hence the reamed
  bearings, and a fork made for every spool that ISO 1007 allows.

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
  cover. Saburo's end plates come to 0.25 mm of the swinging door; only the
  grooves for its end lips are deeper, as the original's are. Photos of an
  original E120 insert show a felt pad on the end block's corner where the door
  edge lands; Saburo's end plates have felt there all round.
* Rails and plate (bronica-etr.com, "Using 220 inserts for 120 film"): the
  inner rails (A) carry the film and set the film plane; the pressure plate
  rests on the outer rails (B), so the B-to-A step sets the film gap (the 220
  plate has two 3 mm wide depressions where it meets rail B, to sit closer).
  An X-shaped leaf spring under the plate pushes it against rail B. Saburo's
  plate presses 35 mm film straight onto rail A and does not use rail B; the
  step between them (`Shell.outer_rail_step`) only matters for the film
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
  the insert down. Here its two leaf springs do that, on the caps' lids
  (`Mech.lid_press`), harder than the pressure plate's bow springs push back;
  everything else stops 0.45 mm short of the door. To be checked on the test
  print together with the end plates' seat on the shell (`Mech.end_seat_w`,
  `Mech.end_relief`).
