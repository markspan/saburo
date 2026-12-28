#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Saburo (三郎, "third son"): a 3D-printable 35 mm insert for the Bronica ETR E220 back.
# Copyright (C) 2026 Mark Span
#
# This program is free software: you can redistribute it and/or modify it under
# the terms of the GNU General Public License as published by the Free Software
# Foundation, either version 3 of the License, or (at your option) any later
# version. This program is distributed WITHOUT ANY WARRANTY; see
# <https://www.gnu.org/licenses/> for details.
"""
Saburo v2: parametric CadQuery model of a manual-advance 135 insert that
replaces the 120/220 insert ("magazine") of a Bronica ETR E220 back.

What the shell gives us (measured, see measurements.md)
-------------------------------------------------------
* The shell's back frame carries the film rails: inner rails A (their tops
  are the film plane) 28.88 to both sides of the window's middle, outer rails
  B a little higher at 33.15. The 645 aperture is 55.8 (X) x 42.0 (Y).
* The rear cover (the door) is a U-channel hinged along X, open at both X
  ends. At each end a 0.7 wall closes the interior (|x| 36.55 to 37.25): the
  frame's end wall, a good 2 behind rail A, the door's end lip above it. The
  insert's end plates have a slot for it like the original 220 insert's end
  blocks: inner flange inside, the wall in the slot, outer plate outside,
  standing on the shell 2.0 in front of rail A. The door's lip swings into
  the slot in its own plane, so the door shuts without meeting anything.
  Where that lip comes, across both caps too, the slot is a little wider,
  and deeper than the lip stands out from the door's floor
  (``lip_report``). The insert is located by the slots and clamped by the
  closing door; it has no lock features.
* The window is not midway between those walls but 1.65 towards -X
  (``Shell.rails_x``): the film's way through the insert is too, its ends are
  not.
* The two ends differ outside the walls. At +X come the leaf spring that
  holds the dark slide's pin and the slide's handle; at -X the frame's floor
  goes on further, with a post on it and a sloping wall beside it, on the
  latches' side only. The body leaves room for each (``frame_end_room``).
* In the corners beside the door the shut back is open at its ends, but for
  a bit of foam of its own (``Layout.side_openings``).
* On the door's floor two leaf springs, one near each end, press on what
  lies under them.
* On the hinge side (+Y) the door's hinge needs the room the original leaves
  between its legs: past the inner edge of its hinge-side roller, nothing.

Design (all manual, no camera coupling)
---------------------------------------
* 35 mm film runs along X (the 56 mm side of the aperture): frames are
  55.8 x 25 mm, the shell's whole opening across, masked up and down by
  two guide rails on the pressure plate's edges (``pano_rail``) that wrap
  round the film's edges; without them 55.8 x 35, perforations exposed.
* Spools outside the door: the cassette (+X) and the take-up (-X) sit
  through the door's open ends, axes along Y, each in a housing on its end
  plate, as far in as the door leaves room (``Layout.spool_c``). Each is
  turned directly by a knob on its own axis, above the back's -Y side: no
  gears in the drive. The knobs' rims stand off the door on necks, behind the
  back's two latches, and an arrow shows which way each winds.
* Every cassette fits: its room, the pocket for its long spool end, the fork
  that turns its spool and the stops for its lip suit the largest and the
  smallest one that ISO 1007 allows (``Film``, ``cassette_report``).
* Film path: the film is wound emulsion-in, so it leaves the cassette's lip
  downwards on the cassette's inner side, wraps the +X sprocket (behind the
  film, base side), runs over the gate, wraps the -X idler roller and goes
  up onto the take-up core, emulsion in. Nothing else may touch it
  (``film_report``).
* Metering: the +X roller is a 4-tooth sprocket engaging both perforation
  rows; the film drives it. A 12:39 spur pair turns the detent wheel once
  per 13 perforations (61.75 mm): one click per frame, positive and
  slip-free.
* Advance: knob and take-up spool are glued on one 4 mm steel shaft. Rewind:
  a second such shaft carries the knob and a printed fork, whose tines take
  the bar in the cassette's spool; pull the knob out (``Layout.crank_pull``)
  to free the cassette.
* Housings: a cradle under each spool, closed by a cap. The cap is a plain
  plug in the drop-in opening above the spool, and rests all round on a
  sloping step in it; inside the door its lid carries the door's leaf spring,
  so the shut door holds it down.
* Light: black felt between the end plates with their caps and the back's
  ends (``Insert.felt``). In the back's four open corners a pad under it lifts
  it against the back's own foam. The strip along the rear edge goes on over
  body and cap in one piece, and is cut once, at the cap's edges: from then on
  the cap takes its own piece along. Light that comes through such a cut finds
  the cap's step behind it. Everywhere else it has to bounce its way through a
  narrow gap. ``light_report`` follows it in, ``seal_report`` checks that the
  felt meets the back all round.
* Supports: every turning part has two radial supports and an axial stop
  each way; rods are glued at one end only; the plate has two posts so it
  cannot turn, in a bar that clicks into both side walls and takes the
  springs' force. The cassette rides on its own spool (the rewind fork at one
  end, the pocket for the long spool end at the other); the end plate's core
  and a stop bar keep its lip from turning. ``support_report`` checks the
  numbers, ``turning_report`` that nothing rubs, ``hold_report`` that no part
  can leave its place by itself, ``spring_report`` the springs' forces and
  strains (``mechanics.py``).

Coordinates (assembly frame, mm)
--------------------------------
Origin: on the film plane (top of inner rails A), midway between the back's
end walls and in the middle of the aperture's 42 mm. +X along the film
towards the cassette, +Y across the film towards the door's hinge, +Z towards
the rear of the camera. The rails, the window and all that follows them
(pressure plate, rollers) have their middle at x = ``Shell.rails_x``.

Units are millimetres and degrees. A positive rotation about +Y turns
clockwise as seen from -Y (the view of the XZ sections), which is the way
the film drags the cassette shell during advance.

Structure of this file
----------------------
1. Parameters: ``Shell`` (measured), ``Film`` (ISO 1007's limits), ``Mech``
   (design choices), bundled in ``Params``; ``V1`` is the measured
   configuration.
2. ``Layout``: positions shared by several parts (numbers only, no solids).
3. Geometry helpers: gear profiles, primitive solids, axis mapping.
4. ``Rod`` and ``Felt``: the steel rods and the light seals' strips.
5. ``Insert``: one method per part, plus collections.
6. Checks and export: interference (rods and felt included, gear meshes
   with a volume limit), gear kinematics, supports, springs, film path,
   running gaps, what holds each part, cassettes' way in and stops, door
   swing, the room for the door's lips, its springs, felt, light
   (``light.py``), printability (overhangs, thin walls); STL, STEP and
   report.json.

Usage
-----
``python saburo.py`` rebuilds every part, runs every check, writes ``out/``
and exits with status 1 if a check fails. ``python -m pytest tests`` runs
the fast numeric checks. Change a design value in ``Mech`` (or a measured
one in ``Shell``) and rebuild; derived positions follow.
"""
from __future__ import annotations

import dataclasses
import functools
import inspect
import itertools
import json
import math
import re
import sys
from collections import Counter, defaultdict
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import TypeVar

import cadquery as cq
import numpy as np
import shapely
from OCP.BRepAdaptor import BRepAdaptor_Surface
from shapely import affinity
from shapely.geometry import LineString, MultiPolygon, Point, Polygon
from shapely.geometry import box as rect
from shapely.geometry.polygon import orient
from shapely.ops import substring, unary_union

import light
import mechanics

HERE = Path(__file__).resolve().parent
T = TypeVar("T")

# --------------------------------------------------------------------------- #
# Parameters
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class Shell:
    """Measured E220 shell and cover geometry (see measurements.md).

    x counts from the middle between the back's end walls, which the insert
    straddles. The film rails and the window have a middle of their own
    (``rails_x``), and their sizes count from that one.

    What only photos show, or two readings disagree on, is taken on the safe
    side: ``taken high`` and the like. Where one side is safe for the fit and
    the other for the light, there are two numbers.

    How high the shut door stands over the frame is one reading,
    ``cover_lip_z``. All else about the door was measured on the door itself
    and moves with it: its floor, its rim, its springs and both tracings."""

    rails_x: float = -1.65              # middle of the film rails and the window, off the end walls' middle.
                                        # Caliper, 2026-12-26: 4.15 from rail B to the +X end wall, so 0.85 at -X
    inner_rail_x: float = 28.875        # inner rails A, centre, either side of the rails' middle (edges 59.7 / 55.8)
    inner_rail_w: float = 1.95          # inner rail A width
    inner_rail_half_len: float = 20.6   # ... rails A run to this |y| (photos, +-0.3)
    outer_rail_x: float = 33.15         # outer rails B, centre, either side of the rails' middle (edges 68.1 / 64.5)
    outer_rail_w: float = 1.80          # outer rail B width
    outer_rail_half_len: float = 22.3   # ... rails B run to this |y| (photos, +-0.3)
    outer_rail_step: float = 0.40       # B top above A top, taken high (depth rod: 0.1; photos: 0.25 to 0.4)
    wall_x: float = 36.55               # end walls' inner faces: half the interior's length
    aperture_half_y: float = 21.0       # C bar to C bar = 42.0
    cover_end_x: float = 37.2           # cover tunnel 74.4 long
    cover_end_latch_z: float = 9.1      # the door's ends start this high on the latches' side (end photo, +-0.2)
    cover_end_hinge_z: float = 9.8      # ... and this high on the hinge side (the same)
    cover_centre_y: float = 1.0         # cover centre relative to aperture centre
    cover_half_w_rim: float = 30.5      # 61.0 inside at the rim
    cover_half_w_floor: float = 29.22   # 58.44 inside at the floor
    cover_lip_z: float = 35.0           # edge of the shut door's end lips, at its floor. Its other heights go by this.
                                        # Caliper, 2026-12-28: the door's outside is 42.0 behind M2, this edge 5.0 less
    cover_lip_h: float = 2.1            # ... the lips stand this far out of the door's inside floor (D2/D3 less D1)
    cover_lip_in: float = 0.75          # ... that edge may stand this much nearer to the film.
                                        # The insert's grooves are deep enough for that, and so for any place of the
                                        # door: its floor meets the insert before a lip meets a groove (``lip_report``)
    cover_lip_out: float = 1.05         # ... or lie this much further out than traced, all round: felt covers that.
                                        # Crushed foil had put it there at the door's floor (2026-11-25), at 36.05.
                                        # At the sides the photos have it up to 0.6 out
    cover_lip_latch_y: float = -31.1    # ... its edge low at the sides, taken far out: on the latches' side (end photo)
    cover_lip_hinge_y: float = 33.1     # ... and on the hinge side (end photo).
                                        # The tracing shows the frame's wall ends there, which stand in front of it
    cover_wall_h: float = 30.3          # height of the door's long walls: from its inside floor to their rim (E1)
    door_spring_in_x: float = 28.4      # the door's two leaf springs, one at each end of its floor: from this |x| ...
    door_spring_out_x: float = 34.3     # ... to this |x| (video and photos, +-0.3)
    door_spring_top: float = 9.6        # ... length (Y) of their flat tops, in the middle of the insert
    door_spring_len: float = 44.0       # ... length (Y) of the springs, foot to foot
    door_spring_t: float = 0.4          # ASSUMED: their thickness, taken large
    end_rest_z: float = -2.0            # M2: surfaces the end blocks stand on, outside the end walls
    end_wall_t: float = 0.7             # G5: end wall of the interior (frame wall + door lip), from wall_x out
    end_wall_top_z: float = 3.0         # G4: top of the frame's end walls, taken high (photos: 2.1 to 2.5)
    end_wall_low_z: float = 2.1         # ... the same, taken low
    end_wall_corner_z: float = 5.0      # ... their tops in the corners, beside the long walls (photos, +-0.1)
    end_wall_rise: float = 1.1          # ... they rise to that within this of the thicker wall ends' faces (photos)
    end_wall_gap_y0: float = -5.8       # cut-out in the -X end wall: from this y (photos, +-0.3)
    end_wall_gap_y1: float = 4.7        # ... to this y. How deep it is does not show: taken as open down to M2
    end_step_h: float = 4.9             # F1: the original's front step stands this far out of its flat front edge
    end_step_in: float = 4.5            # B: ... and starts this far in from its end block's edges (C, -Y: 4.0)
    strip_z: float = -0.8               # M3: strips between the C bars and the frame's long walls
    strip_w_hinge: float = 8.0          # E: strip on the hinge side (+Y), from the film roller's slot to the long wall
    strip_w_other: float = 6.5          # M3: the same on the other side
    corner_r: float = 6.0               # ASSUMED: rounded corner between strip and long wall (Mark), taken large
    film_roller_d: float = 1.5          # the shell's film rollers, the "C bars" beside the window (photo, about)
    film_roller_half_x: float = 32.0    # ... they end about this far from the rails' middle (photo)
    frame_in_w: float = 62.3            # D: between the frame's long walls (not quite parallel)
    frame_wall_h: float = 20.0          # F: the hinge-side long wall's height above its strip (photos: 14.4)
    frame_end_w: float = 58.0           # K: between the long walls' thicker ends (caliper, the same at both ends)
    frame_end_hinge_y: float = 29.3     # the thicker end's face on the hinge side (photos fitted with K, +-0.2)
    frame_end_x: float = 30.0           # the walls are thicker from this |x| out, taken low (photos: 31.4 and 33.0)
    frame_end_out_x: float = 33.5       # ... to this |x|, taken low (photos: 33.8 and 34.3); then comes an open corner
    corner_room: float = 3.8            # ... which goes this far past the thicker ends' faces, taken deep (photos)
    corner_foam_x: float = 36.2         # ... and is shut above the end wall by the back's own foam, up to this |x|.
                                        # Taken low (photos: 36.2 to 36.8)
    frame_end_floor_z: float = 0.1      # floor between the thicker ends, past the film rollers (photos: -0.1, +-0.2)
    frame_end_top_z: float = 13.6       # tops of the thicker ends (photos, +-0.2)
    roller_inner_y: float = 22.15       # R1-R3: original hinge-side roller's inner edge, from the cover centre
    hinge_free_half_x: float = 29.5     # hinge side kept open to the original roller's inner edge, |x| < this
    hinge_end_y: float = 28.5           # ... and nearer the ends to this y. Nothing stands there to 31.8 (end photo).
                                        # The first print's wall, at 31.2, stopped the door (2026-12-17)
    cover_t: float = 0.7                # door sheet thickness at its open ends (caliper)
    hinge_y: float = 34.6               # door hinge axis, |y| from the cover centre (its pin in both end photos, +-0.4)
    hinge_z: float = 7.6                # ... and its height, taken low (the same photos: 7.5 to 8.4).
                                        # About a low axis the opening door's far side comes further in over the insert
    hinge_side: int = 1                 # hinge on +Y (its pin in the photos, 2026-12-03 and 2026-12-23)
    original_overall_x: float = 91.4    # whole back across the 220 insert end frames
    # the frame outside its +X end wall: the dark slide's end
    leaf_x: float = 39.1                # leaf spring that holds the dark slide's pin: from this x (photos, +-0.2)
    leaf_top_z: float = 0.0             # ... spring and pin stay below this: at most 2 above M2 (Mark, 2026-12-26)
    slide_rim_x: float = 40.0           # rim beside the leaf spring: from this x (photos, +-0.2)
    slide_rim_out_x: float = 41.2       # ... to this x (photos, +-0.2)
    slide_rim_z: float = 2.4            # ... its top, taken high (photos: 2.0 to 2.4)
    dark_slide_in_z: float = -1.3       # the dark slide's handle outside that rim: its top (photos, +-0.3)
    dark_slide_strip_x: float = 45.9    # ... it has a raised strip along its outer edge, from this x (photos, +-0.3)
    dark_slide_top_z: float = 4.5       # ... which stays below this (Mark, 2026-12-03)
    dark_slide_half_y: float = 36.2     # ... it is as wide as the back, about: |y| at most (photos)
    # the frame outside its -X end wall: the gears' end
    floor_out_x: float = 47.3           # M2 ends at a rim at this |x| (photos, +-0.3)
    end_post_x: float = 45.2            # post on M2, against that rim: its centre's |x| (photos, +-0.3)
    end_post_y: float = 25.1            # ... its centre's y (photos, +-0.3)
    end_post_d: float = 3.8             # ... its diameter (photos)
    end_post_z: float = 3.0             # ... its top, level with the rim's: 5 above M2 (Mark, 2026-12-26)
    slope_y: float = -35.0              # sloping wall beside M2, on the latches' side only: its face (photos, +-0.15)
    slope_z: float = 9.4                # ... its top at the end wall (photo, +-0.2)
    slope_fall: float = 0.63            # ... it falls so much per mm on its way out (photo)
    floor_mark_x: float = 39.1          # three round marks on M2: their centres' |x| (photos, +-0.3)
    floor_mark_y: float = 0.15          # ... y of the middle one (photos, +-0.3)
    floor_mark_pitch: float = 28.75     # ... y from one to the next (photos)
    floor_mark_r: float = 0.7           # ... their radius (photos)
    floor_mark_h: float = 0.3           # ASSUMED: ... they may stand this far out of M2; a photo cannot tell
    latch_in_x: float = 20.6            # the frame's two latches, opposite the hinge: from this |x| (photos, +-1)
    latch_out_x: float = 42.6           # ... to this |x|, their push pads' outer ends (photos, +-0.5)
    latch_out_y: float = 41.6           # ... the pads stand out to this |y| (photos, +-0.3)
    latch_top_z: float = 7.5            # ... and reach this far to the rear (photos, +-0.3)

    @property
    def cover_floor_z(self) -> float:
        """The shut door's inside floor: in its middle, and right behind its
        end lips too."""
        return self.cover_lip_z + self.cover_lip_h

    @property
    def cover_rim_z(self) -> float:
        """The rim of the shut door's long walls."""
        return self.cover_floor_z - self.cover_wall_h

    @property
    def door_spring_z(self) -> float:
        """Tops of the bows of the door's two leaf springs, the door shut on
        nothing: level with its end lips, less than a paper's thickness below
        them (Mark, 2026-12-26)."""
        return self.cover_lip_z


@dataclass(frozen=True)
class Film:
    """135 film and its cassette, in the limits of ISO 1007:1979 (its metric
    columns): what fits the largest and holds the smallest fits them all.

    y counts from the film's middle. The long spool end is at +Y, the hinge
    side. It is as in any camera: with the back open, the cassette on the left
    and the film running to the right with its emulsion away from you, the
    long end points down. Here that way round has the hinge below, and the
    flat end, which the rewind fork goes into, at the knobs' side."""

    width: float = 35.0                # film width
    thickness: float = 0.13            # film thickness, base and emulsion
    roll_length: float = 1600.0        # 36 exposures and leader: sizes the full take-up roll
    perf_pitch: float = 4.75           # perforation pitch (KS)
    perf_row_y: float = 14.1           # perforation row centre (2.00 in from the film's edge, 2.80 wide)
    perf_h: float = 2.8                # perforation size across the film (KS)
    cassette_r: float = 12.65          # cassette: radius over its end caps, at most
    cassette_r_min: float = 12.45      # ... at least
    flat_end_y: float = 21.4           # its flat end (-Y, the rewind fork's side): |y| at most
    flat_end_y_min: float = 20.3       # ... at least
    long_end_y: float = 23.0           # its other end (+Y): y at most, without the long spool end
    long_end_y_min: float = 21.0       # ... at least
    spindle_y: float = 26.6            # long spool end: y at most
    spindle_r: float = 5.7             # ... radius at most (a real one: 5.5, caliper)
    spool_hole_r: float = 4.6          # hole in the spool's flat end, for the rewind fork: radius at least
    spool_hole_y: float = 10.0         # ... it goes in at least to this |y|
    spool_bar_y: float = 15.5          # bar across that hole, which the fork turns: starts at this |y| at most
    spool_bar_y_min: float = 14.1      # ... at least
    spool_bar_t: float = 3.0           # ... thickness at most
    lip_end: float = 12.75             # its lip ends this far past the axis, the way the film goes, at most
    lip_end_min: float = 8.75          # ... at least
    lip_t: float = 3.8                 # lip thickness at most, inwards from the plane that touches the cassette's round
    lip_film_in: float = 1.9           # film line in the lip, inwards from that plane (at most 2.4)
    lip_half_len: float = 20.0         # ASSUMED: the lip keeps to |y| < this (ISO 1007 gives no limit; a real one: 18)


@dataclass(frozen=True)
class Mech:
    """Insert mechanism: free design choices (mm and degrees). Positions are
    in assembly coordinates (see the module docstring)."""

    # metering ---------------------------------------------------------------
    frame_perfs: int = 13              # 13 x 4.75 = 61.75 mm pitch: 55.8 frame + 5.95 gap
    roller_r: float = 3.0              # idler roller at the -X end (film bend radius)
    sprocket_teeth: int = 4            # capstan sprocket, per perforation row
    tooth_h: float = 0.8               # radial height above the hub
    tooth_w: float = 1.5               # along the film at the base (perforation 1.98)
    tooth_wy: float = 2.2              # across the film at the base (perforation 2.79)
    tooth_clear_b: float = 0.2         # tooth tip above rail B at the bottom of the turn
    roller_gear_teeth: int = 12        # capstan gear; detent = 12 * 13 / 4 = 39
    roller_gear_m: float = 0.4         # module of the capstan gear / detent wheel pair
    detent_angle_deg: float = 35.0     # detent wheel direction from the capstan, +Z towards -X: clear of the +X flange
    detent_disc_r: float = 5.0         # detent wheel's notched disc, radius
    detent_disc_t: float = 1.2         # detent wheel's notched disc, thickness
    pawl_gap: float = 0.45             # pawl beam above the disc's rim
    pawl_ride: float = 0.3             # the rim lifts the pawl's bump this far between clicks
    pawl_t: float = 1.3                # pawl beam thickness, the way it bends (0.8 clicked too softly to feel)
    pawl_w: float = 1.5                # pawl beam width: clear of the side wall behind it
    # pressure plate -----------------------------------------------------------
    plate_edge_in: float = 0.8         # plate's film side ends this far inside the outer edges of the rails A
    plate_half_y: float = 17.65        # film width (35) + 0.15 each side: the guide rails glue to its edges
    plate_t: float = 1.2               # plate thickness
    plate_lead: float = 0.5            # 45 degree chamfer on the plate's ends, film side: the film bends away there
    plate_end_t: float = 0.7           # ... and a bevel on their back: down to this height above the film side
    plate_bevel_len: float = 1.0       # ... over this length: the film on the idler roller passes close behind
    plate_rib_h: float = 2.5           # two ribs along the plate's back, through the posts: keep it flat
    plate_rib_half_x: float = 27.0     # ... they run this far from the plate's middle: short of the bevels
    bow_preload: float = 0.65          # bow spring compression with film under the plate.
                                       # It is wall_top_gap less once it has pushed the insert back to the door's floor
    bow_y: float = 9.0                 # the two bow springs' centre planes, |y|
    bow_w: float = 3.2                 # bow spring width (Y)
    bow_t: float = 0.5                 # bow spring thickness: printed flat, 5 layers of 0.1 (0.8 pressed 4x too hard)
    bow_half_x: float = 24.1           # the bends start this far from the plate's middle
    bow_foot_len: float = 3.0          # flat end of each strip past the bend, glued in a groove in the plate
    bow_groove_d: float = 0.6          # foot groove depth in the plate's back (plate_t 1.2: 0.6 left)
    bow_glue_gap: float = 0.1          # groove clearance round the foot, each side, for the glue
    carrier_z0: float = 7.0            # underside of the carrier bar (bows push against it)
    carrier_t: float = 5.5             # carrier bar thickness: at 2.5 it gave way and took a third off the bows' force
    carrier_half_x: float = 3.0        # carrier bar: half its width along the film
    carrier_play: float = 0.15         # ... room round its ends: to the side walls and, along the film, in the windows
    carrier_nose: float = 1.0          # ... a nose on each end clicks this far into the window in the side wall there
    carrier_sill: float = 1.3          # ... past a strip of that wall, this high, which keeps the bar in
    # spools (through the door's open ends) -------------------------------------
    cassette_z: float = 22.3           # cassette axis height behind the film plane.
                                       # Lower, its lip comes near the sprocket's teeth; higher, its room comes near
                                       # the groove for the door's lip
    spindle_wall: float = 0.9          # wall between the slot and the pocket for its long spool end: keeps light out
    lip_deg: float = 183.0             # cassette held with its lip on this side (deg from +X towards +Z, seen from -Y)
    takeup_z: float = 19.2             # take-up axis height: clears the sprocket (a full roll) and the dark slide
    takeup_core_r: float = 8.0         # take-up core radius: the film wraps the sprocket ~100 deg from the first turn
    takeup_half_len: float = 17.8      # half the take-up core's length (film 35 wide)
    leader_slot_w: float = 1.2         # take-up leader slot width (ISO 1019 spool slots: 0.7 to 1.5)
    leader_slot_half_len: float = 16.0 # leader slot runs |y| <= this: any tongue, or a straight-cut end
    leader_slot_offset: float = 3.5    # leader slot's centre plane from the core axis, clear of the shaft
    takeup_glue_d: float = 1.5         # hole through the core to its shaft, for a drop of glue
    takeup_bearing: float = 3.0        # advance shaft's end runs this deep in the housing's +Y wall
    # shafts and metering gears ----------------------------------------------------
    fork_r: float = 4.3                # rewind fork, glued on its shaft's end: goes into the hole in a cassette's spool
    fork_slot_w: float = 3.4           # ... its slot, over the bar across that hole
    tine_len: float = 3.3              # ... its two tines beside the slot
    fork_base_t: float = 4.0           # ... its base behind them, round the shaft: the glue's length
    capstan_hub_r: float = 1.5         # sprocket's hub, solid: runs in the -Y bracket
    capstan_seat_r: float = 1.1        # ... its end, which the capstan gear is glued on
    hub_land: float = 1.2              # hub bearing length; coned open beyond it, so the sprocket can tilt in
    # knobs ------------------------------------------------------------------------
    knob_r: float = 8.5                # knob radius (6.5 was small to grip; 9.2 at most, for fingers on the latches)
    knob_t: float = 7.0                # knob thickness, its neck included
    knob_neck_t: float = 1.5           # neck on the boss: the rim clears the door's leather, fingertips fit behind it
    knob_edge: float = 0.8             # chamfer round the outer face, this far in: deeper than the flutes
    knob_flutes: int = 30              # flutes across the rim, for grip
    knob_flute_d: float = 0.45         # flute depth
    knob_mark_d: float = 0.7           # arrow cut in the outer face: a V-groove this deep, 1.2 wide
    # body and fits ----------------------------------------------------------------
    wall: float = 1.6                  # side-wall thickness (and other thin walls)
    end_plate_out: float = 6.0         # outer plate thickness (X), outside the slot
    end_gap: float = 75.0              # between the outer plates' inner faces (Mark's end blocks, 2026-12-02)
    slot_w: float = 1.0                # end-plate slot for the 0.7 end wall (original 0.8; 1.0 to print)
    door_lip_gap: float = 0.2          # ... wider by this on its inside, behind that wall: for the door's end lip
    door_lip_lead: float = 0.3         # ... and there its rear edge has a 45 degree bevel, which leads that lip in
    door_lip_fillet: float = 0.3       # ... in the caps, a 45 degree fillet of this size in that groove's outer corner.
                                       # The cassette's room comes close under it there
    flange_t: float = 1.0              # inner flange, inside the end wall (Mark's; the original's is 1.5)
    door_gap: float = 0.25             # door to the end plates' core and flange, and frame to the hinge-side stops
    stop_gap: float = 0.8              # side wall and flange to the frame's -Y wall ends: loose, known to +-0.2
    stop_in_x: float = 31.0            # hinge-side stops run from the slot in to this |x|: past the frame's wall ends
    end_relief: float = 0.5            # end plates and housings stay this far off the frame's ends, bar their seats
    end_seat_w: float = 1.5            # seat: the end plate stands on M2 up to this far outside its slot
    wall_z0: float = 9.2               # side walls and brackets start here, above the door's rim (6.8)
    axle_d: float = 2.0                # steel rod for rollers and detent wheel
    shaft_d: float = 4.0               # steel rod for both knobs' shafts
    clearance: float = 0.3             # general gap between parts that must not touch
    bore_clear: float = 0.15           # printed holes: added to a rod's diameter, and to a hub's or post's radius
    wall_top_gap: float = 0.45         # side walls and plate backs stop this far below the door's floor
    root_r: float = 0.6                # rounds the inside corners where small arms stand on a wall
    # caps ---------------------------------------------------------------------------
    cap_step: float = 1.5              # width of the 45 degree step all round a cap: its seat, and its light trap
    cap_rim: float = 1.1               # what a housing's wall leaves standing round a cap, outside that step
    cap_gap: float = 0.2               # room at a cap's sides: it rests on its step alone, and that centres it
    cap_edge: float = 0.35             # least height of a cap's side above its step: no knife edge
    cap_leg: float = 0.8               # a cap's sides end where the round room leaves them this thin: no knife edge
    cap_corner_r: float = 0.6          # rounds the drop-in opening's corners, so that the cap does not jam
    lid_t: float = 7.0                 # cap's lid over the room inside the door: thickness under the door's spring.
                                       # The gap at its sides is as deep: little of the light gets through that
    lid_press: float = 1.2             # ... presses the door's spring in this far
    lid_rim_t: float = 1.0             # walls beside the lid's pocket for that spring
    lid_shoulder: float = 3.0          # ... each lid is this much narrower, at both sides, than the take-up's room
    # light seals: black self-adhesive felt ------------------------------------------
    felt_t: float = 1.0                # the felt as it comes: thickness
    seal_room: float = 0.8             # ... the room left for it, which presses it
    seal_wide_w: float = 5.0           # wide strips: at the sides of both ends, and across the gears' end from M2 up
    seal_slim_w: float = 2.0           # narrow strips: across the front of the dark slide's end, and the rear of both
    seal_in: float = 0.2               # the side strips keep this far outside the frame's opening
    seal_pad_in: float = 0.1           # pads under the side strips end this far inside the openings beside the door.
                                       # So do their steps. The strip over a pad then meets the back's own foam right
                                       # up to the opening's edges; a pad cut longer only fills more
    seal_pad_step: float = 0.2         # ... each lies on a step this high, which shows its place
    seal_press: float = 0.3            # at the gears' end the strips stand out this far in front: M2 presses them in
    # supports (README "Supports") -------------------------------------------
    # Every turning part has two radial supports and a stop in both axial
    # directions; support_report() checks the numbers below.
    shaft_ream_d: float = 4.1          # knob-shaft bearings, reamed with a drill after printing
    bearing_wall: float = 1.7          # wall around the knob-shaft bearings
    axial_gap: float = 0.2             # play at each thrust face and between knob and bearing
    post_y: float = 14.0               # the plate's two posts, in its middle at this |y|: so it cannot turn
    post_r: float = 1.4                # post radius (holes in the carrier add bore_clear)
    plate_travel: float = 0.5          # retainer gap; < bow_preload, so the bows stay loaded
    # panoramic guide rails on the plate's edges ---------------------------------
    pano_margin: float = 0.2           # mask edge inside the perforation rows' inner edges
    pano_lip_gap: float = 0.3          # mask lip's back in front of the film plane (rail A)
    pano_lip_t: float = 0.6            # mask lip thickness
    pano_flange_t: float = 1.0         # rail's flange beside the film edge
    pano_hook: float = 0.8             # rail's hook over the plate's back edge (sets its height)
    pano_lead: float = 0.4             # rails' film channel opens this much wider at both ends: the leader finds it
    pano_lead_len: float = 2.0         # ... over this length
    pano_end_gap: float = 0.5          # rails end this far short of the rails A: more than the plate's play
    retainer_t: float = 1.0            # retainer bar glued on the post tops
    lip_gap: float = 0.5               # cassette lip to its rewind stop bar (rotation before contact)
    lip_bar_w: float = 2.0             # rewind stop bar thickness, square to the lip


@dataclass(frozen=True)
class Params:
    """Every model input: measured shell, film standard, design choices.
    Frozen; make variants with ``dataclasses.replace`` (see tests/)."""

    shell: Shell = field(default_factory=Shell)
    film: Film = field(default_factory=Film)
    mech: Mech = field(default_factory=Mech)


V1 = Params()   # the measured v1 configuration (all defaults)


# --------------------------------------------------------------------------- #
# Cover profiles (digitised tracing)
# --------------------------------------------------------------------------- #


def _load_profile(name: str) -> np.ndarray:
    """Traced profile ``data/<name>.csv``: rows of (z, y_min, y_max), the
    width at each height of the door's open end, its inside (``cover_inner``)
    and outside (``cover_outer``), z counted from the edge of its end lip
    (``Layout.door_profile``); or that of the original insert's end frame
    (``frame_original``, z behind the film plane, y about its own centre; made
    by ``tools/digitise_tracing.py``)."""
    return np.loadtxt(HERE / "data" / f"{name}.csv", delimiter=",")


def end_block_outline(layer: str) -> Polygon:
    """(y, z) outline of one layer ("plate", "core" or "flange") of the end
    block Mark drew in SolidCraft over the original (2026-12-02), in this
    model's frame: ``data/end_block_<layer>.csv``, written by
    ``tools/import_endblock.py``."""
    pts = np.loadtxt(HERE / "data" / f"end_block_{layer}.csv", delimiter=",", skiprows=1)
    return Polygon(pts)


GEAR_FACE = 1.5     # mm: face width of the capstan gear and the detent wheel's gear
TOOTH_HOLD = 0.3    # mm: a sprocket tooth holds the film while its tip stands this far through it
FORK_LEAD = 0.5     # mm: chamfers at the rewind fork's tips
SILL_LEAD = 0.7     # mm: chamfer on the side walls' edge where the carrier's noses go in
NOSE_LEAD = 0.4     # mm: ... and on the noses: together they start the noses between the walls without a push
PIN_WALL = 1.0      # mm: round pin C's bore in both arms that hold it
HUB_ROOT = 1.0      # mm: from this far under its hub on, the sprocket is solid
ROD_B_SHORT = 1.0   # mm: rod B ends this far from there: cut a little too long, it still does not jam the sprocket
SEAT_FLAT = 0.7     # the flat on the capstan gear's seat: its distance from the middle, in shares of the radius
SEAT_FIT = 0.05     # mm: between that seat and the gear, for the glue
CASSETTE_SIZES = ("largest", "smallest")   # ``Layout.cassette``: the limits every other one lies between
FILL_LAP = 0.1      # mm: what rounds an inside corner reaches this far into the faces beside it
BRACKET_IN = 2.6    # mm: the roller brackets reach this far inwards of their roller's axis
CIRCLE_SEGS = 32    # sides per quarter circle of the spools' rooms: within 0.004 mm of round; more only slows every cut
CORNER_SEGS = 4     # sides per quarter circle of small rounded corners: within 0.02 mm of round
STOP_TIP_H = 1.5    # mm: height (Z) of the hinge-side stops' tips
FRAME_HALF_Y = 45.0   # mm: the back's frame is drawn this far to both sides
FRAME_DEPTH = 3.0   # mm: ... and down to this far below M2
FRAME_WALL_T = 4.0  # mm: ... its long walls this thick: outwards past the open corners at their ends
FRAME_RIM_T = 2.1   # mm: thickness of the rim round M2 at the -X end (photos); its sloping wall is half that
GAUGE_PLATE_T = 2.5   # mm: the fit gauge has this much of its end plate's outer plate
GAUGE_COMB_X = (20.0, 23.0, 25.0)   # mm: its comb: teeth from, the wall they stand on from, that wall to
GAUGE_COMB_Z = 12.0   # mm: ... its teeth's outer ends reach up to here
GAUGE_TEETH = 5     # teeth at each end of the comb, 1 mm wide, 1 mm apart
GAUGE_WINDOW = (11.0, 10.0, 29.0)   # mm: the opening through the gauge: |y| up to, z of its point and of its rear
GAUGE_MARK_Z = 8.0  # mm: height of the hole that marks the gauge's hinge side
PROFILE_TOL = 0.1   # mm: max deviation when simplifying the traced profiles
ADVANCE_TURN = 1    # +1: advancing turns both spools anticlockwise seen from outside (-Y); rewinding, the other way
KNOB_LAND = 0.85    # mm: a knob's face outside its ring. It prints first, on its own: two lines of a 0.4 mm nozzle
KNOB_ARROW = 0.6    # the arrow's radius, in shares of the ring's
KNOB_HEAD = 0.5     # ... and its head's length and width
ARROW_SWEEP = 250.0   # degrees: how far round the arrow runs
V_PROUD = 0.05      # mm: V-cutters stand this far out of the face they cut: none of their edges lies in it
LATCH_FINGER = 2.5  # mm: room left round the latches' push pads for a fingertip
SLIDE_PULL = 20.0   # mm: the dark slide's way out is drawn this far past the original's end
SWING_MAX_DEG = 45.0  # door swing checked from closed to this; past it the door is clear
DOOR_TOUCH = 0.02   # mm2: a smaller overlap of the door's section with a part's is noise
# Printing the body: rear plane (Layout.rear_z) on the bed, i.e. +Z down.
PRINT_UP = (0.0, 0.0, -1.0)
PRINT_ARCH_R = 4.0          # mm: round holes and bosses up to this radius arch over; not counted
PRINT_CONE_K = 1.2          # printed cones: length per mm of radius, 50 deg off the bed (45 is the limit)
PRINT_OVERHANG_MAX = 350.0  # mm2: body faces steeper than 45 deg off the bed (v1 upright: 2743)


