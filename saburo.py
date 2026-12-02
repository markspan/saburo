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
Saburo v1: parametric CadQuery model of a manual-advance 135 insert that
replaces the 120/220 insert ("magazine") of a Bronica ETR E220 back.

What the shell gives us (measured 2026-11-25, see measurements.md)
------------------------------------------------------------------
* The shell's back frame carries the film rails. Inner rails A (top = film
  plane) at |x| = 28.88, outer rails B 0.10 mm higher at |x| = 33.15. The 645
  aperture is 55.8 (X) x 42.0 (Y).
* The rear cover (the door) is a U-channel hinged along X. At each X end a
  0.7 wall closes the interior (|x| 36.55 to 37.25): the frame's end wall up
  to 3.0 behind rail A, the door's end lip above it. The insert's end plates
  straddle it like the original 220 insert's end blocks (2026-11-26): inner
  flange inside, the wall in a slot, outer plate outside, standing on the
  shell 2.0 in front of rail A. The door's lip swings into the slot in its
  own plane, so the door shuts without meeting anything, and the slot is the
  light trap. The insert is located by the slots and clamped by the closing
  door; it has no lock features.
* On the hinge side (+Y) the door's hinge needs the room the original leaves
  between its legs: past the inner edge of its hinge-side roller, nothing.
* Behind the film plane there is ~35.6 mm of depth, ~58-61 mm of width (Y),
  but only ~69 mm of length (X) between the end plates.

Design (all manual, no camera coupling)
---------------------------------------
* 35 mm film runs along X (the 56 mm side of the aperture): frames are
  55.8 x 35 mm with the perforations exposed (full gate). A 24 x 54 gate/mask
  in the shell aperture can be added later without changing this insert.
* At each X end the film makes a tight U-turn (r = 3 mm) around a roller that
  sits behind the film, so only the film base touches it, and runs back
  inward behind the pressure plate to the cassette (+X) and take-up (-X).
* Metering: the -X U-turn roller is a 4-tooth sprocket engaging both
  perforation rows (~153 deg wrap: 1-2 teeth engaged per row; the film
  drives it, so the load is only the detent). It sits ~1 mm higher than a plain roller so
  a tooth at the bottom of the turn clears rail B. A 12:39 spur pair turns the
  detent wheel once per 13 perforations (61.75 mm): one click per frame,
  positive and slip-free.
* Advance: knob on the -X end plate -> 1:1 miter pair -> take-up spool.
* Rewind: knob on the +X end plate -> pinion -> crown wheel on the rewind fork,
  which engages the cassette spool. (A miter pair does not fit: there is no
  room beyond the spool end.)