def _simplify(pts: list[tuple[float, float]], tol: float) -> list[tuple[float, float]]:
    """Ramer-Douglas-Peucker polyline simplification (keeps both end points).

    The traced profiles have a vertex every 0.5 mm; simplifying them to within
    ``tol`` removes pencil noise and the many tiny facets it would create in
    the end plates, without changing the fit (tol << print tolerance).
    """
    if len(pts) < 3:
        return pts
    (x0, y0), (x1, y1) = pts[0], pts[-1]
    dx, dy = x1 - x0, y1 - y0
    norm = math.hypot(dx, dy) or 1e-12
    dists = [abs(dy * (x - x0) - dx * (y - y0)) / norm for x, y in pts[1:-1]]
    i = max(range(len(dists)), key=dists.__getitem__)
    if dists[i] <= tol:
        return [pts[0], pts[-1]]
    i += 1
    return _simplify(pts[: i + 1], tol)[:-1] + _simplify(pts[i:], tol)


def ring_points(poly: Polygon, tol: float = 1e-3) -> list[tuple[float, float]]:
    """A polygon's outer ring for a CAD sketch: simplified within ``tol``
    and without the closing point or points closer than ``tol`` (OCC
    rejects zero-length edges)."""
    out: list[tuple[float, float]] = []
    for q in list(poly.simplify(tol).exterior.coords)[:-1]:
        if not out or math.dist(q, out[-1]) > tol:
            out.append((float(q[0]), float(q[1])))
    if len(out) > 1 and math.dist(out[0], out[-1]) <= tol:
        out.pop()
    return out


def _areas(geom) -> Polygon:
    """The polygon parts of a shapely result (drops the stray lines and
    points that a boolean on touching outlines can leave)."""
    parts = [g for g in getattr(geom, "geoms", [geom]) if g.geom_type in ("Polygon", "MultiPolygon")]
    return unary_union(parts) if parts else Polygon()


def without_thin(area: Polygon, least: float) -> Polygon:
    """``area`` less what is narrower than ``least``, so that no thin wall is
    left standing. Its square corners stay as they are; one that comes to a
    point ends about where it gets that narrow."""
    core = area.buffer(-least / 2, join_style="mitre")
    # 1.5: just past the 1.41 that a square corner needs. Between a pointed corner's sides it would stick out
    return _areas(core.buffer(least / 2, join_style="mitre", mitre_limit=1.5).intersection(area))


def belt_path(pulleys: list[tuple[tuple[float, float], float, int]], n_arc: int,
              wrap_at: int) -> tuple[list[tuple[float, float]], float]:
    """Film centreline over ``pulleys`` in the XZ plane, as (x, z) points,
    plus the wrap angle (deg) on pulley ``wrap_at``.

    Each pulley is (centre, radius, s), s = +1 for anticlockwise travel
    round it and -1 for clockwise (seen with +X right and +Z up); a point is
    a pulley of radius 0. The film runs on belt tangents between them and
    ends with a quarter turn on the last pulley.
    """
    def tangent(p1, p2):
        """Belt tangent from pulley p1 to p2 in the travel direction:
        (exit point on p1, entry point on p2)."""
        (c1, r1, s1), (c2, r2, s2) = p1, p2
        dx, dz = c2[0] - c1[0], c2[1] - c1[1]
        dist = math.hypot(dx, dz)
        k = s2 * r2 - s1 * r1
        base = math.atan2(dz, dx)
        best = None
        for sign in (1, -1):
            phi = base + sign * math.acos(max(-1.0, min(1.0, k / dist)))
            left = (math.cos(phi), math.sin(phi))
            q1 = (c1[0] - s1 * r1 * left[0], c1[1] - s1 * r1 * left[1])
            q2 = (c2[0] - s2 * r2 * left[0], c2[1] - s2 * r2 * left[1])
            u = (left[1], -left[0])                     # travel direction
            if (q2[0] - q1[0]) * u[0] + (q2[1] - q1[1]) * u[1] > 0:
                best = (q1, q2)
        return best

    segs = [tangent(pulleys[i], pulleys[i + 1]) for i in range(len(pulleys) - 1)]
    pts = [segs[0][0]]
    wrap = 0.0
    for i, (q1, q2) in enumerate(segs):
        if i > 0:                                   # arc on pulley i from the previous entry to this exit
            c, r, sgn = pulleys[i]
            if r > 0:
                a0 = math.atan2(pts[-1][1] - c[1], pts[-1][0] - c[0])
                a1 = math.atan2(q1[1] - c[1], q1[0] - c[0])
                sweep = (a1 - a0) % (2 * math.pi) if sgn > 0 else -((a0 - a1) % (2 * math.pi))
                if i == wrap_at:
                    wrap = abs(math.degrees(sweep))
                pts += [(c[0] + r * math.cos(a0 + sweep * k / n_arc), c[1] + r * math.sin(a0 + sweep * k / n_arc))
                        for k in range(1, n_arc + 1)]
        pts.append(q2)
    c, r, sgn = pulleys[-1]                          # a quarter turn on the last pulley
    a0 = math.atan2(pts[-1][1] - c[1], pts[-1][0] - c[0])
    pts += [(c[0] + r * math.cos(a0 + sgn * math.pi / 2 * k / 8), c[1] + r * math.sin(a0 + sgn * math.pi / 2 * k / 8))
            for k in range(1, 9)]
    return pts, wrap


def profile_polygon(name: str, min_width: float, offset: float) -> list[tuple[float, float]]:
    """Closed (y, z) polygon of a traced cover profile, grown by ``offset``.

    Rows narrower than ``min_width`` (partial traces at the shell end) are
    dropped. The polygon runs up the -Y side and back down the +Y side; the
    offset is applied per side in Y and at the closing (deepest) row in Z.
    """
    t = _load_profile(name)
    t = t[(t[:, 2] - t[:, 1]) > min_width]
    z, y0, y1 = t[:, 0], t[:, 1] - offset, t[:, 2] + offset
    z_far = z[-1] + max(offset, 0.05)
    left = _simplify(list(zip(y0, z, strict=True)), PROFILE_TOL)
    right = _simplify(list(zip(y1, z, strict=True)), PROFILE_TOL)[::-1]
    pts = [*left, (y0[-1], z_far), (y1[-1], z_far), *right]
    out = [pts[0]]
    for q in pts[1:]:
        if math.dist(q, out[-1]) > 1e-3:
            out.append(q)
    if math.dist(out[0], out[-1]) < 1e-3:
        out.pop()
    return [(float(a), float(b)) for a, b in out]


# --------------------------------------------------------------------------- #
# Derived layout
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class Cassette:
    """Outside of one 135 cassette, between the limits in ``Film``."""

    r: float            # radius over its end caps
    flat_end_y: float   # y of its flat end (negative)
    long_end_y: float   # y of its other end, without the long spool end
    lip_end: float      # its lip ends this far past the axis, the way the film goes


@dataclass(frozen=True)
class Layout:
    """Positions and sizes derived from the parameters: the axes, faces and
    radii that several parts (and the checks) share. Numbers only, no
    solids, so it is cheap; the tests use it directly."""

    p: Params

    # film rails and window ----------------------------------------------------
    def off_rails(self, x: float) -> tuple[float, float]:
        """(lo, hi): the two places ``x`` either side of the rails' middle,
        which is not the insert's (``Shell.rails_x``)."""
        middle = self.p.shell.rails_x
        return middle - x, middle + x

    @property
    def window_x(self) -> tuple[float, float]:
        """(lo, hi): the film window along the film, from rail A to rail A."""
        s = self.p.shell
        return self.off_rails(s.inner_rail_x - s.inner_rail_w / 2)

    @property
    def rails_out_x(self) -> tuple[float, float]:
        """(lo, hi): the outer edges of the rails A, where the film leaves them."""
        s = self.p.shell
        return self.off_rails(s.inner_rail_x + s.inner_rail_w / 2)

    # plate ------------------------------------------------------------------
    # The pressure plate with everything on it is centred on the film rails and
    # alike at both ends, so it cannot go in the wrong way round.
    @property
    def plate_face_x(self) -> float:
        """Half the length of the plate's film side: it ends ``plate_edge_in``
        inside the outer edges of the rails A, so the film can turn away from
        them freely."""
        s = self.p.shell
        return s.inner_rail_x + s.inner_rail_w / 2 - self.p.mech.plate_edge_in

    @property
    def plate_half_x(self) -> float:
        """Half the plate's length: its film side and the chamfer past it."""
        return self.plate_face_x + self.p.mech.plate_lead

    @property
    def plate_on_rail(self) -> float:
        """How wide the plate presses the film on each rail A."""
        s = self.p.shell
        return self.plate_face_x - (s.inner_rail_x - s.inner_rail_w / 2)

    @property
    def pano_half_x(self) -> float:
        """Half the guide rails' length: ``pano_end_gap`` short of the rails A."""
        s = self.p.shell
        return s.inner_rail_x - s.inner_rail_w / 2 - self.p.mech.pano_end_gap

    @property
    def plate_play_x(self) -> float:
        """How far the plate's edges, with the guide rails on them, can move
        along the film: the carrier in its windows, and the plate's posts in
        the carrier, one each way, which turns the plate."""
        m = self.p.mech
        return m.carrier_play + m.bore_clear * (m.plate_half_y + m.pano_flange_t) / m.post_y

    @property
    def plate_z0(self) -> float:
        """Underside of the pressure plate: on the film, which lies on rails A (z = 0).

        The film plane is set by rails A and what lies between film and
        plate. 120 film has backing paper there, so a 120 plate sits film
        plus paper behind the rails; 135 film has none, so this plate sits
        only the film's thickness behind them.
        """
        return self.p.film.thickness

    @property
    def plate_z1(self) -> float:
        """Top of the pressure plate."""
        return self.plate_z0 + self.p.mech.plate_t

    # rollers -----------------------------------------------------------------
    @property
    def roller_c(self) -> tuple[float, float]:
        """-X idler roller centre (x is negative). Bottom clears rail B by 0.1
        with film under it; outer side clears the shell wall."""
        s, f, m = self.p.shell, self.p.film, self.p.mech
        z = s.outer_rail_step + f.thickness + 0.1 + m.roller_r
        x = s.wall_x - f.thickness - 0.27 - m.roller_r
        return (-x, z)

    # metering: toothed capstan sprocket --------------------------------------
    @property
    def sprocket_rp(self) -> float:
        """Pitch radius: one turn = sprocket_teeth perforations (film neutral axis)."""
        return self.p.mech.sprocket_teeth * self.p.film.perf_pitch / (2 * math.pi)

    @property
    def sprocket_rhub(self) -> float:
        """Sprocket hub radius: puts the film's neutral axis on the pitch radius."""
        return self.sprocket_rp - self.p.film.thickness / 2

    @property
    def sprocket_tip_r(self) -> float:
        """Sprocket tooth tip radius."""
        return self.sprocket_rhub + self.p.mech.tooth_h

    @property
    def capstan_c(self) -> tuple[float, float]:
        """+X sprocket centre, under the cassette's lip: the film comes down
        from the lip and wraps it ~110 deg on its way to the gate (at the -X
        end, on its way to the take-up, it could wrap only ~80-100 deg).
        Raised so a tooth at the bottom of the turn clears rail B; pulled in
        so a tooth at the outer side clears the shell wall."""
        s, m = self.p.shell, self.p.mech
        z = s.outer_rail_step + m.tooth_clear_b + self.sprocket_tip_r
        x = s.wall_x - 0.25 - self.sprocket_tip_r
        return (x, z)

    @property
    def detent_teeth(self) -> int:
        """Detent wheel teeth for one wheel turn per frame: the capstan gear
        turns frame_perfs / sprocket_teeth times per frame, so the wheel
        needs that many times its teeth (must come out whole)."""
        m = self.p.mech
        n = m.roller_gear_teeth * m.frame_perfs / m.sprocket_teeth
        assert abs(n - round(n)) < 1e-9, "roller_gear_teeth * frame_perfs must be divisible by sprocket_teeth"
        return round(n)

    @property
    def frame_pitch(self) -> float:
        """Film advance per click: frame_perfs perforations."""
        return self.p.mech.frame_perfs * self.p.film.perf_pitch

    @property
    def detent_c(self) -> tuple[float, float]:
        """Detent wheel centre (x, z): one centre distance from the capstan,
        in the direction detent_angle_deg (from +Z towards -X, inwards)."""
        m = self.p.mech
        d = m.roller_gear_m * (m.roller_gear_teeth + self.detent_teeth) / 2
        a = math.radians(m.detent_angle_deg)
        cx, cz = self.capstan_c
        return (cx - d * math.sin(a), cz + d * math.cos(a))

    @property
    def mesh_phase_deg(self) -> tuple[float, float]:
        """Turns (deg, in the XZ plane from +X towards +Z) that put a tooth of
        the capstan gear on the line to the detent wheel and a gap of the
        wheel opposite it, so the two mesh as modelled (each builder puts a
        tooth on +X)."""
        m = self.p.mech
        (cx, cz), (dx, dz) = self.capstan_c, self.detent_c
        phi = math.degrees(math.atan2(dz - cz, dx - cx))
        pc, pw = 360 / m.roller_gear_teeth, 360 / self.detent_teeth
        turn_c = phi - pc * round(phi / pc)
        back = phi + 180
        turn_w = back - pw * (math.floor(back / pw - 0.5) + 0.5)
        return turn_c, turn_w

    @property
    def gear_side(self) -> int:
        """The capstan gear, detent wheel and their yoke sit outside the -Y
        roller bracket: +Y is the hinge side, which is kept free."""
        return -1

    # spools ------------------------------------------------------------------
    @property
    def cassette_c(self) -> tuple[float, float]:
        """(x, z) of the cassette axis (+X end): as far in as two things
        allow that must stay outside the slot, i.e. outside the door's end:
        the crank shaft's bearing (``boss_r``), and the room for the
        cassette's long spool end with a wall beside it that keeps the
        slot's light out (``spindle_wall``). The cap's step is wider than that
        wall is thick: it cuts right through it and leaves no thin fin."""
        f, m = self.p.film, self.p.mech
        return (self.slot_x1 + max(self.boss_r, m.spindle_wall + m.clearance + f.spindle_r), m.cassette_z)

    @property
    def takeup_c(self) -> tuple[float, float]:
        """(x, z) of the take-up axis (-X end): as far in as the crank
        shaft's bearing allows, which must stay outside the slot."""
        return (-(self.slot_x1 + self.boss_r), self.p.mech.takeup_z)

    def spool_c(self, side: int) -> tuple[float, float]:
        """(x, z) of the spool axis at ``side``: +1 cassette, -1 take-up."""
        return self.cassette_c if side > 0 else self.takeup_c

    @property
    def takeup_full_r(self) -> float:
        """Radius of a full roll on the take-up core (film area / pi + core area)."""
        f, m = self.p.film, self.p.mech
        return math.sqrt(f.roll_length * f.thickness / math.pi + m.takeup_core_r ** 2)

    def cavity_r(self, side: int) -> float:
        """Radius of the room round the spool at ``side`` (+1 cassette, -1
        take-up with a full roll)."""
        f, m = self.p.film, self.p.mech
        return (f.cassette_r if side > 0 else self.takeup_full_r) + m.clearance

    # cassette ------------------------------------------------------------------
    def cassette(self, size: str = "largest") -> Cassette:
        """The "largest" or "smallest" cassette that ISO 1007 allows."""
        f = self.p.film
        return {"largest": Cassette(f.cassette_r, -f.flat_end_y, f.long_end_y, f.lip_end),
                "smallest": Cassette(f.cassette_r_min, -f.flat_end_y_min, f.long_end_y_min, f.lip_end_min)}[size]

    def lip_point(self, out: float, along: float, turn_deg: float = 0.0) -> tuple[float, float]:
        """(x, z) of a point of the cassette's lip: ``out`` from the axis,
        square to the lip, and ``along`` it, the way the film leaves; its
        shell turned by ``turn_deg``, anticlockwise seen from -Y (the way the
        film drags it while winding on)."""
        a, (cx, cz) = math.radians(self.p.mech.lip_deg + turn_deg), self.cassette_c
        return (cx + out * math.cos(a) - along * math.sin(a), cz + out * math.sin(a) + along * math.cos(a))

    def lip_polygon(self, size: str = "largest", turn_deg: float = 0.0) -> list[tuple[float, float]]:
        """(x, z) outline of the lip, from beside the axis to its end
        (``turn_deg``: ``lip_point``). Its outer face lies in a plane that
        touches the cassette's round."""
        c, t = self.cassette(size), self.p.film.lip_t
        return [self.lip_point(out, along, turn_deg)
                for out, along in ((c.r - t, 0), (c.r, 0), (c.r, c.lip_end), (c.r - t, c.lip_end))]

    def mouth(self, size: str = "largest", turn_deg: float = 0.0) -> tuple[float, float]:
        """(x, z) where the film leaves the lip (``turn_deg``: ``lip_point``)."""
        c = self.cassette(size)
        return self.lip_point(c.r - self.p.film.lip_film_in, c.lip_end, turn_deg)

    # film path ------------------------------------------------------------------
    def film_path(self, n_arc: int = 24, roll_r: float | None = None, mouth: tuple[float, float] | None = None,
                  sprocket_r: float | None = None) -> tuple[list[tuple[float, float]], float]:
        """Film centreline in the XZ plane, cassette mouth -> sprocket -> gate
        -> idler -> take-up, as (x, z) points; plus the sprocket wrap angle
        in degrees. ``roll_r`` is the radius of the film already on the
        take-up: the empty core by default, up to ``takeup_full_r``. ``mouth``
        is where the film leaves the cassette, the largest one's by default.
        ``sprocket_r`` is the radius it lies on at the sprocket: its hub by
        default, ``sprocket_tip_r`` for a film held off the teeth.

        Built from belt tangents (``belt_path``): each pulley is (centre,
        radius, s) with s = +1 for anticlockwise travel round it and -1 for
        clockwise (seen with +X right and +Z up). Points are pulleys of
        radius 0.
        """
        f, m = self.p.film, self.p.mech
        t2 = f.thickness / 2
        rail_lo, rail_hi = self.rails_out_x
        pulleys = [
            (mouth or self.mouth(), 0.0, 1),
            (self.capstan_c, (self.sprocket_rhub if sprocket_r is None else sprocket_r) + t2, -1),
            ((rail_hi, t2), 0.0, 1),
            ((rail_lo, t2), 0.0, 1),
            (self.roller_c, m.roller_r + t2, -1),
            (self.takeup_c, (m.takeup_core_r if roll_r is None else roll_r) + t2, ADVANCE_TURN),
        ]
        return belt_path(pulleys, n_arc, wrap_at=1)

    @property
    def film_past_flange_z(self) -> float:
        """Height above which the film, on its way up from the idler to the
        take-up, has come ``clearance`` inside the -X end plate's inner
        flange. Below it the flange has to leave the film's width open, or it
        scrapes the emulsion. The empty core counts: a growing roll draws the
        film further inwards."""
        x_in = -self.end_inner_x + self.p.mech.clearance + self.p.film.thickness / 2
        pts, _ = self.film_path(200)
        for (x0, z0), (x1, z1) in itertools.pairwise(pts):
            if z0 > self.roller_c[1] and x0 < x_in <= x1:
                return z0 + (z1 - z0) * (x_in - x0) / (x1 - x0)
        raise ValueError("the film never comes inside the -X flange")

    def mouth_turn_deg(self, size: str = "largest", turn_deg: float = 0.0) -> float:
        """How far the film turns as it leaves the lip for the sprocket (deg),
        the cassette's shell turned by ``turn_deg`` (``lip_point``)."""
        pts, _ = self.film_path(4, mouth=self.mouth(size, turn_deg))
        (mx, mz), (qx, qz) = pts[0], pts[1]
        a = math.radians(self.p.mech.lip_deg + turn_deg)
        off = math.atan2(qz - mz, qx - mx) - math.atan2(math.cos(a), -math.sin(a))
        return abs(math.degrees(math.remainder(off, 2 * math.pi)))

    @property
    def tooth_reach_deg(self) -> float:
        """How far before the film's first touch on the sprocket, and past its
        last, a tooth still holds it (deg): its tip then stands
        ``TOOTH_HOLD`` through the film, which has left the hub in a
        straight line."""
        film_out = self.sprocket_rhub + self.p.film.thickness
        return math.degrees(math.acos((film_out + TOOTH_HOLD) / self.sprocket_tip_r))

    @property
    def gear_y0(self) -> float:
        """Inner face of the capstan gear and the detent wheel, outside the
        roller bracket on the gear side (|y|, like all the gear train's)."""
        return self.bracket_y1 + 0.3

    @property
    def capstan_bore_y(self) -> float:
        """Bottom of the sprocket's bore for rod B, on the gear side (|y|)."""
        return self.bracket_y0 - 0.3 - HUB_ROOT

    @property
    def wheel_y1(self) -> float:
        """Outer face of the detent wheel: its gear, then its notched disc."""
        return self.gear_y0 + GEAR_FACE + self.p.mech.detent_disc_t

    @property
    def pawl_y(self) -> tuple[float, float]:
        """The pawl beam's sides: over the notched disc and outwards, and
        ``clearance`` off the wheel's gear, which stands higher than the
        beam beside it."""
        m = self.p.mech
        y0 = self.gear_y0 + GEAR_FACE + m.clearance
        return (y0, y0 + m.pawl_w)

    @property
    def pawl_len(self) -> float:
        """Free length of the pawl beam: the +X end plate's flange to the
        bump over the detent wheel's axis."""
        return self.end_inner_x - self.detent_c[0]

    @property
    def detent_pin_y(self) -> tuple[float, float]:
        """Detent pin C (|y|): from the arm in line with the roller bracket,
        clear of the film's edge, to its blind end in the side wall."""
        return (self.bracket_y0, self.gear_y0 + 5.0)

    @property
    def hub_tilt_deg(self) -> tuple[float, float]:
        """(needed, allowed) tilt of the sprocket as it goes in from the lens
        side, hub first through its bracket (deg). Needed: its other end
        passes the far bracket's lower edge. Allowed: the hub binds in the
        bearing's ``hub_land``."""
        m = self.p.mech
        reach = (self.bracket_y0 + self.bracket_y1) / 2 + self.bracket_y0       # bearing to the far bracket
        rise = self.capstan_c[1] - self.bracket_z0                              # its lower edge to the axis
        needed = math.degrees(math.atan2(rise, reach) + math.asin(self.sprocket_rhub / math.hypot(reach, rise)))
        r, bore = m.capstan_hub_r, m.capstan_hub_r + m.bore_clear
        # the hub's edge meets the land's: r / cos(a) + land / 2 tan(a) = bore
        lo, hi = 0.0, 60.0
        for _ in range(40):
            mid = (lo + hi) / 2
            a = math.radians(mid)
            free = r / math.cos(a) + m.hub_land / 2 * math.tan(a) < bore
            lo, hi = (mid, hi) if free else (lo, mid)
        return needed, lo

    # brackets -----------------------------------------------------------------
    @property
    def bracket_y0(self) -> float:
        """Inner face of the roller brackets: the cassette's lip comes down
        between them."""
        return self.p.film.lip_half_len + self.p.mech.clearance

    @property
    def bracket_y1(self) -> float:
        """Outer face of the roller brackets (2.4 mm thick)."""
        return self.bracket_y0 + 2.4

    @property
    def bracket_z0(self) -> float:
        """Lower edge of the roller brackets and of the flange that carries
        them: ``clearance`` over the rails B, and ``end_relief`` over the floor
        between the frame's thicker wall ends."""
        s, m = self.p.shell, self.p.mech
        return max(s.outer_rail_step + m.clearance, s.frame_end_floor_z + m.end_relief)

    # loading ----------------------------------------------------------------------
    @property
    def fog_run(self) -> float:
        """Film length from the mouth of the cassette with the shortest lip to
        the window's far (-X) edge.

        Everything outside the cassette is fogged while loading; after the
        door closes, fresh film must travel this far before a whole frame of
        it lies in the window."""
        edge = self.window_x[0]
        pts, _ = self.film_path(200, mouth=self.mouth("smallest"))
        run = 0.0
        for (x0, z0), (x1, z1) in itertools.pairwise(pts):
            if abs(z1) < 0.5 and x1 <= edge <= x0:           # on the gate run, passing the edge
                return run + (x0 - edge)
            run += math.hypot(x1 - x0, z1 - z0)
        raise ValueError("film path never reaches the window's far edge")

    @property
    def loading(self) -> tuple[int, int, float]:
        """(perforations back, clicks, margin mm) for loading with the least
        film lost. Before the film goes on the sprocket, turn the sprocket to
        the click and then back one full turn (``sprocket_teeth``
        perforations): the next click then comes that many perforations
        after the door closes. Advancing ``clicks`` clicks brings fresh film
        ``margin`` mm past ``fog_run`` (room for the few mm the cassette's
        lips may let fog)."""
        m, f = self.p.mech, self.p.film
        back = m.sprocket_teeth
        first = back * f.perf_pitch
        clicks = 1 + max(0, math.ceil((self.fog_run - first) / self.frame_pitch))
        return back, clicks, first + (clicks - 1) * self.frame_pitch - self.fog_run

    # housings, rewind fork and shafts (Y positions) -----------------------------------
    @property
    def drum_room_y(self) -> tuple[float, float]:
        """(lo, hi): the end faces of the cassette's room, ``clearance`` past
        the longest one."""
        c, gap = self.cassette(), self.p.mech.clearance
        return (c.flat_end_y - gap, c.long_end_y + gap)

    @property
    def spindle_room_y(self) -> float:
        """Far end of the pocket in the +Y wall for the long spool end."""
        return self.p.film.spindle_y + self.p.mech.clearance

    @property
    def fork_y(self) -> tuple[float, float, float]:
        """The rewind fork, knob pushed in: its back, the bottom of its slot
        (``clearance`` off the bar in the cassette's spool), its tips."""
        m = self.p.mech
        slot = -(self.p.film.spool_bar_y + m.clearance)
        return (slot - m.fork_base_t, slot, slot + m.tine_len)

    @property
    def crank_pull(self) -> float:
        """How far the rewind knob pulls out: the fork's tips then lie level
        with the end of the cassette's room."""
        return self.fork_y[2] - self.drum_room_y[0]

    @property
    def fork_room_y(self) -> float:
        """Bottom of the bore that the rewind fork is pulled back into. The
        fork stops there, and the shaft's bearing begins."""
        return self.fork_y[0] - self.crank_pull - self.p.mech.axial_gap

    @property
    def cap_wall(self) -> float:
        """Thickness of a housing's wall that a cap rests in: its step, and
        the rim outside that."""
        return self.p.mech.cap_step + self.p.mech.cap_rim

    @property
    def wall_out_neg(self) -> float:
        """Outer face of both housings' -Y wall: behind the fork's bore."""
        return self.fork_room_y - self.p.mech.wall

    @property
    def wall_out_pos(self) -> float:
        """Outer face of both housings' +Y wall."""
        return self.spindle_room_y + self.cap_wall

    def door_profile(self, name: str, offset: float = 0.0) -> list[tuple[float, float]]:
        """(y, z) polygon of the shut door's open end as traced, its inside
        (``cover_inner``) or outside (``cover_outer``), grown by ``offset``
        (``profile_polygon``). The door hangs on the edge of its end lip
        (``Shell.cover_lip_z``)."""
        return [(y, z + self.p.shell.cover_lip_z) for y, z in profile_polygon(name, 40.0, offset)]

    @property
    def door_out_y(self) -> float:
        """The door's outside on the -Y side, where it is widest (the traced
        profile at its open ends; further in, leather covers it)."""
        return float(_load_profile("cover_outer")[:, 1].min())

    @property
    def knob_y0(self) -> float:
        """Inner face of both knobs, i.e. of their necks, which run on the
        bosses: just clear of the door's outside, so the bosses give the
        shafts a long bearing."""
        return self.door_out_y - self.p.mech.clearance

    @property
    def knob_rim_y(self) -> float:
        """Inner face of the knobs' rims, which reach in over the door's ends."""
        return self.knob_y0 - self.p.mech.knob_neck_t

    @property
    def knob_y1(self) -> float:
        """Outer face of both knobs."""
        return self.knob_y0 - self.p.mech.knob_t

    @property
    def knob_socket_y(self) -> float:
        """Bottom of the knobs' sockets, where their shafts end: twice as far
        behind the outer face as the arrow is cut into it."""
        return self.knob_y1 + 2 * self.p.mech.knob_mark_d

    @property
    def boss_r(self) -> float:
        """Radius of the crank bearings' bosses, and of the knobs' necks."""
        return self.p.mech.shaft_ream_d / 2 + self.p.mech.bearing_wall

    @property
    def boss_y1(self) -> float:
        """Outer end of the crank bearings (bosses on the -Y walls)."""
        return self.knob_y0 + self.p.mech.axial_gap

    @property
    def takeup_wall_y(self) -> float:
        """|y| of the take-up housing's inner end faces: the spool runs
        between them, and everything outside them but the shaft's bearings
        is solid, so no light comes in along the spool."""
        return self.p.mech.takeup_half_len + self.p.mech.clearance

    # envelope -----------------------------------------------------------------
    # At each end of the back a 0.7 wall closes the interior: the frame's end
    # wall up to end_wall_top_z, and above it the door's end lip. The end
    # plates straddle it like the original's end blocks: inner flange inside,
    # the wall in a slot, outer plate outside; a core fills the opening.
    @property
    def slot_x1(self) -> float:
        """Outer face of the end-plate slot (+X end): the outer plate's inner face."""
        return self.p.mech.end_gap / 2

    @property
    def slot_x0(self) -> float:
        """Inner face of the slot: the inner flange's outer face."""
        return self.slot_x1 - self.p.mech.slot_w

    @property
    def lip_x(self) -> tuple[float, float]:
        """|x| that a door's end lip may take up, from and to. By the door's
        own length and sheet the lips stand 73.0 apart, by the frame's end
        walls, which they continue, 73.1: this leaves room for both."""
        s = self.p.shell
        return min(s.wall_x, s.cover_end_x - s.cover_t), max(s.cover_end_x, s.wall_x + s.end_wall_t)

    @property
    def end_inner_x(self) -> float:
        """Inner face of the end plates (the inner flange's inside)."""
        return self.slot_x0 - self.p.mech.flange_t

    @property
    def core_z0(self) -> float:
        """Lower edge of the end plates' core: ``door_gap`` above the frame's
        end wall."""
        return self.p.shell.end_wall_top_z + self.p.mech.door_gap

    @property
    def rear_z(self) -> float:
        """The body's rear plane: the end plates' and side walls' backs end
        here, so the body prints on it with no support under the walls. Set
        by the shut door's floor."""
        s, m = self.p.shell, self.p.mech
        return s.cover_floor_z - m.wall_top_gap

    # Inside the door each cap goes on as a lid over the room, and the door's
    # own leaf spring presses on it: that holds the cap shut and the insert on
    # its seats. The spring's place in the lid is a shallow pocket.
    @property
    def lid_pocket_x(self) -> tuple[float, float]:
        """|x| of the pocket for the door's spring, from and to: ``clearance``
        beside the spring, and at the other side up to the lid's outer rim,
        which stands ``lid_rim_t`` in from the end plates' flange."""
        m = self.p.mech
        return (self.p.shell.door_spring_in_x - m.clearance, self.end_inner_x - m.lid_rim_t)

    @property
    def lid_in_x(self) -> float:
        """|x| of a cap's inner end: the lid's inner rim is outside this."""
        return self.lid_pocket_x[0] - self.p.mech.lid_rim_t

    @property
    def lid_half_y(self) -> float:
        """Half the width of both lids, below their step."""
        return self.takeup_wall_y - self.p.mech.lid_shoulder

    @property
    def lid_shoulder_x(self) -> float:
        """|x| of the shoulders in which both lids end: up to there an opening
        is as wide as the lid, from there on as its spool's room. They place
        the cap along the film. The cassette's room begins there; the take-up's
        a little further in, but its spool drops in clear of them."""
        return self.cassette_c[0] - self.cavity_r(+1)

    @property
    def lid_pad_z(self) -> float:
        """Bottom of the lid's pocket: the door's spring stands on it, pressed
        in by ``lid_press``."""
        return self.p.shell.door_spring_z + self.p.mech.lid_press

    @property
    def lid_z0(self) -> float:
        """Underside of both caps' lids, and of the shoulders beside them
        (``Insert.lid_shoulders``): ``lid_t`` in front of the door's spring.
        Light that creeps in round a cap comes out there, in sight of the
        film."""
        return self.lid_pad_z - self.p.mech.lid_t

    # Felt fills the gap between each end plate and the end of the back, in a
    # closed ring: at the front it lies against the frame's end wall, at the
    # sides against the frame's walls and the door, and at the rear, on end plate
    # and cap, against the door's end lip. The closing door slides over it.
    @property
    def seal_x(self) -> float:
        """|x| of the felt's back, in a recess in the end plate's inner face:
        ``seal_room`` from the door's end."""
        return self.p.shell.cover_end_x + self.p.mech.seal_room

    @property
    def seal_y(self) -> tuple[float, float]:
        """(lo, hi): inner edges of the felt at the sides, ``seal_in`` outside
        the frame's opening."""
        (lo, hi), out = self.frame_end_y, self.p.mech.seal_in
        return (lo - out, hi + out)

    def seal_front_z(self, side: int) -> tuple[float, float]:
        """(from, to): height of the front strip of felt at ``side``, against
        the frame's end wall, between the side strips, which reach as far down.

        At -X that wall has a cut-out, open down to the floor outside it (M2):
        the strip is a wide one and stands on that floor. At +X the wall is
        whole, but beside the leaf spring (``end_front``) there is room for a
        narrow foot only. A narrow strip lies there as high as it can, right
        under the end plate's core, so its recess takes nothing off that foot."""
        s, m = self.p.shell, self.p.mech
        if side < 0:
            return (s.end_rest_z, s.end_rest_z + m.seal_wide_w - m.seal_press)
        return (self.core_z0 - m.seal_slim_w, self.core_z0)

    def seal_ring(self, side: int) -> Polygon:
        """(y, z) outline of the recess for the felt at ``side``. It runs out
        at the end plate's edges, wherever those are: a rim left beside the
        strips would be thinner than a printed line. The strips' inner edges
        show where they go."""
        (y0, y1), (z0, z1) = self.seal_y, self.seal_front_z(side)
        return rect(-60, z0, 60, self.rear_z).difference(rect(y0, z1, y1, self.seal_rear_z))

    @property
    def side_openings(self) -> tuple[Polygon, Polygon]:
        """(latches' side, hinge side): where each end of the shut back is
        open, in (y, z), as wide as the side strips of felt: between the
        corner of the frame's end wall and the door's end. The back closes it
        with foam of its own, which lies deeper than those
        (``Shell.corner_foam_x``)."""
        s, w, (y0, y1) = self.p.shell, self.p.mech.seal_wide_w, self.seal_y
        return (rect(y0 - w, s.end_wall_corner_z, y0, s.cover_end_latch_z),
                rect(y1, s.end_wall_corner_z, y1 + w, s.cover_end_hinge_z))

    def seal_pads(self, short: float = 0.0) -> MultiPolygon:
        """(y, z) outlines of the steps for the pads of felt under the side
        strips, a little shorter than ``side_openings``: the pads lift the
        strips against the back's own foam there. The model counts on pads
        that are no longer than their steps. ``short`` less at both ends."""
        less = self.p.mech.seal_pad_in + short
        return MultiPolygon([rect(y0, z0 + less, y1, z1 - less)
                             for y0, z0, y1, z1 in (q.bounds for q in self.side_openings)])

    @property
    def seal_rear_z(self) -> float:
        """Lower edge of the strips of felt along the rear edge."""
        return self.rear_z - self.p.mech.seal_slim_w

    @property
    def end_outer_x(self) -> float:
        """Outer face of the end plates; the knobs sit just outside it."""
        return self.slot_x1 + self.p.mech.end_plate_out

    @property
    def frame_y(self) -> tuple[float, float]:
        """(lo, hi): the frame's long walls, inside.

        From the window out come a thin film roller (the "C bar") in its
        slot, the strip and the wall. The slots were not measured; taken as
        wide on both sides, they are what the window and the strips leave of
        the width between the walls (2.9 each; about 2.6 and 2.9 in a
        photo)."""
        s = self.p.shell
        slot = (s.frame_in_w - 2 * s.aperture_half_y - s.strip_w_hinge - s.strip_w_other) / 2
        hi = s.aperture_half_y + slot + s.strip_w_hinge
        return (hi - s.frame_in_w, hi)

    @property
    def frame_room(self) -> Polygon:
        """(y, z) section of the free room in the frame between the long
        walls' thicker ends: above the strips (``rounded_room``)."""
        s = self.p.shell
        return rounded_room(*self.frame_y, s.strip_z, s.corner_r)

    @property
    def frame_end_y(self) -> tuple[float, float]:
        """(lo, hi): the frame's long walls at the back's ends
        (|x| > ``frame_end_x``), where they are thicker: the narrowest place
        the insert goes into, and what places it across the film."""
        s = self.p.shell
        return (s.frame_end_hinge_y - s.frame_end_w, s.frame_end_hinge_y)

    @property
    def frame_end_walls(self) -> Polygon:
        """(y, z) section of the long walls' thicker ends with the rounded
        corners at their feet, up to their tops, from the floor up. (The
        corners' radius is taken as large as further in; photos show about
        2.) They stop short of the end walls (``Shell.frame_end_out_x``)."""
        s, (lo, hi) = self.p.shell, self.frame_end_y
        z = s.frame_end_floor_z
        return rect(lo - 5.0, z, hi + 5.0, s.frame_end_top_z).difference(rounded_room(lo, hi, z, s.corner_r))

    def end_wall(self, side: int, least: bool = False) -> Polygon:
        """(y, z) outline of the frame's end wall at ``side``, from below M2
        up: higher in its two corners than between them. As large as it may
        be, with a square step to those; or ``least``: as small, with the
        slope that the photos show there, taken far out, and at -X with its
        cut-out, whose depth is not known, open down to M2."""
        s, (lo, hi) = self.p.shell, self.frame_end_y
        z0, z1, half = s.end_rest_z - FRAME_DEPTH, s.end_wall_corner_z, FRAME_HALF_Y
        if least:
            top, foot, head = s.end_wall_low_z, 0.0, s.end_wall_rise    # how far past the thicker wall ends' faces
        else:
            top, foot, head = s.end_wall_top_z, -s.end_wall_rise, -s.end_wall_rise
        wall = Polygon([(-half, z0), (half, z0), (half, z1), (hi + head, z1), (hi + foot, top),
                        (lo - foot, top), (lo - head, z1), (-half, z1)])
        if least and side < 0:
            wall = wall.difference(rect(s.end_wall_gap_y0, s.end_rest_z, s.end_wall_gap_y1, top + 1))
        return wall

    @property
    def frame_wall_top_z(self) -> tuple[float, float]:
        """(-Y, +Y): tops of the frame's long walls between their thicker
        ends. Only the hinge side's (+Y) was measured, and higher than photos
        show it (the insert has room for both); the other one is as high as
        its ends."""
        s = self.p.shell
        return (s.frame_end_top_z, s.strip_z + s.frame_wall_h)

    @property
    def end_recess_y(self) -> tuple[float, float]:
        """(lo, hi): where the frame's ends are known to be open down to M2:
        the original's front step goes in there. Its place across the film is
        only known to about 1.5 mm, so on the hinge side the recess is taken
        to end at the frame's long wall."""
        s = self.p.shell
        lo, _, hi, _ = end_block_outline("plate").bounds
        return (lo + s.end_step_in, min(hi - s.end_step_in, self.frame_y[1]))

    @property
    def foot_y(self) -> tuple[float, float]:
        """(lo, hi): the end plates' feet, across the film: ``door_gap`` inside
        the recess in the frame's ends (``end_recess_y``)."""
        (y0, y1), gap = self.end_recess_y, self.p.mech.door_gap
        return (y0 + gap, y1 - gap)

    def end_front(self, side: int) -> Polygon:
        """(|x|, z) outline of the room the insert leaves the frame outside
        the end plates' seats, over its whole width. At -X the frame is an
        open floor there (M2; what stands on it: ``Insert.frame_end_room``).
        At +X comes first the leaf spring that holds the dark slide's pin. It
        stands on edge right beside that floor and has to be free to move, so
        the seat is narrower there. Then come a rim and the slide's handle."""
        s, m = self.p.shell, self.p.mech
        seat, gap = self.slot_x1 + m.end_seat_w, m.end_relief
        if side < 0:
            return rect(seat, -60, 90, s.end_rest_z + gap)
        x_leaf, z_leaf = s.leaf_x - gap, s.leaf_top_z + gap
        z, z_handle = s.end_rest_z + s.end_step_h + gap, s.dark_slide_top_z + m.clearance
        x_handle = s.dark_slide_strip_x - gap
        return Polygon([(x_leaf, -60), (x_leaf, z_leaf), (seat, z_leaf), (seat, z - m.root_r), (seat + m.root_r, z),
                        (x_handle, z), (x_handle, z_handle), (90, z_handle), (90, -60)])

    @property
    def end_room(self) -> Polygon:
        """(y, z) outline that everything outside the end walls keeps to on
        its film side, like the original's end blocks: the feet in the middle
        (``foot_y``), and beside them ``end_relief`` above the original's flat
        front edge, up to which the frame may be solid."""
        s, (y0, y1) = self.p.shell, self.foot_y
        return rect(y0, -60, y1, 90).union(
            rect(-90, s.end_rest_z + s.end_step_h + self.p.mech.end_relief, 90, 90))

    @property
    def hinge_line_y(self) -> float:
        """Inside the door nothing of the insert goes past this towards the
        hinge (+Y), as nothing of the original does: the inner edge of its
        hinge-side roller. Only at the cassette's end, outside
        ``Shell.hinge_free_half_x``, the wall round its room does
        (``end_y1``)."""
        s = self.p.shell
        return s.cover_centre_y + s.roller_inner_y

    def end_y1(self, side: int) -> float:
        """How far towards the hinge (+Y) everything inside the door goes at
        the end ``side`` (+1 cassette, -1 take-up)."""
        return self.drum_room_y[1] + self.cap_wall if side > 0 else self.hinge_line_y

    def wall_outer_y(self, side: int, z: float) -> float:
        """Outer face (y) of the side wall on ``side`` at height z: on the
        hinge side it stands inside the hinge line."""
        s, m = self.p.shell, self.p.mech
        if side > 0:
            return self.hinge_line_y - m.clearance
        return s.cover_centre_y - (self.side_wall_y(z) - m.clearance)

    def side_wall_y(self, z: float) -> float:
        """Half-width (about the cover centre) of the tunnel interior at z."""
        s = self.p.shell
        t = (z - s.cover_rim_z) / (s.cover_floor_z - s.cover_rim_z)
        return s.cover_half_w_rim + t * (s.cover_half_w_floor - s.cover_half_w_rim)


# --------------------------------------------------------------------------- #
# Geometry helpers
# --------------------------------------------------------------------------- #


def rounded_room(y0: float, y1: float, z: float, r: float) -> Polygon:
    """(y, z) section of the room between two walls and above a floor at z,
    open upwards, its lower corners rounded with radius ``r`` (the arcs'
    chords lie inside the room)."""
    return unary_union([rect(y0, z + r, y1, 90), rect(y0 + r, z, y1 - r, 90),
                        *(Point(y, z + r).buffer(r, 8) for y in (y0 + r, y1 - r))])


def rounded_outline(poly: Polygon, r_out: float, r_in: float) -> list[tuple[float, float]]:
    """``poly``'s outer ring, anticlockwise, with its corners rounded: radius
    ``r_out`` where it sticks out and ``r_in`` where it turns in. Each arc is
    ``CORNER_SEGS`` chords per quarter turn."""
    corner = np.array(ring_points(orient(poly)))
    side = np.roll(corner, -1, axis=0) - corner                             # from each corner to the next one
    length = np.hypot(*side.T)
    on = side / length[:, None]
    back = -np.roll(on, 1, axis=0)
    turn = np.arctan2(on[:, 0] * back[:, 1] - on[:, 1] * back[:, 0], -(on * back).sum(axis=1))    # > 0: it sticks out
    r = np.where(turn > 0, r_out, r_in)
    cut = r * np.tan(np.abs(turn) / 2)                                      # the arcs start this far from the corners
    if (short := cut + np.roll(cut, -1) > length).any():
        x, y = corner[short.argmax()]
        raise ValueError(f"no room for the rounds on the side from ({x:.2f}, {y:.2f})")
    start = corner + cut[:, None] * back
    centre = start + (np.copysign(r, turn) * np.array([back[:, 1], -back[:, 0]])).T
    out = []
    for (dx, dy), (cx, cz), angle in zip(start - centre, centre, turn, strict=True):
        n = max(1, math.ceil(abs(angle) / (math.pi / 2) * CORNER_SEGS))
        for a in np.linspace(0, angle, n + 1).tolist():
            ca, sa = math.cos(a), math.sin(a)
            out.append((float(cx + dx * ca - dy * sa), float(cz + dx * sa + dy * ca)))
    return out


def offset_outline(outline: list[tuple[float, float]], d: float) -> list[tuple[float, float]]:
    """An anticlockwise outline moved out by ``d`` (in, if negative), side by
    side. Every corner keeps its place in the list, so an outline and its
    offset can be joined corner to corner (``skin``)."""
    pts = np.array(outline)
    along = np.roll(pts, -1, axis=0) - pts
    out = np.stack([along[:, 1], -along[:, 0]], axis=1) / np.hypot(*along.T)[:, None]     # each side's way out
    before = np.roll(out, 1, axis=0)
    moved = pts + d * (before + out) / (1 + (before * out).sum(axis=1))[:, None]
    if ((np.roll(moved, -1, axis=0) - moved) * along).sum(axis=1).min() <= 0:
        raise ValueError(f"a side of the outline vanishes when it moves by {d:g}")
    return [(float(x), float(y)) for x, y in moved]


def skin(rings: list[list[tuple[float, float, float]]]) -> cq.Workplane:
    """The solid through ``rings``: plane polygons with as many corners each,
    joined to the next one corner to corner and closed by the first and the
    last. Matching sides must be parallel, which makes every face flat."""
    quads = [[a[i - 1], a[i], b[i], b[i - 1]] for a, b in itertools.pairwise(rings) for i in range(len(a))]
    faces = [cq.Face.makeFromWires(cq.Wire.makePolygon([cq.Vector(*q) for q in f], close=True))
             for f in (rings[0], *quads, rings[-1])]
    return cq.Workplane("XY").add(cq.Solid.makeSolid(cq.Shell.makeShell(faces)))


def involute_profile(teeth: int, module: float, pa_deg: float = 20.0,
                     backlash: float = 0.06, steps: int = 6) -> list[tuple[float, float]]:
    """Closed outline (xy points) of an external involute spur gear."""
    pa = math.radians(pa_deg)
    rp = module * teeth / 2
    rb, ra, rf = rp * math.cos(pa), rp + module, max(rp - 1.25 * module, 0.4 * rp)

    def inv(a: float) -> float:
        """Involute function: tan(a) - a."""
        return math.tan(a) - a

    half = math.pi / (2 * teeth) - backlash / (2 * rp) + inv(pa)

    def theta(r: float) -> float:
        """Half the tooth's angular width at radius r."""
        return half if r <= rb else half - inv(math.acos(rb / r))

    r0 = max(rb, rf)
    radii = [rf] + [r0 + (ra - r0) * i / steps for i in range(steps + 1)]
    pts: list[tuple[float, float]] = []
    for i in range(teeth):
        c = 2 * math.pi * i / teeth
        for r in radii:
            t = max(theta(r), 0.02)
            pts.append((r * math.cos(c - t), r * math.sin(c - t)))
        for r in reversed(radii):
            t = max(theta(r), 0.02)
            pts.append((r * math.cos(c + t), r * math.sin(c + t)))
    out = [pts[0]]
    for q in pts[1:]:
        if math.dist(q, out[-1]) > 1e-6:
            out.append(q)
    return out


def spur_gear(teeth: int, module: float, thickness: float) -> cq.Workplane:
    """Spur gear, axis +Z, z = 0..thickness."""
    return cq.Workplane("XY").polyline(involute_profile(teeth, module)).close().extrude(thickness)


def without_voids(wp: cq.Workplane) -> cq.Workplane:
    """The solid with any closed cavity filled: only its outer shell kept.
    The booleans can leave a sealed sliver of air inside (the body had a
    0.2 mm one by the -X end plate); a slicer would print its walls."""
    solid = wp.val()
    shells = solid.Shells()
    if len(shells) <= 1:
        return wp
    outer = max(shells, key=lambda sh: sh.BoundingBox().DiagonalLength)
    return cq.Workplane("XY").add(cq.Solid.makeSolid(outer))


# Marks in a flat face, V-shaped with their walls as steep as printed cones
# (``PRINT_CONE_K``), so the face prints on the bed without support. The cutters
# stand in a frame of their own: the face is z = 0 seen from +z, the part below.


def v_ring(r: float, depth: float, start: float = 0.0, sweep: float = 360.0) -> cq.Solid:
    """V-cut ``depth`` deep along a circle of radius r about the origin:
    ``sweep`` degrees anticlockwise from ``start`` (all round by default)."""
    w = (depth + V_PROUD) / PRINT_CONE_K
    section = cq.Wire.makePolygon(
        [cq.Vector(r - w, 0, V_PROUD), cq.Vector(r + w, 0, V_PROUD), cq.Vector(r, 0, -depth)], close=True)
    origin, z_axis = cq.Vector(0, 0, 0), cq.Vector(0, 0, 1)
    return cq.Solid.revolve(section, [], sweep, origin, z_axis).rotate(origin, z_axis, start)


def v_triangle(corners: list[tuple[float, float]]) -> cq.Solid:
    """V-cut triangle with these corners in the face: a pyramid whose walls
    meet below the centre of the inscribed circle."""
    sides = [math.dist(corners[i - 2], corners[i - 1]) for i in range(3)]          # each opposite its corner
    cx, cy = (sum(s * c[k] for s, c in zip(sides, corners, strict=True)) / sum(sides) for k in (0, 1))
    depth = PRINT_CONE_K * 2 * Polygon(corners).area / sum(sides)                  # ... times that circle's radius
    grow = 1 + V_PROUD / depth
    rim = [cq.Vector(cx + grow * (x - cx), cy + grow * (y - cy), V_PROUD) for x, y in corners]
    tip = cq.Vector(cx, cy, -depth)
    faces = [rim, *([rim[i - 1], rim[i], tip] for i in range(3))]
    return cq.Solid.makeSolid(cq.Shell.makeShell(
        [cq.Face.makeFromWires(cq.Wire.makePolygon(f, close=True)) for f in faces]))


def turn_arrow(r: float, depth: float, head: float, turn: int) -> list[cq.Solid]:
    """V-cut arrow along a circle about the origin, for "turn it this way":
    anticlockwise (``turn`` = +1) or clockwise (-1), the gap at the bottom.
    ``depth`` is the line's; the head is ``head`` long and wide."""
    def at(deg: float) -> tuple[float, float]:
        """Point on the circle."""
        return r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg))

    # drawn anticlockwise: from the lower right over the top to the lower left
    start, end = 90 - ARROW_SWEEP / 2, 90 + ARROW_SWEEP / 2
    neck = end - math.degrees(2 * math.asin(head / (2 * r)))                       # the head's base, on the circle too
    (bx, by), (tx, ty) = at(neck), at(end)
    hx, hy = (tx - bx) / 2, (ty - by) / 2                                          # half the head, along its axis
    line = v_ring(r, depth, start, neck - start + math.degrees(1.5 * depth / r))   # ... and on into the head
    cut = [line, v_triangle([(bx - hy, by + hx), (bx + hy, by - hx), (tx, ty)])]
    return cut if turn > 0 else [c.mirror("YZ") for c in cut]


def cyl_y(r: float, y0: float, y1: float, x: float, z: float) -> cq.Workplane:
    """Cylinder of radius r along Y from y0 to y1, axis through (x, z)."""
    lo, hi = min(y0, y1), max(y0, y1)
    return cq.Workplane("XZ", origin=(0, hi, 0)).center(x, z).circle(r).extrude(hi - lo)


def cyl_z(r: float, z0: float, z1: float, x: float, y: float) -> cq.Workplane:
    """Cylinder of radius r along Z from z0 to z1, axis through (x, y)."""
    lo, hi = min(z0, z1), max(z0, z1)
    return cq.Workplane("XY", origin=(0, 0, lo)).center(x, y).circle(r).extrude(hi - lo)


def box(x0, x1, y0, y1, z0, z1) -> cq.Workplane:
    """Axis-aligned box between two corners (corner order does not matter)."""
    return cq.Workplane("XY").box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)).translate(
        ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))


def yz_prism(poly: list[tuple[float, float]], x0: float, x1: float) -> cq.Workplane:
    """Extrude a (y, z) polygon along X from x0 to x1."""
    lo, hi = min(x0, x1), max(x0, x1)
    return cq.Workplane("YZ", origin=(lo, 0, 0)).polyline(poly).close().extrude(hi - lo)


def beyond(side: int, x: float, lo: float = -60.0, hi: float = 90.0) -> Polygon:
    """Everything outside |x| = ``x`` at the end ``side`` (+1 or -1), from
    ``lo`` to ``hi`` along the other axis."""
    return rect(min(side * x, side * 90), lo, max(side * x, side * 90), hi)


def at_side(poly: Polygon, side: int) -> Polygon:
    """An outline drawn with |x| as its first coordinate, at the end ``side``
    (+1 or -1)."""
    return affinity.scale(poly, side, 1, origin=(0, 0))


def yz_solid(area, x0: float, x1: float) -> cq.Workplane:
    """Extrude every part of a (y, z) area, holes and all, along X."""
    def prism(ring) -> cq.Workplane:
        """What one ring of the outline encloses."""
        return yz_prism(ring_points(Polygon(ring)), x0, x1)

    parts = [functools.reduce(cq.Workplane.cut, map(prism, q.interiors), prism(q.exterior))
             for q in getattr(area, "geoms", [area])]
    return functools.reduce(cq.Workplane.union, parts)


def gable(lo: float, hi: float, point_z: float, rear_z: float) -> Polygon:
    """An opening from ``lo`` to ``hi`` and from ``rear_z`` towards the film,
    where its sides come together in a point at ``point_z``, at 45 degrees:
    a part that prints rear-down needs no supports in it."""
    half = (hi - lo) / 2
    return Polygon([(lo, rear_z), (lo, point_z + half), (lo + half, point_z), (hi, point_z + half), (hi, rear_z)])


def corner_fill(corner: tuple[float, float], way_a: tuple[float, float], way_b: tuple[float, float],
                r: float) -> Polygon:
    """What rounds a square inside corner with radius ``r``: the area between
    the two faces, which run from the corner along the unit directions
    ``way_a`` and ``way_b``, and the round. It reaches ``FILL_LAP`` into the
    material behind both."""
    c, a, b = map(np.array, (corner, way_a, way_b))
    turns = np.linspace(0, math.pi / 2, CORNER_SEGS + 1)
    arc = [c + r * ((1 - math.sin(t)) * a + (1 - math.cos(t)) * b) for t in turns]
    back = [arc[-1] - FILL_LAP * a, c - FILL_LAP * (a + b), arc[0] - FILL_LAP * b]
    return Polygon([(float(x), float(y)) for x, y in (*arc, *back)])


def axis_y(wp: cq.Workplane, sign: int, x: float, y: float, z: float) -> cq.Workplane:
    """Map a +Z-axis part so +Z points along sign*Y, origin -> (x, y, z)."""
    return wp.rotate((0, 0, 0), (1, 0, 0), -90 if sign > 0 else 90).translate((x, y, z))


# --------------------------------------------------------------------------- #
# Hardware
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class Rod:
    """A piece of round steel rod along Y."""

    key: str
    use: str
    d: float                                 # diameter
    x: float
    z: float
    y0: float
    y1: float
    glue: str                                # where it is glued; anywhere else it or the part on it turns

    @property
    def length(self) -> float:
        """Cut length: the model span rounded to 0.5 mm."""
        return round(abs(self.y1 - self.y0) * 2) / 2

    def solid(self) -> cq.Workplane:
        """The rod over its exact model span (STEP and interference check)."""
        return cyl_y(self.d / 2, self.y0, self.y1, self.x, self.z)


@dataclass(frozen=True)
class Felt:
    """Strips of black self-adhesive felt to cut for the light seals, all
    alike."""

    use: str
    count: int
    width: float
    length: int                              # rounded up to whole mm: trim it in place


# --------------------------------------------------------------------------- #
# Parts (assembly coordinates)
# --------------------------------------------------------------------------- #