* Body: two end plates (outline traced from the original end frame; flange,
  slot and core round the back's end wall) joined by two side walls; roller brackets hang down from the end
  plates into the shell; the pressure plate is sprung from a carrier bar.
* Supports: every turning part has two radial supports and an axial stop
  each way. The knob shafts run in reamed bores (end plate plus a tube or a
  boss); rods are glued at one end only; the plate has two posts so it
  cannot turn. The cassette rides on its own spool, and a bar under its lip
  stops it turning with the film. ``support_report`` checks the numbers.

Coordinates (assembly frame, mm)
--------------------------------
Origin: aperture centre on the film plane (top of inner rails A).
+X along the film towards the cassette, +Y across the film towards the cover
hinge (assumed, see measurements.md), +Z towards the rear of the camera.

Units are millimetres and degrees. A positive rotation about +Y turns
clockwise as seen from -Y (the view of the XZ sections), which is the way
the film drags the cassette shell during advance.

Structure of this file
----------------------
1. Parameters: ``Shell`` (measured), ``Film`` (ISO 1007), ``Mech`` (design
   choices), bundled in ``Params``; ``V1`` is the measured configuration.
2. ``Layout``: positions shared by several parts (numbers only, no solids).
3. Geometry helpers: gear profiles, primitive solids, axis mapping.
4. ``Journal`` and ``Rod``: the knob-shaft bearings and the steel rods.
5. ``Insert``: one method per part, plus collections.
6. Checks and export: interference (rods included, gear meshes with a volume
   limit), gear kinematics, supports, cassette path and stops; STL, STEP
   and report.json.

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
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import TypeVar

import cadquery as cq
import numpy as np
from OCP.BRepAdaptor import BRepAdaptor_Surface
from shapely import affinity
from shapely.geometry import Polygon
from shapely.geometry import box as rect
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
T = TypeVar("T")

# --------------------------------------------------------------------------- #
# Parameters
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class Shell:
    """Measured E220 shell and cover geometry (see measurements.md)."""

    inner_rail_x: float = 28.875       # inner rails A, centre |x| (edges 59.7 / 55.8 apart)
    inner_rail_w: float = 1.95         # inner rail A width
    outer_rail_x: float = 33.15        # outer rails B, centre |x| (edges 68.1 / 64.5 apart)
    outer_rail_w: float = 1.80         # outer rail B width
    outer_rail_step: float = 0.10       # B top above A top (towards the rear)
    rail_half_len: float = 24.0         # ASSUMED: rails run to about |y| = 24
    wall_x: float = 36.55               # shell side walls, interior half-length
    aperture_half_y: float = 21.0       # C bar to C bar = 42.0
    cover_end_x: float = 37.2           # cover tunnel 74.4 long
    cover_centre_y: float = 1.0         # cover centre relative to aperture centre
    cover_rim_z: float = 7.85           # top of the cover's high walls
    cover_half_w_rim: float = 30.5      # 61.0 inside at the rim
    cover_half_w_floor: float = 29.22   # 58.44 inside at the floor
    cover_floor_z: float = 38.15        # inside floor, centre
    cover_floor_z_ends: float = 36.05   # inside floor near the open ends
    cover_end_chamfer_len: float = 4.0  # ASSUMED: inner chamfers at the open ends
    end_rest_z: float = -2.0            # M2: surfaces the end blocks stand on, outside the end walls
    end_wall_t: float = 0.7             # G5: end wall of the interior (frame wall + door lip), from wall_x out
    end_wall_top_z: float = 3.0         # G4: top of the frame's end wall (the door lip carries on above it)
    strip_z: float = -0.8               # M3: strips between the C bars and the frame's long walls
    strip_w_hinge: float = 8.3          # M3: strip width, hinge side (+Y)
    strip_w_other: float = 6.5          # M3: strip width, other side
    roller_inner_y: float = 22.15       # R1-R3: original hinge-side roller's inner edge, from the cover centre
    hinge_free_half_x: float = 24.0     # ASSUMED (photo): hinge side open between the original's legs, |x| <
    cover_t: float = 0.7                # door sheet thickness at its open ends (caliper)
    hinge_y: float = 37.5               # ASSUMED: door hinge axis, |y| from the cover centre (outline bump)
    hinge_z: float = 9.0                # ASSUMED: door hinge axis height
    original_overall_x: float = 91.4    # whole back across the 220 insert end frames


@dataclass(frozen=True)
class Film:
    """135 film and cassette (ISO 1007; cassette Ø per mraggett.wordpress.com)."""

    width: float = 35.0                # film width
    thickness: float = 0.13            # film thickness, base and emulsion
    roll_length: float = 1600.0        # 36 exposures and leader: sizes the full take-up roll
    perf_pitch: float = 4.75           # perforation pitch (KS)
    perf_row_y: float = 13.84          # perforation row centre (rows 24.89 apart, inner edges)
    cassette_r: float = 12.55          # 25.1 mm shell
    cassette_half_len: float = 19.25   # half the shell length over the end caps (38.5)
    spindle_len: float = 5.3           # long spool end beyond the shell (rewind fork side, -Y)
    spindle_r: float = 3.6             # long spool end radius
    spindle_bore_r: float = 2.5        # MEASURE with the fork test print
    hub_len: float = 1.4               # short spool end beyond the shell (cradle side, +Y)
    hub_r: float = 3.4                 # short spool end radius
    mouth_depth: float = 3.8           # lip (felt mouth) beyond the shell; modelled as a box
    mouth_width: float = 8.0           # lip width across the slot (modelled)


@dataclass(frozen=True)
class Mech:
    """Insert mechanism: free design choices (mm and degrees). Positions are
    in assembly coordinates (see the module docstring)."""

    # metering ---------------------------------------------------------------
    frame_perfs: int = 13              # 13 x 4.75 = 61.75 mm pitch: 55.8 frame + 5.95 gap
    roller_r: float = 3.0              # idler U-turn roller (film bend radius)
    sprocket_teeth: int = 4            # capstan sprocket, per perforation row
    tooth_h: float = 0.8               # radial height above the hub
    tooth_w: float = 1.5               # along the film at the base (perforation 1.98)
    tooth_wy: float = 2.2              # across the film at the base (perforation 2.79)
    tooth_clear_b: float = 0.2         # tooth tip above rail B at the bottom of the turn
    roller_gear_teeth: int = 12        # capstan gear; detent = 12 * 13 / 4 = 39
    roller_gear_m: float = 0.4         # module of the capstan gear / detent wheel pair
    detent_angle_deg: float = 20.0     # detent wheel direction from the capstan, +Z towards +X (clear of the hinge)
    # pressure plate -----------------------------------------------------------
    plate_half_x: float = 30.1         # plate covers rails A (|x| 27.9..29.85) with margin
    plate_half_y: float = 17.0         # just inside the film width (35)
    plate_notch_x: float = 28.4        # plate stops here in the perforation rows (-X end)
    plate_t: float = 1.2               # plate thickness
    bow_preload: float = 0.6           # bow spring compression with film under the plate
    bow_y: float = 9.0                 # the two bow springs' centre planes, |y|
    bow_w: float = 3.2                 # bow spring width (Y)
    bow_t: float = 0.8                 # bow spring thickness: printed flat, 4 layers of 0.2
    bow_end_in: float = 6.0            # the bends start this far in from the plate's ends
    bow_foot_len: float = 3.0          # flat end of each strip past the bend, glued in a groove in the plate
    bow_groove_d: float = 0.6          # foot groove depth in the plate's back (plate_t 1.2: 0.6 left)
    bow_glue_gap: float = 0.1          # groove clearance round the foot, each side, for the glue
    carrier_z0: float = 7.0            # underside of the carrier bar (bows push against it)
    carrier_t: float = 2.5             # carrier bar thickness
    # spools -------------------------------------------------------------------
    cassette_x: float = 19.0           # cassette axis X position (the axis runs along Y)
    cassette_z: float = 22.6           # cassette axis height behind the film plane
    takeup_x: float = -12.0            # low and inward: maximises sprocket wrap (~153 deg)
    takeup_z: float = 17.0             # take-up axis height behind the film plane
    takeup_core_r: float = 6.0         # take-up core radius (first turn of film)
    takeup_half_len: float = 17.8      # core half-length along Y (film 35 wide)
    leader_slot_w: float = 1.2         # take-up leader slot width (ISO 1019 spool slots: 0.7 to 1.5)
    leader_slot_half_len: float = 16.0 # leader slot runs |y| <= this: any tongue, or a straight-cut end
    leader_slot_offset: float = 2.6    # leader slot's centre plane from the core axis: passes rod C
    # gears and drive ------------------------------------------------------------
    miter_m: float = 0.6               # advance: 1:1 miter pair, shaft (X) to take-up (Y)
    miter_teeth: int = 12              # teeth on each miter
    miter_face: float = 2.0            # face width along the cone
    crown_teeth: int = 26              # rewind: crown wheel on the fork ...
    crown_m: float = 0.5               # module of the crown wheel and its pinion
    pinion_teeth: int = 8              # ... driven by the pinion on the rewind shaft
    pinion_w: float = 2.4              # covers the crown's 2.2 mm tooth length
    tine_len: float = 2.5              # rewind fork tines into the cassette spool
    capstan_hub_r: float = 1.5         # runs in the +Y bracket, carries the glued gear
    # body and fits ----------------------------------------------------------------
    wall: float = 1.6                  # side-wall thickness (and other thin walls)
    end_plate_out: float = 6.0         # outer plate thickness (X), outside the slot
    end_gap: float = 75.0              # between the outer plates' inner faces (Mark's end blocks, 2026-12-02)
    slot_w: float = 1.0                # end-plate slot for the 0.7 end wall (original 0.8; 1.0 to print)
    flange_t: float = 1.0              # inner flange, inside the end wall (Mark's; the original's is 1.5)
    door_gap: float = 0.25             # door (and frame) to the core and flange of the end plates
    end_relief: float = 0.5            # end plate front stands this far off M2, except its seat
    end_seat_w: float = 1.5            # seat: the strip of the end plate front beside the end wall, on M2
    wall_z0: float = 9.2               # side walls and brackets start here, above the door rim (7.85)
    wall_step: float = 2.5             # near the ends a side wall steps in this far, over this length
    wall_joint_h: float = 8.0          # ... from the shell top up this far (clear of the rewind pinion)
    axle_d: float = 2.0                # steel rod for spools/rollers/wheels
    shaft_d: float = 4.0               # knob shafts (printed)
    clearance: float = 0.3             # general gap between parts that must not touch
    bore_clear: float = 0.15           # radial clearance: rod in a printed hole
    wall_top_gap: float = 0.45         # side walls and plate backs stop this far below the door's floor
    floor_rise_margin: float = 1.0     # full-height walls stop this far before the door's end chamfers
    # supports (README "Supports") -------------------------------------------
    # Every turning part has two radial supports and a stop in both axial
    # directions; support_report() checks the numbers below.
    shaft_ream_d: float = 4.1          # knob-shaft bearings, reamed with a drill after printing
    bearing_wall: float = 1.7          # wall around the knob-shaft bearings
    axial_gap: float = 0.2             # play at each thrust face and between knob and end plate
    play_limit_m: float = 0.25         # design rule: radial play at a gear <= this many modules
    rewind_hub_r: float = 2.4          # pinion hub, outward stop on the rewind bearing
    post_y: float = 14.0               # twin pressure-plate posts at (0, +-post_y): no rotation
    post_r: float = 1.4                # post radius (holes in the carrier add bore_clear)
    plate_travel: float = 0.5          # retainer gap; < bow_preload, so the bows stay loaded
    retainer_t: float = 1.0            # retainer bar glued on the post tops
    notch_clear: float = 0.8           # plate notch clearance around the teeth, each side
    lip_gap: float = 0.5               # cassette lip to its stop bar (rotation before contact)
    lip_bar_w: float = 2.5             # stop bar width along X
    lip_bar_z0: float = 4.0            # stop bar underside: clear of the plate bows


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
    width at each height of the cover's inside (``cover_inner``), outside
    (``cover_outer``) or the original insert's end frame (``frame_original``,
    y about its own centre; made by ``tools/digitise_tracing.py``)."""
    return np.loadtxt(HERE / "data" / f"{name}.csv", delimiter=",")


def end_block_outline(layer: str) -> Polygon:
    """(y, z) outline of one layer ("plate", "core" or "flange") of the end
    block Mark drew in SolidCraft over the original (2026-12-02), in this
    model's frame: ``data/end_block_<layer>.csv``, written by
    ``tools/import_endblock.py``."""
    pts = np.loadtxt(HERE / "data" / f"end_block_{layer}.csv", delimiter=",", skiprows=1)
    return Polygon(pts)


PROFILE_TOL = 0.1   # mm: max deviation when simplifying the traced profiles
SWING_MAX_DEG = 45.0  # door swing checked from closed to this; past it the door is clear
# Printing the body: rear plane (Layout.rear_z) on the bed, i.e. +Z down.
PRINT_UP = (0.0, 0.0, -1.0)
PRINT_ARCH_R = 4.0          # mm: round holes and bosses up to this radius arch over; not counted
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


def _areas(geom) -> Polygon:
    """The polygon parts of a shapely result (drops the stray lines and
    points that a boolean on touching outlines can leave)."""
    parts = [g for g in getattr(geom, "geoms", [geom]) if g.geom_type in ("Polygon", "MultiPolygon")]
    return unary_union(parts) if parts else Polygon()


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
    pts = left + [(y0[-1], z_far), (y1[-1], z_far)] + right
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
class Layout:
    """Positions and sizes derived from the parameters: the axes, faces and
    radii that several parts (and the checks) share. Numbers only, no
    solids, so it is cheap; the tests use it directly."""

    p: Params

    # plate ------------------------------------------------------------------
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

    # U-turn rollers ---------------------------------------------------------
    @property
    def roller_c(self) -> tuple[float, float]:
        """+X roller centre. Bottom clears rail B by 0.1 with film under it;
        outer side clears the shell wall."""
        s, f, m = self.p.shell, self.p.film, self.p.mech
        z = s.outer_rail_step + f.thickness + 0.1 + m.roller_r
        x = s.wall_x - f.thickness - 0.27 - m.roller_r
        return (x, z)

    @property
    def back_run_z(self) -> float:
        """Top of the film where it runs over the idler roller; the cassette mouth aims just above it."""
        return self.roller_c[1] + self.p.mech.roller_r + self.p.film.thickness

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
        """-X sprocket centre (x is negative). Raised so a tooth at the bottom
        of the turn clears rail B; pulled in so a tooth at the outer side
        clears the shell wall."""
        s, m = self.p.shell, self.p.mech
        z = s.outer_rail_step + m.tooth_clear_b + self.sprocket_tip_r
        x = s.wall_x - 0.25 - self.sprocket_tip_r
        return (-x, z)

    @property
    def detent_teeth(self) -> int:
        """Detent wheel teeth for one wheel turn per frame: the capstan gear
        turns frame_perfs / sprocket_teeth times per frame, so the wheel
        needs that many times its teeth (must come out whole)."""
        m = self.p.mech
        n = m.roller_gear_teeth * m.frame_perfs / m.sprocket_teeth
        assert abs(n - round(n)) < 1e-9, "roller_gear_teeth * frame_perfs must be divisible by sprocket_teeth"
        return int(round(n))

    @property
    def frame_pitch(self) -> float:
        """Film advance per click: frame_perfs perforations."""
        return self.p.mech.frame_perfs * self.p.film.perf_pitch

    @property
    def detent_c(self) -> tuple[float, float]:
        """Detent wheel centre (x, z): one centre distance from the capstan,
        in the direction detent_angle_deg (from +Z towards +X)."""
        m = self.p.mech
        d = m.roller_gear_m * (m.roller_gear_teeth + self.detent_teeth) / 2
        a = math.radians(m.detent_angle_deg)
        cx, cz = self.capstan_c
        return (cx + d * math.sin(a), cz + d * math.cos(a))

    # film path ------------------------------------------------------------------
    @property
    def mouth_angle(self) -> float:
        """Direction of the cassette mouth from the cassette axis (rad, XZ
        plane): towards the idler roller, just above the film's back run."""
        m = self.p.mech
        ix, _ = self.roller_c
        return math.atan2(self.back_run_z + 2 - m.cassette_z, ix - 2 - m.cassette_x)

    def film_path(self, n_arc: int = 24) -> tuple[list[tuple[float, float]], float]:
        """Film centreline in the XZ plane, cassette mouth -> idler -> gate ->
        sprocket -> take-up core, as (x, z) points; plus the sprocket wrap
        angle in degrees.

        Built from belt tangents: each pulley is (centre, radius, s) with s = +1
        for counter-clockwise travel around it and -1 for clockwise (seen with
        +X right and +Z up). Points are pulleys of radius 0.
        """
        f, m = self.p.film, self.p.mech
        t2 = f.thickness / 2
        cx, cz = m.cassette_x, m.cassette_z
        ix, iz = self.roller_c
        ang = self.mouth_angle
        mouth = (cx + (f.cassette_r + f.mouth_depth) * math.cos(ang), cz + (f.cassette_r + f.mouth_depth) * math.sin(ang))
        a_edge = self.p.shell.inner_rail_x + self.p.shell.inner_rail_w / 2
        pulleys = [
            (mouth, 0.0, 1),
            ((ix, iz), m.roller_r + t2, -1),
            ((a_edge, t2), 0.0, 1),
            ((-a_edge, t2), 0.0, 1),
            (self.capstan_c, self.sprocket_rhub + t2, -1),
            ((m.takeup_x, m.takeup_z), m.takeup_core_r + t2, +1),
        ]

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
        wrap_sprocket = 0.0
        for i, (q1, q2) in enumerate(segs):
            if i > 0:                                   # arc on pulley i from previous exit to this entry
                (c, r, sgn) = pulleys[i]
                if r > 0:
                    a0 = math.atan2(pts[-1][1] - c[1], pts[-1][0] - c[0])
                    a1 = math.atan2(q1[1] - c[1], q1[0] - c[0])
                    sweep = (a1 - a0) % (2 * math.pi) if sgn > 0 else -((a0 - a1) % (2 * math.pi))
                    if i == 4:
                        wrap_sprocket = abs(math.degrees(sweep))
                    pts += [(c[0] + r * math.cos(a0 + sweep * k / n_arc), c[1] + r * math.sin(a0 + sweep * k / n_arc))
                            for k in range(1, n_arc + 1)]
            pts.append(q2)
        c, r, _ = pulleys[-1]                            # a quarter turn on the take-up core
        a0 = math.atan2(pts[-1][1] - c[1], pts[-1][0] - c[0])
        pts += [(c[0] + r * math.cos(a0 + math.pi / 2 * k / 8), c[1] + r * math.sin(a0 + math.pi / 2 * k / 8))
                for k in range(1, 9)]
        return pts, wrap_sprocket

    @property
    def gear_y0(self) -> float:
        """Inner face of the capstan gear (outside the +Y roller bracket)."""
        return self.bracket_y1 + 0.3

    @property
    def detent_pin_y(self) -> tuple[float, float]:
        """Detent pin E: from the yoke's second arm (in line with the roller
        brackets, clear of the film edge) to the blind end in the first arm."""
        return (self.bracket_y0, self.gear_y0 + 5.0)

    # brackets -----------------------------------------------------------------
    @property
    def bracket_y0(self) -> float:
        """Inner face of the roller brackets, just outside the film edge."""
        return self.p.film.width / 2 + 0.5

    @property
    def bracket_y1(self) -> float:
        """Outer face of the roller brackets (2.4 mm thick)."""
        return self.bracket_y0 + 2.4

    # spools -------------------------------------------------------------------
    @property
    def fog_run(self) -> float:
        """Film length from the cassette mouth to the window's far (-X) edge.

        Everything outside the cassette is fogged while loading; after the
        door closes, fresh film must travel this far before a whole frame of
        it lies in the window."""
        s = self.p.shell
        edge = -(s.inner_rail_x - s.inner_rail_w / 2)
        pts, _ = self.film_path(200)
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

    @property
    def takeup_full_r(self) -> float:
        """Radius of a full roll on the take-up core (film area / pi + core area)."""
        f, m = self.p.film, self.p.mech
        return math.sqrt(f.roll_length * f.thickness / math.pi + m.takeup_core_r ** 2)

    @property
    def spindle_sign(self) -> int:
        """Long spool end of the cassette. Film leaves the cassette towards +X
        with its emulsion facing the cassette axis (+Z); that is a standard
        camera rotated 180 deg about X, so the long end points to -Y."""
        return -1

    @property
    def miter_R(self) -> float:
        """Pitch radius of the miters at their big end."""
        return self.p.mech.miter_m * self.p.mech.miter_teeth / 2

    @property
    def miter_h(self) -> float:
        """Axial length of a miter's toothed cone (face width x cos 45 deg)."""
        return self.p.mech.miter_face * math.cos(math.radians(45))

    @property
    def takeup_gear_y(self) -> float:
        """Big face of the take-up miter, just beyond the core's -Y end."""
        return -(self.p.mech.takeup_half_len + 0.6)

    @property
    def advance_axis(self) -> tuple[float, float]:
        """(y, z) of the advance shaft: one miter pitch radius beyond the
        take-up gear, at take-up height, so the two cone apexes meet."""
        return (self.takeup_gear_y - self.miter_R, self.p.mech.takeup_z)

    @property
    def crown_rp(self) -> float:
        """Crown wheel pitch radius."""
        return self.p.mech.crown_m * self.p.mech.crown_teeth / 2

    @property
    def crown_face_y(self) -> float:
        """+Y face of the crown disc (teeth stand on it, towards the cassette)."""
        f = self.p.film
        return -(f.cassette_half_len + f.spindle_len + 0.15)

    @property
    def crown_tooth_h(self) -> float:
        """Crown tooth height (2.25 module), standing on the crown face."""
        return 2.25 * self.p.mech.crown_m

    @property
    def crown_r_in(self) -> float:
        """Inner end of the crown teeth (radius)."""
        return self.crown_rp - 1.2

    @property
    def crown_r_out(self) -> float:
        """Outer end of the crown teeth (radius)."""
        return self.crown_rp + 1.0

    @property
    def pinion_rp(self) -> float:
        """Rewind pinion pitch radius."""
        return self.p.mech.crown_m * self.p.mech.pinion_teeth / 2

    @property
    def rewind_axis(self) -> tuple[float, float]:
        """(y, z) of the rewind shaft. A crown wheel's teeth are radial, so a
        pinion meshes only where they run parallel to its axis: on the crown's
        X radius. The shaft therefore runs at the crown's centre height, one
        pinion pitch radius off the pitch plane."""
        pitch_plane = self.crown_face_y + self.crown_tooth_h / 2
        return (pitch_plane + self.pinion_rp, self.p.mech.cassette_z)

    @property
    def pinion_x(self) -> float:
        """Pinion centre: on the crown's +X radius, mid-tooth."""
        return self.p.mech.cassette_x + (self.crown_r_in + self.crown_r_out) / 2

    @property
    def cassette_max_x(self) -> float:
        """Furthest +X reach of the cassette (shell or lip tip corner). The
        cassette goes in from the rear, so it sweeps everything above this."""
        f, m = self.p.film, self.p.mech
        a, w = self.mouth_angle, f.mouth_width / 2
        lip = max((f.cassette_r + f.mouth_depth) * math.cos(a) - t * math.sin(a) for t in (-w, w))
        return m.cassette_x + max(f.cassette_r, lip)

    @property
    def rewind_bearing_x0(self) -> float:
        """Inner end of the rewind bearing. The shaft passes just beside the
        cassette's end cap, so a full-round bearing can only start where the
        cassette (lip included) cannot reach, in place or on its way in."""
        f, m = self.p.film, self.p.mech
        r_b = m.shaft_ream_d / 2 + m.bearing_wall
        if self.rewind_axis[0] + r_b <= -(f.cassette_half_len + m.clearance):   # clear of the cassette
            return self.rewind_hub_x0 + 2 * m.axial_gap
        return self.cassette_max_x + m.clearance

    @property
    def rewind_hub_x0(self) -> float:
        """Pinion hub starts just beyond the crown's outer edge."""
        return self.p.mech.cassette_x + self.crown_r_out + self.p.mech.clearance

    @property
    def rewind_hub_r(self) -> float:
        """Hub radius, limited so it passes the cassette end cap with clearance."""
        f, m = self.p.film, self.p.mech
        room = -(f.cassette_half_len + m.clearance) - self.rewind_axis[0]
        return min(m.rewind_hub_r, room)

    @property
    def advance_gear_x(self) -> float:
        """Back (big) face of the advance miter; its apex is on the take-up axis."""
        return self.p.mech.takeup_x - self.miter_R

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
    def end_inner_x(self) -> float:
        """Inner face of the end plates (the inner flange's inside)."""
        return self.slot_x0 - self.p.mech.flange_t

    @property
    def rear_z(self) -> float:
        """The body's rear plane: the end plates' and side walls' backs end
        here, so the body prints on it with no support under the walls. Set
        by the door's floor (centre, where it is shallowest along the tunnel)."""
        s, m = self.p.shell, self.p.mech
        return s.cover_floor_z - m.wall_top_gap

    @property
    def end_outer_x(self) -> float:
        """Outer face of the end plates; the knobs sit just outside it."""
        return self.slot_x1 + self.p.mech.end_plate_out

    @property
    def frame_y(self) -> tuple[float, float]:
        """(lo, hi): the frame's long walls, inside, from the C bars plus the
        M3 strips (the hinge side, +Y, has the wider strip)."""
        s = self.p.shell
        return (-(s.aperture_half_y + s.strip_w_other), s.aperture_half_y + s.strip_w_hinge)

    @property
    def hinge_line_y(self) -> float:
        """Between the original's legs the door's hinge needs everything
        outboard of this (+Y, the hinge side): the inner edge of the
        original's hinge-side roller."""
        s = self.p.shell
        return s.cover_centre_y + s.roller_inner_y

    def wall_outer_y(self, side: int, z: float, x: float) -> float:
        """Outer face (y) of the side wall on ``side`` at (x, z). On the hinge
        side, between the original's legs, the wall stands inside the hinge line."""
        s, m = self.p.shell, self.p.mech
        y = s.cover_centre_y + side * (self.side_wall_y(z) - m.clearance)
        if side > 0 and abs(x) < s.hinge_free_half_x:
            y = min(y, self.hinge_line_y - m.clearance)
        return y

    def side_wall_y(self, z: float) -> float:
        """Half-width (about the cover centre) of the tunnel interior at z."""
        s = self.p.shell
        t = (z - s.cover_rim_z) / (s.cover_floor_z - s.cover_rim_z)
        return s.cover_half_w_rim + t * (s.cover_half_w_floor - s.cover_half_w_rim)