class Insert:
    """The insert's parts as CadQuery solids in assembly coordinates (the
    STLs are written in their print poses, see ``PRINT_POSE``). One method
    per part; ``printed_parts``, ``hardware`` and ``dummies`` collect them,
    and ``rods`` describes the steel rods as data."""

    def __init__(self, p: Params = V1):
        """Parts for the parameters ``p`` (default: the measured v1 configuration)."""
        self.p = p
        self.L = Layout(p)

    # ---- film path ----------------------------------------------------------
    def _to_gear_side(self, wp: cq.Workplane) -> cq.Workplane:
        """A part built with its gear side at +Y, moved to ``Layout.gear_side``."""
        return wp if self.L.gear_side > 0 else wp.mirror("XZ")

    def roller(self, side: int) -> cq.Workplane:
        """Film roller. ``side`` = +1: the plain idler (-X end). ``side`` = -1:
        the metering capstan (+X end), a sprocket with ``sprocket_teeth`` teeth in
        each perforation row and a hub through the gear-side bracket. Rod B
        ends inside the sprocket: round it the hub, which has to pass the
        bracket, would only be a thin tube."""
        L, f, m = self.L, self.p.film, self.p.mech
        if side > 0:
            rx, rz = L.roller_c
            r = cyl_y(m.roller_r, -L.bracket_y0 + 0.3, L.bracket_y0 - 0.3, rx, rz)
            return r.cut(cyl_y((m.axle_d + m.bore_clear) / 2, -40, 40, rx, rz))
        cx, cz = L.capstan_c
        rh = L.sprocket_rhub
        r = cyl_y(rh, -L.bracket_y0 + 0.3, L.bracket_y0 - 0.3, cx, cz)
        # teeth: tapered blocks, base sunk 0.2 into the hub
        tooth = (cq.Workplane("XY").rect(m.tooth_w, m.tooth_wy).workplane(offset=m.tooth_h + 0.2)
                 .rect(m.tooth_w - 0.5, m.tooth_wy - 0.4).loft(ruled=True).translate((0, 0, rh - 0.2)))
        for row in (-1, 1):
            for i in range(m.sprocket_teeth):
                ang = 360 * i / m.sprocket_teeth + 45.0     # no tooth straight down at rest
                r = r.union(tooth.rotate((0, 0, 0), (0, 1, 0), ang)
                            .translate((cx, row * f.perf_row_y, cz)))
        # hub runs through the gear-side bracket; the gear is glued on
        # afterwards (a one-piece sprocket+gear could not pass the bracket)
        r = r.union(cyl_y(m.capstan_hub_r, L.bracket_y0 - 0.3, L.gear_y0, cx, cz)).union(self._gear_seat())
        return self._to_gear_side(r.cut(cyl_y((m.axle_d + m.bore_clear) / 2, -40, L.capstan_bore_y, cx, cz)))

    def _gear_seat(self, fit: float = 0.0) -> cq.Workplane:
        """The end of the sprocket's hub, on which the capstan gear sits, drawn
        with the gear side at +Y; ``fit`` larger, the hole for it in the gear.
        It has a flat, so the gear cannot slip on it: the glue only keeps it
        from coming off."""
        L, r = self.L, self.p.mech.capstan_seat_r
        cx, cz = L.capstan_c
        y0, y1 = L.gear_y0 - 0.1, L.gear_y0 + GEAR_FACE + 2 * fit
        return cyl_y(r + fit, y0, y1, cx, cz).intersect(box(cx - 9, cx + SEAT_FLAT * r + fit, 0, 60, cz - 9, cz + 9))

    def capstan_gear(self) -> cq.Workplane:
        """Spur gear glued onto the end of the capstan's hub (``_gear_seat``),
        outboard of the gear-side bracket."""
        L, m = self.L, self.p.mech
        cx, cz = L.capstan_c
        g = axis_y(spur_gear(m.roller_gear_teeth, m.roller_gear_m, GEAR_FACE), +1, cx, L.gear_y0, cz)
        g = g.rotate((cx, 0, cz), (cx, 1, cz), -L.mesh_phase_deg[0])     # about +Y: +X towards -Z
        return self._to_gear_side(g.cut(self._gear_seat(SEAT_FIT)))

    def detent_wheel(self) -> cq.Workplane:
        """Detent wheel: 39T gear meshing with the capstan gear, plus a disc
        with one notch for the pawl. One wheel turn per frame, so one click
        per frame."""
        L, m = self.L, self.p.mech
        dx, dz = L.detent_c
        y0 = L.gear_y0
        g = axis_y(spur_gear(L.detent_teeth, m.roller_gear_m, GEAR_FACE), +1, dx, y0, dz)
        g = g.rotate((dx, 0, dz), (dx, 1, dz), -L.mesh_phase_deg[1])     # about +Y: +X towards -Z
        disc_r, y_disc = m.detent_disc_r, y0 + GEAR_FACE
        disc = cyl_y(disc_r, y_disc, L.wheel_y1, dx, dz)
        notch = (cq.Workplane("XZ").polyline([(0, disc_r - 0.8), (-0.9, disc_r + 0.5), (0.9, disc_r + 0.5)])
                 .close().extrude(-(m.detent_disc_t + 0.2)).translate((dx, y_disc - 0.1, dz)))
        w = g.union(disc).cut(notch)
        return self._to_gear_side(w.cut(cyl_y((m.axle_d + m.bore_clear) / 2, -40, 40, dx, dz)))

    def _on_rails(self, wp: cq.Workplane) -> cq.Workplane:
        """A part built about x = 0, moved to the middle of the film rails:
        the pressure plate and all that goes with it."""
        return wp.translate((self.p.shell.rails_x, 0, 0))

    def pressure_plate(self) -> cq.Workplane:
        """Matte black plate pressing the film onto inner rails A only, with
        two locating posts and four grooves in its back for the ends of the
        two bow springs (``bow_spring``: flat strips, glued in, that bend up
        in place). Each groove runs as far in as the bent strip lies below
        the plate's back, plus the glue gap. It is as wide as the film plus
        0.15 each side, so the panoramic guide rails (``pano_rail``) glue to
        its edges. Two posts, not one: the plate must not turn, or the film
        does not run straight between those rails.

        Both ends are alike. They are chamfered on the film side
        (``plate_lead``): past the rails A the film turns away to the rollers,
        and a square end would crease it. A bevel on their back lets the film
        by on the idler roller, which stands close to the rail there. Two ribs
        along the back, through the posts, keep the springs' end moments from
        bowing the plate (``spring_report``)."""
        L, m = self.L, self.p.mech
        (hx, hy), z0, z1 = (L.plate_half_x, m.plate_half_y), L.plate_z0, L.plate_z1
        blank = box(-hx, hx, -hy, hy, z0, z1).edges("|Z").fillet(1.0)
        bevel_x, end_z = hx - m.plate_bevel_len, z0 + m.plate_end_t
        side_view = Polygon([(-L.plate_face_x, z0), (L.plate_face_x, z0), (hx, z0 + m.plate_lead), (hx, end_z),
                             (bevel_x, z1), (-bevel_x, z1), (-hx, end_z), (-hx, z0 + m.plate_lead)])
        plate = blank.intersect(self._xz_prism(side_view, -hy - 1, hy + 1))
        for sgn in (-1, 1):
            plate = plate.union(box(-m.plate_rib_half_x, m.plate_rib_half_x, sgn * m.post_y - m.wall / 2,
                                    sgn * m.post_y + m.wall / 2, z1 - 0.1, z1 + m.plate_rib_h))
        # foot grooves: where each spring lies below the plate's back, plus the glue gap
        g = m.bow_glue_gap
        for side in (-1, 1):
            feet = self._bow_spring_bent(side).intersect(box(-60, 60, -60, 60, -10, L.plate_z1))
            for foot in feet.val().Solids():
                bb = foot.BoundingBox()
                plate = plate.cut(box(bb.xmin - g, bb.xmax + g, bb.ymin - g, bb.ymax + g,
                                      L.plate_z1 - m.bow_groove_d, L.plate_z1 + 1))
        # posts run up through the carrier and carry the retainer bar
        post_top = self.retainer_z0 + m.retainer_t
        for y in (-m.post_y, m.post_y):
            plate = plate.union(cq.Workplane("XY").circle(m.post_r).extrude(post_top - L.plate_z1)
                                .translate((0, y, L.plate_z1)))
        return self._on_rails(plate)

    @property
    def pano_half_h(self) -> float:
        """Half the panoramic frame's height: the guide rails' mask lips stop
        ``pano_margin`` inside the perforation rows' inner edges."""
        f = self.p.film
        return f.perf_row_y - f.perf_h / 2 - self.p.mech.pano_margin

    def pano_rail(self, side: int = 1) -> cq.Workplane:
        """Panoramic guide rail on ``side`` (+Y or -Y) of the pressure plate:
        an L that wraps the film's edge. Its flange is glued to the plate's
        edge (the hook over the plate's back sets its height) and guides the
        film's edge; its lip runs in front of the film, ``pano_lip_gap``
        clear of it, and masks the perforations: the frame is the shell's
        opening across (rail A to rail A) by ``2 * pano_half_h``. The rails
        stop ``pano_end_gap`` short of rails A, so the plate's play cannot
        bring them onto the rails. At both ends the channel flares
        (``pano_lead``) so a leader pushed in from the end finds it. Printed
        lying on the lip's front face."""
        L, m = self.L, self.p.mech
        xr = L.pano_half_x
        y_in, y_f, y_out = self.pano_half_h, m.plate_half_y, m.plate_half_y + m.pano_flange_t
        z_lip0, z_lip1 = -m.pano_lip_gap - m.pano_lip_t, -m.pano_lip_gap
        z_top = L.plate_z1 + 0.5
        prof = [(y_in, z_lip0), (y_out, z_lip0), (y_out, z_top), (y_f - m.pano_hook, z_top),
                (y_f - m.pano_hook, L.plate_z1), (y_f, L.plate_z1), (y_f, z_lip1), (y_in, z_lip1)]
        rail = yz_prism(prof, -xr, xr)
        x_l, d = xr - m.pano_lead_len, m.pano_lead
        for sgn in (-1, 1):     # flares: the lip's back, and the flange's inside in front of the plate
            lip = Polygon([(sgn * x_l, z_lip1), (sgn * xr, z_lip1), (sgn * xr, z_lip1 - d)])
            flange = Polygon([(sgn * x_l, y_f), (sgn * xr, y_f), (sgn * xr, y_f + d)])
            rail = rail.cut(self._xz_prism(lip, y_in - 1, y_f)).cut(self._xy_prism(flange, z_lip1 - d, L.plate_z0))
        return self._on_rails(rail if side > 0 else rail.mirror("XZ"))

    def bow_centreline(self, n: int = 81) -> list[tuple[float, float]]:
        """(x, z) of a bow spring's centre line where it sits, x from the
        plate's middle: flat feet in the plate's grooves, and between them the
        shape a straight strip takes when its ends are held flat and pushed
        together (a clamped strip buckled in its first mode, z = h/2 (1 +
        cos(2 pi x / L))), rising until its top is ``bow_preload`` above the
        carrier bar."""
        L, m = self.L, self.p.mech
        c = m.bow_half_x                                  # where each foot ends and the bow begins
        z_f = L.plate_z1 - m.bow_groove_d + m.bow_t / 2   # foot centre line, in the groove
        h = m.carrier_z0 + m.bow_preload - m.bow_t / 2 - z_f
        bow = [(x, z_f + h / 2 * (1 + math.cos(math.pi * x / c))) for x in np.linspace(-c, c, n)]
        return [(-c - m.bow_foot_len, z_f), *bow, (c + m.bow_foot_len, z_f)]

    @property
    def bow_length(self) -> float:
        """Length of a bow spring's centre line: the flat strip to print."""
        pts = self.bow_centreline(401)
        return sum(math.dist(a, b) for a, b in itertools.pairwise(pts))

    def bow_spring(self) -> cq.Workplane:
        """A bow spring as printed: a flat strip, ``bow_length`` long,
        ``bow_w`` wide, ``bow_t`` thick (layers along its length). Its ends
        glue flat into grooves in the plate's back (``pressure_plate``);
        pushed together that far, it bends up in place to the carrier bar
        (``bow_spring_installed``). Shown lying on the plate's +Y half."""
        L, m = self.L, self.p.mech
        hl, hw, y = self.bow_length / 2, m.bow_w / 2, m.bow_y
        z0 = L.plate_z1 + m.carrier_z0                     # clear of the plate: only drawn, not assembled
        return self._on_rails(box(-hl, hl, y - hw, y + hw, z0, z0 + m.bow_t))

    def bow_spring_installed(self, side: int = 1) -> cq.Workplane:
        """A bow spring bent in place on ``side`` (+Y or -Y half of the
        plate). This is what the assembly and its checks use."""
        return self._on_rails(self._bow_spring_bent(side))

    def _bow_spring_bent(self, side: int) -> cq.Workplane:
        """``bow_spring_installed`` about the plate's own middle: the flat
        strip swept along ``bow_centreline``."""
        m = self.p.mech
        y = side * m.bow_y
        # a polyline of short straight pieces, not a spline: plane faces keep
        # the booleans (grooves, checks) reliable; 40 pieces follow the bend
        # within 0.01 mm
        pts = [cq.Vector(x, y, z) for x, z in self.bow_centreline(41)]
        path = cq.Wire.makePolygon(pts)
        corners = ((-m.bow_w / 2, -m.bow_t / 2), (m.bow_w / 2, -m.bow_t / 2),
                   (m.bow_w / 2, m.bow_t / 2), (-m.bow_w / 2, m.bow_t / 2))
        section = cq.Wire.makePolygon([pts[0] + cq.Vector(0, dy, dz) for dy, dz in corners], close=True)
        return cq.Workplane("XY").add(cq.Solid.sweep(section, [], path, transitionMode="right"))

    @property
    def carrier_z1(self) -> float:
        """Top of the carrier bar and its noses: there the bows press them
        against the rear edges of their windows."""
        return self.p.mech.carrier_z0 + self.p.mech.carrier_t

    @property
    def retainer_z0(self) -> float:
        """Underside of the retainer bar: carrier top plus the plate's free travel."""
        return self.carrier_z1 + self.p.mech.plate_travel

    def plate_retainer(self) -> cq.Workplane:
        """Bar glued on both post tops: keeps the sprung plate captive when the
        insert is out of the back."""
        m = self.p.mech
        half = m.post_y + m.post_r + m.wall
        bar = box(-2.5, 2.5, -half, half, self.retainer_z0, self.retainer_z0 + m.retainer_t)
        for y in (-m.post_y, m.post_y):
            bar = bar.cut(cyl_z(m.post_r + 0.05, self.retainer_z0 - 1, self.retainer_z0 + 2, 0, y))
        return self._on_rails(bar)

    @property
    def carrier_sill_z(self) -> float:
        """Front edge of the carrier's windows: the strips of the side walls
        in front of them, their sills, end here."""
        return self.p.mech.wall_z0 + self.p.mech.carrier_sill

    def plate_carrier(self) -> cq.Workplane:
        """Bar across the tunnel that the bows push against, between the side
        walls; the plate's two posts slide in its holes. It is thick: by as much
        as it bends, the bows are pressed less (``spring_report``).

        A nose on each end stands in a window in the wall there
        (``carrier_windows``). Its flat top takes the bows' force on the
        window's rear edge. Its underside slopes at 45 degrees: so it prints
        without support, and a firm pull on the bar's end takes it out again.
        The bar goes in from the lens side, one end first; pushed on, the
        other one spreads the walls a little and clicks in."""
        m = self.p.mech
        z0, z1, z_sill = m.carrier_z0, self.carrier_z1, self.carrier_sill_z
        reach, play = m.carrier_nose, m.carrier_play
        # one end of the bar from its underside up: (mm past the side wall's inner face, z)
        end = [(-play, z0), (-play, z_sill), (reach, z_sill + play + reach), (reach, z1 - NOSE_LEAD),
               (reach - NOSE_LEAD, z1)]
        near, far = ([(self.carrier_wall_y(side) + side * out, z) for out, z in end] for side in (-1, 1))
        bar = yz_prism(far + near[::-1], -m.carrier_half_x, m.carrier_half_x)
        for y in (-m.post_y, m.post_y):
            bar = bar.cut(cyl_z(m.post_r + m.bore_clear, z0 - 1, z1 + 1, 0, y))
        return self._on_rails(bar)

    def carrier_wall_y(self, side: int) -> float:
        """Inner face (y) of the side wall on ``side`` beside the carrier, at
        the height where it stands furthest in."""
        return side * min(abs(self._wall_inner_y(side, z)) for z in (self.p.mech.wall_z0, self.carrier_z1))

    def carrier_windows(self) -> cq.Workplane:
        """The windows for the carrier's noses, right through both side walls:
        ``carrier_play`` wider than those on each side, their rear edges level
        with the noses' tops. In front of each the wall goes on as a sill,
        chamfered inside, where a nose slides in: it keeps the bar in."""
        m = self.p.mech
        half = m.carrier_half_x + m.carrier_play
        cuts = []
        for side in (-1, 1):
            y, y_edge = self.carrier_wall_y(side), self._wall_inner_y(side, m.wall_z0)
            cuts.append(box(-half, half, *sorted((y - side, y + side * 2 * m.wall)), self.carrier_sill_z,
                            self.carrier_z1))
            lead = SILL_LEAD + 1.0                       # the chamfer, from 1.0 outside the wall's edge
            cuts.append(yz_prism([(y_edge - side, m.wall_z0 - 1), (y_edge + side * lead, m.wall_z0 - 1),
                                  (y_edge - side, m.wall_z0 + lead)], -half, half))
        return self._on_rails(functools.reduce(cq.Workplane.union, cuts))

    # ---- spools and cranks ------------------------------------------------------
    def takeup_spool(self) -> cq.Workplane:
        """Take-up spool, through the -X end of the door: a plain core on the
        advance knob's steel shaft (``rods``: D), which runs right through it
        into the housing's +Y wall and so carries it at both ends.

        The spool drops into its housing, then the shaft goes in from
        outside, and a drop of thin glue down the small hole in the core
        fixes the two: the hole keeps the glue away from the bearings.

        The leader slot is a blind cut along a chord of the core, beside the
        shaft and nearly the core's full length, so any tongue fits, or a
        straight-cut end. Push the tongue in and turn the knob: the first
        turn of film wraps over the slot's mouth and holds it. On this side
        of the shaft the film leaves the slot with the lesser bend.

        It prints standing on either end, without support.
        """
        L, m = self.L, self.p.mech
        tx, tz = L.takeup_c
        r, half = m.takeup_core_r, m.takeup_half_len
        x0, x1 = (tx + m.leader_slot_offset + s * m.leader_slot_w / 2 for s in (-1, 1))
        top = tz + math.sqrt(r ** 2 - max(abs(x0 - tx), abs(x1 - tx)) ** 2) - 1.2   # stops 1.2 short of the far side
        slot = box(x0, x1, -m.leader_slot_half_len, m.leader_slot_half_len, tz - r - 1, top)
        glue_hole = cq.Workplane("YZ", origin=(tx - r - 1, 0, tz)).circle(m.takeup_glue_d / 2).extrude(r + 1)
        bore = self.shaft_socket(-half - 1, half + 1, tx, tz)
        return cyl_y(r, -half, half, tx, tz).cut(slot).cut(glue_hole).cut(bore)

    def shaft_socket(self, y0: float, y1: float, x: float, z: float) -> cq.Workplane:
        """The hole in a part that is glued on a knob's shaft: reamed like the
        bearings the shaft turns in (``shaft_ream_d``), so one drill does
        them all. A round rod holds: a finger's 5 N at the knob's rim puts
        less than 0.5 N/mm2 on the glue."""
        return cyl_y(self.p.mech.shaft_ream_d / 2, y0, y1, x, z)

    def knob(self, which: str) -> cq.Workplane:
        """Knob on the -Y side: a fluted rim on a neck, with an arrow in its
        outer face for the way it winds (``knob_head``) and a socket in its
        neck for its steel shaft (``rods``: D and E). 'advance' (-X end) and
        'rewind' (+X end) differ in their arrows only."""
        L = self.L
        advance = which == "advance"
        x, z = L.takeup_c if advance else L.cassette_c
        seen_from_outside = cq.Plane(origin=(x, L.knob_y0, z), xDir=(1, 0, 0), normal=(0, -1, 0))
        head = self.knob_head(ADVANCE_TURN if advance else -ADVANCE_TURN)
        k = cq.Workplane("XY").add(head.val().moved(seen_from_outside.location))
        return k.cut(self.shaft_socket(L.knob_y0 + 1, L.knob_socket_y, x, z))

    def knob_head(self, turn: int) -> cq.Workplane:
        """What both knobs have in common, axis +Z: z = 0 is the inner face,
        ``knob_t`` the outer one, seen from +z as from outside the back.

        The neck is as wide as the boss it runs on, so only the rim reaches
        over the door. The rim is chamfered at both edges and has round
        flutes, which take four fifths of it. An arrow and, two thirds as
        deep, a ring round it are cut in the face; ``turn`` is the arrow's
        way, +1 for anticlockwise.

        It prints outer face down with no support: the face's chamfer and
        cuts are as steep as printed cones (``PRINT_CONE_K``), and past the
        rim it only gets narrower."""
        m = self.p.mech
        r, t, neck, edge = m.knob_r, m.knob_t, m.knob_neck_t, m.knob_edge
        half_section = [(0, 0), (self.L.boss_r, 0), (self.L.boss_r, neck), (r - edge / 2, neck), (r, neck + edge / 2),
                        (r, t - PRINT_CONE_K * edge), (r - edge, t), (0, t)]
        blank = cq.Workplane("XZ").polyline(half_section).close().revolve(360, (0, 0, 0), (0, 1, 0))
        half_w = 0.8 * math.pi * r / m.knob_flutes                    # half a flute's width at the rim
        flute_r = (half_w ** 2 + m.knob_flute_d ** 2) / (2 * m.knob_flute_d)
        flutes = (cq.Workplane("XY", origin=(0, 0, neck - 1))
                  .polarArray(r - m.knob_flute_d + flute_r, 0, 360, m.knob_flutes).circle(flute_r).extrude(t))
        ring_d = m.knob_mark_d * 2 / 3
        ring_r = r - edge - KNOB_LAND - ring_d / PRINT_CONE_K
        marks = [v_ring(ring_r, ring_d), *turn_arrow(KNOB_ARROW * ring_r, m.knob_mark_d, KNOB_HEAD * ring_r, turn)]
        marked = blank.cut(flutes).val().cut(*(c.translate(cq.Vector(0, 0, t)) for c in marks))
        return cq.Workplane("XY").add(marked)

    def rewind_fork(self) -> cq.Workplane:
        """Fork glued on the end of the rewind knob's steel shaft (``rods``: E).
        It goes into the hole in the flat end of the cassette's spool, its two
        tines on either side of the bar across that hole.

        The tips are chamfered, outside and at the slot, to find the hole and
        the bar. With the knob pulled out the fork lies in a bore in the
        housing's -Y wall, whose bottom stops it. It prints standing on its
        back."""
        L, m = self.L, self.p.mech
        cx, cz = L.cassette_c
        back, bottom, tips = L.fork_y
        half, wide = m.fork_slot_w / 2, m.fork_slot_w / 2 + FORK_LEAD
        slot = Polygon([(cx - half, bottom), (cx + half, bottom), (cx + half, tips - FORK_LEAD), (cx + wide, tips),
                        (cx + wide, tips + 1), (cx - wide, tips + 1), (cx - wide, tips), (cx - half, tips - FORK_LEAD)])
        fork = cyl_y(m.fork_r, back, tips, cx, cz).faces(">Y").chamfer(FORK_LEAD)
        return fork.cut(self._xy_prism(slot, cz - 10, cz + 10)).cut(self.shaft_socket(back - 1, bottom, cx, cz))

    def fit_gauge(self) -> cq.Workplane:
        """Small print to try in the back before the body: the insert's +X
        end from the seat to the rear plane, without room for a cassette. It
        has the body's seat, slot, flange, side walls and frame stops and, all
        across body and cap, the groove for the door's end lip
        (``swing_clear_inside``). So it goes in, and the door shuts over it,
        only if that end of the insert does.

        A comb reaches over the film window: the outer faces of its last
        teeth are level with the window sides of the shell's two film rollers
        when the ends of the frame's walls are where the model has them. Seen from the
        lens side against the light, the gap or overlap there is the error,
        and the teeth are the scale. The hole marks the hinge side.

        It prints like the body, on its rear plane and without supports.
        Therefore the comb stands on a wall, and all openings are gables:
        one through that wall and the end plate, for the light and to save
        plastic, and one in the side walls, for the door's leaf spring."""
        L, s, m = self.L, self.p.shell, self.p.mech
        z0, z1 = L.bracket_z0, L.rear_z                   # over rails and rollers, like the roller brackets
        x_tooth, x_wall, x_wall1 = GAUGE_COMB_X
        slab = self.end_plate(+1).intersect(box(L.end_inner_x, L.slot_x1 + GAUGE_PLATE_T, -60, 60, -10, 60))
        under_lip = Polygon(self.swing_clear_inside(m.door_gap)).intersection(
            rect(-60, L.spool_c(+1)[1], L.end_y1(+1), z1))             # the part of the core that belongs to the cap
        flange_rear = self.end_plate_sections(+1)["flange"].intersection(     # thicker there, as the cap's lid makes it
            rect(-60, under_lip.bounds[3] - m.lid_rim_t, 60, z1))
        slab = (slab.union(yz_solid(under_lip, L.slot_x0 - 0.01, L.slot_x1 + 0.01))
                .union(yz_solid(flange_rear, L.end_inner_x - m.lid_rim_t / 2, L.end_inner_x + FILL_LAP)))
        sides = self.side_walls(L.end_inner_x + FILL_LAP).intersect(box(x_wall, 60, -60, 60, -10, 60))
        between = self.side_wall_band(m.wall_z0, z1).union(rect(0, m.wall_z0, L.bracket_y1, z1)).convex_hull
        wall = yz_solid(between.union(rect(-L.bracket_y1, z0, L.bracket_y1, m.wall_z0 + 1)), x_wall, x_wall1)
        g = self._off_wall_ends(slab.union(sides).union(wall), +1).union(self.frame_stops(+1))
        half, z_point, z_rear = GAUGE_WINDOW
        g = g.cut(yz_solid(gable(-half, half, z_point, z_rear), x_wall - 1, 60))
        spring = (L.lid_pocket_x[0], s.door_spring_out_x + m.clearance)
        g = g.cut(self._xz_prism(gable(*spring, s.door_spring_z - (spring[1] - spring[0]) / 2, 60), -60, 60))
        tooth = Polygon([(x_wall + FILL_LAP, z0), (x_tooth, z0), (x_tooth, GAUGE_COMB_Z),
                         (x_wall + FILL_LAP, GAUGE_COMB_Z + x_wall + FILL_LAP - x_tooth)])
        for sg, i in itertools.product((-1, 1), range(GAUGE_TEETH)):
            y = s.aperture_half_y - 2 * i
            g = g.union(self._xz_prism(tooth, *sorted((sg * y, sg * (y - 1)))))
        y_hole = (L.end_recess_y[1] + end_block_outline("plate").bounds[2]) / 2
        hole = cq.Workplane("YZ").center(y_hole, GAUGE_MARK_Z).circle(1.6).extrude(60)
        return without_voids(g.cut(hole).cut(self.lip_room(+1)))

    # ---- body -------------------------------------------------------------------
    def _wall_inner_y(self, side: int, z: float) -> float:
        """Inner face (y) of the side wall on ``side`` (+1 or -1) at height z."""
        outer = self.L.wall_outer_y(side, z) if side > 0 else self.side_wall_outer(z)
        return outer - side * self.p.mech.wall

    def side_wall_outer(self, z: float) -> float:
        """Outer face (y) of the -Y side wall at height z: the edge of what
        the door leaves free as it swings open (``swing_clear_behind``,
        ``door_gap`` included). Near the rear plane that is well inside the
        door's inside: as the door opens, its far wall swings in over the
        insert's top corner."""
        clear = Polygon(self.swing_clear_behind(self.p.mech.door_gap))
        return clear.intersection(LineString([(-60, z), (60, z)])).bounds[0]

    def side_wall_band(self, z0: float, z1: float) -> Polygon:
        """(y, z) section of the -Y side wall from z0 to z1: ``wall`` thick
        inside ``side_wall_outer``, with that outline's own corners, so that
        the end plates' flanges, which end on it too, lie flush with the wall."""
        corners = [z for y, z in self.swing_clear_behind(self.p.mech.door_gap)
                   if z0 < z < z1 and abs(y - self.side_wall_outer(z)) < 1e-6]
        outer = [(self.side_wall_outer(z), z) for z in (z0, *sorted(corners), z1)]
        return Polygon(outer + [(y + self.p.mech.wall, z) for y, z in reversed(outer)])

    def side_walls(self, half_x: float) -> cq.Workplane:
        """Both side walls, ``half_x`` long to each side, with the windows
        that hold the pressure plate's carrier in them."""
        L, m, z0 = self.L, self.p.mech, self.p.mech.wall_z0
        near = yz_prism(ring_points(self.side_wall_band(z0, L.rear_z)), -half_x, half_x)
        y = L.wall_outer_y(+1, L.rear_z)
        return near.union(box(-half_x, half_x, y - m.wall, y, z0, L.rear_z)).cut(self.carrier_windows())

    def end_plate_sections(self, side: int) -> dict[str, Polygon]:
        """(y, z) outlines of the end plate's three layers (see ``end_plate``)
        at the +X (``side`` = +1) or -X end, from the end block Mark drew in
        SolidCraft over the original (``data/end_block_*.csv``,
        ``tools/import_endblock.py``), each kept where it has to be:

        * plate: Mark's outline, front edge at M2 (the seat; ``end_plate``
          cuts the room for the frame in front of the rest), its front corners
          cut back like the original's: only the step between them goes down
          into the frame's end (``Layout.end_room``).
        * core: Mark's core, and round the spool's room and its cap
          (``Layout.cap_wall``) up to the door's end lip: without that, light
          that has come past the door's end shines in beside the spool. All
          inside the end opening (``core_room``), above the frame's end wall.
          Where that leaves less than ``cap_leg`` beside the cap, nothing is
          left standing.
        * flange: Mark's flange, carried on to the rear plane, inside the
          door's sheet as it swings (``swing_clear_behind``), ``stop_gap``
          clear of the long walls' thicker ends (``Layout.frame_end_walls``)
          and above the rails B and the floor between those ends
          (``Layout.bracket_z0``).
          Between the roller brackets it leaves the film's way open: at -X up
          to where the film has come inside the flange, at +X all the way up
          to the cassette, whose lip comes down there and, as the film drags
          it, stops against the core. Beside those (and the capstan gear) it
          comes down right behind the brackets and carries them over their
          whole height.

        Core and flange go no further towards the hinge than
        ``Layout.end_y1``.

        The spool housings and their caps (``body``) cut the drop-in
        openings through all three.
        """
        L, s, m = self.L, self.p.shell, self.p.mech
        lo, hi = L.frame_end_y
        g, cz = m.door_gap, L.spool_c(side)[1]
        drawn = {k: end_block_outline(k) for k in ("plate", "core", "flange")}
        off_hinge = rect(-60, -60, L.end_y1(side), 90)
        opening = self.core_room().intersection(off_hinge).difference(L.end_wall(side).buffer(g, join_style="mitre"))
        x_mid = side * (L.slot_x0 + L.slot_x1) / 2
        (y0, y1), (w0, w1) = ([b[1], b[3]] for b in (
            Polygon(self.drop_outline(side, grow)).intersection(LineString([(x_mid, -60), (x_mid, 60)])).bounds
            for grow in (0.0, m.cap_step)))
        core = drawn["core"].union(rect(w0 - m.cap_rim, drawn["core"].bounds[1], w1 + m.cap_rim, 60))
        core = without_thin(core.intersection(opening).difference(rect(y0, cz, y1, 90)), m.cap_leg)
        behind = Polygon(self.swing_clear_behind(g)).union(
            rect(lo, L.bracket_z0, hi, s.cover_rim_z + 1.0)).difference(L.frame_end_walls.buffer(m.stop_gap))
        # Mark's flange stops 1.5 short of the rear plane; carried on to it, it
        # prints standing on the bed instead of overhanging (the door's inside
        # behind its end lip leaves room: ``swing_clear_behind``)
        f = drawn["flange"]
        z_top = f.bounds[3]
        band = f.intersection(rect(-60, z_top - 3.0, 60, 80))
        f = f.union(affinity.translate(band, 0, L.rear_z - z_top + 0.1))
        flange = f.intersection(behind).intersection(off_hinge)
        # keep out of the film's and the lip's way between the brackets, and at
        # +X clear of the capstan gear outside its bracket
        if side > 0:
            z_keep = cz
            gear_z = L.capstan_c[1] + m.roller_gear_m * (m.roller_gear_teeth + 2) / 2 + m.clearance
            y0, y1 = sorted(L.gear_side * y for y in (L.bracket_y1, 60))
            flange = flange.difference(rect(y0, -10, y1, gear_z))
        else:
            z_keep = max(L.roller_c[1] + m.roller_r + self.p.film.thickness + m.clearance, L.film_past_flange_z)
        flange = flange.difference(rect(-L.bracket_y0, -10, L.bracket_y0, z_keep))
        flange = max(getattr(flange, "geoms", [flange]), key=lambda q: q.area)
        plate = drawn["plate"].intersection(L.end_room)
        cut = rect(-60, L.rear_z, 60, 80)
        return {k: _areas(v.difference(cut)) for k, v in
                {"core": core, "flange": flange, "plate": plate}.items()}

    def frame_stop_section(self, side: int) -> Polygon:
        """(y, z) outline of what stops the insert at ``side`` (+1 or -1 along
        y) against the thicker ends of the frame's long wall there: low enough
        that the insert is in place in the open frame and the door still
        closes over it. Towards the rear both slope at 45 degrees, to print
        without supports.

        * +Y, towards the hinge: a tab out of the side wall and the inner
          flange, which end at the hinge line, to ``door_gap`` from the
          frame's wall, above the rounded corner at its foot (whose radius is
          assumed).
        * -Y, the other way: the side wall itself, ``stop_gap`` from the
          frame's wall. What that leaves of it is thin, so it is made ``wall``
          thick inwards."""
        L, s, m = self.L, self.p.shell, self.p.mech
        if side > 0:
            tip, root = L.frame_end_y[1] - m.door_gap, L.hinge_line_y - 1.2            # root: 1.2 into the flange
            z0 = s.frame_end_floor_z + s.corner_r
            z1 = z0 + STOP_TIP_H
            return Polygon([(root, z0), (tip, z0), (tip, z1), (root, z1 + tip - root)])
        face, z1 = L.frame_end_y[0] + m.stop_gap, s.frame_end_top_z + m.stop_gap
        return Polygon([(face, m.wall_z0), (face + m.wall, m.wall_z0), (face + m.wall, z1), (face, z1 + m.wall)])

    def frame_stops(self, end: int) -> cq.Workplane:
        """Both stops (``frame_stop_section``) at the ``end`` +X (+1) or -X
        (-1). The frame's walls are thicker only along a few mm, and photos
        show where to about half a mm: the stops run past those on both
        sides, so they meet them wherever they are."""
        L, s, m = self.L, self.p.shell, self.p.mech
        tab = yz_prism(ring_points(self.frame_stop_section(+1)), end * m.stop_in_x, end * L.slot_x0)
        wall = yz_prism(ring_points(self.frame_stop_section(-1)), end * (s.frame_end_x - m.clearance - m.wall),
                        end * (L.end_inner_x + FILL_LAP))
        return tab.union(wall)

    def _off_wall_ends(self, wp: cq.Workplane, end: int) -> cq.Workplane:
        """``wp`` without what comes within ``stop_gap`` of the thicker ends of
        the frame's long walls at the ``end`` +1 or -1."""
        L, s, m = self.L, self.p.shell, self.p.mech
        near = L.frame_end_walls.buffer(m.stop_gap, join_style="mitre")
        return wp.cut(yz_solid(near, end * (s.frame_end_x - m.clearance), end * L.slot_x0))

    def end_plate(self, side: int) -> cq.Workplane:
        """End plate, laid out like the original 220 insert's end blocks, in
        the shape of the end block Mark drew over the original
        (``end_plate_sections``).

        At each end the back's interior is closed by a 0.7 wall: the frame's
        end wall up to ``end_wall_top_z``, the door's end lip above it. The
        end plate straddles it (``end_plate_sections``): an inner flange
        inside the wall, the wall in a ``slot_w`` slot, a core through the
        opening, and the outer plate outside, standing on the shell (M2) on
        a seat along the wall and clear of what else is there
        (``frame_end_room``). The door's lip swings into the slot in its own
        plane, so nothing is in its way (``door_report``). Felt closes the gap
        between the outer plate and the back's end; its recess is cut later
        (``seal_recess``), and leaves of the seat what lies outside it.
        Roller brackets hang from the flange into the shell. Shown before the
        spool housing cuts its drop-in opening through it.
        """
        L, s, m = self.L, self.p.shell, self.p.mech
        sec = self.end_plate_sections(side)

        # the outer plate: its front on M2 along the end wall (the seat), and
        # clear of the frame further out
        plate = (yz_solid(sec["plate"], L.slot_x1, L.end_outer_x).cut(self.frame_end_room(side))
                 .union(yz_solid(sec["core"], L.slot_x0 - 0.01, L.slot_x1 + 0.01))
                 .union(yz_solid(sec["flange"], L.end_inner_x, L.slot_x0 + 0.01)))
        # roller brackets hang down into the shell, both sides of the film, the
        # corner between each and the flange rounded where the flange has room
        # for that; at +X the gear-side one is the capstan hub's bearing, with
        # the gear beside it
        rx, rz = (L.capstan_c if side > 0 else (-L.roller_c[0], L.roller_c[1]))
        rx = abs(rx)
        for sgn in (-1, 1):
            y0, y1 = sorted((sgn * L.bracket_y0, sgn * L.bracket_y1))
            br = box(rx - BRACKET_IN, s.wall_x - 0.35, y0, y1, L.bracket_z0, m.wall_z0 + 0.5)
            if side > 0 and sgn == L.gear_side:
                br = br.cut(self.hub_bore())
            else:
                br = br.cut(cyl_y((m.axle_d + m.bore_clear) / 2, -45, 45, rx, rz))
                if abs(sec["flange"].bounds[1 if sgn < 0 else 3]) - L.bracket_y1 > m.root_r:
                    root = corner_fill((L.end_inner_x, sgn * L.bracket_y1), (-1, 0), (0, sgn), m.root_r)
                    br = br.union(self._xy_prism(root, L.bracket_z0, m.wall_z0 + 0.5))
            plate = plate.union(br)
        return plate if side > 0 else plate.mirror("YZ")

    def frame_end_room(self, side: int) -> cq.Workplane:
        """What the end plate at ``side`` and the housing on it leave to the
        back's frame outside the seat, drawn at +X for both ends as they are:
        its front line (``Layout.end_front``) and at -X, ``end_relief`` larger
        all round,

        * the post on M2, on to the rim that it is joined to;
        * the sloping wall beside M2, on the latches' side only;
        * the three marks on M2, which the seat stands over."""
        L, s, m = self.L, self.p.shell, self.p.mech
        room = self._xz_prism(L.end_front(side), -60, 60)
        if side > 0:
            return room
        gap = m.end_relief
        post, mark = s.end_post_d / 2 + gap, s.floor_mark_r + gap
        room = room.union(box(s.end_post_x - post, 90, s.end_post_y - post, s.end_post_y + post,
                              -60, s.end_post_z + gap))
        room = room.union(self._xz_prism(self._end_slope(gap), -60, s.slope_y + gap))
        for y in self._floor_marks_y():
            room = room.union(cyl_z(mark, -60, s.end_rest_z + gap, s.floor_mark_x, y))
        return room

    def _end_slope(self, grow: float = 0.0) -> Polygon:
        """(|x|, z) outline of the sloping wall beside M2 at the -X end, its
        top ``grow`` higher; on from the end wall to past everything."""
        s = self.p.shell
        x0, x1 = s.wall_x, 90.0
        z0, z1 = (s.slope_z + grow - s.slope_fall * (x - s.wall_x - s.end_wall_t) for x in (x0, x1))
        return Polygon([(x0, -60), (x0, z0), (x1, z1), (x1, -60)])

    def _floor_marks_y(self) -> tuple[float, ...]:
        """y of the three round marks on M2 at the -X end."""
        s = self.p.shell
        return tuple(s.floor_mark_y + i * s.floor_mark_pitch for i in (-1, 0, 1))

    def hub_bore(self) -> cq.Workplane:
        """The capstan hub's bearing in the gear-side bracket: ``hub_land``
        long in the middle, opening in 45 degree cones to both faces.

        The sprocket goes in tilted, its hub through this bore, until its
        other end clears the far bracket (``Layout.hub_tilt_deg``); a
        straight bore through the whole bracket holds the hub too square for
        that."""
        L, m = self.L, self.p.mech
        cx, cz = L.capstan_c
        r = m.capstan_hub_r + m.bore_clear
        mid = L.gear_side * (L.bracket_y0 + L.bracket_y1) / 2
        half = (L.bracket_y1 - L.bracket_y0) / 2 + 0.1            # 0.1 past each face
        bore = cyl_y(r, mid - half, mid + half, cx, cz)
        flare = half - m.hub_land / 2
        for sgn in (-1, 1):
            cone = cq.Solid.makeCone(r, r + flare, flare, cq.Vector(cx, mid + sgn * m.hub_land / 2, cz),
                                     cq.Vector(0, sgn, 0))
            bore = bore.union(cq.Workplane("XY").add(cone))
        return bore

    # ---- spool housings and caps --------------------------------------------------
    def spool_room(self, side: int) -> list[tuple[float, float, float]]:
        """The room round the spool at ``side`` (+1 cassette, -1 take-up) as
        pieces along its axis: (y0, y1, radius), first the one through which
        the spool drops in.

        Cassette: the largest one; the pocket in the +Y wall for its long
        spool end; and the bore in the -Y wall into which the rewind fork is
        pulled back. Take-up: a full roll."""
        L, c = self.L, self.p.mech.clearance
        if side < 0:
            return [(-L.takeup_wall_y, L.takeup_wall_y, L.cavity_r(-1))]
        y0, y1 = L.drum_room_y
        return [(y0, y1, L.cavity_r(+1)), (y1, L.spindle_room_y, self.p.film.spindle_r + c),
                (L.fork_room_y, y0, self.p.mech.fork_r + c)]

    def _room_xz(self, side: int, r: float) -> Polygon:
        """(x, z) section of a piece of the spool's room of radius ``r``,
        shaped so the body prints rear-down without support: plain round if
        a printed arch spans it (``PRINT_ARCH_R``); else, outside the end
        plate, with a 90 degree V under it. The V stays ``wall`` away from the
        housing's front (``Layout.end_front``)."""
        L, m = self.L, self.p.mech
        cx, cz = L.spool_c(side)
        circ = Point(cx, cz).buffer(r, CIRCLE_SEGS)
        if r <= PRINT_ARCH_R:
            return circ
        v = Polygon([(cx - r * math.sqrt(0.5), cz - r * math.sqrt(0.5)), (cx, cz - r * math.sqrt(2)),
                     (cx + r * math.sqrt(0.5), cz - r * math.sqrt(0.5))])
        front = at_side(L.end_front(side), side)
        return circ.union(v.intersection(beyond(side, L.end_inner_x)).difference(front.buffer(m.wall, CORNER_SEGS)))

    def _xz_prism(self, poly: Polygon, y0: float, y1: float) -> cq.Workplane:
        """Extrude every part of an (x, z) polygon along Y from y0 to y1."""
        out = None
        for q in getattr(poly, "geoms", [poly]):
            if q.area < 1e-6:
                continue
            solid = (cq.Workplane("XZ", origin=(0, max(y0, y1), 0)).polyline(ring_points(q)).close()
                     .extrude(abs(y1 - y0)))
            out = solid if out is None else out.union(solid)
        return out

    def _xy_prism(self, poly: Polygon, z0: float, z1: float) -> cq.Workplane:
        """Extrude every part of an (x, y) polygon along Z from z0 to z1."""
        out = None
        for q in getattr(poly, "geoms", [poly]):
            if q.area < 1e-6:
                continue
            solid = cq.Workplane("XY", origin=(0, 0, z0)).polyline(ring_points(q)).close().extrude(z1 - z0)
            out = solid if out is None else out.union(solid)
        return out

    def room_solid(self, side: int) -> cq.Workplane:
        """The spool's room as a solid (what the housing and cap leave empty)."""
        first, *others = (self._xz_prism(self._room_xz(side, r), y0, y1) for y0, y1, r in self.spool_room(side))
        return functools.reduce(cq.Workplane.union, others, first)

    def drop_outline(self, side: int, grow: float = 0.0) -> list[tuple[float, float]]:
        """(x, y) outline, anticlockwise, of the opening through which the
        spool drops in, moved out by ``grow``: its room seen from the rear,
        and further inwards the narrower strip under the cap's lid
        (``Layout.lid_half_y``), with a shoulder on both sides between the two
        (``Layout.lid_shoulder_x``).

        The corners are rounded, or the cap would jam in them:
        ``cap_corner_r`` here where the outline sticks out, and as much one
        ``cap_step`` further out where it turns in."""
        L, m = self.L, self.p.mech
        cx, half = L.spool_c(side)[0], L.lid_half_y
        room = unary_union([rect(cx - r, y0, cx + r, y1) for y0, y1, r in self.spool_room(side)[:2]])  # no fork's bore
        past_lid = side * (L.lid_in_x - 3.0)                # the opening ends in the open there: anywhere past the lid
        lid = rect(min(cx, past_lid), -half, max(cx, past_lid), half)
        outline = room.intersection(beyond(side, L.lid_shoulder_x)).union(lid)
        outline = rounded_outline(outline, m.cap_corner_r, m.cap_corner_r + m.cap_step)
        return offset_outline(outline, grow) if grow else outline

    def cap_step_z(self, side: int) -> float:
        """Height at which the cap's step begins: halfway between the room's
        top and the rear plane, or lower where the cap is so thin that nothing
        but a knife's edge would be left above the step (``cap_edge``)."""
        L, m = self.L, self.p.mech
        cz = L.spool_c(side)[1]
        return min((cz + L.cavity_r(side) + L.rear_z) / 2, L.rear_z - m.cap_step - m.cap_edge)

    def paint_zone(self, side: int) -> cq.Workplane:
        """What gets matt black paint at ``side``, as a solid to cut it out
        with: both sides of the gap round the cap, outside the slot. Those are
        the cap's edges with its step, and in the body the edges of its
        opening with the step that the cap lies on. Their rear faces stay
        bare, and so does the spool's room, whose top reaches as high as the
        step. Light creeps in along shiny edges, and it needs only one of the
        two."""
        L, m = self.L, self.p.mech
        z0 = self.cap_step_z(side) - m.cap_gap                     # the cap is that much smaller than its opening
        body, cap = (Polygon(self.drop_outline(side, grow)) for grow in (m.cap_step + FILL_LAP, -m.cap_gap - FILL_LAP))
        gap = body.difference(cap).intersection(beyond(side, L.slot_x1))
        return self._xy_prism(gap, z0, L.rear_z - 0.05)

    def cap_low_z(self, side: int) -> float:
        """Height of the cap's lower ends: beside the room its sides get
        thinner downwards, and end where they are still ``cap_leg`` thick."""
        L, m = self.L, self.p.mech
        r = L.cavity_r(side)
        return L.spool_c(side)[1] + math.sqrt(r ** 2 - (r - m.cap_gap - m.cap_leg) ** 2)

    def drop_opening(self, side: int, shrink: float = 0.0) -> cq.Workplane:
        """The opening above the spool through which it drops in, and the cap
        fills: ``drop_outline`` from the axis up, widening by ``cap_step`` at
        45 degrees at the step (a level ledge would overhang when the body
        prints rear-down). ``shrink`` moves its sides in, for the cap's play
        there. The slope stays where it is: on it the cap rests, level with
        the rear plane, and it slides to the middle."""
        L, m = self.L, self.p.mech
        cz = L.spool_c(side)[1]
        zs = self.cap_step_z(side) - shrink                      # as much down as in: along the slope
        low, wide = (self.drop_outline(side, grow - shrink) for grow in (0.0, m.cap_step))
        return skin([[(x, y, z) for x, y in outline]
                     for outline, z in ((low, cz), (low, zs), (wide, zs + m.cap_step), (wide, 60.0))])

    def housing(self, side: int) -> cq.Workplane:
        """The spool housing outside the end plate's slot (before its room
        and opening are cut): a cradle round the room with a V bottom, walls
        at -Y and +Y, and on the -Y wall the boss that carries the crank
        shaft, with a web to the rear plane so it prints rear-down. Its
        front keeps out of the frame's end like the end plate's
        (``Layout.end_room``, ``frame_end_room``), and at +X clear of the
        dark slide's handle."""
        L, m = self.L, self.p.mech
        cx, cz = L.spool_c(side)
        sx = abs(cx)
        r_out = L.cavity_r(side) + m.wall
        circ = Point(sx, cz).buffer(r_out, CIRCLE_SEGS)
        v = Polygon([(sx - r_out * math.sqrt(0.5), cz - r_out * math.sqrt(0.5)), (sx, cz - r_out * math.sqrt(2)),
                     (sx + r_out * math.sqrt(0.5), cz - r_out * math.sqrt(0.5))])
        top = rect(L.slot_x1, cz, sx + L.cavity_r(side) + L.cap_wall, L.rear_z)
        xz = unary_union([circ, v, top]).intersection(rect(L.slot_x1, -60, 90, L.rear_z))
        h = self._xz_prism(xz, L.wall_out_neg, L.wall_out_pos)
        h = h.intersect(yz_prism(ring_points(L.end_room), 0, 90)).cut(self.frame_end_room(side))
        # crank bearing boss on the -Y wall, with its web to the rear plane
        r_b = L.boss_r
        boss = cyl_y(r_b, L.wall_out_neg + 0.1, L.boss_y1, sx, cz).union(
            box(sx - r_b * math.sqrt(0.5), sx + r_b * math.sqrt(0.5), L.boss_y1, L.wall_out_neg + 0.1, cz, L.rear_z))
        h = h.union(boss)
        return h if side > 0 else h.mirror("YZ")

    def housing_bores(self, side: int) -> cq.Workplane:
        """The crank shaft's bearings, reamed to ``shaft_ream_d`` after
        printing: through the boss and the -Y wall and, at the take-up, a
        blind hole in the +Y wall for the shaft's far end."""
        L, m = self.L, self.p.mech
        r, (cx, cz) = m.shaft_ream_d / 2, L.spool_c(side)
        if side > 0:
            return cyl_y(r, L.boss_y1 - 1, L.fork_room_y + 1, cx, cz)
        y = L.takeup_wall_y
        return cyl_y(r, L.boss_y1 - 1, 1 - y, cx, cz).union(cyl_y(r, y - 1, y + m.takeup_bearing, cx, cz))

    def cap_blank(self, side: int) -> cq.Workplane:
        """What the cap at ``side`` may fill, before the drop-in opening gives
        it its sides and the spool's room its inside. From the outside in:

        * the housing and the end plate, up to the rear plane;
        * across the slot: a tongue under the door's end lip, and beside that
          lip the room it needs along the film (``lip_room``, less
          ``groove_fillet``);
        * inside the door the lid, up to the rear plane again. A pocket in it
          takes the door's leaf spring (``Layout.lid_pocket_x``)."""
        L, m = self.L, self.p.mech
        low = self.cap_low_z(side)
        past_slot = box(side * L.slot_x1, side * 90, -60, 60, low, 60)
        blank = self.housing(side).union(self.end_plate(side)).intersect(past_slot)
        inside, behind = (Polygon(f(m.door_gap)) for f in (self.swing_clear_inside, self.swing_clear_behind))
        full, lid = (rect(-60, z, 60, L.rear_z) for z in (low, L.lid_z0))
        for room, x0, x1 in ((inside.intersection(full), L.slot_x0, L.slot_x1),
                             (behind.intersection(full), L.end_inner_x, L.slot_x0),
                             (behind.intersection(lid), L.lid_in_x, L.end_inner_x)):
            blank = blank.union(yz_prism(ring_points(room), side * x0, side * x1))
        return blank.cut(self.spring_room(side)).cut(self.lip_room(side)).union(self.groove_fillet(side))

    def groove_fillet(self, side: int) -> cq.Workplane:
        """What fills the outer corner of the groove for the door's end lip in
        the cap at ``side``: ``door_lip_fillet``, at 45 degrees, along the
        level part of its floor. Under that corner the cassette's room comes
        closest: the tongue there is all that holds the cap's outer part and
        its lid together. The lip keeps clear of it (``beside_lip``)."""
        x, t = self.L.slot_x1, self.p.mech.door_lip_fillet
        floor = self.swing_clear_inside(self.p.mech.door_gap)
        z = max(height for _, height in floor)
        level = [y for y, height in floor if height > z - 1e-6]
        low, out = z - FILL_LAP, x + FILL_LAP
        corner = Polygon([(x - t, z), (x, z + t), (out, z + t), (out, low), (x - t, low)])
        return self._xz_prism(at_side(corner, side), min(level), max(level))

    def cap(self, side: int) -> cq.Workplane:
        """Cap over the spool at ``side`` (+1 cassette, -1 take-up): a plug
        that fills the drop-in opening above the spool down to the room. All
        round it rests on the opening's step, with ``cap_gap`` left at its
        sides (``drop_opening``), so light from outside has to turn twice
        (``cap_blank``).

        With the door shut, the door's leaf spring presses on the lid and the
        end lip stands over the tongue, so the cap comes off only with the
        door open. It prints rear face down."""
        fills = self.drop_opening(side, shrink=self.p.mech.cap_gap)
        c = self.cap_blank(side).intersect(fills).cut(self.room_solid(side)).cut(self.seal_recess(side))
        return without_voids(c)

    def cap_ends(self, side: int) -> tuple[float, float]:
        """(lo, hi) y of the edges of the cap at ``side`` where the felt along
        the back's rear edge lies across them. There that is cut."""
        outline = Polygon(self.drop_outline(side, self.p.mech.cap_step))
        x = side * self.L.seal_x
        _, lo, _, hi = outline.intersection(LineString([(x, -60), (x, 60)])).bounds
        return lo, hi

    # ---- light seals ----------------------------------------------------------------
    def seal_recess(self, side: int) -> cq.Workplane:
        """The recess for felt in the end plate at ``side`` and its cap, from
        the back's end outwards (``Layout.seal_ring``), but for the steps that
        the pads lie on. Its lower edge slopes at 45 degrees, so that the foot
        under it prints without support."""
        L, x0 = self.L, self.p.shell.cover_end_x
        z = L.seal_front_z(side)[0] + FILL_LAP
        slope = Polygon([(x0, z), (L.seal_x, z), (L.seal_x, z - FILL_LAP), (x0, z - FILL_LAP - (L.seal_x - x0))])
        recess = yz_solid(L.seal_ring(side), side * x0, side * L.seal_x)
        return recess.union(self._xz_prism(at_side(slope, side), -60, 60)).cut(self._pad_steps(side))

    def _pad_steps(self, side: int) -> cq.Workplane:
        """The steps in the floor of the felt's recess at ``side`` that show
        where the pads go (``Layout.seal_pads``)."""
        L = self.L
        return yz_solid(L.seal_pads(), side * (L.seal_x - self.p.mech.seal_pad_step), side * L.seal_x)

    def seal_pieces(self, side: int, short: float = 0.0) -> dict[str, Polygon]:
        """(y, z) outlines of the felt between the end plate at ``side`` with
        its cap and the back's end, as far as the end plate reaches. Together
        the strips go all the way round:

        * rear and cap: one strip along the rear edge, from side to side of
          the back. It goes on with the cap in place, over both, and is cut at
          the cap's edges (``cap_ends``): its ends stay on the body, its
          middle on the cap;
        * sides: two on the body, from there down past the ends of the front
          one. Where the back is open beside the door, pads lift them
          (``_over_pads``);
        * front: one on the body, in between those (``Layout.seal_front_z``).

        At its corners the felt has joints that run along the back's end, not
        across it: light that gets into one has a long way to go, or a corner
        to go round. A front strip that went on under the side ones would
        leave a straight way in to the film. Where the rear strip is cut the
        way is short, but the cap's step lies behind it. ``short`` is how far
        every joint stands open, as if the strips had been cut badly."""
        L, w = self.L, self.p.mech.seal_wide_w
        (y0, y1), (z0, z1), z2, (c0, c1) = L.seal_y, L.seal_front_z(side), L.seal_rear_z, self.cap_ends(side)
        strips = {"rear": MultiPolygon([rect(y0 - w, z2, c0 - short, L.rear_z),
                                        rect(c1 + short, z2, y1 + w, L.rear_z)]),
                  "cap": rect(c0, z2, c1, L.rear_z),
                  "sides": MultiPolygon([rect(a, z0, a + w, z2 - short) for a in (y0 - w, y1)]),
                  "front": rect(y0 + short, z0, y1 - short, z1)}
        plate = self.end_plate_sections(side)["plate"]
        return {name: strip.intersection(plate) for name, strip in strips.items()}

    def _over_pads(self, side: int, short: float) -> cq.Workplane:
        """What the side strips at ``side`` fill of the openings beside the
        door (``Layout.side_openings``), where only the back's soft foam
        presses them: they climb over their pads (``Layout.seal_pads``, also
        for ``short``), at 45 degrees; a strip that hugs its pad fills more."""
        L, s, m = self.L, self.p.shell, self.p.mech
        top = L.seal_x - m.seal_pad_step - 2 * m.felt_t                                  # |x| of the strip's face there
        climb = s.cover_end_x - top
        humps = []
        for gap, pad in zip(L.side_openings, L.seal_pads(short).geoms, strict=True):
            y0, z0, y1, z1 = pad.bounds
            section = Polygon([(L.seal_x, z0 - climb), (s.cover_end_x, z0 - climb), (top, z0),
                               (top, z1), (s.cover_end_x, z1 + climb), (L.seal_x, z1 + climb)])
            section = section.intersection(rect(0, gap.bounds[1], 90, gap.bounds[3]))
            humps.append(self._xz_prism(at_side(section, side), y0, y1))
        return humps[0].union(humps[1])

    def felt_solid(self, outline: Polygon, side: int) -> cq.Workplane:
        """Felt of this (y, z) outline in its place between the end plate at
        ``side`` and the back's end, pressed to ``seal_room``."""
        return yz_solid(outline, side * self.p.shell.cover_end_x, side * self.L.seal_x)

    def felt_pieces(self, side: int, short: float = 0.0) -> dict[str, cq.Workplane]:
        """The felt between the end plate at ``side`` with its cap and the
        back's end, in its place and pressed to ``seal_room``: the strips of
        ``seal_pieces``, also for ``short``, and the ``pads`` that the side ones
        go over (``Layout.seal_pads``). At -X the ``sides`` and the ``front``
        stand out of their recess at the front, by ``seal_press``: M2 presses
        that in."""
        L, m = self.L, self.p.mech
        flat, on_step = self.seal_pieces(side, short), L.seal_x - m.seal_pad_step
        if side < 0:
            for name in ("sides", "front"):
                flat[name] = flat[name].union(affinity.translate(flat[name], 0, -m.seal_press))
        pads = yz_solid(L.seal_pads(short), side * (on_step - m.felt_t), side * on_step)
        sides = self.felt_solid(flat["sides"], side).union(self._over_pads(side, short))
        return {"pads": pads,
                "sides": sides.cut(pads).cut(self._pad_steps(side)),
                **{name: self.felt_solid(flat[name], side) for name in ("rear", "cap", "front")}}

    def felt(self, short: float = 0.0) -> dict[str, cq.Workplane]:
        """The light seals in place: at both ends a closed ring with pads
        under its side strips (``felt_pieces``, also for ``short``). Each name
        begins with ``felt_`` and the printed part that carries the felt
        (``felt_on``). ``felt_strips`` lists the pieces to cut."""
        out = {}
        for side, spool in ((1, "cassette"), (-1, "takeup")):
            piece = self.felt_pieces(side, short)
            out[f"felt_body_pads_{spool}"] = piece["pads"]
            out[f"felt_body_{spool}"] = piece["sides"].union(piece["front"]).union(piece["rear"])
            out[f"felt_cap_{spool}"] = piece["cap"]
        return out

    def felt_strips(self) -> list[Felt]:
        """The pieces to cut for ``felt``, in the order they go on, their
        lengths rounded up to whole mm. The side strips start at the rear one.
        They are longer than their place by their climb over the pads and, at
        -X, by ``seal_press``."""
        L, m, (y0, y1) = self.L, self.p.mech, self.L.seal_y
        climb = 2 * (math.sqrt(2) - 1) * (m.seal_pad_step + m.felt_t)
        pad = max(z1 - z0 for _, z0, _, z1 in (q.bounds for q in L.seal_pads().geoms))
        by_gears, by_slide = (L.seal_rear_z - L.seal_front_z(side)[0] + climb + press
                              for side, press in ((-1, m.seal_press), (+1, 0.0)))
        lengths = (pad, y1 - y0 + 2 * m.seal_wide_w, by_gears, by_slide, y1 - y0)
        pad, across, by_gears, by_slide, between = (math.ceil(round(length, 3)) for length in lengths)
        return [Felt("pads under the side strips", 4, m.seal_wide_w, pad),
                Felt("rear of both ends, over body and cap", 2, m.seal_slim_w, across),
                Felt("sides of the gears' end", 2, m.seal_wide_w, by_gears),
                Felt("sides of the dark slide's end", 2, m.seal_wide_w, by_slide),
                Felt("front of the gears' end", 1, m.seal_wide_w, between),
                Felt("front of the dark slide's end", 1, m.seal_slim_w, between)]

    def spring_room(self, side: int) -> cq.Workplane:
        """Room for the door's leaf spring at ``side`` with the door shut: a
        pocket in the cap's lid, whose floor the spring presses on, that goes
        on across what the lid rests on, a little past the spring's ends."""
        L = self.L
        p0, p1 = L.lid_pocket_x
        half = self.p.shell.door_spring_len / 2 + 1.0
        return box(side * p0, side * p1, -half, half, L.lid_pad_z, 60)

    def core_room(self) -> Polygon:
        """(y, z) outline of what may stand in the slots, through both the
        door's end opening and the frame's: what the swinging door's lip and
        sheet never reach (``swing_clear_inside``) and, below the door's rim,
        what is between the ends of the frame's walls."""
        gap, (lo, hi) = self.p.mech.door_gap, self.L.frame_end_y
        return Polygon(self.swing_clear_inside(gap)).union(
            rect(lo + gap, self.L.core_z0, hi - gap, self.p.shell.cover_rim_z + 1.0))

    def lip_room(self, side: int) -> cq.Workplane:
        """What is taken off the inside of the slot at ``side`` for the door's
        end lip.

        The frame's end wall fits closely into the slot, which places the
        insert along the film. The lips behind it may stand as near to each
        other as the slots' inner faces (``Layout.lip_x``): they would rub on
        those, and over a print that came out a little long the door would
        not shut. So there the face steps back by ``door_lip_gap``, from the
        door's rim to the rear, wherever the lip may be: all round the core
        (``core_room``). At the rear edge a bevel leads the lip in. That edge
        is also the first layer on the printer's bed, which bulges a
        little."""
        s, m, x, z, past = self.p.shell, self.p.mech, self.L.slot_x0, self.L.rear_z, 0.5
        back = x - m.door_lip_gap
        edge = Polygon([(x + past, s.cover_rim_z), (x, s.cover_rim_z), (back, s.cover_rim_z + m.door_lip_gap),
                        (back, z - m.door_lip_lead), (back - m.door_lip_lead - past, z + past), (x + past, z + past)])
        return self._xz_prism(at_side(edge, side), -60, 60).cut(
            yz_solid(self.core_room(), side * (back - past), side * (x + 2 * past)))

    def lid_shoulders(self, side: int) -> cq.Workplane:
        """What a cap's lid rests on inside the door: the side walls beside it
        made as thick as the opening leaves them, from the rear plane to the
        lid's underside. So the gap between the two is as deep as the lid."""
        L = self.L
        half, z0, y1 = L.lid_half_y, L.lid_z0, L.wall_outer_y(+1, L.rear_z)
        return box(side * L.lid_in_x, side * (L.end_inner_x + 0.1), -60, -half, z0, L.rear_z).union(
            box(side * L.lid_in_x, side * (L.end_inner_x + 0.1), half, y1, z0, L.rear_z))

    def drum_wall(self) -> cq.Workplane:
        """Wall round the hinge-side end of the cassette's room, as far as
        that lies inside the door: it carries the end plate on to the side
        wall, which stands further in. The hinge leaves room for it there
        (``Shell.hinge_free_half_x``, ``Shell.hinge_end_y``)."""
        L, s, m = self.L, self.p.shell, self.p.mech
        y0 = L.wall_outer_y(+1, L.rear_z) - m.wall
        return box(s.hinge_free_half_x + m.clearance, L.slot_x0, y0, L.end_y1(+1), m.wall_z0, L.rear_z)

    def body(self) -> cq.Workplane:
        """The one-piece body: end plates (flange, core, plate, roller
        brackets) with the spool housings on them, side walls, rod bores,
        carrier windows, detent yoke and pawl, and the cassette's rewind stop.
        On the hinge side (+Y) the wall stands inside the hinge line, end
        plate to end plate, and nothing reaches past it but the wall round the
        cassette (``drum_wall``) and the two tabs low down against the
        frame's wall (``frame_stops``). Inside the door everything is trimmed
        to where the swinging door never passes (``swing_clear_behind``) and
        kept out of the frame's thicker wall ends (``Layout.frame_end_walls``).
        Each housing's room and drop-in opening, with the step for its cap,
        are cut through all of it."""
        L, m, x_face = self.L, self.p.mech, self.L.slot_x0
        b = self.end_plate(-1).union(self.end_plate(+1)).union(self.side_walls(L.end_inner_x + 0.1))
        for side in (-1, 1):  # where the caps' lids rest
            b = b.union(self.lid_shoulders(side))
        b = b.union(self.drum_wall()).union(self.detent_yoke()).union(self.lip_stop())
        for end in (-1, 1):   # nothing near the thicker ends of the frame's walls but the stops
            b = self._off_wall_ends(b, end).union(self.frame_stops(end))
        # inside the door keep only what the swinging door never meets
        keep = yz_prism(list(Polygon(self.swing_clear_behind(m.door_gap)).exterior.coords)[:-1],
                        -x_face - 1, x_face + 1)
        b = b.cut(box(-x_face, x_face, -60, 60, m.wall_z0, 60).cut(keep))
        for side in (-1, 1):
            b = b.cut(self.spring_room(side)).cut(self.lip_room(side))
        # the spool housings, then their rooms, drop-in openings and bearings
        for side in (-1, 1):
            b = b.union(self.housing(side))
        for side in (-1, 1):
            b = b.cut(self.room_solid(side)).cut(self.drop_opening(side)).cut(self.housing_bores(side))
            b = b.cut(self.seal_recess(side))
        # beside the cassette the door leaves no room for the cap's step on the
        # -Y side: the wall there ends level at its foot, not in a knife's edge
        b = b.cut(box(L.spool_c(+1)[0] - L.cavity_r(+1) - m.cap_step, (L.slot_x0 + L.slot_x1) / 2, -60,
                      L.drum_room_y[0], self.cap_step_z(+1), 60))
        # pin C's hole, through everything that grew round the yoke, and on
        # along the lip stop's outer edge, where the pin is laid in and
        # pushed home from the film side
        dx, dz = L.detent_c
        y0, y1 = L.detent_pin_y
        b = b.cut(cyl_y((m.axle_d + m.bore_clear) / 2, -L.gear_side * y0, L.gear_side * y1, dx, dz))
        return without_voids(b)

    # ---- supports -------------------------------------------------------------------
    def detent_yoke(self) -> cq.Workplane:
        """What holds pin C on both sides of the detent wheel, and the pawl
        whose bump drops into the wheel's notch, on the gear side
        (``Layout.gear_side``). Inside, an arm from the +X end plate, in one
        piece with the roller bracket below it; outside, a boss on the side
        wall. The pin goes in from the film side, through the arm, and stops in
        a blind hole in the boss. Where arm and pawl spring from something, the
        inside corners are rounded (``root_r``): a sharp one doubles the
        stress there."""
        L, m = self.L, self.p.mech
        dx, dz = L.detent_c
        pin_y0, pin_y1 = L.detent_pin_y
        r_boss = (m.axle_d + m.bore_clear) / 2 + PIN_WALL
        x_root = L.end_inner_x                             # the arm's root: the end plate's flange
        boss = cyl_y(r_boss, L.wheel_y1 + m.axial_gap, pin_y1 + 0.5, dx, dz)
        arm_y = (pin_y0, L.gear_y0 - m.clearance)
        x_bracket = L.capstan_c[0] - BRACKET_IN
        arm = (box(dx, x_root + FILL_LAP, *arm_y, dz - r_boss, dz + r_boss).union(cyl_y(r_boss, *arm_y, dx, dz))
               .union(box(x_bracket, x_root + FILL_LAP, *arm_y, m.wall_z0, dz)))
        # the pawl: clear of the wheel's gear beside it, its bump over the disc only
        pz = dz + m.detent_disc_r + m.pawl_gap
        beam = box(dx - 3.0, x_root + FILL_LAP, *L.pawl_y, pz, pz + m.pawl_t)
        bump = (cq.Workplane("XZ").polyline([(dx - 0.9, pz), (dx + 0.9, pz), (dx, pz - m.pawl_gap - m.pawl_ride)])
                .close().extrude(-(L.wheel_y1 - L.pawl_y[0])).translate((0, L.pawl_y[0], 0)))
        yoke = boss.union(arm).union(beam).union(bump)
        for corner, ways, ys in (((x_root, dz + r_boss), ((-1, 0), (0, 1)), arm_y),
                                 ((x_bracket, dz - r_boss), ((-1, 0), (0, -1)), arm_y),
                                 ((x_root, pz), ((-1, 0), (0, -1)), L.pawl_y),
                                 ((x_root, pz + m.pawl_t), ((-1, 0), (0, 1)), L.pawl_y)):
            yoke = yoke.union(self._xz_prism(corner_fill(corner, *ways, m.root_r), *ys))
        return self._to_gear_side(yoke.cut(cyl_y((m.axle_d + m.bore_clear) / 2, pin_y0 - 1, pin_y1, dx, dz)))

    def lip_stop(self) -> cq.Workplane:
        """Rewind stop for the cassette: a bar under the lip's outer face.

        The shell rides on its own spool (the rewind fork and the pocket for
        the long spool end), so it needs no other radial support, but it must
        not turn with the film. During advance the film drags the lip
        anticlockwise (seen from -Y) against the +X end plate's core. During
        rewind the lip turns the other way, onto this bar: ``lip_bar_w``
        thick, square to the lip and ``lip_gap`` from the largest cassette's,
        beside it, so the cassette's way in stays clear; its top is a 45
        degree slope so it prints rear-down. It spans the lip's length and
        reaches the yoke's arm at -Y and the hinge-side wall at +Y."""
        L, m = self.L, self.p.mech
        c = L.cassette()
        near, far = c.r + m.lip_gap, c.r + m.lip_gap + m.lip_bar_w
        # the bar along the middle of the lip's outer face, reaching the shortest too
        a0, a1 = 0.35 * c.lip_end, 0.75 * c.lip_end
        p = [L.lip_point(out, along) for out, along in ((near, a0), (near, a1), (far, a1), (far, a0))]
        # its top (outer end) cut to a 45 degree slope through the corner
        # nearest the lip, falling outwards: it prints rear-down
        x0, z0 = p[0]
        below = Polygon([(x0 - 50, z0 - 50), (x0 + 50, z0 + 50), (x0 + 50, z0 - 200), (x0 - 50, z0 - 200)])
        bar = Polygon(p).intersection(below)
        y_lo = -(L.gear_y0 - m.clearance) if L.gear_side < 0 else -L.bracket_y1
        y_hi = L.wall_outer_y(+1, L.rear_z) - m.wall + 0.1
        return self._xz_prism(bar, y_lo, y_hi)

    # ---- dummies (not printed) ----------------------------------------------------
    def dummy_cassette(self, size: str = "largest") -> cq.Workplane:
        """The "largest" 135 cassette that ISO 1007 allows, or the "smallest",
        as an obstacle (not printed): its shell with the lip, the long spool
        end at +Y, and in the flat end the hole and bar for the rewind fork
        (the bar as near that end as it may be)."""
        L, f = self.L, self.p.film
        (cx, cz), c = L.cassette_c, L.cassette(size)
        shell = cyl_y(c.r, c.flat_end_y, c.long_end_y, cx, cz).union(
            cyl_y(f.spindle_r, c.long_end_y, f.spindle_y, cx, cz)).union(
            self._xz_prism(Polygon(L.lip_polygon(size)), -f.lip_half_len, f.lip_half_len))
        hole = cyl_y(f.spool_hole_r, c.flat_end_y - 1, -f.spool_hole_y, cx, cz)
        bar = box(cx - f.spool_bar_t / 2, cx + f.spool_bar_t / 2, -f.spool_bar_y, -f.spool_hole_y, cz - 90, cz + 90)
        return shell.cut(hole.cut(bar))

    def dummy_takeup_roll(self) -> cq.Workplane:
        """A full roll of film on the take-up core (obstacle)."""
        tx, tz = self.L.takeup_c
        half = self.p.film.width / 2
        return cyl_y(self.L.takeup_full_r, -half, half, tx, tz)

    def dummy_dark_slide(self) -> cq.Workplane:
        """The dark slide's handle outside the rim at the +X end, and the way
        that the raised strip along its edge takes when the slide is pulled
        out (as far as ``SLIDE_PULL``)."""
        s = self.p.shell
        half, z0 = s.dark_slide_half_y, s.end_rest_z
        handle = box(s.slide_rim_out_x, s.dark_slide_strip_x, -half, half, z0, s.dark_slide_in_z)
        return handle.union(box(s.dark_slide_strip_x, s.original_overall_x / 2 + SLIDE_PULL, -half, half,
                                z0, s.dark_slide_top_z))

    def dummy_latches(self) -> cq.Workplane:
        """Room for the two latches that hold the door shut, on the frame's
        side opposite the hinge, and for the fingertips that push their pads
        (``LATCH_FINGER``). The knobs stand right behind them. They stay on
        the frame when the door opens, so they never swing past the knobs."""
        s, side = self.p.shell, -self.p.shell.hinge_side
        y_door, y_pad = abs(self.L.door_out_y), s.latch_out_y + LATCH_FINGER
        d = box(s.latch_in_x, s.latch_out_x + LATCH_FINGER, side * y_door, side * y_pad,
                0, s.latch_top_z + LATCH_FINGER)
        return d.union(d.mirror("YZ"))

    @functools.cache  # noqa: B019 - one Insert per Params; the cache is the point
    def dummy_shell(self, lip_out: float = 0.0, lip_in: float = 0.0, least: bool = False) -> cq.Workplane:
        """The back as one obstacle solid: its frame (``dummy_frame``) and the
        door: its traced outside, its tunnel, and its end lips, which continue
        the frame's end walls. ``lip_out`` and ``lip_in`` move those lips'
        edges (``door_section``). ``least`` draws the frame as small as it
        may be, and the door's ends as an end photo shows them low at the
        sides: they begin at ``Shell.cover_end_latch_z`` and
        ``cover_end_hinge_z`` (below that the back is open beside its end
        walls' corners), and from there up to where the traced lip is widest
        their edges are at ``cover_lip_latch_y`` and ``cover_lip_hinge_y``."""
        s = self.p.shell
        behind, _ = self.door_wall_section()
        free = yz_prism(list(behind.exterior.coords)[:-1], -s.wall_x, s.wall_x)
        inside = list(self.door_section(lip_out, lip_in)[0].exterior.coords)[:-1]
        for sg in (-1, 1):
            free = free.union(yz_prism(inside, sg * (s.wall_x - 0.01), sg * (s.cover_end_x + 1)))
        outer = Polygon(self.L.door_profile("cover_outer"))
        z_first = outer.bounds[1]
        outer = outer.union(rect(outer.bounds[0], s.cover_rim_z, outer.bounds[2], z_first + 0.01))
        cover = yz_prism(list(outer.exterior.coords)[:-1], -s.cover_end_x, s.cover_end_x).cut(free)
        if least:
            _, z_wide = max(self._door_trace(0.0).exterior.coords)
            open_low = unary_union([rect(-60, 0, 0, s.cover_end_latch_z), rect(0, 0, 60, s.cover_end_hinge_z),
                                    rect(s.cover_lip_latch_y, 0, s.cover_lip_hinge_y, z_wide)])
            for sg in (-1, 1):
                cover = cover.cut(yz_solid(open_low, sg * s.wall_x, sg * (s.cover_end_x + 1)))
        return self.dummy_frame(least).union(cover)

    def dummy_frame(self, least: bool = False) -> cq.Workplane:
        """The back's frame without the door: the film side the insert stands
        on. Where readings leave a choice it is as large as it may be, so that
        nothing meets it; or, with ``least``, as small as it may be, for what
        counts on it: shutting out the light and holding the insert.

        Inside the end walls (``Layout.end_wall``) there are the rails A and
        B, the film rollers beside the window (ASSUMED: no higher than rail
        B, nor the small plates that hold their ends: 120 film runs over them),
        the M3 strips, the long walls and the rounded corners between them
        (``Layout.frame_room``), with the walls' thicker ends and the floor
        between those (``Layout.frame_end_walls``). Those ends stop short of
        the end walls (``Shell.frame_end_out_x``), which leaves four open
        corners; as large as it may be, the frame has them filled. Outside the
        end walls: ``_frame_outside``."""
        L, s = self.L, self.p.shell
        lo, hi = L.frame_y
        z_base, x_wall = s.end_rest_z - FRAME_DEPTH, s.wall_x + s.end_wall_t
        x_ends = s.frame_end_out_x if least else x_wall
        r = cq.Workplane("XY")
        for centre, width, half_len, top in (
                (s.inner_rail_x, s.inner_rail_w, s.inner_rail_half_len, 0.0),
                (s.outer_rail_x, s.outer_rail_w, s.outer_rail_half_len, s.outer_rail_step)):
            for x in L.off_rails(centre):
                r = r.union(box(x - width / 2, x + width / 2, -half_len, half_len, -1.0, top))
        window = rect(-s.aperture_half_y, -90, s.aperture_half_y, 90)
        walls = zip((lo - FRAME_WALL_T, 0), (0, hi + FRAME_WALL_T), L.frame_wall_top_z, strict=True)
        for y0, y1, z1 in walls:                                                    # strips, corners, long walls
            section = rect(y0, z_base, y1, z1).difference(L.frame_room).difference(window)
            r = r.union(yz_prism(ring_points(section), -x_ends, x_ends))
        floor = rect(lo - FRAME_WALL_T, z_base, hi + FRAME_WALL_T, s.frame_end_floor_z + 0.01).difference(
            window.buffer(s.film_roller_d, join_style="mitre"))
        for sg in (-1, 1):
            r = r.union(yz_solid(floor, sg * s.frame_end_x, sg * x_wall))
            r = r.union(yz_solid(L.frame_end_walls, sg * s.frame_end_x, sg * x_ends))
            r = r.union(yz_solid(L.end_wall(sg, least), sg * s.wall_x, sg * x_wall))
            y0, y1 = sorted((sg * s.aperture_half_y, sg * (s.aperture_half_y + s.film_roller_d)))
            r = r.union(box(*L.off_rails(s.film_roller_half_x), y0, y1, z_base, s.outer_rail_step))
            if least:
                r = r.union(self._frame_corners(sg))
        return r.union(self._frame_outside(+1, least)).union(self._frame_outside(-1, least))

    def _frame_corners(self, end: int) -> cq.Workplane:
        """What shuts the frame's two open corners at the ``end`` +1 or -1
        towards the outside: a rib as high as the end wall's corners, and on
        it, as far as the door, the back's own foam, which ends a little short
        of the end wall's outer face (``Shell.corner_foam_x``)."""
        s, (lo, hi) = self.p.shell, self.L.frame_end_y
        sides = unary_union([rect(-FRAME_HALF_Y, s.end_rest_z - FRAME_DEPTH, lo - s.corner_room, 90),
                             rect(hi + s.corner_room, s.end_rest_z - FRAME_DEPTH, FRAME_HALF_Y, 90)])
        rib = sides.intersection(rect(-90, -90, 90, s.end_wall_corner_z))
        foam = sides.intersection(rect(-90, s.end_wall_corner_z, 90, s.cover_rim_z + 0.01))
        x0 = end * s.frame_end_out_x
        return yz_solid(rib, x0, end * (s.wall_x + 0.01)).union(yz_solid(foam, x0, end * s.corner_foam_x))

    def _frame_outside(self, end: int, least: bool) -> cq.Workplane:
        """The frame outside its end wall at the ``end`` +1 or -1: the floor
        that the end plate's seat stands on (M2) and what comes after it.

        * +X: the leaf spring that holds the dark slide's pin, and a rim;
        * -X: a rim with a post against it, the sloping wall on the latches'
          side, and three marks.

        Beside the recess that the original's front step goes into the frame
        may be solid up to the original's flat front edge, at +X as far as the
        dark slide's handle."""
        L, s = self.L, self.p.shell
        half, z_base, x_wall = FRAME_HALF_Y, s.end_rest_z - FRAME_DEPTH, s.wall_x + s.end_wall_t
        if end > 0:
            r = (box(x_wall, s.leaf_x, -half, half, z_base, s.end_rest_z)
                 .union(box(s.leaf_x, s.slide_rim_x, -half, half, z_base, s.leaf_top_z))
                 .union(box(s.slide_rim_x, s.slide_rim_out_x, -half, half, z_base, s.slide_rim_z)))
        else:
            rim, radius = s.floor_out_x + FRAME_RIM_T, s.end_post_d / 2
            slope = self._xz_prism(self._end_slope().intersection(rect(x_wall, z_base, rim, 90)),
                                   s.slope_y - FRAME_RIM_T / 2, s.slope_y)
            r = (box(x_wall, s.floor_out_x, -half, half, z_base, s.end_rest_z)
                 .union(box(s.floor_out_x, rim, -half, half, z_base, s.end_post_z)).union(slope)
                 .union(cyl_z(radius, z_base, s.end_post_z, s.end_post_x, s.end_post_y))
                 .union(box(s.end_post_x, rim, s.end_post_y - radius, s.end_post_y + radius, z_base, s.end_post_z)))
            for y in self._floor_marks_y():
                r = r.union(cyl_z(s.floor_mark_r, z_base, s.end_rest_z + s.floor_mark_h, s.floor_mark_x, y))
        if not least:
            x_out = s.slide_rim_out_x if end > 0 else s.original_overall_x / 2
            for y0, y1 in ((-half, L.end_recess_y[0]), (L.end_recess_y[1], half)):
                r = r.union(box(x_wall, x_out, y0, y1, z_base, s.end_rest_z + s.end_step_h))
        return r if end > 0 else r.mirror("YZ")

    def dummy_hinge_space(self) -> cq.Workplane:
        """The room inside the back that is kept free for the door's hinge
        (+Y): past ``Layout.hinge_line_y`` along the door, past
        ``Shell.hinge_end_y`` near its ends. Anything there may stop the door
        from closing, as the v1 print's side wall did.

        Not part of it: the two corners beside the end walls, inside the
        thicker ends of the frame's long wall and below their tops. The door
        is hinged outside that wall, nothing of the back stands there (end
        photo), and the tabs against that wall do (``frame_stops``)."""
        s, L, m = self.p.shell, self.L, self.p.mech
        hx, z0, z1 = s.hinge_free_half_x, s.end_rest_z, s.cover_floor_z + 3
        room = box(-hx, hx, L.hinge_line_y, 45, z0, z1)
        for sg in (-1, 1):
            room = room.union(box(sg * hx, sg * s.wall_x, s.hinge_end_y, 45, z0, z1))
        room = room.cut(self.dummy_shell())
        for sg in (-1, 1):
            room = room.cut(box(sg * (m.stop_in_x - m.clearance), sg * s.wall_x, 0, L.frame_end_y[1], -10,
                                s.frame_end_top_z))
        return room

    def _door_trace(self, offset: float) -> Polygon:
        """The traced inside of the door's open end grown by ``offset``,
        continued straight down to the door's rim (the trace starts just
        above it).

        On the latches' side (-Y) it goes straight down from where it is
        widest. What the tracing shows below that is the end of the frame's
        wall, which stands in front of the lip there and does not swing with
        the door; the lip's own edge is further out
        (``Shell.cover_lip_latch_y``, both end photos). On the hinge's side
        the tracing shows that wall too. It may stay: there the door swings
        away from the insert."""
        s = self.p.shell
        trace = self.L.door_profile("cover_inner", offset)
        z_first = min(z for _, z in trace)
        ys = [y for y, z in trace if abs(z - z_first) < 1e-9]
        y_wide, z_wide = min(trace)
        return unary_union([Polygon(trace), rect(min(ys), s.cover_rim_z, max(ys), z_first + 0.01),
                            rect(y_wide, s.cover_rim_z, 0, z_wide)])

    def door_section(self, lip_out: float = 0.0, lip_in: float = 0.0) -> tuple[Polygon, Polygon]:
        """(inside, lip): the door's open end in (y, z), closed.

        Inside is the opening the end lip leaves: the traced inside of the
        open end (the tracing follows the lip's inner edge). The lip, the
        door's 0.7 end wall above the frame's (``end_wall_t``, from
        ``wall_x`` to ``cover_end_x``), reaches from there out to the door's
        inside further along (``door_wall_section``).

        The lip's edge can be moved to where the readings leave it: out all
        round, up to the door's inside, by ``lip_out``
        (``Shell.cover_lip_out``), or by ``lip_in`` straight towards the film
        (``Shell.cover_lip_in``).
        """
        behind, _ = self.door_wall_section()
        inside = self._door_trace(lip_out)
        if lip_out:
            inside = inside.intersection(behind)
        if lip_in:
            inside = inside.intersection(affinity.translate(inside, 0, -lip_in))
        return inside, _areas(behind.difference(inside))

    def door_wall_section(self) -> tuple[Polygon, Polygon]:
        """(behind, sheet): the door's inside just behind its end lip (the
        tunnel, or the traced opening where that is wider) and the
        ``cover_t`` sheet around it, above the rim."""
        s = self.p.shell
        behind = Polygon(self.tunnel_mid_polygon(0.0)).union(self._door_trace(0.0))
        sheet = behind.buffer(s.cover_t, join_style="mitre").difference(behind)
        return behind, _areas(sheet.intersection(rect(-60, s.cover_rim_z, 60, 60)))

    @property
    def hinge_axis(self) -> tuple[float, float]:
        """(y, z) of the door's hinge."""
        s = self.p.shell
        return (s.cover_centre_y + s.hinge_side * s.hinge_y, s.hinge_z)

    def door_swing(self, section: Polygon, step_deg: float) -> dict[float, Polygon]:
        """A section of the door at every angle it is open, from closed to
        ``SWING_MAX_DEG``, about ``step_deg`` apart."""
        n = math.ceil(SWING_MAX_DEG / step_deg)
        # turning about +X (anticlockwise in y-z) by a negative angle lifts
        # the side away from a +Y hinge
        return {a: affinity.rotate(section, -self.p.shell.hinge_side * a, origin=self.hinge_axis)
                for a in (i * SWING_MAX_DEG / n for i in range(n + 1))}

    def swing_step_deg(self, sheet: Polygon) -> float:
        """Angle step that moves the sheet's farthest point by 0.8 of its
        thickness, so no contact slips between two steps."""
        reach = max(math.dist(q, self.hinge_axis) for g in getattr(sheet, "geoms", [sheet]) for q in g.exterior.coords)
        return math.degrees(0.8 * self.p.shell.cover_t / reach)

    def _swing_clear(self, inside: Polygon, sheet: Polygon, gap: float) -> list[tuple[float, float]]:
        """(y, z) polygon: ``inside`` less everywhere ``sheet`` passes while
        the door swings open, less ``gap``. Something this shape cannot hook
        under an inward step of the door, as a plain offset of the inside
        would at its corners."""
        swept = unary_union(list(self.door_swing(sheet, self.swing_step_deg(sheet)).values()))
        clear = inside.difference(swept).buffer(-gap, join_style="mitre")
        if clear.geom_type == "MultiPolygon":
            clear = max(clear.geoms, key=lambda g: g.area)
        clear = clear.simplify(PROFILE_TOL)
        return [(float(y), float(z)) for y, z in list(clear.exterior.coords)[:-1]]

    @functools.cache  # noqa: B019 - one Insert per Params; the cache is the point
    def swing_clear_inside(self, gap: float) -> list[tuple[float, float]]:
        """What may sit in the door's end opening, in the slot's X range:
        clear of the lip, as far in as that may be (``Shell.cover_lip_in``),
        and the sheet (``_swing_clear``). The end plates' core has this shape
        above the frame's end wall, and the caps' groove its floor."""
        inside, lip = self.door_section(lip_in=self.p.shell.cover_lip_in)
        _, sheet = self.door_wall_section()
        return self._swing_clear(inside, _areas(lip.union(sheet)), gap)

    @functools.cache  # noqa: B019 - one Insert per Params; the cache is the point
    def swing_clear_behind(self, gap: float) -> list[tuple[float, float]]:
        """What may sit inside the door just behind its end lip: clear of
        the sheet (``_swing_clear``). Bounds the end plates' inner flange."""
        behind, sheet = self.door_wall_section()
        return self._swing_clear(behind, sheet, gap)

    def door_zones(self) -> dict[str, tuple[float, float, Polygon]]:
        """The door as prisms along X: (|x| from, |x| to, (y, z) section) for
        its tunnel and its end lips, those as far in as they may be; each
        section is the traced outside less what the door leaves inside (the
        tunnel; the end opening)."""
        s = self.p.shell
        outer = Polygon(self.L.door_profile("cover_outer"))
        outer = outer.union(rect(outer.bounds[0], s.cover_rim_z, outer.bounds[2], outer.bounds[1] + 0.01))
        behind, _ = self.door_wall_section()
        inside, _ = self.door_section(lip_in=s.cover_lip_in)
        return {"tunnel": (0.0, s.wall_x, _areas(outer.difference(behind))),
                "end lip": (s.wall_x, s.cover_end_x, _areas(outer.difference(inside)))}

    def door_end(self) -> cq.Workplane:
        """The door's ends, closed: the end lip, and the sheet from just
        inside the end plates' flange."""
        s, L = self.p.shell, self.L
        _, lip = self.door_section()
        _, sheet = self.door_wall_section()
        end = yz_prism(list(sheet.exterior.coords)[:-1], L.end_inner_x - 1.0, s.cover_end_x)
        for g in getattr(lip, "geoms", [lip]):
            if g.area > 0.01:
                end = end.union(yz_prism(list(g.exterior.coords)[:-1], s.wall_x, s.cover_end_x))
        return end.union(end.mirror("YZ"))

    def tunnel_mid_polygon(self, inset: float) -> list[tuple[float, float]]:
        """(y, z) interior of the cover tunnel away from its open ends, from the rim."""
        s, L = self.p.shell, self.L
        yc, z0, z1 = s.cover_centre_y, s.cover_rim_z, s.cover_floor_z
        h0, h1 = L.side_wall_y(z0) - inset, L.side_wall_y(z1) - inset
        return [(yc - h0, z0), (yc - h1, z1 - inset), (yc + h1, z1 - inset), (yc + h0, z0)]

    # ---- collections ---------------------------------------------------------------
    def part_builders(self) -> dict[str, Callable[[], cq.Workplane]]:
        """Every printed part by STL name, as a builder, so one part can be
        built on its own (the drawings record which parameters each reads)."""
        return {
            "body": self.body,
            "pressure_plate": self.pressure_plate,
            "pano_rail": self.pano_rail,
            "bow_spring": self.bow_spring,
            "plate_carrier": self.plate_carrier,
            "plate_retainer": self.plate_retainer,
            "capstan_roller": lambda: self.roller(-1),
            "capstan_gear": self.capstan_gear,
            "idler_roller": lambda: self.roller(+1),
            "detent_wheel": self.detent_wheel,
            "takeup_spool": self.takeup_spool,
            "knob_advance": lambda: self.knob("advance"),
            "rewind_fork": self.rewind_fork,
            "knob_rewind": lambda: self.knob("rewind"),
            "cap_cassette": lambda: self.cap(+1),
            "cap_takeup": lambda: self.cap(-1),
        }

    def printed_parts(self) -> dict[str, cq.Workplane]:
        """Every printed part by STL name, built, in assembly position."""
        return {name: build() for name, build in self.part_builders().items()}

    def assembled_parts(self) -> dict[str, cq.Workplane]:
        """``printed_parts`` as they sit in the assembly (``in_place``): the
        whole assembly."""
        return self.in_place(self.printed_parts())

    def in_place(self, parts: dict[str, cq.Workplane]) -> dict[str, cq.Workplane]:
        """Printed parts as they sit in the assembly: the bow springs bent in
        place (printed flat), and the extra copies of parts used more than
        once (``PRINT_COPIES``) where they go."""
        placed = {**parts, "bow_spring": self.bow_spring_installed(+1)}
        return {**placed, **copies_in_place(placed)}

    def rods(self) -> list[Rod]:
        """The steel rods, with where each one is glued: three Ø2 axles and
        the two knobs' Ø4 shafts."""
        L, m = self.L, self.p.mech
        (rx, rz), (kx, kz), (dx, dz) = L.roller_c, L.capstan_c, L.detent_c
        g = L.gear_side
        return [
            Rod("A", "idler roller", m.axle_d, rx, rz, -L.bracket_y1, L.bracket_y1, "one bracket"),
            Rod("B", "capstan sprocket", m.axle_d, kx, kz, -g * L.bracket_y1, g * (L.capstan_bore_y - ROD_B_SHORT),
                "the bracket without the hub"),
            Rod("C", "detent wheel", m.axle_d, dx, dz, g * L.detent_pin_y[0], g * L.detent_pin_y[1],
                "the arm on the film side"),
            Rod("D", "advance knob and take-up spool", m.shaft_d, *L.takeup_c, L.knob_socket_y,
                L.takeup_wall_y + m.takeup_bearing - m.axial_gap, "the knob and the spool"),
            Rod("E", "rewind knob and fork", m.shaft_d, *L.cassette_c, L.knob_socket_y, L.fork_y[1],
                "the knob and the fork"),
        ]

    def hardware(self) -> dict[str, cq.Workplane]:
        """The steel rods as solids, named rod_A to rod_E."""
        return {f"rod_{r.key}": r.solid() for r in self.rods()}

    def dummy_door_springs(self) -> cq.Workplane:
        """The door's two leaf springs, the door shut, pressed in by the caps'
        lids: a flat top on each lid, and from there down to the door's
        floor at both ends."""
        L, s = self.L, self.p.shell
        z0, z1, t = L.lid_pad_z, s.cover_floor_z, s.door_spring_t
        y0, y1 = s.door_spring_top / 2, s.door_spring_len / 2
        side = [(-y1, z1 - t), (-y0, z0), (y0, z0), (y1, z1 - t)]
        strip = yz_prism([*side, *((y, z + t) for y, z in reversed(side))], s.door_spring_in_x, s.door_spring_out_x)
        return strip.union(strip.mirror("YZ"))

    def dummy_tooth_sweep(self) -> cq.Workplane:
        """Annulus swept by the sprocket teeth in both perforation rows."""
        L, f, m = self.L, self.p.film, self.p.mech
        cx, cz = L.capstan_c
        ring = cq.Workplane("XY")
        for row in (-1, 1):
            y0 = row * f.perf_row_y - m.tooth_wy / 2
            ring = ring.union(cyl_y(L.sprocket_tip_r, y0, y0 + m.tooth_wy, cx, cz)
                              .cut(cyl_y(L.sprocket_rhub + 0.05, y0 - 1, y0 + m.tooth_wy + 1, cx, cz)))
        return ring

    def dummies(self) -> dict[str, cq.Workplane]:
        """Obstacles that are not printed: cassette, full take-up roll, shell
        and cover (its end lips as far in as they may be), the door's leaf
        springs, the hinge's room, the dark slide's handle, the latches, and
        the volume the sprocket teeth sweep."""
        return {
            "DUMMY_tooth_sweep": self.dummy_tooth_sweep(),
            "DUMMY_cassette": self.dummy_cassette(),
            "DUMMY_takeup_full": self.dummy_takeup_roll(),
            "DUMMY_shell_cover": self.dummy_shell(lip_in=self.p.shell.cover_lip_in),
            "DUMMY_door_springs": self.dummy_door_springs(),
            "DUMMY_hinge_space": self.dummy_hinge_space(),
            "DUMMY_dark_slide": self.dummy_dark_slide(),
            "DUMMY_latches": self.dummy_latches(),
        }


# --------------------------------------------------------------------------- #
# Parameter bookkeeping: names, meanings and who reads what
# --------------------------------------------------------------------------- #

PARAM_GROUPS = {"shell": "Shell: measured (measurements.md)",
                "film": "Film and cassette: ISO 1007",
                "mech": "Mech: design choices"}
UNITS: dict[str, str] = {}   # exceptions; otherwise: int = count, *_deg = deg, float = mm


class ParamRecorder:
    """Stands in for ``Params`` and notes every parameter read through it,
    as "group.name" (e.g. "mech.shaft_d"). Building a part with it shows
    exactly which parameters set that part's shape or position."""

    def __init__(self, target, used: set[str], group: str = ""):
        """Wrap ``target`` (Params, or one group of it, named ``group``);
        names read are added to ``used``."""
        object.__setattr__(self, "_target", target)
        object.__setattr__(self, "_used", used)
        object.__setattr__(self, "_group", group)

    def __getattr__(self, name: str):
        """A group comes back wrapped; a parameter is noted and returned. A
        number that a group derives from its parameters (a property, like
        ``Shell.cover_floor_z``) is worked out through the recorder: noted are
        the parameters behind it."""
        derived = getattr(type(self._target), name, None)
        if isinstance(derived, property):
            return derived.fget(self)
        value = getattr(self._target, name)
        if not self._group:                                  # Params -> a recording group
            return ParamRecorder(value, self._used, name)
        self._used.add(f"{self._group}.{name}")
        return value

    def __setattr__(self, name: str, value) -> None:
        """Parameters are frozen; so is their recorder."""
        raise AttributeError("parameters are read-only")