# --------------------------------------------------------------------------- #
# Geometry helpers
# --------------------------------------------------------------------------- #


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


def half_pitch(gear: cq.Workplane, teeth: int) -> cq.Workplane:
    """Turn a gear (axis +Z) by half a tooth pitch. The builders put a tooth
    on +X; where two gears meet, one needs a gap there instead."""
    return gear.rotate((0, 0, 0), (0, 0, 1), 180 / teeth)


def miter_gear(teeth: int, module: float, face: float) -> cq.Workplane:
    """1:1 miter gear, axis +Z, big face at z = 0, apex at z = R (spur profile
    lofted towards the apex; standard approximation for printed miters)."""
    R = module * teeth / 2
    h = face * math.cos(math.radians(45))
    s = 1 - h / R
    prof = involute_profile(teeth, module)
    small = [(x * s, y * s) for x, y in prof]
    return (cq.Workplane("XY").polyline(prof).close()
            .workplane(offset=h).polyline(small).close().loft(ruled=True))


def crown_gear(teeth: int, module: float, r_in: float, r_out: float,
               disc_t: float, backlash: float = 0.08) -> cq.Workplane:
    """Crown (face) wheel, axis +Z: a disc z = -disc_t..0 with rack-profile
    teeth standing on its +Z face (height 2.25 m), extruded radially.

    Meshes with a spur pinion whose axis lies parallel to the face, one pitch
    radius above the tooth mid-height. Tooth width is set at the mean radius;
    fine for a low-torque, hand-turned rewind.
    """
    rm = (r_in + r_out) / 2
    p = 2 * math.pi * rm / teeth
    h = 2.25 * module
    tan = math.tan(math.radians(20))
    w_mid = p / 2 - backlash
    w0, w1 = w_mid + h * tan, max(w_mid - h * tan, 0.15)
    tooth = (cq.Workplane("YZ").polyline([(-w0 / 2, 0), (w0 / 2, 0), (w1 / 2, h), (-w1 / 2, h)])
             .close().extrude(r_out - r_in).translate((r_in, 0, 0)))
    disc = cq.Workplane("XY").circle(r_out).extrude(-disc_t)
    for i in range(teeth):
        disc = disc.union(tooth.rotate((0, 0, 0), (0, 0, 1), 360 * i / teeth))
    return disc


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


def cyl_y(r: float, y0: float, y1: float, x: float, z: float) -> cq.Workplane:


    """Cylinder of radius r along Y from y0 to y1, axis through (x, z)."""
    lo, hi = min(y0, y1), max(y0, y1)
    return cq.Workplane("XZ", origin=(0, hi, 0)).center(x, z).circle(r).extrude(hi - lo)


def cyl_x(r: float, x0: float, x1: float, y: float, z: float) -> cq.Workplane:


    """Cylinder of radius r along X from x0 to x1, axis through (y, z)."""
    lo, hi = min(x0, x1), max(x0, x1)
    return cq.Workplane("YZ", origin=(lo, 0, 0)).center(y, z).circle(r).extrude(hi - lo)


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


def axis_y(wp: cq.Workplane, sign: int, x: float, y: float, z: float) -> cq.Workplane:
    """Map a +Z-axis part so +Z points along sign*Y, origin -> (x, y, z)."""
    return wp.rotate((0, 0, 0), (1, 0, 0), -90 if sign > 0 else 90).translate((x, y, z))


def axis_x(wp: cq.Workplane, sign: int, x: float, y: float, z: float) -> cq.Workplane:


    """Map a +Z-axis part so +Z points along sign*X, origin -> (x, y, z)."""
    return wp.rotate((0, 0, 0), (0, 1, 0), 90 if sign > 0 else -90).translate((x, y, z))


# --------------------------------------------------------------------------- #
# Bearings and hardware
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class Journal:
    """A knob-shaft bearing along X: one bore from x0 to x1 at (y, z),
    carrying a gear centred at gear_x."""

    name: str
    y: float
    z: float
    x0: float
    x1: float
    gear_x: float
    module: float

    @property
    def length(self) -> float:
        """Bore length along X."""
        return self.x1 - self.x0

    @property
    def overhang(self) -> float:
        """Gear centre beyond the nearer bore end (0 if inside the bore)."""
        return max(self.x0 - self.gear_x, self.gear_x - self.x1, 0.0)

    def radial_play(self, clearance: float) -> float:
        """Worst radial movement of the gear centre: the shaft shifts by the
        clearance and tilts across the bore (clearance at both ends, opposite
        sides), and the tilt is levered out to the gear."""
        return clearance * (1 + 2 * self.overhang / self.length)


@dataclass(frozen=True)
class Rod:
    """A piece of Ø2 steel rod along Y. Glued into the body at one place
    only; the part it carries turns on it everywhere else."""

    key: str
    use: str
    x: float
    z: float
    y0: float
    y1: float
    glue: str

    @property
    def length(self) -> float:
        """Cut length: the model span rounded to 0.5 mm."""
        return round(abs(self.y1 - self.y0) * 2) / 2

    def solid(self, d: float) -> cq.Workplane:

        """The rod over its exact model span (STEP and interference check)."""
        return cyl_y(d / 2, self.y0, self.y1, self.x, self.z)


# --------------------------------------------------------------------------- #
# Parts (assembly coordinates)
# --------------------------------------------------------------------------- #