def recorded(p: Params, build: Callable[[Insert], T]) -> tuple[T, set[str]]:
    """Run ``build`` on a fresh Insert for ``p``; return its result and the
    names of the parameters it read."""
    used: set[str] = set()
    return build(Insert(ParamRecorder(p, used))), used


@dataclass(frozen=True)
class ParamDoc:
    """One parameter as written in this file."""

    name: str                  # "group.field", e.g. "mech.shaft_d"
    value: float | int
    unit: str                  # "mm", "deg", "modules", or "" for a count
    meaning: str               # the comment beside the field
    section: str               # PARAM_GROUPS title, or the Mech section comment


def parameter_docs(p: Params = V1) -> list[ParamDoc]:
    """Every parameter with its value, unit and meaning, in source order.
    The meaning is the comment beside the field, or its first line if it goes
    on below, and the section is the nearest ``# title ---`` line above it, so
    the drawings and the report use this file's own words."""
    field_line = re.compile(r"^\s+(\w+)\s*:[^=]+=[^#]+?(?:#\s*(.*))?$")
    section_line = re.compile(r"^\s+#\s*([a-z][a-z ]*?)\s*(?:\(.*\))?\s*-{3,}\s*$")
    docs = []
    for group, title in PARAM_GROUPS.items():
        obj = getattr(p, group)
        meaning, section, current = {}, {}, title
        for line in inspect.getsource(type(obj)).splitlines():
            if m := section_line.match(line):
                current = f"{title}, {m.group(1)}"
            elif m := field_line.match(line):
                meaning[m.group(1)], section[m.group(1)] = (m.group(2) or "").strip(), current
        for fld in dataclasses.fields(obj):
            v = getattr(obj, fld.name)
            name = f"{group}.{fld.name}"
            unit = UNITS.get(name, "" if isinstance(v, int) else "deg" if fld.name.endswith("_deg") else "mm")
            docs.append(ParamDoc(name, v, unit, meaning[fld.name], section[fld.name]))
    return docs


def nudged(p: Params, name: str, delta: float) -> Params:
    """``p`` with one parameter ("group.field") changed by ``delta``."""
    group, fld = name.split(".")
    values = getattr(p, group)
    return dataclasses.replace(p, **{group: dataclasses.replace(values, **{fld: getattr(values, fld) + delta})})


@dataclass(frozen=True)
class Effect:
    """Where one parameter acts on one part (see ``parameter_effect``)."""

    kind: str          # "regions": acts at ``regions``; "position": only moves the part; "none"
    regions: tuple = ()  # ((centre x, y, z), (xmin, ymin, zmin, xmax, ymax, zmax)), largest first
    size: float = 0.0    # mm3 of the part that come or go with one small step of the parameter


def _face_key(face: cq.Face) -> tuple:
    """A face's type, area and centre, rounded: equal keys = unchanged face.
    The model's numbers often end in half a digit, where noise in the last
    bits decides which way they round: they are first moved off that edge."""
    def rounded(value: float, digits: int) -> float:
        """``value`` to so many digits, 0.137 of the last one up first."""
        return round(value + 0.137 * 10 ** -digits, digits)

    return (face.geomType(), rounded(face.Area(), 3), *(rounded(c, 2) for c in face.Center().toTuple()))


def _face_keys(shape: cq.Shape) -> list[tuple]:
    """Sorted face keys of a shape: equal lists = same faces."""
    return sorted(_face_key(f) for f in shape.Faces())


def _movement(base: cq.Shape, other: cq.Shape) -> cq.Vector:
    """How far ``base`` moved as a whole to become ``other``: along each axis
    as far as most of its faces went, provided that all went that way (where
    one stays or goes back, the part has grown). Faces are recognised by type
    and area; equal ones that went equally far, as a gear's teeth, count once."""
    was, now = defaultdict(list), defaultdict(list)     # type and area -> centres of the faces like that
    for shape, centres in ((base, was), (other, now)):
        for f in shape.Faces():
            centres[_face_key(f)[:2]].append(f.Center())
    went = [(kind, (b - a).toTuple()) for kind in was if len(was[kind]) == len(now[kind])
            for a, b in zip(was[kind], now[kind], strict=True)]
    move = []
    for axis in range(3):
        ways = {(kind, round(way[axis], 6)): way[axis] for kind, way in went}
        votes = Counter(way for _, way in ways)
        most = max(votes, key=votes.__getitem__, default=0.0)
        together = min(votes, default=0.0) > 0 or max(votes, default=0.0) < 0
        moved = together and 2 * votes[most] > len(ways)
        move.append(next(exact for (_, way), exact in ways.items() if way == most) if moved else 0.0)
    return cq.Vector(*move)


def _middle(region: cq.Solid) -> cq.Vector:
    """A point to show a region by: its centre or, if that is not in its
    material (a ring), the middle of the material straight behind it (+Z)."""
    c = region.Center()
    if region.isInside(c):
        return c
    behind = cq.Edge.makeLine(c, cq.Vector(c.x, c.y, region.BoundingBox().zmax + 1.0))
    return min((e.Center() for e in region.intersect(behind).Edges()), key=lambda q: q.z, default=c)


def _solid_regions(base: cq.Shape, other: cq.Shape) -> list[tuple[cq.Vector, tuple, float]] | None:
    """Where two shapes differ, exactly: the solids of base - other and
    other - base, as (``_middle``, bounding box, volume). None if that
    leaves most of ``base``: a part and its nudged copy have most of
    themselves in common, so OpenCASCADE has then failed to see it."""
    gone, new = base.cut(other), other.cut(base)
    if gone.Volume() > 0.5 * base.Volume():
        return None
    return [(_middle(r), _bbox_tuple(r), r.Volume()) for r in gone.Solids() + new.Solids() if r.Volume() > 1e-4]


def _union_box(boxes: list[tuple[float, ...]]) -> tuple[float, ...] | None:
    """Bounding box around several (xmin, ymin, zmin, xmax, ymax, zmax) boxes."""
    if not boxes:
        return None
    return tuple(min(b[i] for b in boxes) for i in range(3)) + tuple(max(b[i] for b in boxes) for i in range(3, 6))


def _face_regions(base: cq.Shape, other: cq.Shape, gap: float = 5.0) -> list[tuple[cq.Vector, tuple, float]]:
    """Where two shapes differ, from their faces alone (far cheaper than
    booleans on lofted gear teeth). Faces of either shape without an equal
    in the other are grouped while their centres are within ``gap``.

    Per group: if its bounding box moved on some sides (a face lengthened
    or shifted), the region is the most-moved side and its size the volume
    swept (side area x shift), as a boolean would give. Otherwise (teeth
    reshaped in place) it is the group's area-weighted centre, ranked by
    area but below any group that moved. Returns (centre, box, size).
    """
    keys_base, keys_other = set(_face_keys(base)), set(_face_keys(other))
    changed = ([(fc, 0) for fc in base.Faces() if _face_key(fc) not in keys_other]
               + [(fc, 1) for fc in other.Faces() if _face_key(fc) not in keys_base])
    groups: list[list[tuple[cq.Face, int, cq.Vector]]] = []
    for fc, origin in changed:
        c = fc.Center()
        near = [g for g in groups if any((c - gc).Length < gap for _, _, gc in g)]
        far = [g for g in groups if all(g is not n for n in near)]
        groups = [*far, [(fc, origin, c), *itertools.chain.from_iterable(near)]]
    out = []
    for g in groups:
        before, after = (_union_box([_bbox_tuple(fc) for fc, o, _ in g if o == k]) for k in (0, 1))
        box = _union_box([b for b in (before, after) if b])
        area = sum(fc.Area() for fc, _, _ in g)
        centre = sum((c.multiply(fc.Area()) for fc, _, c in g), cq.Vector()).multiply(1 / area)
        size, best = 1e-6 * area, 0.0
        if before and after:
            for i in range(6):
                shift = abs(before[i] - after[i])
                if shift < 1e-6:
                    continue
                a, b = (k for k in range(3) if k != i % 3)
                swept = (box[a + 3] - box[a]) * (box[b + 3] - box[b]) * shift
                size += swept
                if swept > best:
                    best = swept
                    mid = [(box[k] + box[k + 3]) / 2 for k in range(3)]
                    mid[i % 3] = (before[i] + after[i]) / 2
                    centre = cq.Vector(*mid)
        out.append((centre, box, size))
    return out


def parameter_effect(p: Params, name: str, build: Callable[[Insert], cq.Workplane], base: cq.Shape,
                     max_regions: int = 2) -> Effect:
    """Where parameter ``name`` acts on the part that ``build`` makes.

    The part is rebuilt with only that parameter nudged (0.1 mm, 1 degree,
    or the smallest count step the model accepts) and compared with
    ``base``, the part as built, after moving it back if it moved as a whole
    (``_movement``). If nothing differs then, the parameter only positions
    the part ("position"). Otherwise the regions that differ are where it
    acts: exact solid differences, or the changed faces, where those fail and
    for parts with lofted (B-spline) faces, which take solid differences far
    longer. The largest region is kept, plus up to ``max_regions - 1`` more
    that are at least a quarter of its size and 10 mm away (e.g. both knob
    bearings for the bore size).
    """
    group, fld = name.split(".")
    value = getattr(getattr(p, group), fld)
    steps = (1, 2, 4, -1) if isinstance(value, int) else (1.0, -1.0) if fld.endswith("_deg") else (0.1, -0.1)
    exact = all(fc.geomType() != "BSPLINE" for fc in base.Faces())
    base_keys = _face_keys(base)
    for step in steps:
        try:
            other = build(Insert(nudged(p, name, step))).val()
        except Exception:                   # the model rejects this value (e.g. teeth that no longer divide)
            continue
        if _face_keys(other) == base_keys:  # no change at this value: try the other direction
            continue
        other = other.translate(-_movement(base, other))
        if _face_keys(other) == base_keys:
            return Effect("position")
        regions = _solid_regions(base, other) if exact else None
        if regions is None:
            regions = _face_regions(base, other)
        if regions:
            break
    else:
        return Effect("none")
    regions.sort(key=lambda r: -r[2])
    kept: list[tuple[cq.Vector, tuple, float]] = []
    for r in regions:
        if len(kept) == max_regions or r[2] < 0.25 * regions[0][2]:
            break
        if all((r[0] - k[0]).Length >= 10 for k in kept):
            kept.append(r)
    return Effect("regions", tuple((c.toTuple(), box) for c, box, _ in kept), sum(size for *_, size in regions))


def _bbox_tuple(shape: cq.Shape) -> tuple[float, ...]:
    """Bounding box as (xmin, ymin, zmin, xmax, ymax, zmax)."""
    b = shape.BoundingBox()
    return (b.xmin, b.ymin, b.zmin, b.xmax, b.ymax, b.zmax)


# --------------------------------------------------------------------------- #
# Checks and export
# --------------------------------------------------------------------------- #

MESH_MAX_MM3 = 0.1   # phased gear pairs: only tooth-tip slivers may overlap
PAWL_MAX_MM3 = 0.5   # the pawl bump's preload into the detent disc; more means the wheel meets the body

# Intended contacts: pair -> largest allowed overlap (mm3), None = any.
EXPECTED: dict[frozenset, float | None] = {frozenset(k): v for k, v in (
    (("capstan_gear", "detent_wheel"), MESH_MAX_MM3),       # spur mesh
    (("bow_spring", "plate_carrier"), None),                # spring preload
    (("bow_spring_2", "plate_carrier"), None),              # spring preload
    (("capstan_gear", "capstan_roller"), None),             # glued on the hub
    (("plate_retainer", "pressure_plate"), None),           # glued on the posts
    (("detent_wheel", "body"), PAWL_MAX_MM3),               # pawl preload: the bump in the disc only
    (("takeup_spool", "DUMMY_takeup_full"), None),          # film on its spool,
    (("rod_D", "DUMMY_takeup_full"), None),                 # ... whose shaft runs through both
    (("capstan_roller", "DUMMY_tooth_sweep"), None),        # the teeth themselves
    (("felt_body_cassette", "DUMMY_shell_cover"), None),    # felt, pressed a little more by the frame's end wall,
    (("felt_body_takeup", "DUMMY_shell_cover"), None),      # ... which stands 0.05 out past the door's end, here by M2,
    (("felt_body_pads_cassette", "DUMMY_shell_cover"), None),   # ... and with its pads by the back's own foam,
    (("felt_body_pads_takeup", "DUMMY_shell_cover"), None),     # ... drawn as if it filled the corners
    (("DUMMY_latches", "DUMMY_shell_cover"), None),         # both are the back's: its frame, drawn out to |y| = 45,
    (("DUMMY_latches", "DUMMY_dark_slide"), None),          # ... and the slide's handle, at a finger's reach
)}


def overlap(a: cq.Shape, b: cq.Shape) -> float:
    """Intersection volume (mm3), skipping disjoint bounding boxes."""
    ba, bb = a.BoundingBox(), b.BoundingBox()
    if (ba.xmax < bb.xmin or bb.xmax < ba.xmin or ba.ymax < bb.ymin or bb.ymax < ba.ymin
            or ba.zmax < bb.zmin or bb.zmax < ba.zmin):
        return 0.0
    return a.intersect(b).Volume()


def interference_report(parts: dict[str, cq.Workplane], tol: float = 1e-3) -> list[dict]:
    """Intersection volume of every pair of solids above ``tol`` (mm3), each
    marked expected or not against EXPECTED (bounding boxes prefilter)."""
    solids = {k: v.val() for k, v in parts.items()}
    out = []
    for a, b in itertools.combinations(solids, 2):
        v = overlap(solids[a], solids[b])
        if v > tol:
            key = frozenset({a, b})
            limit = EXPECTED.get(key, 0.0)
            out.append({"a": a, "b": b, "volume_mm3": round(v, 3),
                        "expected": key in EXPECTED and (limit is None or v <= limit)})
    return out


def mesh_report(p: Params) -> list[dict]:
    """Kinematics of the gear pair, from the layout. Overlap volume cannot
    tell a working mesh from crossed teeth; the axes can."""
    L, m = Layout(p), p.mech
    a, a0 = math.dist(L.capstan_c, L.detent_c), m.roller_gear_m * (m.roller_gear_teeth + L.detent_teeth) / 2
    return [{"pair": "capstan_gear / detent_wheel", "ok": bool(abs(a - a0) < 1e-6),
             "detail": f"centre distance {a:.3f} (nominal {a0:.3f})"}]


FORK_GRIP_MIN = 1.0        # mm: least length of the rewind fork's tines beside the bar in the cassette's spool
FILM_TURN_MAX = 20.0       # deg: the film's turn at the cassette's lip, with the cassette at rest
PLATE_ON_RAIL_MIN = 0.5    # mm: the pressure plate holds the film at least this wide on each rail A


def support_report(p: Params) -> list[dict]:
    """Bearings, stops and fits where position matters, against the rules
    in Mech, for every cassette between the limits in ``Film``: each knob
    shaft's bearing is at least 1.5 diameters long (no gears ride on them;
    the bore only keeps the knob square), the rewind fork reaches beside the
    bar in the cassette's spool and leaves the cassette when the knob is
    pulled, the film turns little at the lip, the pressure plate's play leaves
    it on both rails A and its guide rails off them, pin C is held both sides
    of the wheel, and a tooth of the sprocket always holds the film."""
    L, f, m = Layout(p), p.film, p.mech
    bearing = L.fork_room_y - L.boss_y1                    # the shorter one, the rewind's: boss and wall, along -Y
    back, _, tips = L.fork_y
    grip = [tips - FORK_LEAD + bar for bar in (f.spool_bar_y_min, f.spool_bar_y)]
    pulled = {"out_of_cassette_mm": L.cassette().flat_end_y - tips + L.crank_pull,
              "off_bore_bottom_mm": back - L.crank_pull - L.fork_room_y}
    turns = {size: L.mouth_turn_deg(size) for size in CASSETTE_SIZES}
    out = [
        {"part": "knob shaft bearings", "ok": bearing >= 1.5 * m.shaft_d,
         "bore_length_mm": round(bearing, 1), "min_mm": 1.5 * m.shaft_d,
         "radial_play_mm": round((m.shaft_ream_d - m.shaft_d) / 2, 3)},
        {"part": "rewind fork", "ok": (grip[0] >= FORK_GRIP_MIN and tips < -f.spool_hole_y
                                       and min(pulled.values()) >= m.axial_gap - 1e-9),
         "beside_bar_mm": [round(g, 2) for g in grip], "min_mm": FORK_GRIP_MIN, "pull_mm": round(L.crank_pull, 2),
         **{k: round(v, 2) for k, v in pulled.items()}},
        {"part": "cassette lip", "ok": max(turns.values()) <= FILM_TURN_MAX,
         "film_turn_deg": {size: round(t, 1) for size, t in turns.items()}, "limit_deg": FILM_TURN_MAX},
    ]
    # pressure plate on two posts, its carrier in two windows
    on_rail = L.plate_on_rail - L.plate_play_x
    out.append({"part": "pressure_plate", "ok": on_rail >= PLATE_ON_RAIL_MIN and L.plate_play_x < m.pano_end_gap,
                "on_each_rail_mm": round(on_rail, 2), "min_mm": PLATE_ON_RAIL_MIN,
                "play_mm": round(L.plate_play_x, 2), "guide_rail_gap_mm": m.pano_end_gap})
    # the sprocket has to go in between its brackets, hub first
    needed, allowed = L.hub_tilt_deg
    out.append({"part": "capstan_roller goes in", "ok": allowed >= needed + 2.0,
                "tilt_needed_deg": round(needed, 1), "tilt_allowed_deg": round(allowed, 1)})
    # detent wheel: pin C held on both sides of the wheel
    y0, y1 = L.detent_pin_y
    out.append({"part": "detent_wheel", "ok": y0 < L.gear_y0 and y1 > L.wheel_y1,
                "pin_mm": [round(y0, 2), round(y1, 2)], "wheel_mm": [round(L.gear_y0, 2), round(L.wheel_y1, 2)]})
    # sprocket: at least one tooth in each row always holds the film, on the
    # hub or on its way there and off again (``Layout.tooth_reach_deg``)
    wrap = min(L.film_path(mouth=L.mouth(size))[1] for size in CASSETTE_SIZES)
    held = wrap + 2 * L.tooth_reach_deg
    out.append({"part": "capstan_roller", "ok": held >= 360 / m.sprocket_teeth + 10, "wrap_deg": round(wrap, 1),
                "teeth_hold_deg": round(held, 1), "tooth_pitch_deg": 360 / m.sprocket_teeth})
    return out


PLATE_FLAT = 0.05          # mm: the pressure plate's face may bow this far
STRAIN_KEPT_MAX = 0.015    # PETG bent for good: above about 1.5 % it creeps and goes slack
STRAIN_PASSING_MAX = 0.02  # PETG bent for a moment, once per frame
INSERT_WEIGHT = 1.2        # N: insert (68 cm3 of PETG), rods and a loaded cassette
FILM_FRICTION = 0.25       # ASSUMED: film on the plate and on rails A
KNOB_FORCE_MAX = 5.0       # N: comfortable at a small knob's rim
PAWL_FORCE_MIN = 0.5       # N: below this the click is lost in the film's drag
CLICK_FORCE_MAX = 15.0     # N: to spread one side wall; a thumb on the bar does twice that over the noses' slopes


def spring_report(p: Params) -> list[dict]:
    """The printed springs, by ``mechanics.py``.

    * Bow springs, at both ends of the room the closed door leaves the
      insert: standing on its seats (the full ``bow_preload``), and pushed
      back until its rear meets the door's floor (``wall_top_gap`` less). The
      springs must hold the insert against the door whichever way the camera
      points, without creeping, bowing the plate past ``PLATE_FLAT`` or
      dragging on the film so that the advance knob turns hard. The carrier
      they push against bends too, and they are pressed that much less.
    * Side walls: as the carrier clicks in, its noses spread them. At worst
      both at once and all the way; put in one end first, half as far.
    * Pawl: a click firm enough to feel, without overbending the beam.
    """
    ins = Insert(p)
    L, m = ins.L, p.mech
    half = m.bow_half_x
    foot = m.plate_t - m.bow_groove_d + m.bow_t / 2           # the feet's centre line above the plate's face
    rise = m.carrier_z0 + m.bow_preload - m.bow_t / 2 - (L.plate_z0 + foot)
    ribbed = mechanics.section([(2 * m.plate_half_y, 0.0, m.plate_t),
                                (2 * m.wall, m.plate_t, m.plate_t + m.plate_rib_h)])
    bow = functools.partial(mechanics.bow_spring_load, half, rise, m.bow_w, m.bow_t)
    bar = mechanics.section([(2 * m.carrier_half_x, 0.0, m.carrier_t)])
    give = mechanics.bar_give((ins.carrier_wall_y(-1), ins.carrier_wall_y(+1)), (-m.bow_y, m.bow_y), bar.inertia)
    seated, pushed = (mechanics.settled(bow, push, give) for push in (m.bow_preload, m.bow_preload - m.wall_top_gap))
    foot_to_rail = L.plate_face_x - L.plate_on_rail / 2 - half - m.bow_foot_len / 2           # middle to middle
    bows = [mechanics.plate_bow(2, load, ribbed, foot, foot_to_rail, half) for load in (seated, pushed)]
    pawl_force, pawl_strain = mechanics.cantilever(L.pawl_len, m.pawl_w, m.pawl_t, m.pawl_ride)
    click_force, click_strain = mechanics.clamped_strip(2 * L.end_inner_x, L.rear_z - m.wall_z0, m.wall,
                                                        m.carrier_nose)
    # drag of film between plate and rails, wound onto a full roll by the knob
    knob = 2 * FILM_FRICTION * 2 * seated.force * L.takeup_full_r / m.knob_r
    return [
        {"part": "bow springs", "ok": (2 * pushed.force >= INSERT_WEIGHT and seated.strain <= STRAIN_KEPT_MAX
                                      and knob <= KNOB_FORCE_MAX),
         "force_both_N": [round(2 * pushed.force, 1), round(2 * seated.force, 1)], "min_N": INSERT_WEIGHT,
         "strain_pct": round(100 * seated.strain, 2), "max_pct": 100 * STRAIN_KEPT_MAX,
         "carrier_bends_mm": round(give * seated.force, 2),
         "film_drag_at_knob_N": round(knob, 1), "max_at_knob_N": KNOB_FORCE_MAX},
        {"part": "pressure plate", "ok": max(map(abs, bows)) <= PLATE_FLAT,
         "bow_mm": [round(b, 3) for b in reversed(bows)], "max_mm": PLATE_FLAT},
        {"part": "side walls, as the carrier clicks in",
         "ok": click_force <= CLICK_FORCE_MAX and click_strain <= STRAIN_PASSING_MAX,
         "force_N": round(click_force, 1), "max_N": CLICK_FORCE_MAX,
         "strain_pct": round(100 * click_strain, 2), "max_pct": 100 * STRAIN_PASSING_MAX},
        {"part": "pawl", "ok": pawl_force >= PAWL_FORCE_MIN and pawl_strain <= STRAIN_PASSING_MAX,
         "force_N": round(pawl_force, 2), "min_N": PAWL_FORCE_MIN,
         "strain_pct": round(100 * pawl_strain, 2), "max_pct": 100 * STRAIN_PASSING_MAX},
    ]


# What the film may touch: it runs on these; anything else scratches it.
FILM_RUNS_ON = ("capstan_roller", "idler_roller", "pressure_plate", "takeup_spool")
FILM_MIN_GAP = 0.2         # mm: film to every other part (it flutters and curls)
FILM_CREASE_MAX = 0.001    # mm2 of film section inside the pressure plate's; more means its ends crease the film
CASSETTE_LOOK_DEG = 45.0   # how far a cassette is turned to look for its stop
CASSETTE_TURN_MAX = 10.0   # deg: something must stop its shell within this, either way
LIP_TEETH_MIN = 0.5        # mm: until then its lip stays this far off the sprocket's teeth


def cassette_stops(ins: Insert, body: cq.Workplane, cap: cq.Workplane) -> dict[str, dict[str, float]]:
    """How far (deg) the shell of the largest and of the smallest cassette
    turns about its axis, from its place at rest, until its lip meets the
    body or the cap: "advance", the way the film drags it while winding on
    (anticlockwise seen from -Y), and "rewind", the other way. Seen along Y,
    over the lip's length; ``CASSETTE_LOOK_DEG`` if nothing stops it."""
    half = ins.p.film.lip_half_len
    fixed = unary_union([silhouette(wp, "Y", [(-half, half)]) for wp in (body, cap)])

    def stop(size: str, sign: int) -> float:
        """The first turn, in steps of 0.1 degree, at which the lip cuts into something."""
        lips = ((deg, Polygon(ins.L.lip_polygon(size, sign * deg)))
                for deg in np.arange(0.0, CASSETTE_LOOK_DEG, 0.1).tolist())
        return next((deg for deg, lip in lips if lip.intersection(fixed).area > 1e-3), CASSETTE_LOOK_DEG)

    return {size: {"advance": round(stop(size, 1), 1), "rewind": round(stop(size, -1), 1)} for size in CASSETTE_SIZES}


def film_report(ins: Insert, parts: dict[str, cq.Workplane], stops: dict[str, dict[str, float]]) -> dict:
    """The film along ``Layout.film_path`` against every part: with the
    take-up empty, half full and full, and coming from the largest and the
    smallest cassette, each turned either way against its stop
    (``cassette_stops``).

    The film is as wide as ``Film.width`` and straight across, so everything
    is exact in the XZ plane: its section against the silhouette of what
    each part has within that width. Only ``FILM_RUNS_ON`` may touch it,
    the pressure plate's ends must not bend it, and even then a tooth of the
    sprocket always holds it."""
    L, f, m = ins.L, ins.p.film, ins.p.mech
    in_width = [(-f.width / 2, f.width / 2)]
    seen = {name: g for name, wp in parts.items() if (g := silhouette(wp, "Y", in_width)) is not None}
    nearest = {name: math.inf for name in seen if name not in FILM_RUNS_ON}
    turned = [(size, turn) for size, stop in stops.items() for turn in (stop["advance"], -stop["rewind"])]
    from_lips = [L.film_path(mouth=L.mouth(size, turn)) for size, turn in turned]
    last_turn = L.takeup_full_r - f.thickness             # the film that arrives is itself the full roll's last turn
    to_rolls = [L.film_path(roll_r=roll) for roll in np.linspace(m.takeup_core_r, last_turn, 3)]
    crease = 0.0
    for path, _ in (*to_rolls, *from_lips):
        # a hair thinner than the film, so lying on a face is not cutting it
        film = LineString(path).buffer(f.thickness / 2 - 0.002, cap_style="flat")
        crease = max(crease, film.intersection(seen["pressure_plate"]).area)
        nearest = {name: min(gap, film.distance(seen[name])) for name, gap in nearest.items()}
    close = {name: round(gap, 3) for name, gap in nearest.items() if gap < FILM_MIN_GAP}
    held = min(wrap for _, wrap in from_lips) + 2 * L.tooth_reach_deg
    return {"ok": not close and crease <= FILM_CREASE_MAX and held >= 360 / m.sprocket_teeth,
            "min_mm": FILM_MIN_GAP, "too_close": close,
            "nearest_mm": {name: round(gap, 2) for name, gap in sorted(nearest.items(), key=lambda q: q[1])[:4]},
            "into_plate_ends_mm2": round(crease, 4), "teeth_hold_deg": round(held, 1),
            "turn_at_lip_deg": round(max(L.mouth_turn_deg(size, turn) for size, turn in turned), 1)}


TURNING = ("capstan_roller", "capstan_gear", "idler_roller", "detent_wheel", "takeup_spool")
TURN_MIN_GAP = 0.1         # mm: a turning part to anything it does not run on or mesh with
TURN_LOOK = 0.5            # mm: how far round a turning part to look


def turning_report(parts: dict[str, cq.Workplane]) -> dict:
    """Every turning part's gap to the fixed parts and to each other. The
    interference check only sees volume in common: two faces that rub have
    none. Pairs that touch by design (``EXPECTED``) are left out, but not
    the detent wheel and the body: at rest the pawl stands clear in its notch."""
    gaps = {}
    for a, b in itertools.permutations(parts, 2):
        if a not in TURNING or (b in TURNING and a > b):          # each pair once, the turning part first
            continue
        if frozenset({a, b}) in EXPECTED and {a, b} != {"detent_wheel", "body"}:
            continue
        x0, y0, z0, x1, y1, z1 = _bbox_tuple(parts[a].val())
        d = TURN_LOOK                                             # only what is near: far fewer faces to measure
        near = parts[b].intersect(box(x0 - d, x1 + d, y0 - d, y1 + d, z0 - d, z1 + d))
        if near.vals() and near.val().Volume() > 1e-6 and (gap := parts[a].val().distance(near.val())) < d:
            gaps[f"{a} / {b}"] = round(gap, 3)
    close = {pair: gap for pair, gap in gaps.items() if gap < TURN_MIN_GAP}
    return {"ok": not close, "min_mm": TURN_MIN_GAP, "too_close": close, "gaps_mm": gaps}


# What moves as one, by its first part, once it is glued. The body holds rods A, B and C.
ON_PLATE = ("pano_rail", "pano_rail_2", "bow_spring", "bow_spring_2", "plate_retainer")
UNITS: dict[str, tuple[str, ...]] = {
    "idler_roller": (),
    "capstan_roller": ("capstan_gear",),
    "detent_wheel": (),
    "pressure_plate": ON_PLATE,                          # on the carrier's holes
    "plate_carrier": ("pressure_plate", *ON_PLATE),      # and that, with all of it, in the body
    "knob_advance": ("rod_D", "takeup_spool"),
    "knob_rewind": ("rod_E", "rewind_fork"),
    "cap_cassette": (),
    "cap_takeup": (),
}
WAYS = {"+X": (1, 0, 0), "-X": (-1, 0, 0), "+Y": (0, 1, 0), "-Y": (0, -1, 0), "+Z": (0, 0, 1), "-Z": (0, 0, -1)}
CAPS = ("cap_cassette", "cap_takeup")
COMES_OUT = {("knob_rewind", "-Y"), *((cap, "+Z") for cap in CAPS)}   # by hand, to load the film
HOLD_LOOK = 1.0            # mm: a unit moved this far any other way ...
HOLD_MIN = 0.2             # mm3: ... cuts at least this much into what holds it
NOSE_BEARING_MIN = 2.0     # mm2: each of the carrier's noses lies on its side wall with at least this


def hold_report(parts: dict[str, cq.Workplane], units: dict[str, tuple[str, ...]] = UNITS) -> dict:
    """What holds each of the ``units`` in its place, once it is there: moved
    ``HOLD_LOOK`` any way, it runs into another part. Only the few that
    ``COMES_OUT`` lists have a way free, and those do.

    The carrier takes the bow springs' force, so what holds it counts for
    more: moved to the rear by a hair, it has to meet the body at both ends.
    ``noses_bear_mm2`` is how much of it does."""
    def cuts(names: tuple[str, ...], way: tuple[int, int, int], far: float, others: dict[str, cq.Shape]) -> float:
        """mm3 more that ``names`` cut into the ``others`` when they move ``far``."""
        total = 0.0
        for name, (other, shape) in itertools.product(names, others.items()):
            moved = parts[name].val().translate(cq.Vector(*way) * far)
            total += overlap(moved, shape) - at_rest.setdefault((name, other), overlap(parts[name].val(), shape))
            if total > HOLD_MIN:
                break
        return total

    at_rest: dict[tuple[str, str], float] = {}
    loose, stuck = [], []
    for first, rest in units.items():
        unit = (first, *rest)
        x0, y0, z0, x1, y1, z1 = _bbox_tuple(cq.Compound.makeCompound([parts[name].val() for name in unit]))
        d = HOLD_LOOK
        near = box(x0 - d, x1 + d, y0 - d, y1 + d, z0 - d, z1 + d)       # only what is near: far fewer faces to cut
        others = {name: piece.val() for name, wp in parts.items()
                  if name not in unit and (piece := wp.intersect(near)).solids().vals()}
        for way, vector in WAYS.items():
            free = cuts(unit, vector, HOLD_LOOK, others) <= HOLD_MIN
            if free != ((first, way) in COMES_OUT):
                (loose if free else stuck).append(f"{first} {way}")
    hair, carrier = 0.05, parts["plate_carrier"].val()
    into = carrier.translate(cq.Vector(0, 0, hair)).intersect(parts["body"].val()).Solids()
    bears = {end: round(sum(q.Volume() for q in into if q.Center().y * side > 0) / hair, 1)
             for end, side in (("-Y", -1), ("+Y", 1))}
    return {"ok": not loose and not stuck and min(bears.values()) >= NOSE_BEARING_MIN, "loose": loose, "stuck": stuck,
            "noses_bear_mm2": bears, "min_mm2": NOSE_BEARING_MIN}


def print_overhangs(solid: cq.Shape, up_dir: tuple[float, float, float] = PRINT_UP) -> list[tuple[cq.Face, np.ndarray]]:
    """Faces of ``solid`` that need support when it prints with ``up_dir``
    (default ``PRINT_UP``, the body's) up, each with its overhanging
    triangles ((n, 3, 3) array, mm).

    A triangle overhangs when it looks down more steeply than 45 degrees
    and is not on the bed. Round holes and bosses up to ``PRINT_ARCH_R``
    arch over on their own and are left out.
    """
    up = np.array(up_dir)
    bed = min(np.dot(up, v.toTuple()) for v in solid.Vertices())
    out = []
    for face in solid.Faces():
        if face.geomType() == "CYLINDER" and BRepAdaptor_Surface(face.wrapped).Cylinder().Radius() <= PRINT_ARCH_R:
            continue
        verts, tris = face.tessellate(0.02, 0.2)
        if not tris:
            continue
        tri = np.array([v.toTuple() for v in verts])[np.array(tris)]
        cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        # 45 degrees exactly (a cone made to print) still counts as printable
        steep = cross @ up < -(math.cos(math.radians(45)) + 1e-3) * np.linalg.norm(cross, axis=1)
        above = tri.mean(axis=1) @ up > bed + 0.2
        if (steep & above).any():
            out.append((face, tri[steep & above]))
    return out


# Print poses: which assembly direction points up on the printer, and the
# rotation that brings it to +Z (axis, degrees).
PRINT_POSES: dict[str, tuple[tuple[float, float, float], tuple[tuple[int, int, int], float] | None]] = {
    "+Z": ((0, 0, 1), None),
    "-Z": ((0, 0, -1), ((1, 0, 0), 180.0)),
    "+X": ((1, 0, 0), ((0, 1, 0), -90.0)),
    "-X": ((-1, 0, 0), ((0, 1, 0), 90.0)),
    "+Y": ((0, 1, 0), ((1, 0, 0), 90.0)),
    "-Y": ((0, -1, 0), ((1, 0, 0), -90.0)),
}


def _tri_area(tri: np.ndarray) -> float:
    """Total area of an (n, 3, 3) triangle array."""
    return float(np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1).sum() / 2)


# How each part goes on the printer: the assembly direction that points up
# (``PRINT_POSES``). Flat faces down, round parts standing on an end, and
# where a part has a face that must be smooth, that face on the bed.
PRINT_POSE: dict[str, str] = {
    "body": "-Z",            # rear plane down (PRINT_UP); see print_report
    "pressure_plate": "+Z",  # film face down on a smooth bed: flattest
    "bow_spring": "+Z",      # a flat strip, flat on the bed: layers along it
    "plate_carrier": "+Z",   # flat bottom down, tabs up
    "plate_retainer": "+Z",  # flat
    "capstan_roller": "-Y",  # standing, sprocket end down (its hub is at -Y)
    "capstan_gear": "-Y",    # flat face down
    "idler_roller": "+Y",    # standing
    "detent_wheel": "-Y",    # gear face down, notched disc on top
    "takeup_spool": "+Y",    # standing on an end
    "knob_advance": "+Y",    # outer face down
    "rewind_fork": "+Y",     # standing on its back, tines up
    "knob_rewind": "+Y",     # outer face down
    "cap_cassette": "-Z",    # rear face down: it is flush with the rear plane
    "cap_takeup": "-Z",      # rear face down
    "pano_rail": "+Z",       # lying on the lip's front face, flange and hook up
}
# Parts used more than once: how many to print, and where the extra copies
# go in the assembly (a mirror plane through the origin, normal named).
PRINT_COPIES: dict[str, tuple[int, str]] = {
    "pano_rail": (2, "XZ"),
    "bow_spring": (2, "XZ"),  # the second spring: the first (bent in place) mirrored to the -Y half
}


def copies_in_place(parts: dict[str, cq.Workplane]) -> dict[str, cq.Workplane]:
    """The extra copies of parts used more than once, in assembly position,
    named ``<part>_2`` and on."""
    out = {}
    for name, (n, plane) in PRINT_COPIES.items():
        for i in range(2, n + 1):
            out[f"{name}_{i}"] = parts[name].mirror(plane)
    return out


PRINT_BED_MIN = 5.0          # mm2: least flat area on the bed for a part to stand


PRINT_BED = (220.0, 220.0)   # mm: ASSUMED printer bed (X, Y), the smallest common size; the plate must fit
PRINT_GAP = 6.0              # mm between parts on the plate: room for a brim


# Parts printed together as one block on the plate: the members in a row
# above the leader (+Y on the bed), ``PRINT_GROUP_GAP`` apart, each centred.
PRINT_GROUPS: dict[str, list[str]] = {"pressure_plate": ["bow_spring", "bow_spring_2"]}
PRINT_GROUP_GAP = 3.0        # mm: flat, wide-footed parts need no brim between them


def _skyline(sizes: list[tuple[float, float]], width: float) -> tuple[list[tuple[float, float, bool]], float]:
    """Bottom-left skyline packing of rectangles (w, d), in the order given,
    into a strip ``width`` wide; each may turn 90 degrees. Returns the
    lower-left corner and turn of each, and the height used."""
    sky = [(0.0, 0.0, width)]                          # segments (x, y, w), left to right
    out = []
    for w0, d0 in sizes:
        best = None
        for w, d, turned in ((w0, d0, False), (d0, w0, True)):
            if w > width + 1e-9:
                continue
            for i, (x, _, _) in enumerate(sky):
                if x + w > width + 1e-9:
                    break
                y = max(sy for sx, sy, sw in sky[i:] if sx < x + w - 1e-9)
                key = (y + d, x)
                if best is None or key < best[0]:
                    best = (key, x, y, w, d, turned)
        if best is None:
            raise ValueError(f"a {w0:.0f} x {d0:.0f} mm part is wider than the {width:.0f} mm strip")
        _, x, y, w, d, turned = best
        out.append((x, y, turned))
        new = []                                       # the skyline with the part on it
        for sx, sy, sw in sky:
            for a0, a1 in ((sx, min(sx + sw, x)), (max(sx, x + w), sx + sw)):
                if a1 - a0 > 1e-9:
                    new.append((a0, sy, a1 - a0))
        new.append((x, y + d, w))
        new.sort()
        sky = []
        for seg in new:                                # merge level neighbours
            if sky and abs(sky[-1][1] - seg[1]) < 1e-9 and abs(sky[-1][0] + sky[-1][2] - seg[0]) < 1e-9:
                sky[-1] = (sky[-1][0], sky[-1][1], sky[-1][2] + seg[2])
            else:
                sky.append(seg)
    return out, max(y + (w if t else d) for (x, y, t), (w, d) in zip(out, sizes, strict=True))


def pack_plate(sizes: dict[str, tuple[float, float]], bed: tuple[float, float] = PRINT_BED,
               gap: float = PRINT_GAP) -> dict[str, tuple[float, float, bool]]:
    """Lower-left corner (x, y) on the bed and whether it turns 90 degrees,
    for each footprint (w, d): ``gap`` between parts and from the bed's
    edges, packed into the smallest rectangle found. Tries every strip
    width (1 mm steps) and three orders (tallest, largest, longest side
    first) with bottom-left skyline packing, and keeps the layout whose
    rectangle has the least area (the squarer one on a tie). Raises
    ValueError if nothing fits on the bed."""
    names = list(sizes)
    padded = {n: (w + gap, d + gap) for n, (w, d) in sizes.items()}
    orders = [sorted(names, key=key) for key in (
        lambda n: (-max(sizes[n]), -min(sizes[n])),
        lambda n: -sizes[n][0] * sizes[n][1],
        lambda n: (-min(sizes[n]), -max(sizes[n])))]
    widest = max(min(p) for p in padded.values())
    best = None
    for width in np.arange(math.ceil(widest), bed[0] - gap + 1e-9, 1.0):
        for order in orders:
            try:
                spots, height = _skyline([padded[n] for n in order], float(width))
            except ValueError:
                continue
            used_x = max(x + (padded[n][1] if t else padded[n][0]) for n, (x, _, t) in zip(order, spots, strict=True))
            if used_x + gap > bed[0] + 1e-9 or height + gap > bed[1] + 1e-9:
                continue
            key = (round(used_x * height), abs(used_x - height))
            if best is None or key < best[0]:
                best = (key, {n: (x + gap, y + gap, t) for n, (x, y, t) in zip(order, spots, strict=True)})
    if best is None:
        raise ValueError(f"the parts do not fit on the {bed[0]:g} x {bed[1]:g} bed")
    return best[1]


def print_plate(parts: dict[str, cq.Workplane]) -> tuple[cq.Workplane, dict]:
    """All parts in their print poses (``on_bed``) laid out on one bed as
    one compound for a single STL, centred on the bed: grouped parts
    (``PRINT_GROUPS``) as one block, then everything packed as tightly as
    ``pack_plate`` finds. Returns it with each part's centre on the plate."""
    placed = {name: on_bed(wp, PRINT_POSE[name]).val() for name, wp in parts.items()}
    for name, (n, _) in PRINT_COPIES.items():
        for i in range(2, n + 1):
            placed[f"{name}_{i}"] = placed[name]
    size = {n: (sh.BoundingBox().xlen, sh.BoundingBox().ylen) for n, sh in placed.items()}
    # blocks: lists of (name, x, y) in the block's own frame, and the block's size
    blocks: dict[str, tuple[list[tuple[str, float, float]], float, float]] = {}
    grouped = {m for members in PRINT_GROUPS.values() for m in members}
    for name in placed:
        if name in grouped:
            continue
        members = [name, *PRINT_GROUPS.get(name, [])]
        width = max(size[m][0] for m in members)
        items, y = [], 0.0
        for m in members:
            items.append((m, (width - size[m][0]) / 2, y))
            y += size[m][1] + PRINT_GROUP_GAP
        blocks[name] = (items, width, y - PRINT_GROUP_GAP)
    spots = pack_plate({n: (w, d) for n, (_, w, d) in blocks.items()})
    shapes, where = [], {}
    for name, (items, _, d) in blocks.items():
        bx, by, turned = spots[name]
        for m, in_x, in_y in items:
            sh, lx, ly = placed[m], in_x, in_y
            mw, md = size[m]
            if turned:                                     # the block turned 90 degrees anticlockwise
                sh = sh.rotate((0, 0, 0), (0, 0, 1), 90)
                lx, ly, mw, md = d - (ly + md), lx, md, mw
            bb = sh.BoundingBox()
            where[m] = (bx + lx - bb.xmin, by + ly - bb.ymin)
            shapes.append(sh.translate(cq.Vector(*where[m], 0)))
    compound = cq.Compound.makeCompound(shapes)
    bb = compound.BoundingBox()                        # centre the packed area on the bed
    shift = cq.Vector(-(bb.xmin + bb.xmax) / 2, -(bb.ymin + bb.ymax) / 2, 0)
    compound = compound.translate(shift)
    return cq.Workplane("XY").add(compound), {"footprint_mm": (round(bb.xlen, 1), round(bb.ylen, 1)),
                                              "parts": len(shapes)}


def on_bed_report(wp: cq.Workplane, pose: str) -> dict:
    """A part in its print pose (``on_bed``): overhang that needs support
    (``print_overhangs``), flat area on the bed and height."""
    placed = on_bed(wp, pose).val()
    overhang = sum(_tri_area(tri) for _, tri in print_overhangs(placed, (0.0, 0.0, 1.0)))
    contact = sum(f.Area() for f in placed.Faces()
                  if f.geomType() == "PLANE" and f.normalAt().z < -0.999 and abs(f.Center().z) < 0.01)
    bb = placed.BoundingBox()
    return {"up": pose, "overhang_mm2": round(overhang), "bed_mm2": round(contact, 1),
            "height_mm": round(bb.zlen, 1), "ok": contact >= PRINT_BED_MIN}


def on_bed(wp: cq.Workplane, pose: str) -> cq.Workplane:
    """The part turned to ``pose`` and set on the printer's bed: up is +Z,
    the lowest point at z = 0, centred on x = y = 0. STLs are written so,
    ready to slice."""
    rot = PRINT_POSES[pose][1]
    shape = wp.val() if rot is None else wp.val().rotate((0, 0, 0), rot[0], rot[1])
    bb = shape.BoundingBox()
    return cq.Workplane("XY").add(shape.translate(cq.Vector(-(bb.xmin + bb.xmax) / 2, -(bb.ymin + bb.ymax) / 2,
                                                            -bb.zmin)))


def layer(skin: np.ndarray, z: float) -> Polygon:
    """The section at height ``z`` of a closed skin of triangles, (n, 3, 3),
    the way a slicer cuts it: all that an odd number of its outlines goes
    round. ``z`` must not be the height of a corner."""
    above = skin[:, :, 2] > z
    cut = above.any(axis=1) & ~above.all(axis=1)
    tri, above = skin[cut], above[cut]
    lone = np.where(above.sum(axis=1) == 1, above.argmax(axis=1), above.argmin(axis=1))   # the corner alone on its side
    rows, ends = np.arange(len(tri)), []
    for other in (1, 2):
        edge = np.stack([tri[rows, lone], tri[rows, (lone + other) % 3]], axis=1)
        # its lower end first: the two triangles it belongs to then agree to the last digit on where it is cut
        edge = np.take_along_axis(edge, edge[:, :, 2].argsort(axis=1)[:, :, None], axis=1)
        low, high = edge[:, 0], edge[:, 1]
        ends.append(low[:, :2] + ((z - low[:, 2]) / (high[:, 2] - low[:, 2]))[:, None] * (high - low)[:, :2])
    lines = shapely.linestrings(np.round(np.stack(ends, axis=1), 6))
    outlines = [Polygon(q.exterior) for q in shapely.polygonize(lines).geoms]
    return functools.reduce(Polygon.symmetric_difference, outlines, Polygon())


NOZZLE = 0.4               # mm: the printer's nozzle (README "Printing"), so the width of a printed line
FINE_NOZZLE = 0.2          # mm: ... and the one for the ``FINE`` parts, whose teeth are too small for the other
FINE = ("capstan_gear", "detent_wheel")


def thin_walls(part: cq.Workplane, nozzle: float) -> list[dict]:
    """Where a part, set on the printer's bed, has a wall of less than two
    printed lines, as the boxes round those places. Two lines print a wall as
    it is drawn; a thinner one a slicer may well leave out.

    The part is cut into layers one line's width apart. The edge of a slope
    that can print, of 45 degrees, is that thin in two layers at most; a wall
    goes on, so it is found in three. Crumbs shorter than two lines do not
    count."""
    skin = triangles(part.val())
    heights = np.arange(0.51 * nozzle, skin[:, :, 2].max(), nozzle)      # off by 0.01: at no corner's height
    thin = []
    for z in heights:
        whole = layer(skin, z)
        # what is left where two lines side by side do not fit: half their width is one nozzle's
        thick = whole.buffer(-nozzle, join_style="mitre").buffer(nozzle + 0.02, join_style="mitre", mitre_limit=2.0)
        thin.append(_areas(whole.difference(thick)))
    out = []
    for z, *three in zip(heights[1:], thin, thin[1:], thin[2:], strict=False):
        wall = _areas(functools.reduce(shapely.intersection, three))
        out += [{"z": round(float(z), 1), "box": [round(v, 1) for v in spot.bounds]}
                for spot in getattr(wall, "geoms", [wall]) if spot.area > 2 * nozzle ** 2]
    return out


def wall_report(parts: dict[str, cq.Workplane]) -> dict:
    """Every printed part's walls are thick enough to print as they are drawn
    (``thin_walls``)."""
    found = {name: thin_walls(on_bed(wp, PRINT_POSE[name]), FINE_NOZZLE if name in FINE else NOZZLE)
             for name, wp in parts.items()}
    return {"ok": not any(found.values()), "min_mm": 2 * NOZZLE, "fine_min_mm": 2 * FINE_NOZZLE,
            "thin": {name: spots for name, spots in found.items() if spots}}


def print_report(body: cq.Workplane) -> dict:
    """How much of the body needs support when it prints rear-down
    (``print_overhangs``). Faces of 5 mm2 or more are listed, so the README
    can say where the supports go, and the total is held under
    ``PRINT_OVERHANG_MAX`` so a change cannot quietly make it worse."""
    total, listed = 0.0, []
    for face, tri in print_overhangs(body.val()):
        a = float(np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1).sum() / 2)
        total += a
        if a >= 5.0:
            bb = face.BoundingBox()
            listed.append({"area_mm2": round(a), "x": [round(bb.xmin, 1), round(bb.xmax, 1)],
                           "y": [round(bb.ymin, 1), round(bb.ymax, 1)], "z": [round(bb.zmin, 1), round(bb.zmax, 1)]})
    listed.sort(key=lambda r: -r["area_mm2"])
    return {"ok": total <= PRINT_OVERHANG_MAX, "orientation": "rear plane down (+Z down)",
            "overhang_mm2": round(total), "limit_mm2": PRINT_OVERHANG_MAX, "faces": listed}


def silhouette(wp: cq.Workplane, axis: str, zones: list[tuple[float, float]]) -> Polygon | None:
    """Silhouette of ``wp``, looked at along ``axis``, of its parts between
    each (from, to) of ``zones`` on that axis: the tessellation's triangles,
    merged. (y, z) along "X", (x, z) along "Y"; None if nothing is there."""
    tris = []
    for lo, hi in zones:
        cut = box(lo, hi, -90, 90, -90, 90) if axis == "X" else box(-90, 90, lo, hi, -90, 90)
        piece = wp.intersect(cut)
        if not piece.vals() or piece.val().Volume() < 1e-6:
            continue
        verts, faces = piece.val().tessellate(0.02, 0.2)
        flat = [(v.y if axis == "X" else v.x, v.z) for v in verts]
        for tri in faces:
            (u0, v0), (u1, v1), (u2, v2) = t = [flat[i] for i in tri]
            if abs((u1 - u0) * (v2 - v0) - (v1 - v0) * (u2 - u0)) > 1e-9:
                tris.append(Polygon(t))
    return unary_union(tris) if tris else None


def door_report(ins: Insert, parts: dict[str, cq.Workplane]) -> dict:
    """The hinged door must swing open (to ``SWING_MAX_DEG``) and shut past
    every part, the cassette and a full take-up roll.

    The door is a prism along X in two zones (``Insert.door_zones``): the
    tunnel and its end lips, each the traced outside less its inside. Each
    part's silhouette in a zone, looked at along X, must stay clear of that
    zone's section as it turns about the hinge, in 0.25 degree steps (the
    door is at least 0.7 thick, so nothing slips between steps)."""
    contacts = {}
    for zone, (x0, x1, section) in ins.door_zones().items():
        turned = ins.door_swing(section, 0.25)
        swept = unary_union(list(turned.values()))
        for name, wp in parts.items():
            seen = silhouette(wp, "X", [(x0, x1), (-x1, -x0)])
            if seen is not None and swept.intersection(seen).area >= DOOR_TOUCH:
                contacts[f"{name} ({zone})"] = round(next(
                    a for a, door in turned.items() if door.intersection(seen).area >= DOOR_TOUCH), 2)
    return {"ok": not contacts, "max_deg": SWING_MAX_DEG, "first_contact_deg": contacts}


LID_PRESS_MIN = 0.1   # mm: the door's springs are pressed in at least this far, wherever the shut door may stand


def lid_report(ins: Insert, parts: dict[str, cq.Workplane], springs: cq.Workplane) -> dict:
    """With the door shut its two leaf springs press on the caps, and so hold
    those and the whole insert down: each spring, pressed in by
    ``Mech.lid_press``, lies on its cap and touches no other part. They are
    level with the door's end lips, so they press less if the door stands
    further back than measured. As far back as it may, by
    ``Shell.cover_lip_out``, they still have to be pressed in."""
    at_ends = zip(("-X", "+X"), sorted(springs.val().Solids(), key=lambda q: q.Center().x), strict=True)
    gaps = {f"{name}, {end}": round(wp.val().distance(spring), 3)
            for end, spring in at_ends for name, wp in parts.items()}
    on = {k: gaps.pop(k) for k in ("cap_takeup, -X", "cap_cassette, +X")}
    near = {k: gap for k, gap in gaps.items() if gap < FRONT_MIN_GAP}
    press = ins.p.mech.lid_press
    least = round(press - ins.p.shell.cover_lip_out, 2)
    return {"ok": max(on.values()) < 0.01 and not near and least >= LID_PRESS_MIN, "pressed_in_mm": press,
            "least_mm": least, "on_caps_mm": on, "too_close": near}


FRONT_MIN_GAP = 0.2   # mm: least gap between the back's frame and a part that should not touch it
SEAT_MIN = 30.0       # mm2: least area of an end plate's seat on M2 (50 N on it presses with under 2 MPa)


def front_report(ins: Insert, parts: dict[str, cq.Workplane]) -> dict:
    """How the insert sits on the back's frame, as large as that may be
    (``Insert.dummy_frame``): the body stands on M2 with its end plates' seats
    and nowhere else (bar the slot's 0.05 inner gap round the end wall), the
    pressure plate is a film's thickness off rails A, and every other part
    keeps at least ``FRONT_MIN_GAP`` from the frame."""
    L, s, f, m = ins.L, ins.p.shell, ins.p.film, ins.p.mech
    frame = ins.dummy_frame().val()
    gaps = {name: round(wp.val().distance(frame), 3) for name, wp in parts.items()}
    seat = {"+X": 0.0, "-X": 0.0}
    for face in parts["body"].val().Faces():
        c = face.Center()
        if face.geomType() == "PLANE" and face.normalAt().z < -0.999 and abs(c.z - s.end_rest_z) < 1e-3:
            seat["+X" if c.x > 0 else "-X"] += face.Area()
    zone = box(L.slot_x1 - 0.01, L.slot_x1 + m.end_seat_w + 0.01, -60, 60, -10, s.end_rest_z + 0.3)
    off_seats = parts["body"].cut(zone).cut(zone.mirror("YZ")).val().distance(frame)
    others = {k: v for k, v in gaps.items() if k not in ("body", "pressure_plate") and v < FRONT_MIN_GAP}
    ok = (min(seat.values()) >= SEAT_MIN and off_seats >= 0.05 - 0.02
          and abs(gaps["pressure_plate"] - f.thickness) < 0.01 and not others)
    return {"ok": ok, "seat_on_M2_mm2": {k: round(v, 1) for k, v in seat.items()}, "min_mm2": SEAT_MIN,
            "body_off_seats_mm": round(off_seats, 3), "too_close": others, "gaps_mm": gaps}


def gauge_report(ins: Insert, gauge: cq.Workplane) -> dict:
    """The fit gauge must be one piece that stands on the bed, go into the
    back as modelled, stand there on its seat, and be held across the film by
    its stops just as the body is. The door, its end lips as far in as they
    may be, must shut over it without rubbing and swing open past it. And it
    has no wall that a slicer might leave out."""
    s, m = ins.p.shell, ins.p.mech
    into = overlap(gauge.val(), ins.dummy_shell(lip_in=s.cover_lip_in).val())
    door, rubs = door_report(ins, {"fit_gauge": gauge}), beside_lip(ins, gauge, +1) >= 1e-3
    off_spring = gauge.val().distance(ins.dummy_door_springs().val())
    zones = [(m.stop_in_x + 0.02, s.frame_end_out_x - 0.02)]                   # the frame's wall ends and the stops
    part, back = silhouette(gauge, "X", zones), silhouette(ins.dummy_frame(least=True), "X", zones)
    room = [_slide_room(part, back, sign) for sign in (s.hinge_side, -s.hinge_side)]
    bed, thin = on_bed_report(gauge, PRINT_POSE["body"]), thin_walls(on_bed(gauge, PRINT_POSE["body"]), NOZZLE)
    seated = abs(gauge.val().BoundingBox().zmin - s.end_rest_z) < 1e-6
    ok = (into < 1e-3 and seated and bed["ok"] and not thin and len(gauge.val().Solids()) == 1
          and door["ok"] and not rubs and off_spring >= FRONT_MIN_GAP
          and math.isclose(room[0], m.door_gap, abs_tol=0.02) and math.isclose(room[1], m.stop_gap, abs_tol=0.02))
    return {"ok": ok, "into_back_mm3": round(into, 3), "seated": seated,
            "door_meets_it_at_deg": door["first_contact_deg"], "rubs_on_the_lip": rubs,
            "off_doors_spring_mm": round(off_spring, 2),
            "volume_cm3": round(gauge.val().Volume() / 1000, 1),
            "towards_hinge_mm": round(float(room[0]), 2), "away_from_hinge_mm": round(float(room[1]), 2),
            "bed_mm2": bed["bed_mm2"], "overhang_mm2": bed["overhang_mm2"], "thin": thin}


PLAY_MAX = {"open": 1.2, "shut": 0.6}   # mm: total sideways play in the frame, door open and shut


def _slide_room(part: Polygon, obstacle: Polygon, sign: int, step: float = 0.1) -> float:
    """How far ``part`` can move along y (``sign``) before it meets
    ``obstacle``, both (y, z) silhouettes, compared line by line every
    ``step`` of z; inf if nothing is in the way."""
    room = math.inf
    for z in np.arange(max(part.bounds[1], obstacle.bounds[1]) + step / 2,
                       min(part.bounds[3], obstacle.bounds[3]), step):
        line = LineString([(-60, z), (60, z)])
        ends = [[q.bounds for q in getattr(cut, "geoms", [cut]) if not q.is_empty]
                for cut in (part.intersection(line), obstacle.intersection(line))]
        for (p0, _, p1, _), (q0, _, q1, _) in itertools.product(*ends):
            gap = q0 - p1 if sign > 0 else p0 - q1
            if gap > -0.01:                              # an obstacle on this side of the part
                room = min(room, gap)
    return room


LIP_SPARE_MIN = 0.5    # mm: what a lip still has to go to its groove's floor when the door's floor meets the insert
LIP_BESIDE_MIN = 0.15  # mm: ... and its room along the film, on either side of it


def beside_lip(ins: Insert, part: cq.Workplane, side: int) -> float:
    """How much of a part (mm3) comes nearer than ``LIP_BESIDE_MIN`` to the
    door's end lip at ``side``, along the film: to where that lip may be
    (``Layout.lip_x``), as far in as it may be."""
    _, lip = ins.door_section(lip_in=ins.p.shell.cover_lip_in)
    x0, x1 = ins.L.lip_x
    wide = yz_solid(lip, side * (x0 - LIP_BESIDE_MIN), side * (x1 + LIP_BESIDE_MIN))
    return round(overlap(part.val(), wide.val()), 3)


def lip_report(ins: Insert, parts: dict[str, cq.Workplane]) -> dict:
    """The door's end lips must go into their grooves, across the caps and
    across the end plates beside them, without rubbing (``beside_lip``), and
    must never reach the floor there: the door would stand on them and not
    shut.

    How high the shut door stands over the frame is known to about 1 mm only
    (``Shell.cover_lip_out``), but how far its lips stand out from its inside
    floor is a caliper reading. So compare the two on the built parts: from
    there on the insert may come nearer to the door until it meets the door's
    floor (``floor_room_mm``), and every lip must then have ``LIP_SPARE_MIN``
    left (``lip_room_mm``: from its edge to the parts under it)."""
    s, L, m = ins.p.shell, ins.L, ins.p.mech
    _, lip = ins.door_section()
    over = (("cap_cassette", 1), ("body", 1), ("cap_takeup", -1), ("body", -1))

    def room(name: str, side: int) -> float:
        """How far a part can move to the rear before it meets the lip at that
        end; 0 if it is in there already."""
        part = cut_through([parts[name].val()], "X", side * (s.wall_x + s.cover_end_x) / 2)
        if part.intersection(lip).area > 1e-6:
            return 0.0
        z_first = [shapely.transform(q, lambda yz: yz[:, ::-1]) for q in (part, lip)]
        return round(float(_slide_room(*z_first, +1)), 2)

    lips, rubs = ({f"{name}, {'+X' if side > 0 else '-X'}": told(name, side) for name, side in over}
                  for told in (room, lambda name, side: beside_lip(ins, parts[name], side)))
    floor = s.cover_floor_z - max(wp.val().BoundingBox().zmax for wp in parts.values())
    beside = {"inside": L.lip_x[0] - L.slot_x0 + m.door_lip_gap, "outside": L.slot_x1 - L.lip_x[1]}
    return {"ok": min(lips.values()) >= max(floor, 0.0) + LIP_SPARE_MIN and max(rubs.values()) < 1e-3,
            "lip_room_mm": lips, "floor_room_mm": round(floor, 2), "min_spare_mm": LIP_SPARE_MIN,
            "beside_mm": {where: round(gap, 2) for where, gap in beside.items()}, "min_beside_mm": LIP_BESIDE_MIN,
            "too_near_mm3": {name: v for name, v in rubs.items() if v >= 1e-3}}