class Insert:
    """The insert's parts as CadQuery solids in assembly coordinates (the
    STLs are exported in place; re-orient them in the slicer). One method
    per part; ``printed_parts``, ``hardware`` and ``dummies`` collect them,
    and ``rods`` and ``journals`` describe the supports as data."""

    def __init__(self, p: Params = V1):
        """Parts for the parameters ``p`` (default: the measured v1 configuration)."""
        self.p = p
        self.L = Layout(p)

    # ---- film path ----------------------------------------------------------
    def roller(self, side: int) -> cq.Workplane:
        """U-turn roller. side=+1: plain idler. side=-1: the metering capstan,
        a sprocket with ``sprocket_teeth`` teeth in each perforation row."""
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
        # hub runs through the +Y bracket; the gear is glued on afterwards
        # (a one-piece sprocket+gear could not pass the bracket)
        hub = cyl_y(self.p.mech.capstan_hub_r, L.bracket_y0 - 0.3, L.gear_y0 + 1.5, cx, cz)
        r = r.union(hub)
        return r.cut(cyl_y((m.axle_d + m.bore_clear) / 2, -40, 40, cx, cz))

    def capstan_gear(self) -> cq.Workplane:
        """Spur gear glued onto the capstan hub, outboard of the +Y bracket."""
        L, m = self.L, self.p.mech
        cx, cz = L.capstan_c
        g = axis_y(spur_gear(m.roller_gear_teeth, m.roller_gear_m, 1.5), +1, cx, L.gear_y0, cz)
        return g.cut(cyl_y(self.p.mech.capstan_hub_r + 0.02, L.gear_y0 - 1, L.gear_y0 + 3, cx, cz))

    def detent_wheel(self) -> cq.Workplane:

        """Detent wheel: 39T gear meshing with the capstan gear, plus a disc

        with one notch for the pawl. One wheel turn per frame, so one click per frame.

        """
        L, m = self.L, self.p.mech
        dx, dz = L.detent_c
        y0 = L.gear_y0
        g = axis_y(spur_gear(L.detent_teeth, m.roller_gear_m, 1.5), +1, dx, y0, dz)
        disc_r = 5.0
        disc = cyl_y(disc_r, y0 + 1.5, y0 + 2.7, dx, dz)
        notch = (cq.Workplane("XZ").polyline([(0, disc_r - 0.8), (-0.9, disc_r + 0.5), (0.9, disc_r + 0.5)])
                 .close().extrude(-1.4).translate((dx, y0 + 1.4, dz)))
        w = g.union(disc).cut(notch)
        return w.cut(cyl_y((m.axle_d + m.bore_clear) / 2, -40, 40, dx, dz))

    def pressure_plate(self) -> cq.Workplane:
        """Matte black plate pressing the film onto inner rails A only, with
        two locating posts and four grooves in its back for the ends of the
        two bow springs (``bow_spring``: flat strips, glued in, that bend up
        in place). Each groove runs as far in as the bent strip lies below
        the plate's back, plus the glue gap. Two
        posts, not one: the plate must not turn, or its notches leave the
        sprocket teeth."""
        L, m = self.L, self.p.mech
        hx, hy = m.plate_half_x, m.plate_half_y
        plate = box(-hx, hx, -hy, hy, L.plate_z0, L.plate_z1).edges("|Z").fillet(1.0)
        # notches at the -X end in both perforation rows, clear of the sprocket teeth
        f = self.p.film
        for row in (-1, 1):
            y0 = row * f.perf_row_y - m.tooth_wy / 2 - m.notch_clear
            plate = plate.cut(box(-hx - 1, -m.plate_notch_x, y0, y0 + m.tooth_wy + 2 * m.notch_clear, -1, 5))
        # foot grooves: where each spring lies below the plate's back, plus the glue gap
        g = m.bow_glue_gap
        for side in (-1, 1):
            feet = self.bow_spring_installed(side).intersect(box(-60, 60, -60, 60, -10, L.plate_z1))
            for foot in feet.val().Solids():
                bb = foot.BoundingBox()
                plate = plate.cut(box(bb.xmin - g, bb.xmax + g, bb.ymin - g, bb.ymax + g,
                                      L.plate_z1 - m.bow_groove_d, L.plate_z1 + 1))
        # posts run up through the carrier and carry the retainer bar
        post_top = self.retainer_z0 + m.retainer_t
        for y in (-m.post_y, m.post_y):
            plate = plate.union(cq.Workplane("XY").circle(m.post_r).extrude(post_top - L.plate_z1)
                                .translate((0, y, L.plate_z1)))
        return plate

    def bow_centreline(self, n: int = 81) -> list[tuple[float, float]]:
        """(x, z) of a bow spring's centre line where it sits: flat feet in
        the plate's grooves, and between them the shape a straight strip
        takes when its ends are held flat and pushed together (a clamped
        strip buckled in its first mode, z = h/2 (1 + cos(2 pi x / L))),
        rising until its top is ``bow_preload`` above the carrier bar."""
        L, m = self.L, self.p.mech
        c = m.plate_half_x - m.bow_end_in                 # where each foot ends and the bow begins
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
        return box(-hl, hl, y - hw, y + hw, z0, z0 + m.bow_t)

    def bow_spring_installed(self, side: int = 1) -> cq.Workplane:
        """A bow spring bent in place on ``side`` (+Y or -Y half of the
        plate): the flat strip swept along ``bow_centreline``. This is what
        the assembly and its checks use."""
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
    def retainer_z0(self) -> float:
        """Underside of the retainer bar: carrier top plus the plate's free travel."""
        m = self.p.mech
        return m.carrier_z0 + m.carrier_t + m.plate_travel

    def plate_retainer(self) -> cq.Workplane:
        """Bar glued on both post tops: keeps the sprung plate captive when the
        insert is out of the back."""
        m = self.p.mech
        half = m.post_y + m.post_r + m.wall
        bar = box(-2.5, 2.5, -half, half, self.retainer_z0, self.retainer_z0 + m.retainer_t)
        for y in (-m.post_y, m.post_y):
            bar = bar.cut(cyl_z(m.post_r + 0.05, self.retainer_z0 - 1, self.retainer_z0 + 2, 0, y))
        return bar

    def plate_carrier(self) -> cq.Workplane:

        """Bar across the tunnel that the bows push against. Its end tabs sit

        in pockets in the side walls; the plate's two posts slide in its holes.

        """
        m = self.p.mech
        z0, z1 = m.carrier_z0, m.carrier_z0 + m.carrier_t
        ends = {sgn: self._wall_inner_y(sgn, m.wall_z0, 0.0) for sgn in (-1, 1)}   # wall inner faces
        bar = box(-3, 3, ends[-1], ends[1], z0, z1)
        for sgn, y in ends.items():   # end tabs that rise into the side-wall pockets
            bar = bar.union(box(-3, 3, min(y, y - sgn * 2.0), max(y, y - sgn * 2.0), z0, m.wall_z0 + 3.0))
        for y in (-m.post_y, m.post_y):
            bar = bar.cut(cyl_z(m.post_r + m.bore_clear, z0 - 1, z1 + 1, 0, y))
        # below the door's rim the bar ends inside the frame's long walls
        lo, hi = self.L.frame_y
        rim = self.p.shell.cover_rim_z
        return bar.cut(box(-4, 4, -60, lo + m.clearance, -10, rim)).cut(box(-4, 4, hi - m.clearance, 60, -10, rim))

    # ---- spools ---------------------------------------------------------------
    def takeup_spool(self) -> cq.Workplane:
        """Take-up core with the leader slot, the take-up miter at its -Y end
        and hubs out to both side walls (axial stops). Runs on rod C.

        The leader slot is a blind cut along a chord of the core, beside rod
        C rather than through it, so the tongue goes in about 9 mm before it
        stops; nearly the core's full length, so any tongue fits, or a
        straight-cut end. Push the tongue in and turn the knob: the first
        turn of film wraps over the slot's mouth and holds it.

        The +Y hub is a 48 degree cone from the core, so the spool prints
        standing on that hub's end with nothing overhanging (``PRINT_POSE``).
        """
        L, m = self.L, self.p.mech
        tx, tz = m.takeup_x, m.takeup_z
        hl, r = m.takeup_half_len, m.takeup_core_r
        core = cyl_y(r, -hl, hl, tx, tz)
        x0, x1 = tx + m.leader_slot_offset - m.leader_slot_w / 2, tx + m.leader_slot_offset + m.leader_slot_w / 2
        top = tz + math.sqrt(r ** 2 - (x1 - tx) ** 2) - 1.2          # stops 1.2 short of the far side
        hs = m.leader_slot_half_len
        core = core.cut(box(x0, x1, -hs, hs, tz - r - 1, top))
        gy = L.takeup_gear_y
        gear = axis_y(miter_gear(m.miter_teeth, m.miter_m, m.miter_face), -1, tx, gy, tz)
        neck = cyl_y(2.4, -hl, gy, tx, tz)
        inner_pos = self._wall_inner_y(+1, tz, tx) - m.clearance
        hub_pos = cq.Workplane("XY").add(cq.Solid.makeCone(   # 48 deg off the bed: no support
            r, r - 0.9 * (inner_pos - hl), inner_pos - hl, cq.Vector(tx, hl, tz), cq.Vector(0, 1, 0)))
        hub_neg = cyl_y(1.6, gy - L.miter_h, self._wall_inner_y(-1, tz, tx) + m.clearance, tx, tz)
        s = core.union(gear).union(neck).union(hub_pos).union(hub_neg)
        return s.cut(cyl_y((m.axle_d + m.bore_clear) / 2, -45, 45, tx, tz))

    def advance_shaft(self) -> cq.Workplane:

        """Advance miter (phased to mesh) on the knob shaft. Runs in the

        reamed -X bearing; the miter's back face thrusts on the tube end.

        """
        L, m = self.L, self.p.mech
        ay, az = L.advance_axis
        face_x = L.advance_gear_x
        g = axis_x(half_pitch(miter_gear(m.miter_teeth, m.miter_m, m.miter_face), m.miter_teeth),
                   +1, face_x, ay, az)
        return g.union(self._shaft(face_x, -L.end_outer_x, ay, az, -1))

    def rewind_fork(self) -> cq.Workplane:
        """Crown wheel beyond the long spool end, two tines into the spool."""
        L, f, m = self.L, self.p.film, self.p.mech
        cx, cz = m.cassette_x, m.cassette_z
        crown = crown_gear(m.crown_teeth, m.crown_m, L.crown_r_in, L.crown_r_out, 1.2)
        crown = axis_y(crown, +1, cx, L.crown_face_y, cz)
        tip = L.crown_face_y + m.tine_len
        tines = cyl_y(f.spindle_bore_r - 0.25, L.crown_face_y, tip, cx, cz).cut(
            box(cx - 0.7, cx + 0.7, L.crown_face_y - 1, tip + 1, cz - 5, cz + 5))
        hub = cyl_y(1.8, L.crown_face_y - 1.2, self._wall_inner_y(-1, cz, cx) + m.clearance, cx, cz)
        body = crown.union(tines).union(hub)
        return body.cut(cyl_y((m.axle_d + m.bore_clear) / 2, L.crown_face_y + 0.5, -45, cx, cz))

    def rewind_shaft(self) -> cq.Workplane:
        """Pinion on the crown's +X radius, then a hub whose end stops the
        shaft on its bearing (the knob stops it the other way), then the
        knob shaft through the +X end plate. Fitted from the inside, before
        the fork."""
        L, m = self.L, self.p.mech
        ry, rz = L.rewind_axis
        x0 = L.pinion_x - m.pinion_w / 2
        pin = axis_x(half_pitch(spur_gear(m.pinion_teeth, m.crown_m, m.pinion_w), m.pinion_teeth),
                     +1, x0, ry, rz)
        hub = cyl_x(L.rewind_hub_r, L.rewind_hub_x0, L.rewind_bearing_x0 - m.axial_gap, ry, rz)
        return pin.union(hub).union(self._shaft(x0 + m.pinion_w, L.end_outer_x, ry, rz, +1))

    def _shaft(self, x_in: float, x_wall_out: float, y: float, z: float, d: int) -> cq.Workplane:
        """Knob shaft from x_in to 5 mm beyond the end plate's outer face, with
        a D-flat for the knob."""
        m = self.p.mech
        x_out = x_wall_out + d * 5.0
        s = cyl_x(m.shaft_d / 2, x_in, x_out, y, z)
        flat = box(min(x_wall_out, x_out) - 0.5, max(x_wall_out, x_out) + 0.5, y - 4, y + 4,
                   z + m.shaft_d / 2 - 0.6, z + 4)
        return s.cut(flat)

    def knob(self, which: str) -> cq.Workplane:

        """Knurled knob for ``which`` = 'advance' (-X end) or 'rewind' (+X end),

        glued on the D-flat one axial_gap outside the end plate.

        """
        L, m = self.L, self.p.mech
        if which == "advance":
            (y, z), x0, d = L.advance_axis, -L.end_outer_x, -1
        else:
            (y, z), x0, d = L.rewind_axis, L.end_outer_x, +1
        x0 += d * m.axial_gap
        k = cyl_x(6.5, x0, x0 + d * 5.0, y, z)
        for i in range(16):
            a = 2 * math.pi * i / 16
            k = k.cut(cyl_x(0.7, x0 - 1, x0 + d * 6, y + 6.5 * math.cos(a), z + 6.5 * math.sin(a)))
        bore = cyl_x(m.shaft_d / 2 + 0.1, x0 - d, x0 + d * 4.6, y, z).cut(
            box(min(x0, x0 + d * 4.6) - 1, max(x0, x0 + d * 4.6) + 1, y - 4, y + 4,
                z + m.shaft_d / 2 - 0.5, z + 4))
        return k.cut(bore)

    def fork_test(self) -> cq.Workplane:
        """Tiny print to check the tines against a real cassette spool end."""
        f = self.p.film
        disc = cq.Workplane("XY").circle(5).extrude(2)
        tines = (cq.Workplane("XY").circle(f.spindle_bore_r - 0.25).extrude(self.p.mech.tine_len)
                 .cut(box(-0.7, 0.7, -5, 5, -1, 5)).translate((0, 0, 2)))
        return disc.union(tines)

    # ---- body -------------------------------------------------------------------
    def _wall_inner_y(self, side: int, z: float, x: float) -> float:
        """Inner face (y) of the side wall on ``side`` (+1 or -1) at (x, z)."""
        return self.L.wall_outer_y(side, z, x) - side * self.p.mech.wall

    def end_plate_sections(self) -> dict[str, Polygon]:
        """(y, z) outlines of the end plate's three layers (see ``end_plate``),
        from the end block Mark drew in SolidCraft over the original
        (``data/end_block_*.csv``, ``tools/import_endblock.py``), each kept
        where it has to be:

        * plate: Mark's outline as drawn, front edge at M2 (the seat;
          ``end_plate`` cuts the relief).
        * core: Mark's core, inside the end opening: what the swinging door's
          lip and sheet never reach (``swing_clear_inside``) and, below the
          door's rim, the frame between its long walls above its end wall.
        * flange: Mark's flange, carried on to the rear plane, inside the
          door's sheet as it swings
          (``swing_clear_behind``) and the frame's long walls, above the M3
          strips, and clear of the U-turn rollers, the capstan gear and the
          film in front.
        """
        L, s, m = self.L, self.p.shell, self.p.mech
        lo, hi = L.frame_y
        g = m.door_gap
        drawn = {k: end_block_outline(k) for k in ("plate", "core", "flange")}
        opening = Polygon(self.swing_clear_inside(g)).union(
            rect(lo + g, s.end_wall_top_z + g, hi - g, s.cover_rim_z + 1.0))
        core = drawn["core"].intersection(opening)
        behind = Polygon(self.swing_clear_behind(g)).union(
            rect(lo + g, s.strip_z + g, hi - g, s.cover_rim_z + 1.0))
        # Mark's flange stops 1.5 short of the rear plane; carried on to it, it
        # prints standing on the bed instead of overhanging (the door's inside
        # behind its end lip leaves room: ``swing_clear_behind``)
        f = drawn["flange"]
        z_top = f.bounds[3]
        band = f.intersection(rect(-60, z_top - 3.0, 60, 80))
        f = f.union(affinity.translate(band, 0, L.rear_z - z_top + 0.1))
        flange = f.intersection(behind)
        # keep out of the U-turn parts and the film: rollers, sprocket teeth,
        # capstan gear (on +Y, outboard of the bracket)
        tip = m.roller_gear_m * (m.roller_gear_teeth + 2) / 2
        z_keep = max(L.roller_c[1] + m.roller_r + self.p.film.thickness,
                     L.capstan_c[1] + max(L.sprocket_tip_r, tip)) + m.clearance
        y_keep = L.gear_y0 + 1.5 + m.clearance
        flange = flange.difference(rect(-y_keep, -10, y_keep, z_keep))
        flange = max(getattr(flange, "geoms", [flange]), key=lambda q: q.area)
        cut = rect(-60, L.rear_z, 60, 80)
        return {k: _areas(v.difference(cut)) for k, v in
                {"core": core, "flange": flange, "plate": drawn["plate"]}.items()}

    def end_plate(self, side: int) -> cq.Workplane:
        """End plate, laid out like the original 220 insert's end blocks, in
        the shape of the end block Mark drew over the original
        (``end_plate_sections``).

        At each end the back's interior is closed by a 0.7 wall: the frame's
        end wall up to ``end_wall_top_z``, the door's end lip above it. The
        end plate straddles it (``end_plate_sections``): an inner flange
        inside the wall, the wall in a ``slot_w`` slot, a core through the
        opening, and the outer plate outside, standing on the shell (M2) on
        a seat along the wall and ``end_relief`` clear of it elsewhere. The
        door's lip swings into the slot in its own plane, so nothing is in
        its way (``door_report``), and the slot is the light trap. Roller
        brackets hang from the flange into the shell.
        """
        L, s, m = self.L, self.p.shell, self.p.mech
        sec = self.end_plate_sections()

        def prism(poly, x0, x1):
            """Prisms of every part of ``poly`` between x0 and x1."""
            out = None
            for q in getattr(poly, "geoms", [poly]):
                solid = yz_prism(list(q.exterior.coords)[:-1], x0, x1)
                out = solid if out is None else out.union(solid)
            return out

        # the outer plate: its front on M2 along the end wall (the seat), and
        # ``end_relief`` clear of it further out
        seat_x = L.slot_x1 + m.end_seat_w
        relieved = sec["plate"].intersection(rect(-60, s.end_rest_z + m.end_relief, 60, 80))
        plate = (prism(sec["plate"], L.slot_x1, seat_x + 0.01)
                 .union(prism(relieved, seat_x, L.end_outer_x))
                 .union(prism(sec["core"], L.slot_x0 - 0.01, L.slot_x1 + 0.01))
                 .union(prism(sec["flange"], L.end_inner_x, L.slot_x0 + 0.01)))
        if side < 0:
            plate = plate.mirror("YZ")
        # roller brackets hang down into the shell, both sides of the film
        rx, rz = L.roller_c if side > 0 else (-L.capstan_c[0], L.capstan_c[1])
        for sgn in (-1, 1):
            y0, y1 = sorted((sgn * L.bracket_y0, sgn * L.bracket_y1))
            br = box(side * (rx - 2.6), side * (s.wall_x - 0.35), y0, y1, 0.6, m.wall_z0 + 0.5)
            hole = (m.capstan_hub_r + 0.15) if (side < 0 and sgn > 0) else (m.axle_d + m.bore_clear) / 2  # capstan hub bearing
            plate = plate.union(br.cut(cyl_y(hole, -45, 45, side * rx, rz)))
        return plate

    def body(self) -> cq.Workplane:
        """The one-piece body: end plates (flange, core, plate, roller
        brackets), side walls, rod bores, carrier pockets, detent yoke and
        pawl, cassette cradle and lip stop, and the knob-shaft bearings bored
        to the reamed size. On the hinge side (+Y), between the original's
        legs, the wall stands inside the hinge line and nothing reaches past
        it (``Layout.hinge_line_y``). Near the open ends everything is trimmed
        to where the swinging door never passes (``swing_clear_behind``)."""
        L, s, f, m = self.L, self.p.shell, self.p.film, self.p.mech
        b = self.end_plate(-1).union(self.end_plate(+1))
        # side walls between the end plates, following the tunnel interior;
        # near the ends the foot of each wall steps in to a strip inside the
        # swing-clear outline that runs on into the end plate's flange
        z0, z1 = m.wall_z0, s.cover_floor_z_ends - m.wall_top_gap
        yc = s.cover_centre_y
        x_ch = s.cover_end_x - s.cover_end_chamfer_len
        x_face = L.slot_x0
        clear = Polygon(self.swing_clear_inside(m.door_gap))
        for side in (-1, 1):
            outer0 = yc + side * (L.side_wall_y(z0) - m.clearance)
            outer1 = yc + side * (L.side_wall_y(z1) - m.clearance)
            inner0, inner1 = outer0 - side * m.wall, outer1 - side * m.wall
            b = b.union(yz_prism([(outer0, z0), (outer1, z1), (inner1, z1), (inner0, z0)],
                                 -L.end_inner_x, L.end_inner_x))
            # away from the ends the floor is deeper: walls run up to the rear plane
            outer_r = yc + side * (L.side_wall_y(L.rear_z) - m.clearance)
            x_r = x_ch - m.floor_rise_margin
            b = b.union(yz_prism([(outer1, z1), (outer_r, L.rear_z), (outer_r - side * m.wall, L.rear_z),
                                  (inner1, z1)], -x_r, x_r))
            zj = z0 + m.wall_joint_h
            t = m.wall_joint_h / (z1 - z0)              # the wall's outer face slopes in
            outer_j = outer0 + (outer1 - outer0) * t
            face = inner0 + (inner1 - inner0) * t - side * m.wall_step
            foot = Polygon([(outer0, z0), (outer_j, zj), (face, zj), (face, z0)])
            # the part of the swing-clear outline outboard of the stepped face
            lo, hi = sorted((face, side * 60.0))
            strip = clear.intersection(rect(lo, z0, hi, zj))
            for end in (-1, 1):
                b = b.union(yz_prism(list(foot.exterior.coords)[:-1], end * (x_ch - m.wall_step), end * x_ch))
                for g in getattr(strip, "geoms", [strip]):
                    b = b.union(yz_prism(list(g.exterior.coords)[:-1],
                                         end * (x_ch - m.wall_step), end * x_face))
        # hinge side, between the original's legs: the wall stands just inside
        # the hinge line, from the +X end plate to the detent wheel and on over
        # the wheel to the -X end plate
        dx, dz = L.detent_c
        y_o = L.wall_outer_y(+1, L.rear_z, 0.0)
        wheel_r = m.roller_gear_m * (L.detent_teeth + 2) / 2
        x_a = dx + wheel_r + m.clearance
        b = b.union(box(x_a, L.end_inner_x + 0.1, y_o - m.wall, y_o, z0, L.rear_z))
        b = b.union(box(-L.end_inner_x - 0.1, x_a + 0.1, y_o - m.wall, y_o, dz + wheel_r + m.clearance, L.rear_z))
        # bearings and pockets
        ax = (m.axle_d + m.bore_clear) / 2
        b = b.cut(cyl_y(ax, -60, 60, m.takeup_x, m.takeup_z))
        b = b.cut(cyl_y(ax, -60, L.crown_face_y - 2, m.cassette_x, m.cassette_z))
        for sgn in (-1, 1):   # carrier pockets: 1.0 into each wall, 0.2 round the tab
            yy = self._wall_inner_y(sgn, m.wall_z0, 0.0)
            b = b.cut(box(-3.15, 3.15, *sorted((yy + sgn * 1.0, yy - sgn * 2.2)), m.wall_z0 - 1, m.wall_z0 + 3.2))
        # detent wheel yoke and pawl, from the -X end plate
        y0 = L.gear_y0
        b = b.union(self.detent_yoke())
        pz = dz + 5.0 + 0.45
        beam = box(-L.end_inner_x - 0.1, min(dx + 3.0, -s.hinge_free_half_x - m.clearance),
                   y0 + 1.5, y0 + 2.7, pz, pz + 0.8)
        bump = (cq.Workplane("XZ").polyline([(dx - 0.9, pz), (dx + 0.9, pz), (dx, pz - 0.75)])
                .close().extrude(-1.2).translate((0, y0 + 1.5, 0)))
        b = b.union(beam).union(bump)
        # cassette short-end cradle on +Y (U open to the rear for drop-in)
        cx, cz = m.cassette_x, m.cassette_z
        y_c = f.cassette_half_len + 0.3
        wall_y = self._wall_inner_y(+1, cz, cx)
        # (its arms run back to the rear plane: posts, not cantilevers, rear-down)
        cradle = box(cx - 5.5, cx + 5.5, y_c, wall_y + 0.1, cz - 6, L.rear_z)
        cradle = cradle.cut(cyl_y(f.hub_r + 0.3, y_c - 1, wall_y, cx, cz)).cut(
            box(cx - f.hub_r - 0.3, cx + f.hub_r + 0.3, y_c - 1, wall_y, cz, L.rear_z + 1))
        b = b.union(cradle)
        # cassette rotation stop
        b = b.union(self.lip_stop())
        # hinge side: nothing past the hinge line between the original's legs
        hx = s.hinge_free_half_x
        b = b.cut(box(-hx, hx, L.hinge_line_y, 60, -10, 60))
        # knob-shaft bearings (bored to the reamed size)
        b = b.union(self.bearing_housings())
        for j in self.journals():
            b = b.cut(cyl_x(m.shaft_ream_d / 2, j.x0 - 1, j.x1 + 1, j.y, j.z))
        # near the open ends keep only what the swinging door never meets
        keep = list(Polygon(self.swing_clear_behind(m.door_gap)).exterior.coords)[:-1]
        for end in (-1, 1):
            zone = box(end * x_ch, end * x_face, -60, 60, m.wall_z0, 60)
            b = b.cut(zone.cut(yz_prism(keep, end * (x_ch - 1), end * (x_face + 1))))
        return without_voids(b)

    # ---- supports -------------------------------------------------------------------
    def journals(self) -> list[Journal]:
        """The two knob-shaft bearings. Advance: end plate plus a tube up to
        the miter's back face. Rewind: end plate plus a boss as far in as
        the cassette allows."""
        L, m = self.L, self.p.mech
        (ay, az), (ry, rz) = L.advance_axis, L.rewind_axis
        return [
            Journal("advance", ay, az, -L.end_outer_x, L.advance_gear_x - m.axial_gap,
                    gear_x=L.advance_gear_x + L.miter_h / 2, module=m.miter_m),
            Journal("rewind", ry, rz, L.rewind_bearing_x0, L.end_outer_x,
                    gear_x=L.pinion_x, module=m.crown_m),
        ]

    def bearing_housings(self) -> cq.Workplane:
        """Advance: a tube from the -X end plate whose end is the miter's
        thrust face, on a web to the -Y side wall and the rear plane, trimmed
        clear of the take-up miter. Rewind: a boss on the +X end plate; the pinion hub stops on it."""
        L, m = self.L, self.p.mech
        adv, rew = self.journals()
        r_b = m.shaft_ream_d / 2 + m.bearing_wall
        x_plate = L.end_inner_x + 0.1                      # overlap into the end plates
        # the web to the -Y wall runs back to the rear plane and is as wide
        # as the tube at 45 degrees, so the tube needs no support rear-down
        half = r_b * math.sqrt(0.5)
        tube = cyl_x(r_b, -x_plate, adv.x1, adv.y, adv.z).union(
            box(-x_plate, adv.x1, self._wall_inner_y(-1, adv.z, adv.x1) - 0.1, adv.y + half,
                adv.z - m.wall / 2, L.rear_z))
        tube = tube.cut(box(-60, 0, L.takeup_gear_y - m.clearance, 60, -10, 60))
        boss = cyl_x(r_b, rew.x0, x_plate, rew.y, rew.z)
        return tube.union(boss)

    def detent_yoke(self) -> cq.Workplane:
        """Two arms from the -X end plate hold pin E on both sides of the
        detent wheel. The pin goes in from the film side through the second
        arm and stops in a blind hole in the first."""
        L, m = self.L, self.p.mech
        dx, dz = L.detent_c
        y0 = L.gear_y0
        pin_y0, pin_y1 = L.detent_pin_y
        x_plate = -L.end_inner_x - 0.1                     # overlap into the -X end plate
        stub = cyl_y(1.6, y0 + 2.9, y0 + 4.5, dx, dz)       # first arm, outboard of the wheel
        arm1 = box(dx - 1.0, x_plate, y0 + 4.3, y0 + 5.3, max(dz - 1.6, m.wall_z0 + 0.6), dz + 2.6)
        y_arm2 = (pin_y0, y0 - m.clearance)                # second arm, between wheel and film edge
        arm2 = box(dx, x_plate, *y_arm2, dz - 1.6, dz + 1.6).union(cyl_y(1.6, *y_arm2, dx, dz))
        hole = cyl_y((m.axle_d + m.bore_clear) / 2, pin_y0 - 1, pin_y1, dx, dz)
        return stub.union(arm1).union(arm2).cut(hole)

    def lip_root(self) -> tuple[float, float]:
        """(x, z) where the leading face of the cassette lip (its clockwise
        side, seen from -Y) meets the shell."""
        f, m = self.p.film, self.p.mech
        a, w = self.L.mouth_angle, f.mouth_width / 2
        return (m.cassette_x + f.cassette_r * math.cos(a) + w * math.sin(a),
                m.cassette_z + f.cassette_r * math.sin(a) - w * math.cos(a))

    def lip_stop(self) -> cq.Workplane:
        """Bar under the cassette just ahead of its lip, across the aperture
        and up to both side walls.

        The shell rides on its own spool, which the fork and the cradle hold,
        so it needs no other radial support (saddles would over-constrain
        it). It does need a rotation stop: during advance the film drags the
        lip clockwise onto this bar. During rewind the lip turns the other
        way until it meets the +X end plate.
        """
        s, f, m = self.p.shell, self.p.film, self.p.mech
        x1 = self.lip_root()[0] - m.lip_gap
        x0 = x1 - m.lip_bar_w
        r_c = f.cassette_r + m.clearance
        z_top = m.cassette_z - math.sqrt(r_c ** 2 - (x0 - m.cassette_x) ** 2)   # shell lowest at x0
        y_shell = f.cassette_half_len + m.clearance
        y_ap = s.aperture_half_y - m.clearance
        z_r0, z_r1 = m.wall_z0 + m.clearance, m.wall_z0 + m.clearance + 2 * m.wall
        bar = box(x0, x1, -y_shell, y_shell, m.lip_bar_z0, z_top)
        for sg in (-1, 1):
            bar = bar.union(box(x0, x1, sg * y_shell, sg * y_ap, m.lip_bar_z0, z_r1))      # beside the shell
            bar = bar.union(box(x0, x1, sg * (y_ap - 1.0), min((self._wall_inner_y(sg, z_r1, x) for x in (x0, x1)), key=abs) + sg * 0.1,
                                z_r0, z_r1))                                            # risers to the walls
        return bar

    # ---- dummies (not printed) ----------------------------------------------------
    def dummy_cassette(self) -> cq.Workplane:
        """135 cassette as an obstacle (not printed): shell, long spool end at
        -Y, short hub at +Y, and a box-shaped lip at the mouth angle.
        """
        f, m = self.p.film, self.p.mech
        cx, cz = m.cassette_x, m.cassette_z
        sg = self.L.spindle_sign
        c = cyl_y(f.cassette_r, -f.cassette_half_len, f.cassette_half_len, cx, cz)
        c = c.union(cyl_y(f.spindle_r, sg * f.cassette_half_len, sg * (f.cassette_half_len + f.spindle_len), cx, cz))
        c = c.union(cyl_y(f.hub_r, -sg * f.cassette_half_len, -sg * (f.cassette_half_len + f.hub_len), cx, cz))
        ang = math.degrees(self.L.mouth_angle)
        mouth = box(f.cassette_r - 2, f.cassette_r + f.mouth_depth, -f.cassette_half_len, f.cassette_half_len,
                    -f.mouth_width / 2, f.mouth_width / 2)
        return c.union(mouth.rotate((0, 0, 0), (0, 1, 0), -ang).translate((cx, 0, cz)))

    def dummy_takeup_roll(self) -> cq.Workplane:

        """A full roll of film on the take-up core (obstacle)."""
        m = self.p.mech
        return cyl_y(self.L.takeup_full_r, -17.5, 17.5, m.takeup_x, m.takeup_z)

    def dummy_shell(self) -> cq.Workplane:
        """The back as one obstacle solid: rails A/B; the frame's end walls
        (up to ``end_wall_top_z``), the surfaces outside them that the end
        plates stand on (M2), the strips beside the window (M3) and the
        frame's long walls; and the door: its tunnel, and its end lips
        (``door_section``), which continue the end walls above the frame's."""
        L, s = self.L, self.p.shell
        lo, hi = L.frame_y
        z_base = s.end_rest_z - 3.0
        x_wall = s.wall_x + s.end_wall_t
        r = cq.Workplane("XY")
        for sg in (-1, 1):
            r = r.union(box(sg * (s.inner_rail_x - s.inner_rail_w / 2), sg * (s.inner_rail_x + s.inner_rail_w / 2),
                            -s.rail_half_len, s.rail_half_len, -1.0, 0.0))
            r = r.union(box(sg * (s.outer_rail_x - s.outer_rail_w / 2), sg * (s.outer_rail_x + s.outer_rail_w / 2),
                            -s.rail_half_len, s.rail_half_len, -1.0, s.outer_rail_step))
            r = r.union(box(sg * s.wall_x, sg * x_wall, -45, 45, z_base, s.end_wall_top_z))       # end wall
            r = r.union(box(sg * x_wall, sg * (L.end_outer_x + 3), -45, 45, z_base, s.end_rest_z))  # M2
        for y0, y1 in ((lo, -s.aperture_half_y), (s.aperture_half_y, hi)):                         # M3 strips
            r = r.union(box(-s.wall_x, s.wall_x, y0, y1, z_base, s.strip_z))
        for y0, y1 in ((lo - 2.0, lo), (hi, hi + 2.0)):                                            # long walls
            r = r.union(box(-x_wall, x_wall, y0, y1, z_base, s.cover_rim_z))
        behind, _ = self.door_wall_section()
        free = yz_prism(list(behind.exterior.coords)[:-1], -s.wall_x, s.wall_x)
        inside = list(self.door_section()[0].exterior.coords)[:-1]
        for sg in (-1, 1):
            free = free.union(yz_prism(inside, sg * (s.wall_x - 0.01), sg * (s.cover_end_x + 1)))
        cover = box(-s.cover_end_x, s.cover_end_x, -45, 45, s.cover_rim_z, 46).cut(free)
        return r.union(cover)

    def dummy_hinge_space(self) -> cq.Workplane:
        """The room the door's hinge needs between the original's legs (+Y,
        past ``Layout.hinge_line_y``), inside the back. Anything there stops
        the door from closing, as the v1 print's side wall did."""
        s, L = self.p.shell, self.L
        hx = s.hinge_free_half_x
        return box(-hx, hx, L.hinge_line_y, 45, s.end_rest_z, s.cover_floor_z + 3).cut(self.dummy_shell())

    def _door_trace(self, offset: float) -> Polygon:
        """The traced inside of the door's open end grown by ``offset``,
        continued straight down to the door's rim (the trace starts just
        above it)."""
        s = self.p.shell
        trace = profile_polygon("cover_inner", 40.0, offset)
        z_first = min(z for _, z in trace)
        ys = [y for y, z in trace if abs(z - z_first) < 1e-9]
        return Polygon(trace).union(rect(min(ys), s.cover_rim_z, max(ys), z_first + 0.01))

    def door_section(self) -> tuple[Polygon, Polygon]:
        """(inside, lip): the door's open end in (y, z), closed.

        Inside is the opening the end lip leaves: the traced inside of the
        open end (the tracing follows the lip's inner edge). The lip, the
        door's 0.7 end wall above the frame's (``end_wall_t``, from
        ``wall_x`` to ``cover_end_x``), reaches from there out to the door's
        inside further along (``door_wall_section``).
        """
        inside = self._door_trace(0.0)
        behind, _ = self.door_wall_section()
        return inside, _areas(behind.difference(inside))

    def door_wall_section(self) -> tuple[Polygon, Polygon]:
        """(behind, sheet): the door's inside just behind its end lip (the
        tunnel, or the traced opening where that is wider) and the
        ``cover_t`` sheet around it, above the rim."""
        s = self.p.shell
        behind = Polygon(self.tunnel_mid_polygon(0.0)).union(self._door_trace(0.0))
        sheet = behind.buffer(s.cover_t, join_style="mitre").difference(behind)
        return behind, _areas(sheet.intersection(rect(-60, s.cover_rim_z, 60, 60)))

    def door_swing(self, sheet: Polygon, side: int, step_deg: float) -> list[Polygon]:
        """The door sheet turned open about the hinge on ``side`` (+1: +Y),
        from closed to ``SWING_MAX_DEG``, every ``step_deg``."""
        s = self.p.shell
        origin = (s.cover_centre_y + side * s.hinge_y, s.hinge_z)
        n = math.ceil(SWING_MAX_DEG / step_deg)
        # turning about +X (anticlockwise in y-z) by a negative angle lifts
        # the side away from a +Y hinge
        return [affinity.rotate(sheet, -side * i * SWING_MAX_DEG / n, origin=origin) for i in range(n + 1)]

    def swing_step_deg(self, sheet: Polygon, side: int) -> float:
        """Angle step that moves the sheet's farthest point by 0.8 of its
        thickness, so no contact slips between two steps."""
        s = self.p.shell
        yh, zh = s.cover_centre_y + side * s.hinge_y, s.hinge_z
        reach = max(math.hypot(y - yh, z - zh) for g in getattr(sheet, "geoms", [sheet])
                    for y, z in g.exterior.coords)
        return math.degrees(0.8 * s.cover_t / reach)

    def _swing_clear(self, inside: Polygon, sheet: Polygon, gap: float) -> list[tuple[float, float]]:
        """(y, z) polygon: ``inside`` less everywhere ``sheet`` passes while
        the door swings open (hinge on either side: not yet confirmed), less
        ``gap``. Something this shape cannot hook under an inward step of
        the door, as a plain offset of the inside would at its corners."""
        swept = unary_union([q for side in (1, -1)
                             for q in self.door_swing(sheet, side, self.swing_step_deg(sheet, side))])
        clear = inside.difference(swept).buffer(-gap, join_style="mitre")
        if clear.geom_type == "MultiPolygon":
            clear = max(clear.geoms, key=lambda g: g.area)
        clear = clear.simplify(PROFILE_TOL)
        return [(float(y), float(z)) for y, z in list(clear.exterior.coords)[:-1]]

    @functools.cache  # noqa: B019 - one Insert per Params; the cache is the point
    def swing_clear_inside(self, gap: float) -> list[tuple[float, float]]:
        """What may sit in the door's end opening, in the slot's X range:
        clear of the lip and the sheet (``_swing_clear``). The end plates'
        core has this shape above the frame's end wall."""
        inside, lip = self.door_section()
        _, sheet = self.door_wall_section()
        return self._swing_clear(inside, _areas(lip.union(sheet)), gap)

    @functools.cache  # noqa: B019 - one Insert per Params; the cache is the point
    def swing_clear_behind(self, gap: float) -> list[tuple[float, float]]:
        """What may sit inside the door just behind its end lip: clear of
        the sheet (``_swing_clear``). Bounds the end plates' inner flange."""
        behind, sheet = self.door_wall_section()
        return self._swing_clear(behind, sheet, gap)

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
        built on its own (the drawings record which parameters each reads).
        The fork test is moved clear of the assembly."""
        return {
            "body": self.body,
            "pressure_plate": self.pressure_plate,
            "bow_spring": self.bow_spring,
            "plate_carrier": self.plate_carrier,
            "plate_retainer": self.plate_retainer,
            "capstan_roller": lambda: self.roller(-1),
            "capstan_gear": self.capstan_gear,
            "idler_roller": lambda: self.roller(+1),
            "detent_wheel": self.detent_wheel,
            "takeup_spool": self.takeup_spool,
            "advance_shaft": self.advance_shaft,
            "rewind_fork": self.rewind_fork,
            "rewind_shaft": self.rewind_shaft,
            "knob_advance": lambda: self.knob("advance"),
            "knob_rewind": lambda: self.knob("rewind"),
            "fork_test": lambda: self.fork_test().translate((0, 0, 60)),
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
        """The five Ø2 steel rods, with where each one is glued."""
        L, m = self.L, self.p.mech
        (rx, rz), (kx, kz), (dx, dz) = L.roller_c, L.capstan_c, L.detent_c

        def wall_out(side: int, z: float, x: float) -> float:

            """Outer face of the side wall on ``side`` at (x, z)."""
            return L.wall_outer_y(side, z, x)

        return [
            Rod("A", "idler roller", rx, rz, -L.bracket_y1, L.bracket_y1, "one bracket"),
            Rod("B", "capstan sprocket", kx, kz, -L.bracket_y1, L.gear_y0 + 1.5, "the bracket without the hub"),
            Rod("C", "take-up spool", m.takeup_x, m.takeup_z,
                wall_out(-1, m.takeup_z, m.takeup_x), wall_out(+1, m.takeup_z, m.takeup_x), "one side wall"),
            Rod("D", "rewind fork", m.cassette_x, m.cassette_z,
                wall_out(-1, m.cassette_z, m.cassette_x), L.crown_face_y + 0.5, "the side wall"),
            Rod("E", "detent wheel", dx, dz, *L.detent_pin_y, "the yoke arm on the film side"),
        ]

    def hardware(self) -> dict[str, cq.Workplane]:

        """The steel rods as solids, named rod_A to rod_E."""
        return {f"rod_{r.key}": r.solid(self.p.mech.axle_d) for r in self.rods()}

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

        """Obstacles that are not printed: cassette, full take-up roll, shell and

        cover, and the volume the sprocket teeth sweep.

        """
        return {
            "DUMMY_tooth_sweep": self.dummy_tooth_sweep(),
            "DUMMY_cassette": self.dummy_cassette(),
            "DUMMY_takeup_full": self.dummy_takeup_roll(),
            "DUMMY_shell_cover": self.dummy_shell(),
            "DUMMY_hinge_space": self.dummy_hinge_space(),
        }


# --------------------------------------------------------------------------- #
# Parameter bookkeeping: names, meanings and who reads what
# --------------------------------------------------------------------------- #

PARAM_GROUPS = {"shell": "Shell: measured (measurements.md)",
                "film": "Film and cassette: ISO 1007",
                "mech": "Mech: design choices"}
UNITS = {"mech.play_limit_m": "modules"}   # otherwise: int = count, *_deg = deg, float = mm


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
        """A group comes back wrapped; a parameter is noted and returned."""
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
    The meaning is the comment beside the field and the section is the
    nearest ``# title ---`` line above it, so the drawings and the report
    use this file's own words."""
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