def play_report(ins: Insert, parts: dict[str, cq.Workplane]) -> dict:
    """What holds the insert across the film (y): how far it can slide
    towards the hinge and away from it, in the open frame and with the door
    shut over it, against ``PLAY_MAX``.

    The insert goes into the open frame first and the door closes over it, so
    the frame alone has to place it: as small as that may be
    (``Insert.dummy_frame``). Parts and back are compared in slices along X
    (both ends together), each as its silhouette, out to the end plates'
    slots: past those the frame's edges are not known well enough to count as
    stops (``Layout.end_recess_y``)."""
    L, s, m = ins.L, ins.p.shell, ins.p.mech
    x = (0.0, s.frame_end_x, m.stop_in_x, s.frame_end_out_x, L.end_inner_x, L.slot_x0, L.slot_x1)
    slices = [[(a + 0.02, b - 0.02), (-b + 0.02, -a - 0.02)] for a, b in itertools.pairwise(x)]
    whole = {k: v for k, v in parts.items() if k == "body" or k.startswith(("knob", "cap_"))}
    shapes = [[(name, g) for name, wp in whole.items() if (g := silhouette(wp, "X", zones)) is not None]
              for zones in slices]
    hinge = s.hinge_side
    out: dict = {}
    for door, back in (("open", ins.dummy_frame(least=True)), ("shut", ins.dummy_shell(least=True))):
        room = {1: (math.inf, ""), -1: (math.inf, "")}
        for zones, inside in zip(slices, shapes, strict=True):
            obstacle = silhouette(back, "X", zones)
            if obstacle is None:
                continue
            for (name, part), sign in itertools.product(inside, room):
                room[sign] = min(room[sign], (_slide_room(part, obstacle, sign), name))
        out[door] = {"ok": bool(room[1][0] + room[-1][0] <= PLAY_MAX[door]), "limit_mm": PLAY_MAX[door]}
        for way, sign in (("towards_hinge", hinge), ("away_from_hinge", -hinge)):
            gap, name = room[sign]                       # None: nothing in the way
            out[door][way] = {"mm": round(float(gap), 2), "part": name} if gap < math.inf else None
    return {"ok": all(r["ok"] for r in out.values()), **out}


def cassette_report(ins: Insert, body: cq.Workplane, cap: cq.Workplane, shaft: cq.Workplane,
                    stops: dict[str, dict[str, float]]) -> dict:
    """The largest and the smallest cassette that ISO 1007 allows both drop in
    from above with the cap off and the rewind knob (its ``shaft`` with the
    fork) pulled out, lie clear of everything with the cap on and the fork in
    the spool, and turn only a few degrees each way before something stops
    them (``cassette_stops``): body or cap, and not the sprocket's teeth."""
    L = ins.L
    pulled = shaft.translate((0, -L.crank_pull, 0)).val()

    def clear(cassette: cq.Workplane, *others: cq.Shape) -> bool:
        """True if the cassette overlaps none of the others."""
        return all(overlap(cassette.val(), other) < 1e-3 for other in others)

    out: dict = {}
    for size in CASSETTE_SIZES:
        cassette = ins.dummy_cassette(size)
        drops_in = all(clear(cassette.translate((0, 0, dz)), body.val(), pulled) for dz in (0.5, 1, 2, 4, 8, 16, 32))
        fits = clear(cassette, body.val(), cap.val(), shaft.val())
        turns = (0.0, stops[size]["advance"], -stops[size]["rewind"])
        off_teeth = min(Polygon(L.lip_polygon(size, turn)).distance(Point(*L.capstan_c)) for turn in turns
                        ) - L.sprocket_tip_r
        out[size] = {"ok": bool(drops_in and fits and max(stops[size].values()) <= CASSETTE_TURN_MAX
                                and off_teeth >= LIP_TEETH_MIN),
                     "drops_in": drops_in, "fits": fits, "stops_deg": stops[size],
                     "lip_off_teeth_mm": round(off_teeth, 2)}
    return {"ok": all(r["ok"] for r in out.values()), "max_turn_deg": CASSETTE_TURN_MAX,
            "min_off_teeth_mm": LIP_TEETH_MIN, **out}


LIGHT_ISO = 400            # film speed the light check is for
LIGHT_MIN_S = 600.0        # s: for at least this long in open shade, nothing of a leak shows on the film
LIGHT_FINISHES = {"dull": light.DULL, "shiny": light.SHINY}   # what a black print can be like. Felt and paint are dull
LIGHT_RAYS = 800_000       # rays through each mouth: glossy walls, and the slits that are left without the felt, let
                           # most of the light through along a few narrow ways, which fewer rays find by luck only
LIGHT_CELL = 9.0           # mm: size of the film's cells, which count the light: four across it. The few rays that
                           # glossy walls let through land anywhere, so smaller cells only make their count unsure
LIGHT_LAP = 0.02           # mm: mouths run this far into the parts beside them: no light slips past their edges
LIGHT_JOINT = 0.2          # mm: every joint in the felt stands open this far in the check, as if badly cut
LIGHT_LIFT = 0.1           # mm: ... and both caps stand this far off their steps, as if on a rough print or on dust
SEAL_LAP_MIN = 0.5         # mm: the felt lies at least this wide against the back's end, all round, the door as far
                           # back as it may stand (``Shell.cover_lip_out``)


def triangles(shape: cq.Shape, tol: float = 0.01) -> np.ndarray:
    """(n, 3, 3) triangles of a shape's skin, within ``tol`` of it. It meshes
    a copy, like ``export_stl``: the mesh would stay on the shape, and slow
    down and change what other checks measure."""
    corners, faces = shape.copy().tessellate(tol, 0.1)
    return np.array([c.toTuple() for c in corners])[np.array(faces)]


def flat_triangles(poly: Polygon, axis: str, at: float, sign: int) -> np.ndarray:
    """(n, 3, 3) triangles of a polygon that lies in the plane ``axis`` =
    ``at``, its coordinates the other two axes in order, facing ``sign``
    along that axis."""
    k = "XYZ".index(axis)
    tri = np.array([list(t.exterior.coords)[:3] for t in shapely.constrained_delaunay_triangles(poly).geoms])
    tri = np.insert(tri, k, at, axis=2)
    away = light.triangle_normals(tri)[0][:, k] * sign < 0
    tri[away] = tri[away, ::-1]
    return tri


def cut_through(shapes: list[cq.Shape], axis: str, at: float) -> Polygon:
    """What a cut in the plane ``axis`` = ``at`` shows of ``shapes``, its
    coordinates the other two axes in order: empty if it misses them all."""
    k = "XYZ".index(axis)
    place, normal = (cq.Vector(*(v * (i == k) for i in range(3))) for v in (at, 1.0))
    knife = cq.Face.makePlane(200, 200, place, normal)
    skins = [triangles(face) for shape in shapes for face in knife.intersect(shape).Faces()]
    return unary_union([Polygon(np.delete(corners, k, axis=1)) for skin in skins for corners in skin])


def film_cells(L: Layout, roll_r: float, size: str) -> np.ndarray:
    """(n, 4, 3) flat cells, about ``LIGHT_CELL`` across, of the film outside
    the cassette (``size``: ``Layout.cassette``): the strand from its lip to
    the take-up, and the roll there (``roll_r``), round and on both sides."""
    f, half = L.p.film, L.p.film.width / 2
    across = np.linspace(-half, half, round(f.width / LIGHT_CELL) + 1)

    def strip(line: list[tuple[float, float]]) -> list:
        """Cells along (x, z) points, over the film's width."""
        return [[(x0, a, z0), (x1, a, z1), (x1, b, z1), (x0, b, z0)]
                for (x0, z0), (x1, z1) in itertools.pairwise(line) for a, b in itertools.pairwise(across)]

    (cx, cz), r0, r1 = L.takeup_c, L.p.mech.takeup_core_r, roll_r + f.thickness
    turn = np.linspace(0, 2 * math.pi, round(2 * math.pi * r1 / LIGHT_CELL) + 1)
    rings = [[(cx + r * math.cos(a), cz + r * math.sin(a)) for a in turn]
             for r in np.linspace(r0, r1, max(1, round((r1 - r0) / LIGHT_CELL)) + 1)]
    ends = [[(x, y, z) for x, z in (p0, p1, q1, q0)] for y in (-half, half) for p, q in itertools.pairwise(rings)
            for (p0, q0), (p1, q1) in itertools.pairwise(zip(p, q, strict=True))]
    strand = LineString(L.film_path(4, roll_r, L.mouth(size))[0]).segmentize(LIGHT_CELL)
    return np.array(strip(list(strand.coords)) + strip(rings[-1]) + ends)


def seal_report(ins: Insert, back: cq.Workplane) -> dict:
    """The pieces of felt at each end must together lie against the back's
    end all round: the frame's end wall, its walls, the door and its end lip
    and, in the openings beside the door (``Layout.side_openings``), the
    back's own foam. ``lap_mm`` is their width there at the narrowest place:
    that of the widest brush that could still go all the way round on both.
    At -X the front strip also stands on M2, which shuts the cut-out in the
    end wall: that floor counts as folded down into the plane of the rest.
    ``back`` is the shell as small as it may be, with the edge of the door's
    lip as far out (``Shell.cover_lip_out``)."""
    s, m = ins.p.shell, ins.p.mech
    inside = Point(s.cover_centre_y, (s.end_wall_top_z + s.cover_lip_z) / 2)

    def closed(contact: Polygon, width: float) -> bool:
        """True if a brush of this width can go round the opening on ``contact``."""
        way = contact.buffer(-width / 2)
        return any(Polygon(hole).contains(inside) for q in getattr(way, "geoms", [way]) for hole in q.interiors)

    lap, felt = {}, ins.felt()
    for side, end, spool in ((1, "+X", "cassette"), (-1, "-X", "takeup")):
        at_end, at_foam = (cut_through([back.val()], "X", side * (x - LIGHT_LAP))
                           for x in (s.cover_end_x, s.corner_foam_x))
        raised = cut_through([felt[f"felt_body_{spool}"].val()], "X", side * (s.corner_foam_x - LIGHT_LAP))
        pieces = ins.seal_pieces(side)
        contact = unary_union([unary_union(list(pieces.values())).intersection(at_end),
                               raised.buffer(LIGHT_LAP, join_style="mitre").intersection(at_foam)])
        if side < 0:
            y0, z0, y1, _ = pieces["front"].bounds
            contact = contact.union(rect(y0, z0 - m.seal_room, y1, z0))
        lo, hi = 0.0, 10.0
        for _ in range(12):
            lo, hi = ((lo + hi) / 2, hi) if closed(contact, (lo + hi) / 2) else (lo, (lo + hi) / 2)
        lap[end] = round(lo, 2)
    return {"ok": min(lap.values()) >= SEAL_LAP_MIN, "lap_mm": lap, "min_mm": SEAL_LAP_MIN}


def open_joints(ins: Insert, side: int) -> list[list[tuple[float, float]]]:
    """Where the joints in the felt at ``side`` come out at its outer edge
    when they stand open by ``LIGHT_JOINT``: (y, z) lines across them,
    anticlockwise round the felt."""
    shut, ajar = (unary_union(list(ins.seal_pieces(side, short).values())) for short in (0.0, LIGHT_JOINT))
    ring = orient(Polygon(shut.exterior)).exterior
    start = ring.project(Point(0, ins.L.rear_z))                # the middle of the cap's strip: no joint lies there
    edge = LineString([*substring(ring, start, ring.length).coords, *substring(ring, 0, start).coords[1:]])
    out = []
    for slit in shut.difference(ajar).geoms:
        ends = [edge.project(Point(corner)) for corner in slit.exterior.coords if edge.distance(Point(corner)) < 1e-6]
        out.append([edge.interpolate(at).coords[0] for at in (min(ends) - LIGHT_LAP, max(ends) + LIGHT_LAP)])
    return out


def edges_in(ring: Polygon, area: Polygon) -> list[list[tuple[float, float]]]:
    """The parts of a polygon's outer edges that lie in ``area``, each as two
    points, all running the way the ring does."""
    out = []
    for a, b in itertools.pairwise(ring.exterior.coords):
        part = LineString([a, b]).intersection(area)
        if part.length > 1e-6:
            out.append(sorted(part.coords, key=functools.partial(math.dist, a)))
    return out


def light_mouths(ins: Insert, parts: dict[str, cq.Workplane]) -> dict[str, np.ndarray]:
    """The gaps through which daylight can come into the shut back, each as a
    mouth for ``light.DarkBox``: triangles across it that face inwards.

    They are found on the built parts, at each end: round the door's end,
    between the back's end face and the insert's outer plate, all along the
    outline where the two face each other; where that end face has an opening
    at both sides, between the end wall's corner and the door, across that,
    in as far as the back's own foam (``Insert._frame_corners``); at the
    joints in the felt there, as far open as ``LIGHT_JOINT``; round the cap,
    in the rear plane outside the door; and round the knob's shaft, at the end
    of its bearing. (Light can come under the seats too: the mouth round the
    door's end lies inside them.)"""
    L, s, m = ins.L, ins.p.shell, ins.p.mech
    insert = [parts[name].val() for name in ("body", *CAPS)]
    back = ins.dummy_shell(s.cover_lip_out)                               # its end faces, with no openings in them
    beside_door = rect(-60, s.end_wall_corner_z - LIGHT_LAP, 60, s.cover_end_hinge_z + LIGHT_LAP)

    def without_slits(poly: Polygon) -> Polygon:
        """Closed where a slit is narrower than two of the gap round the caps."""
        return poly.buffer(m.cap_gap, join_style="mitre").buffer(-m.cap_gap, join_style="mitre")

    def in_plane(gap: Polygon, axis: str, at: float, sign: int) -> np.ndarray:
        """A gap that a cut ``axis`` = ``at`` shows, facing ``sign``."""
        gap = gap.buffer(LIGHT_LAP)
        return np.concatenate([flat_triangles(q, axis, at, sign) for q in getattr(gap, "geoms", [gap])])

    out = {}
    for side, spool in ((1, "cassette"), (-1, "take-up")):
        x0, x1 = side * s.cover_end_x, side * L.seal_x                    # the back's end face, and the plate's
        lo, hi = sorted((x0 - side * LIGHT_LAP, x1 + side * LIGHT_LAP))

        def across(line: list[tuple[float, float]], lo: float = lo, hi: float = hi) -> np.ndarray:
            """From one face to the other along a (y, z) line; it faces
            inwards where the line runs anticlockwise round the inside."""
            return light.quads_to_triangles(np.array(
                [[(lo, *a), (hi, *a), (hi, *b), (lo, *b)] for a, b in itertools.pairwise(line)]))

        facing = [without_slits(cut_through(shapes, "X", x)) for shapes, x in
                  (([back.val()], x0 - side * LIGHT_LAP), (insert, x1 + side * LIGHT_LAP))]
        whole = [unary_union([Polygon(q.exterior) for q in getattr(g, "geoms", [g])]) for g in facing]
        both = max(getattr(g := whole[0].intersection(whole[1]).buffer(-LIGHT_LAP), "geoms", [g]), key=lambda q: q.area)
        out[f"door's end, {spool}"] = across(orient(both).exterior.coords)
        to_foam = sorted((side * (s.corner_foam_x - LIGHT_LAP), x0))
        out[f"beside the door, {spool}"] = np.concatenate(
            [across(line, *to_foam) for line in edges_in(orient(both), beside_door)])
        out[f"felt's joints, {spool}"] = np.concatenate([across(line) for line in open_joints(ins, side)])
        z = L.rear_z - LIGHT_LAP / 2
        rear = cut_through(insert, "Z", z)
        out[f"cap's edge, {spool}"] = in_plane(
            without_slits(rear).difference(rear).intersection(beyond(side, L.slot_x1)), "Z", z, -1)
        shaft, bore = (Point(L.spool_c(side)).buffer(r, CIRCLE_SEGS)
                       for r in (m.shaft_d / 2 - LIGHT_LAP, m.shaft_ream_d / 2 + LIGHT_LAP))
        out[f"knob's shaft, {spool}"] = flat_triangles(bore.difference(shaft), "Y", L.boss_y1 + LIGHT_LAP / 2, 1)
    return out


def caps_lifted(pieces: dict[str, cq.Workplane]) -> dict[str, cq.Workplane]:
    """Parts or felt, by name, with the caps and what sticks on them
    ``LIGHT_LIFT`` to the rear; the rest as it is."""
    on_caps = {name for cap in CAPS for name in (cap, *felt_on(cap, pieces))}
    return {name: wp.translate((0, 0, LIGHT_LIFT)) if name in on_caps else wp for name, wp in pieces.items()}


def light_report(ins: Insert, parts: dict[str, cq.Workplane]) -> dict:
    """How long the shut back can lie in open shade before ``LIGHT_ISO`` film
    shows a leak, for each way in (``light_mouths``): traced through the
    built ``parts`` with the felt in place, once with dull black walls and
    once with shiny ones; None is longer than the trace can tell. The felt is
    dull in both, and so is the paint round the caps (``Insert.paint_zone``).

    The back is as leaky as it may be: its frame as small, the edge of the
    door's lips as far out (``Insert.dummy_shell``). Every joint in the felt
    stands open by ``LIGHT_JOINT``, and both caps stand ``LIGHT_LIFT`` off
    their steps, though the door's springs press them down: neither a blunt
    knife nor a bit of dust may let light in. The camera or the dark slide
    closes the front. The cassette in it is the smallest: beside that one the
    most light gets past. ``without_felt_s`` is what is left of the time, with
    dull walls, if the felt is forgotten.

    ``strays`` counts light that got out of the box, from the film, other
    than through a mouth: a way in that ``light_mouths`` does not know."""
    def skin(*pieces: cq.Workplane) -> np.ndarray:
        """The triangles of all these."""
        return np.concatenate([triangles(q) for wp in pieces for q in wp.vals()])

    front = box(-46, 46, -45, 45, -6.0, -4.9)
    cassette, springs = ins.dummy_cassette("smallest"), ins.dummy_door_springs()
    back = ins.dummy_shell(ins.p.shell.cover_lip_out, least=True)
    zones = {cap: ins.paint_zone(side) for cap, side in zip(CAPS, (1, -1), strict=True)}
    paint = {name: parts[name].intersect(zone)
             for name, zone in {**zones, "body": functools.reduce(cq.Workplane.union, zones.values())}.items()}
    paint, felt, parts = (caps_lifted(pieces) for pieces in (paint, ins.felt(short=LIGHT_JOINT), parts))
    mouths = light_mouths(ins, parts)
    film = film_cells(ins.L, ins.L.takeup_full_r, "smallest")
    unpainted = {name: parts[name].cut(on) for name, on in paint.items()}
    printed = skin(*{**parts, **unpainted}.values(), back, front, cassette, springs)
    painted, seals = skin(*paint.values()), skin(*felt.values())

    def told(seconds: float) -> float | None:
        """A time in two digits; None if no light came."""
        return float(f"{seconds:.2g}") if seconds < math.inf else None

    def dark_box(*matt: np.ndarray) -> light.DarkBox:
        """The shut back, with these walls matt."""
        walls = np.concatenate([printed, *matt])
        return light.DarkBox(walls, film, list(mouths.values()), matt=np.arange(len(walls)) >= len(printed))

    closed, bare = dark_box(painted, seals), dark_box(painted)
    strays = closed.strays()
    shown = {}
    for look, finish in LIGHT_FINISHES.items():
        fog = closed.fog(finish, LIGHT_RAYS)
        shown[look] = {"seconds": told(fog.seconds(LIGHT_ISO)),
                       "at_mm": film[fog.brightest].mean(axis=0).round(1).tolist(),
                       "by_opening_s": {name: told(fog.seconds(LIGHT_ISO, i)) for i, name in enumerate(mouths)}}
    dark = all(r["seconds"] is None or r["seconds"] >= LIGHT_MIN_S for r in shown.values())
    return {"ok": dark and not len(strays), "iso": LIGHT_ISO, "limit_s": LIGHT_MIN_S, "strays": len(strays),
            "stray_mm": strays[:5].round(1).tolist(), "joints_open_mm": LIGHT_JOINT, "caps_off_mm": LIGHT_LIFT, **shown,
            "without_felt_s": told(bare.fog(light.DULL, LIGHT_RAYS).seconds(LIGHT_ISO))}


def layout_report(p: Params, body: cq.Workplane) -> dict:
    """Key layout numbers for report.json: size of the built ``body``, film
    path, axes."""
    L, s = Layout(p), p.shell
    bb = body.val().BoundingBox()
    end = s.original_overall_x / 2
    return {
        "body_bbox_mm": [round(v, 2) for v in (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)],
        "overall_x_mm": round(bb.xlen, 2),
        "original_overall_x_mm": s.original_overall_x,
        "past_original_end_mm": {"+X (cassette)": round(bb.xmax - end, 1), "-X (take-up)": round(-bb.xmin - end, 1)},
        "frame_mm": [round(L.window_x[1] - L.window_x[0], 2), p.film.width],
        "window_x_mm": [round(x, 2) for x in L.window_x],
        "frame_pitch_mm": round(L.frame_pitch, 2),
        "sprocket_pitch_r": round(L.sprocket_rp, 3),
        "sprocket_wrap_deg": round(L.film_path()[1], 1),
        "capstan_centre": [round(v, 2) for v in L.capstan_c],
        "detent_teeth": L.detent_teeth,
        "frames_per_36exp": int(36 * 38.0 // L.frame_pitch),
        "roller_centre": [round(v, 2) for v in L.roller_c],
        "cassette_axis_xz": [round(v, 2) for v in L.cassette_c],
        "takeup_axis_xz": [round(v, 2) for v in L.takeup_c],
        "mouth_xz": [round(v, 2) for v in L.mouth()],
        "film_turn_at_lip_deg": round(L.mouth_turn_deg(), 1),
        "takeup_full_r": round(L.takeup_full_r, 2),
        "knob_y_mm": {"neck": round(L.knob_y0, 2), "rim": round(L.knob_rim_y, 2), "outer_face": round(L.knob_y1, 2)},
    }


def export_stl(path: Path, *parts: cq.Workplane) -> None:
    """Write ``parts`` to one STL file, each where it is. Every STL is meshed
    alike: within 0.01 mm of the model, finer than any printer makes it. It
    meshes copies: a mesh stays on its shape, and a check that measures
    triangles (``print_overhangs``) would then depend on what was written."""
    shapes = [shape.copy() for wp in parts for shape in wp.vals()]
    cq.exporters.export(cq.Workplane("XY").newObject(shapes), str(path), tolerance=0.01, angularTolerance=0.1)


def felt_on(part: str, felt: dict[str, T]) -> dict[str, T]:
    """Those pieces of ``Insert.felt`` that the printed ``part`` carries."""
    return {name: piece for name, piece in felt.items() if name.startswith(f"felt_{part}")}


def step_assembly(parts: dict[str, cq.Workplane], rods: dict[str, cq.Workplane], felt: dict[str, cq.Workplane],
                  dummies: dict[str, cq.Workplane]) -> cq.Assembly:
    """Everything in its place, by name and in colour, to look at in a STEP
    viewer. The felt hangs under the part that carries it, so that hiding a
    cap hides its felt too."""
    whole = cq.Assembly(name="saburo")
    for name, wp in parts.items():
        printed = cq.Color(0.25, 0.25, 0.28) if name == "body" else cq.Color(0.85, 0.55, 0.15)
        node = cq.Assembly(wp, name=name, color=printed)
        for own, piece in felt_on(name, felt).items():
            node.add(piece, name=own, color=cq.Color(0.1, 0.1, 0.1))
        whole.add(node)
    for others, colour in ((rods, cq.Color(0.7, 0.7, 0.72)), (dummies, cq.Color(0.3, 0.6, 0.9, 0.35))):
        for name, wp in others.items():
            whole.add(wp, name=name, color=colour)
    return whole


def export_all(out: Path, p: Params = V1) -> dict:
    """Write STL per printed part, all of them on one plate, and the insert
    put together (parts, rods and felt) to look at; the STEP assembly (parts,
    rods, felt, dummies), the body alone as STEP (``saburo_body.step``, beside
    ``out``) and report.json with every check.

    Every part, the rods, the felt, the dummies, the checks and the layout
    report are built through ``recorded``, so the report also says which
    parameters each of them reads; a parameter that nothing reads fails the
    build.
    """
    out.mkdir(parents=True, exist_ok=True)
    (out / "stl").mkdir(exist_ok=True)
    for old in (out / "stl").glob("*.stl"):
        old.unlink()
    docs = parameter_docs(p)
    used_by: dict[str, set[str]] = {d.name: set() for d in docs}

    def run(consumer: str, build: Callable[[Insert], T]) -> T:
        """Build through ``recorded`` and credit what it read to ``consumer``."""
        result, used = recorded(p, build)
        for name in used:
            used_by[name].add(consumer)
        return result

    parts = {name: run(name, lambda ins, n=name: ins.part_builders()[n]()) for name in Insert(p).part_builders()}
    rods = run("rods", lambda ins: ins.hardware())
    felt, strips = run("felt", lambda ins: (ins.felt(), ins.felt_strips()))
    dummies = run("dummies", lambda ins: ins.dummies())
    for name, wp in parts.items():   # each in its print pose, on the bed: ready to slice
        export_stl(out / "stl" / f"{name}.stl", on_bed(wp, PRINT_POSE[name]))
    gauge = run("fit_gauge", lambda ins: ins.fit_gauge())    # a test piece on its own: not on the plate
    export_stl(out / "stl" / "fit_gauge.stl", on_bed(gauge, PRINT_POSE["body"]))
    plate, plate_info = print_plate(parts)   # and all of them (copies too) on one bed, in one file
    export_stl(out / "saburo_plate.stl", plate)
    cq.exporters.export(parts["body"], str(out.resolve().parent / "saburo_body.step"))
    whole = run("bow_spring", lambda ins: ins.in_place(parts))
    step_assembly(whole, rods, felt, dummies).save(str(out / "saburo_assembly.step"))
    export_stl(out / "saburo_assembled.stl", *whole.values(), *rods.values(), *felt.values())   # to look at only
    back = run("checks", lambda ins: ins.dummy_shell(ins.p.shell.cover_lip_out, least=True))
    stops = run("checks", lambda ins: cassette_stops(ins, parts["body"], parts["cap_cassette"]))
    in_back = {k: dummies[k] for k in ("DUMMY_cassette", "DUMMY_takeup_full")}
    checks = {
        "interference": interference_report({**whole, **rods, **felt, **dummies}),
        "meshes": run("checks", lambda ins: mesh_report(ins.p)),
        "supports": run("checks", lambda ins: support_report(ins.p)),
        "springs": run("checks", lambda ins: spring_report(ins.p)),
        "film": run("checks", lambda ins: film_report(ins, whole, stops)),
        "turning": turning_report(whole),
        "hold": hold_report({**whole, **rods}),
        "cassette": run("checks", lambda ins: cassette_report(ins, parts["body"], parts["cap_cassette"],
                                                              parts["rewind_fork"].union(rods["rod_E"]), stops)),
        "door": run("checks", lambda ins: door_report(ins, {**whole, **rods, **in_back})),
        "lips": run("checks", lambda ins: lip_report(ins, whole)),
        "lids": run("checks", lambda ins: lid_report(ins, {**whole, **rods, **in_back}, dummies["DUMMY_door_springs"])),
        "seals": run("checks", lambda ins: seal_report(ins, back)),
        "light": run("checks", lambda ins: light_report(ins, {**whole, **rods})),
        "front": run("checks", lambda ins: front_report(ins, {**whole, **rods})),
        "play": run("checks", lambda ins: play_report(ins, whole)),
        "fit_gauge": run("checks", lambda ins: gauge_report(ins, gauge)),
        "print": print_report(parts["body"]),
        "walls": wall_report(parts),
        "print_poses": {name: on_bed_report(wp, PRINT_POSE[name]) for name, wp in parts.items()},
        "print_plate": {"bed_mm": list(PRINT_BED), "file": "saburo_plate.stl", **plate_info},
        # a part that falls apart in pieces prints as loose pieces, and one whose skin is not closed not at all
        "pieces": {name: len(wp.val().Solids()) for name, wp in parts.items()},
        "broken": [name for name, wp in {**whole, **rods, **felt}.items() if not wp.val().isValid()],
    }
    layout = run("report", lambda ins: layout_report(ins.p, parts["body"]))
    checks["unused_parameters"] = [name for name, users in used_by.items() if not users]
    report = {
        "params": asdict(p),
        "parameters": [{"name": d.name, "value": d.value, "unit": d.unit, "meaning": d.meaning,
                        "used_by": sorted(used_by[d.name])} for d in docs],
        "layout": layout,
        "rods": [{"key": r.key, "use": r.use, "d_mm": r.d, "length_mm": r.length, "glue": r.glue}
                 for r in Insert(p).rods()],
        "felt": [asdict(strip) for strip in strips],
        "checks": checks,
    }
    (out / "report.json").write_text(json.dumps(report, indent=2))
    return report


def failures(report: dict) -> list[str]:
    """Names of the checks that failed (empty when all pass)."""
    c = report["checks"]
    bad = [f"interference {r['a']} x {r['b']}" for r in c["interference"] if not r["expected"]]
    bad += [f"mesh {r['pair']}" for r in c["meshes"] if not r["ok"]]
    bad += [f"support {r['part']}" for r in c["supports"] if not r["ok"]]
    bad += [f"spring {r['part']}" for r in c["springs"] if not r["ok"]]
    bad += [] if c["film"]["ok"] else ["film path"]
    bad += [] if c["turning"]["ok"] else ["turning parts rub"]
    hold = c["hold"]
    bad += [f"nothing holds {way}" for way in hold["loose"]] + [f"no way out for {way}" for way in hold["stuck"]]
    bad += [] if min(hold["noses_bear_mm2"].values()) >= hold["min_mm2"] else ["carrier's noses off the side walls"]
    bad += [] if c["cassette"]["ok"] else ["cassette"]
    bad += [] if c["door"]["ok"] else ["door swing"]
    bad += [] if c["lips"]["ok"] else ["the door's end lips in their grooves"]
    bad += [] if c["lids"]["ok"] else ["the door's springs on the caps"]
    bad += [] if c["seals"]["ok"] else ["felt against the back's ends"]
    bad += [] if c["light"]["ok"] else ["light leak"]
    bad += [] if c["front"]["ok"] else ["fit on the frame"]
    bad += [] if c["play"]["ok"] else ["sideways play in the frame"]
    bad += [] if c["fit_gauge"]["ok"] else ["fit gauge"]
    bad += [] if c["print"]["ok"] else ["body overhang"]
    bad += [f"{name} has a wall too thin to print" for name in c["walls"]["thin"]]
    bad += [f"{name} has no flat face on the bed" for name, r in c["print_poses"].items() if not r["ok"]]
    bad += [f"{name} is {n} separate pieces" for name, n in c["pieces"].items() if n != 1]
    bad += [f"{name} is not a valid solid" for name in c["broken"]]
    bad += [f"parameter {name} is read by nothing" for name in c["unused_parameters"]]
    return bad


def main() -> int:
    """Rebuild, print a summary of every check, return the exit status."""
    rep = export_all(HERE / "out")
    c = rep["checks"]
    print(json.dumps(rep["layout"], indent=2))
    print("\nInterference (!! = unexpected):")
    for r in c["interference"]:
        print(f"  {'ok ' if r['expected'] else '!! '}{r['a']:>20} x {r['b']:<20} {r['volume_mm3']:10.3f}")
    print("\nGear meshes:")
    for r in c["meshes"]:
        print(f"  {'ok ' if r['ok'] else '!! '}{r['pair']:<30} {r['detail']}")
    print("\nSupports:")
    for r in c["supports"]:
        print(f"  {'ok ' if r['ok'] else '!! '}" + ", ".join(f"{k}={v}" for k, v in r.items() if k != "ok"))
    print("\nSprings:")
    for r in c["springs"]:
        print(f"  {'ok ' if r['ok'] else '!! '}" + ", ".join(f"{k}={v}" for k, v in r.items() if k != "ok"))
    print(f"\nFilm path: {c['film']}")
    print(f"Turning parts, gaps under {TURN_LOOK:g} mm: {c['turning']}")
    print(f"What holds each part: {c['hold']}")
    print(f"Cassette: {c['cassette']}")
    print(f"Door swing: {c['door']}")
    print(f"Door's end lips in their grooves: {c['lips']}")
    print(f"Door's springs on the caps: {c['lids']}")
    print(f"Felt against the back's ends: {c['seals']}")
    lit = c["light"]
    print(f"Light, ISO {lit['iso']} film in open shade shows it after (None: longer than can be told; "
          f"limit {lit['limit_s']:g} s; the felt's joints {lit['joints_open_mm']:g} mm open, "
          f"the caps {lit['caps_off_mm']:g} mm off their steps):")
    for look in LIGHT_FINISHES:
        print(f"  {look:<5} walls {lit[look]['seconds']} s; by opening: {lit[look]['by_opening_s']}")
    print(f"  without the felt, dull walls: {lit['without_felt_s']} s")
    print(f"  light that got out another way: {lit['strays']} rays {lit['stray_mm'] or ''}")
    fr = c["front"]
    print(f"On the frame: seats on M2 {fr['seat_on_M2_mm2']} mm2, body elsewhere {fr['body_off_seats_mm']} off, "
          f"pressure plate {fr['gaps_mm']['pressure_plate']} off rails A, too close: {fr['too_close'] or 'none'}")
    for door in ("open", "shut"):
        print(f"Sideways play, door {door}: {c['play'][door]}")
    print(f"Fit gauge: {c['fit_gauge']}")
    print("\nPrint poses (STLs are written so, on the bed):")
    for name, r in c["print_poses"].items():
        print(f"  {'ok ' if r['ok'] else '!! '}{name:<16} up {r['up']}  bed {r['bed_mm2']:7.1f} mm2  "
              f"overhang {r['overhang_mm2']:4d} mm2  height {r['height_mm']:5.1f} mm")
    print(f"All parts on one {PRINT_BED[0]:g} x {PRINT_BED[1]:g} mm bed: out/saburo_plate.stl, "
          f"{c['print_plate']['footprint_mm'][0]} x {c['print_plate']['footprint_mm'][1]} mm")
    print(f"Body print, {c['print']['orientation']}: {c['print']['overhang_mm2']} mm2 to support "
          f"(limit {c['print']['limit_mm2']:g})")
    print(f"Walls thinner than {c['walls']['min_mm']:g} mm ({c['walls']['fine_min_mm']:g} in {' and '.join(FINE)}): "
          f"{c['walls']['thin'] or 'none'}")
    print(f"Pieces per part: {'all one solid' if set(c['pieces'].values()) == {1} else c['pieces']}; "
          f"not valid: {c['broken'] or 'none'}")
    print(f"Parameters: {len(rep['parameters'])}, read by nothing: {c['unused_parameters'] or 'none'}")
    print("\nRods: " + ", ".join(f"{r['key']} Ø{r['d_mm']:g} x {r['length_mm']:g} mm" for r in rep["rods"]))
    print("Felt: " + ", ".join(f"{q['count']} of {q['width']:g} x {q['length']} mm ({q['use']})" for q in rep["felt"]))
    bad = failures(rep)
    print(f"\n{'ALL CHECKS PASS' if not bad else 'FAILED: ' + '; '.join(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