def _face_key(face: cq.Face) -> tuple:
    """A face's type, area and centre, rounded: equal keys = unchanged face."""
    c = face.Center()
    return (face.geomType(), round(face.Area(), 3), round(c.x, 2), round(c.y, 2), round(c.z, 2))


def _face_keys(shape: cq.Shape) -> list[tuple]:
    """Sorted face keys of a shape: equal lists = same faces."""
    return sorted(_face_key(f) for f in shape.Faces())


def _solid_regions(base: cq.Shape, other: cq.Shape) -> list[tuple[cq.Vector, tuple, float]]:
    """Where two shapes differ, exactly: the solids of base - other and
    other - base, as (centre, bounding box, volume)."""
    return [(r.Center(), _bbox_tuple(r), r.Volume())
            for r in base.cut(other).Solids() + other.cut(base).Solids() if r.Volume() > 1e-4]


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
        groups = [g for g in groups if all(g is not n for n in near)] + [[(fc, origin, c)] + [m for n in near for m in n]]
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
    ``base``, the part as built. If the result is ``base`` moved as a
    whole, the parameter only positions the part ("position"). Otherwise
    the regions that differ are where it acts: exact solid differences, or
    for parts with lofted (B-spline) faces the changed faces, which is far
    faster there. The largest region is kept, plus up to ``max_regions - 1``
    more that are at least a quarter of its size and 10 mm away (e.g. both
    knob bearings for the bore size).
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
        other_keys = _face_keys(other)
        if other_keys == base_keys:         # no change at this value: try the other direction
            continue
        if _face_keys(base.translate(other.Center() - base.Center())) == other_keys:
            return Effect("position")
        regions = _solid_regions(base, other) if exact else _face_regions(base, other)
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
    return Effect("regions", tuple((c.toTuple(), box) for c, box, _ in kept))


def _bbox_tuple(shape: cq.Shape) -> tuple[float, ...]:
    """Bounding box as (xmin, ymin, zmin, xmax, ymax, zmax)."""
    b = shape.BoundingBox()
    return (b.xmin, b.ymin, b.zmin, b.xmax, b.ymax, b.zmax)


# --------------------------------------------------------------------------- #
# Checks and export
# --------------------------------------------------------------------------- #

MESH_MAX_MM3 = 0.1   # phased gear pairs: only tooth-tip slivers may overlap

# Intended contacts: pair -> largest allowed overlap (mm3), None = any.
EXPECTED: dict[frozenset, float | None] = {frozenset(k): v for k, v in (
    (("takeup_spool", "advance_shaft"), MESH_MAX_MM3),      # miter mesh
    (("rewind_fork", "rewind_shaft"), MESH_MAX_MM3),        # crown/pinion mesh
    (("capstan_gear", "detent_wheel"), MESH_MAX_MM3),       # spur mesh
    (("bow_spring", "plate_carrier"), None),                # spring preload
    (("bow_spring_2", "plate_carrier"), None),              # spring preload
    (("capstan_gear", "capstan_roller"), None),             # glued on the hub
    (("plate_retainer", "pressure_plate"), None),           # glued on the posts
    (("detent_wheel", "body"), None),                       # pawl preload
    (("takeup_spool", "DUMMY_takeup_full"), None),          # film on its spool
    (("rewind_fork", "DUMMY_cassette"), None),              # tines in the spool end
    (("knob_advance", "advance_shaft"), None),
    (("knob_rewind", "rewind_shaft"), None),
    (("capstan_roller", "DUMMY_tooth_sweep"), None),        # the teeth themselves
    (("plate_carrier", "body"), None),                      # carrier tabs in their pockets
    (("rod_C", "DUMMY_takeup_full"), None),                 # rod through the take-up roll
    (("rod_D", "DUMMY_cassette"), None),                    # pin end inside the (solid) dummy spool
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


    marked expected or not against EXPECTED (bounding boxes prefilter).


    """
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
    """Kinematics of every gear pair, from the layout. Overlap volume cannot
    tell a working mesh from crossed teeth; the axes can."""
    L, m = Layout(p), p.mech
    out = []

    def add(pair: str, ok: bool, detail: str) -> None:

        """Record one gear pair's result."""
        out.append({"pair": pair, "ok": bool(ok), "detail": detail})

    # spur pair: parallel axes (both Y), centre distance m (z1 + z2) / 2
    a, a0 = math.dist(L.capstan_c, L.detent_c), m.roller_gear_m * (m.roller_gear_teeth + L.detent_teeth) / 2
    add("capstan_gear / detent_wheel", abs(a - a0) < 1e-6, f"centre distance {a:.3f} (nominal {a0:.3f})")
    # miter pair: axes X and Y, cone apexes coincide
    ay, az = L.advance_axis
    e = math.dist((L.advance_gear_x + L.miter_R, ay, az), (m.takeup_x, L.takeup_gear_y - L.miter_R, m.takeup_z))
    add("advance_shaft / takeup_spool", e < 1e-6, f"cone apexes {e:.4f} apart")
    # crown and pinion: the pinion axis (X) must cross the crown axis (Y), i.e.
    # lie on a crown radius, with the pinion on the tooth ring, one pitch
    # radius off the crown's pitch plane
    ry, rz = L.rewind_axis
    off, r = abs(rz - m.cassette_z), abs(L.pinion_x - m.cassette_x)
    lift = ry - (L.crown_face_y + L.crown_tooth_h / 2)
    add("rewind_shaft / rewind_fork",
        off < 1e-6 and L.crown_r_in <= r <= L.crown_r_out and abs(lift - L.pinion_rp) < 1e-6,
        f"pinion axis {off:.3f} off the crown centre, at crown radius {r:.2f} "
        f"(teeth {L.crown_r_in:.1f}..{L.crown_r_out:.1f})")
    return out


def support_report(p: Params) -> list[dict]:
    """Bearings and stops where position matters, against the rules in Mech."""
    ins, L, m = Insert(p), Layout(p), p.mech
    out = []
    c = (m.shaft_ream_d - m.shaft_d) / 2                  # radial clearance after reaming
    for j in ins.journals():
        play, limit = j.radial_play(c), m.play_limit_m * j.module
        out.append({"part": f"{j.name}_shaft", "ok": play <= limit,
                    "bore_mm": [round(j.x0, 2), round(j.x1, 2)], "bore_length_mm": round(j.length, 1),
                    "gear_overhang_mm": round(j.overhang, 1), "radial_play_at_gear_mm": round(play, 3),
                    "limit_mm": round(limit, 3), "axial_play_mm": 2 * m.axial_gap})
    # pressure plate on two posts: worst sideways shift of the notches from
    # translation plus rotation, both within the post clearance
    shift = m.bore_clear * math.hypot(1, m.plate_half_x / m.post_y)
    out.append({"part": "pressure_plate", "ok": shift < m.notch_clear,
                "notch_shift_mm": round(shift, 3), "notch_clear_mm": m.notch_clear})
    # detent wheel: pin E held on both sides of the wheel
    y0, y1 = L.detent_pin_y
    out.append({"part": "detent_wheel", "ok": y0 < L.gear_y0 and y1 > L.gear_y0 + 2.7,
                "pin_mm": [round(y0, 2), round(y1, 2)], "wheel_mm": [round(L.gear_y0, 2), round(L.gear_y0 + 2.7, 2)]})
    return out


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
    "capstan_roller": "+Y",  # standing, sprocket end down
    "capstan_gear": "+Y",    # flat face down
    "idler_roller": "+Y",    # standing
    "detent_wheel": "+Y",    # gear face down, notched disc on top
    "takeup_spool": "-Y",    # standing on the +Y hub (a 48 degree cone from the core)
    "advance_shaft": "-X",   # standing on the miter's back face
    "rewind_fork": "+Y",     # on its hub, crown teeth and tines up; support under the disc's plain back
    "rewind_shaft": "+X",    # standing on the pinion end
    "knob_advance": "+X",    # flat face down
    "knob_rewind": "-X",     # flat face down
    "fork_test": "+Z",       # base down
}
# Parts used more than once: how many to print, and where the extra copies
# go in the assembly (a mirror plane through the origin, normal named).
PRINT_COPIES: dict[str, tuple[int, str]] = {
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
    for name, (items, w, d) in blocks.items():
        bx, by, turned = spots[name]
        for m, lx, ly in items:
            sh = placed[m]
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


def door_report(ins: Insert, body: cq.Workplane) -> dict:
    """The hinged door must swing shut without touching the body.

    The 3D door ends (``Insert.door_end``) are turned open about the hinge
    from closed to ``SWING_MAX_DEG``, in the steps ``swing_step_deg`` gives,
    for the hinge on either side (not yet confirmed). This checks the whole
    body near the ends, not only the core and flange that ``swing_clear_inside``
    and ``swing_clear_behind`` shaped.
    """
    s, L = ins.p.shell, ins.L
    door = ins.door_end()
    near = box(L.end_inner_x - 2.0, s.cover_end_x + 1.0, -60, 60, -10, 60)
    zone = body.intersect(near.union(near.mirror("YZ"))).val()
    _, sheet = ins.door_section()
    sides = {}
    for side in (1, -1):
        yh, zh = s.cover_centre_y + side * s.hinge_y, s.hinge_z
        step = ins.swing_step_deg(sheet, side)
        n = math.ceil(SWING_MAX_DEG / step)
        contact = None
        for i in range(n + 1):
            ang = -side * i * SWING_MAX_DEG / n      # see Insert.door_swing
            if overlap(door.rotate((0, yh, zh), (1, yh, zh), ang).val(), zone) > 1e-3:
                contact = round(abs(ang), 2)
                break
        sides["+Y" if side > 0 else "-Y"] = {"first_contact_deg": contact, "steps": n + 1}
    return {"ok": all(v["first_contact_deg"] is None for v in sides.values()),
            "max_deg": SWING_MAX_DEG, "hinge": sides}


def cassette_report(ins: Insert, body: cq.Workplane) -> dict:
    """The body never blocks the cassette from above, and the shell turns
    only a few degrees each way before something stops it."""
    m = ins.p.mech
    cas = ins.dummy_cassette()
    obstacles = [body.val(), ins.rewind_shaft().val()]

    def hits(wp: cq.Workplane) -> bool:

        """True if the solid overlaps any obstacle."""
        return any(overlap(wp.val(), o) > 1e-3 for o in obstacles)

    def stop_deg(sign: int, max_deg: float = 30.0) -> float | None:
        """Smallest rotation (deg) at which the shell meets something;
        +1 = clockwise seen from -Y (the advance direction)."""
        def turned(deg: float) -> cq.Workplane:
            """The cassette turned by ``deg`` about its own axis."""
            return cas.rotate((m.cassette_x, 0, m.cassette_z), (m.cassette_x, 1, m.cassette_z), sign * deg)
        if not hits(turned(max_deg)):
            return None
        lo, hi = 0.0, max_deg
        for _ in range(6):
            mid = (lo + hi) / 2
            lo, hi = (lo, mid) if hits(turned(mid)) else (mid, hi)
        return round(hi, 1)

    clear = not any(hits(cas.translate((0, 0, dz))) for dz in (0.5, 1, 2, 4, 8, 16))
    cw, ccw = stop_deg(+1), stop_deg(-1)
    return {"ok": clear and cw is not None and ccw is not None, "clear_from_above": clear,
            "stop_advance_deg": cw, "stop_rewind_deg": ccw}


def layout_report(p: Params) -> dict:


    """Key layout numbers for report.json: body size, film path, axes."""
    L = Layout(p)
    bb = Insert(p).body().val().BoundingBox()
    return {
        "body_bbox_mm": [round(v, 2) for v in (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)],
        "overall_x_mm": round(bb.xlen, 2),
        "original_overall_x_mm": p.shell.original_overall_x,
        "frame_mm": [2 * (p.shell.inner_rail_x - p.shell.inner_rail_w / 2), p.film.width],
        "frame_pitch_mm": round(L.frame_pitch, 2),
        "sprocket_pitch_r": round(L.sprocket_rp, 3),
        "sprocket_wrap_deg": round(L.film_path()[1], 1),
        "capstan_centre": [round(v, 2) for v in L.capstan_c],
        "detent_teeth": L.detent_teeth,
        "frames_per_36exp": int(36 * 38.0 // L.frame_pitch),
        "roller_centre": [round(v, 2) for v in L.roller_c],
        "back_run_z": round(L.back_run_z, 2),
        "advance_axis_yz": [round(v, 2) for v in L.advance_axis],
        "rewind_axis_yz": [round(v, 2) for v in L.rewind_axis],
        "takeup_full_r": round(L.takeup_full_r, 2),
    }


def export_all(out: Path, p: Params = V1) -> dict:
    """Write STL per printed part, the STEP assembly (parts, rods, dummies)
    and report.json with every check.

    Every part, the rods, the dummies, the checks and the layout report are
    built through ``recorded``, so the report also says which parameters
    each of them reads; a parameter that nothing reads fails the build.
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
    dummies = run("dummies", lambda ins: ins.dummies())
    for name, wp in parts.items():   # each in its print pose, on the bed: ready to slice
        cq.exporters.export(on_bed(wp, PRINT_POSE[name]), str(out / "stl" / f"{name}.stl"),
                            tolerance=0.01, angularTolerance=0.1)
    plate, plate_info = print_plate(parts)   # and all of them (copies too) on one bed, in one file
    cq.exporters.export(plate, str(out / "saburo_plate.stl"), tolerance=0.01, angularTolerance=0.1)
    assy = cq.Assembly(name="saburo")
    whole = run("bow_spring", lambda ins: ins.in_place(parts))
    for name, wp in whole.items():
        col = (0.25, 0.25, 0.28) if name == "body" else (0.85, 0.55, 0.15)
        assy.add(wp, name=name, color=cq.Color(*col))
    for name, wp in rods.items():
        assy.add(wp, name=name, color=cq.Color(0.7, 0.7, 0.72))
    for name, wp in dummies.items():
        assy.add(wp, name=name, color=cq.Color(0.3, 0.6, 0.9, 0.35))
    assy.save(str(out / "saburo_assembly.step"))
    checked = {k: v for k, v in whole.items() if k != "fork_test"}
    inter = interference_report({**checked, **rods, **dummies})
    checks = {
        "interference": inter,
        "meshes": run("checks", lambda ins: mesh_report(ins.p)),
        "supports": run("checks", lambda ins: support_report(ins.p)),
        "cassette": run("checks", lambda ins: cassette_report(ins, parts["body"])),
        "door": run("checks", lambda ins: door_report(ins, parts["body"])),
        "print": print_report(parts["body"]),
        "print_poses": {name: on_bed_report(wp, PRINT_POSE[name]) for name, wp in parts.items()},
        "print_plate": {"bed_mm": list(PRINT_BED), "file": "saburo_plate.stl", **plate_info},
        # a part that falls apart in pieces prints as loose pieces
        "pieces": {name: len(wp.val().Solids()) for name, wp in parts.items()},
    }
    layout = run("report", lambda ins: layout_report(ins.p))
    checks["unused_parameters"] = [name for name, users in used_by.items() if not users]
    report = {
        "params": asdict(p),
        "parameters": [{"name": d.name, "value": d.value, "unit": d.unit, "meaning": d.meaning,
                        "used_by": sorted(used_by[d.name])} for d in docs],
        "layout": layout,
        "rods": [{"key": r.key, "use": r.use, "length_mm": r.length, "glue": r.glue} for r in Insert(p).rods()],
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
    bad += [] if c["cassette"]["ok"] else ["cassette"]
    bad += [] if c["door"]["ok"] else ["door swing"]
    bad += [] if c["print"]["ok"] else ["body overhang"]
    bad += [f"{name} has no flat face on the bed" for name, r in c["print_poses"].items() if not r["ok"]]
    bad += [f"{name} is {n} separate pieces" for name, n in c["pieces"].items() if n != 1]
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
    print(f"\nCassette: {c['cassette']}")
    print(f"Door swing: {c['door']}")
    print("\nPrint poses (STLs are written so, on the bed):")
    for name, r in c["print_poses"].items():
        print(f"  {'ok ' if r['ok'] else '!! '}{name:<16} up {r['up']}  bed {r['bed_mm2']:7.1f} mm2  "
              f"overhang {r['overhang_mm2']:4d} mm2  height {r['height_mm']:5.1f} mm")
    print(f"All parts on one {PRINT_BED[0]:g} x {PRINT_BED[1]:g} mm bed: out/saburo_plate.stl, "
          f"{c['print_plate']['footprint_mm'][0]} x {c['print_plate']['footprint_mm'][1]} mm")
    print(f"Body print, {c['print']['orientation']}: {c['print']['overhang_mm2']} mm2 to support "
          f"(limit {c['print']['limit_mm2']:g})")
    print(f"Pieces per part: {'all one solid' if set(c['pieces'].values()) == {1} else c['pieces']}")
    print(f"Parameters: {len(rep['parameters'])}, read by nothing: {c['unused_parameters'] or 'none'}")
    print("\nRods: " + ", ".join(f"{r['key']} {r['length_mm']:g} mm" for r in rep["rods"]))
    bad = failures(rep)
    print(f"\n{'ALL CHECKS PASS' if not bad else 'FAILED: ' + '; '.join(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
