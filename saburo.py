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
  plane) at |x| = 28.88, outer rails B 0.10 mm higher at |x| = 33.15. Shell
  walls at |x| = 36.55. The 645 aperture is 55.8 (X) x 42.0 (Y).
* The rear cover is a U-channel, open at both X ends. The insert's end plates
  cap those ends; each end plate has a groove that receives the cover's end
  edge (light trap). The insert is located by that groove and clamped by the
  closing cover; it has no lock features.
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
* Body: two end plates (outline = cover outer profile + 1 mm, groove = cover
  wall) joined by two side walls; roller brackets hang down from the end
  plates into the shell; the pressure plate is sprung from a carrier bar.

Coordinates (assembly frame, mm)
--------------------------------
Origin: aperture centre on the film plane (top of inner rails A).
+X along the film towards the cassette, +Y across the film towards the cover
hinge (assumed, see measurements.md), +Z towards the rear of the camera.

Run ``python saburo.py`` to rebuild all parts, run the fit checks and export
STEP/STL plus report.json.
"""
from __future__ import annotations

import itertools
import json
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path

import cadquery as cq
import numpy as np

HERE = Path(__file__).resolve().parent

# --------------------------------------------------------------------------- #
# Parameters
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class Shell:
    """Measured E220 shell and cover geometry (see measurements.md)."""

    inner_rail_x: float = 28.875
    inner_rail_w: float = 1.95
    outer_rail_x: float = 33.15
    outer_rail_w: float = 1.80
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
    shell_top_z: float = 9.2            # ASSUMED: where the end plates sit on the shell
    original_overall_x: float = 91.4    # whole back across the 220 insert end frames


@dataclass(frozen=True)
class Film:
    """135 film and cassette (ISO 1007; cassette Ø per mraggett.wordpress.com)."""

    width: float = 35.0
    thickness: float = 0.13
    roll_length: float = 1600.0
    perf_pitch: float = 4.75
    perf_row_y: float = 13.84          # perforation row centre (rows 24.89 apart, inner edges)
    cassette_r: float = 12.55          # 25.1 mm shell
    cassette_half_len: float = 19.25
    spindle_len: float = 5.3
    spindle_r: float = 3.6
    spindle_bore_r: float = 2.5        # MEASURE with the fork test print
    hub_len: float = 1.4
    hub_r: float = 3.4
    mouth_depth: float = 3.8
    mouth_width: float = 8.0


@dataclass(frozen=True)
class Mech:
    """Insert mechanism (free design choices)."""

    frame_perfs: int = 13              # 13 x 4.75 = 61.75 mm pitch: 55.8 frame + 5.95 gap
    roller_r: float = 3.0              # idler U-turn roller (film bend radius)
    sprocket_teeth: int = 4            # capstan sprocket, per perforation row
    tooth_h: float = 0.8               # radial height above the hub
    tooth_w: float = 1.5               # along the film at the base (perforation 1.98)
    tooth_wy: float = 2.2              # across the film at the base (perforation 2.79)
    tooth_clear_b: float = 0.2         # tooth tip above rail B at the bottom of the turn
    roller_gear_teeth: int = 12        # capstan gear; detent = 12 * 13 / 4 = 39
    roller_gear_m: float = 0.4
    detent_angle_deg: float = 40.0
    plate_half_x: float = 30.1
    plate_half_y: float = 17.0
    plate_notch_x: float = 28.4        # plate stops here in the perforation rows (-X end)
    plate_t: float = 1.2
    bow_preload: float = 0.6
    carrier_z0: float = 7.0
    carrier_t: float = 2.5
    cassette_x: float = 19.0
    cassette_z: float = 22.6
    takeup_x: float = -12.0          # low and inward: maximises sprocket wrap (~153 deg)
    takeup_z: float = 17.0
    takeup_core_r: float = 6.0
    takeup_half_len: float = 17.8
    miter_m: float = 0.6
    miter_teeth: int = 12
    miter_face: float = 2.0
    crown_teeth: int = 26
    crown_m: float = 0.5
    pinion_teeth: int = 8
    wall: float = 1.6
    end_plate_out: float = 6.0         # solid end plate beyond the groove bottom
    plug_depth: float = 2.5            # how far the end plate reaches into the tunnel
    groove_clear: float = 0.25
    outline_offset: float = 1.0        # end plate outline = cover outer + this
    axle_d: float = 2.0                # steel rod for spools/rollers/wheels
    shaft_d: float = 4.0               # knob shafts
    clearance: float = 0.3
    bore_clear: float = 0.15
    z_max: float = 35.6                # stay below the raised floor near the ends


@dataclass(frozen=True)
class Params:
    shell: Shell = field(default_factory=Shell)
    film: Film = field(default_factory=Film)
    mech: Mech = field(default_factory=Mech)


# --------------------------------------------------------------------------- #
# Cover profiles (digitised tracing)
# --------------------------------------------------------------------------- #


def _load_profile(name: str) -> np.ndarray:
    return np.loadtxt(HERE / "data" / f"{name}.csv", delimiter=",")


PROFILE_TOL = 0.1   # mm: max deviation when simplifying the traced profiles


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
    left = _simplify(list(zip(y0, z)), PROFILE_TOL)
    right = _simplify(list(zip(y1, z)), PROFILE_TOL)[::-1]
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
    p: Params

    # plate ------------------------------------------------------------------
    @property
    def plate_z0(self) -> float:
        return self.p.film.thickness

    @property
    def plate_z1(self) -> float:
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
        return self.roller_c[1] + self.p.mech.roller_r + self.p.film.thickness

    # metering: toothed capstan sprocket --------------------------------------
    @property
    def sprocket_rp(self) -> float:
        """Pitch radius: one turn = sprocket_teeth perforations (film neutral axis)."""
        return self.p.mech.sprocket_teeth * self.p.film.perf_pitch / (2 * math.pi)

    @property
    def sprocket_rhub(self) -> float:
        return self.sprocket_rp - self.p.film.thickness / 2

    @property
    def sprocket_tip_r(self) -> float:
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
        m = self.p.mech
        n = m.roller_gear_teeth * m.frame_perfs / m.sprocket_teeth
        assert abs(n - round(n)) < 1e-9, "roller_gear_teeth * frame_perfs must be divisible by sprocket_teeth"
        return int(round(n))

    @property
    def frame_pitch(self) -> float:
        return self.p.mech.frame_perfs * self.p.film.perf_pitch

    @property
    def detent_c(self) -> tuple[float, float]:
        m = self.p.mech
        d = m.roller_gear_m * (m.roller_gear_teeth + self.detent_teeth) / 2
        a = math.radians(m.detent_angle_deg)
        cx, cz = self.capstan_c
        return (cx + d * math.sin(a), cz + d * math.cos(a))

    # film path ------------------------------------------------------------------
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
        ang = math.atan2(self.back_run_z + 2 - cz, ix - 2 - cx)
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

    # brackets -----------------------------------------------------------------
    @property
    def bracket_y0(self) -> float:
        return self.p.film.width / 2 + 0.5

    @property
    def bracket_y1(self) -> float:
        return self.bracket_y0 + 2.4

    # spools -------------------------------------------------------------------
    @property
    def takeup_full_r(self) -> float:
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
        return self.p.mech.miter_m * self.p.mech.miter_teeth / 2

    @property
    def miter_h(self) -> float:
        return self.p.mech.miter_face * math.cos(math.radians(45))

    @property
    def takeup_gear_y(self) -> float:
        return -(self.p.mech.takeup_half_len + 0.6)

    @property
    def advance_axis(self) -> tuple[float, float]:
        return (self.takeup_gear_y - self.miter_R, self.p.mech.takeup_z)

    @property
    def crown_rp(self) -> float:
        return self.p.mech.crown_m * self.p.mech.crown_teeth / 2

    @property
    def crown_face_y(self) -> float:
        """+Y face of the crown disc (teeth stand on it, towards the cassette)."""
        f = self.p.film
        return -(f.cassette_half_len + f.spindle_len + 0.15)

    @property
    def crown_tooth_h(self) -> float:
        return 2.25 * self.p.mech.crown_m

    @property
    def pinion_rp(self) -> float:
        return self.p.mech.crown_m * self.p.mech.pinion_teeth / 2

    @property
    def rewind_axis(self) -> tuple[float, float]:
        pitch_plane = self.crown_face_y + self.crown_tooth_h / 2
        return (pitch_plane + self.pinion_rp, self.p.mech.cassette_z + self.crown_rp)

    # envelope -----------------------------------------------------------------
    @property
    def end_inner_x(self) -> float:
        """Inner face of the end plates (start of the plug)."""
        return self.p.shell.cover_end_x - self.p.mech.plug_depth

    @property
    def end_outer_x(self) -> float:
        s, m = self.p.shell, self.p.mech
        return s.cover_end_x + m.groove_clear + m.end_plate_out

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
        return math.tan(a) - a

    half = math.pi / (2 * teeth) - backlash / (2 * rp) + inv(pa)

    def theta(r: float) -> float:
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


def cyl_y(r: float, y0: float, y1: float, x: float, z: float) -> cq.Workplane:
    lo, hi = min(y0, y1), max(y0, y1)
    return cq.Workplane("XZ", origin=(0, hi, 0)).center(x, z).circle(r).extrude(hi - lo)


def cyl_x(r: float, x0: float, x1: float, y: float, z: float) -> cq.Workplane:
    lo, hi = min(x0, x1), max(x0, x1)
    return cq.Workplane("YZ", origin=(lo, 0, 0)).center(y, z).circle(r).extrude(hi - lo)


def box(x0, x1, y0, y1, z0, z1) -> cq.Workplane:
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
    return wp.rotate((0, 0, 0), (0, 1, 0), 90 if sign > 0 else -90).translate((x, y, z))


# --------------------------------------------------------------------------- #
# Parts (assembly coordinates)
# --------------------------------------------------------------------------- #


class Insert:
    CAPSTAN_HUB_R = 1.5  # capstan hub: runs in the +Y bracket, carries the glued gear
    RETAINER_T = 1.0     # pressure plate retaining washer

    def __init__(self, p: Params = Params()):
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
        hub = cyl_y(self.CAPSTAN_HUB_R, L.bracket_y0 - 0.3, L.gear_y0 + 1.5, cx, cz)
        r = r.union(hub)
        return r.cut(cyl_y((m.axle_d + m.bore_clear) / 2, -40, 40, cx, cz))

    def capstan_gear(self) -> cq.Workplane:
        """Spur gear glued onto the capstan hub, outboard of the +Y bracket."""
        L, m = self.L, self.p.mech
        cx, cz = L.capstan_c
        g = axis_y(spur_gear(m.roller_gear_teeth, m.roller_gear_m, 1.5), +1, cx, L.gear_y0, cz)
        return g.cut(cyl_y(self.CAPSTAN_HUB_R + 0.02, L.gear_y0 - 1, L.gear_y0 + 3, cx, cz))

    def detent_wheel(self) -> cq.Workplane:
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
        two printed bow springs and a centre locating post."""
        L, m = self.L, self.p.mech
        hx, hy = m.plate_half_x, m.plate_half_y
        plate = box(-hx, hx, -hy, hy, L.plate_z0, L.plate_z1).edges("|Z").fillet(1.0)
        # notches at the -X end in both perforation rows, clear of the sprocket teeth
        f = self.p.film
        for row in (-1, 1):
            y0 = row * f.perf_row_y - m.tooth_wy / 2 - 0.6
            plate = plate.cut(box(-hx - 1, -m.plate_notch_x, y0, y0 + m.tooth_wy + 1.2, -1, 5))
        s = m.carrier_z0 - L.plate_z1 + m.bow_preload      # free bow height
        c = hx - 6.0
        r = (c * c + s * s) / (2 * s)
        zc = L.plate_z1 + s - r
        for y in (-9.0, 9.0):
            bow = cyl_y(r, y - 1.6, y + 1.6, 0, zc).cut(cyl_y(r - 0.8, y - 2, y + 2, 0, zc))
            plate = plate.union(bow.intersect(box(-c, c, y - 2, y + 2, L.plate_z1, L.plate_z1 + s + 1)))
        # post runs up through the carrier and carries the retaining washer
        post_top = m.carrier_z0 + m.carrier_t + 0.5 + self.RETAINER_T
        post = cq.Workplane("XY").circle(1.4).extrude(post_top - L.plate_z1)
        return plate.union(post.translate((0, 0, L.plate_z1)))

    def plate_retainer(self) -> cq.Workplane:
        """Washer glued on the post top: keeps the sprung plate captive when the
        insert is out of the back (0.5 mm travel, less than the bow preload)."""
        m = self.p.mech
        z0 = m.carrier_z0 + m.carrier_t + 0.5
        return (cq.Workplane("XY").circle(3.2).circle(1.4).extrude(self.RETAINER_T)
                .translate((0, 0, z0)))

    def plate_carrier(self) -> cq.Workplane:
        L, s, m = self.L, self.p.shell, self.p.mech
        z0, z1 = m.carrier_z0, m.carrier_z0 + m.carrier_t
        half = L.side_wall_y(s.shell_top_z) - m.wall - m.clearance
        yc = s.cover_centre_y
        bar = box(-3, 3, yc - half, yc + half, z0, z1)
        for sgn in (-1, 1):   # end tabs that rise into the side-wall pockets
            bar = bar.union(box(-3, 3, yc + sgn * (half - 2.0), yc + sgn * half, z0, s.shell_top_z + 3.0))
        return bar.cut(cq.Workplane("XY").circle(1.7).extrude(10).translate((0, 0, z0 - 1)))

    # ---- spools ---------------------------------------------------------------
    def takeup_spool(self) -> cq.Workplane:
        L, f, m = self.L, self.p.film, self.p.mech
        tx, tz = m.takeup_x, m.takeup_z
        hl = m.takeup_half_len
        core = cyl_y(m.takeup_core_r, -hl, hl, tx, tz)
        core = core.cut(box(tx - 0.6, tx + 0.6, -11, 11, tz - m.takeup_core_r - 1, tz + 1.5))
        gy = L.takeup_gear_y
        gear = axis_y(miter_gear(m.miter_teeth, m.miter_m, m.miter_face), -1, tx, gy, tz)
        neck = cyl_y(2.4, -hl, gy, tx, tz)
        inner_pos = self._wall_inner_y(+1, tz) - m.clearance
        hub_pos = cyl_y(2.4, hl, inner_pos, tx, tz)
        hub_neg = cyl_y(1.6, gy - L.miter_h, self._wall_inner_y(-1, tz) + m.clearance, tx, tz)
        s = core.union(gear).union(neck).union(hub_pos).union(hub_neg)
        return s.cut(cyl_y((m.axle_d + m.bore_clear) / 2, -45, 45, tx, tz))

    def advance_shaft(self) -> cq.Workplane:
        L, m = self.L, self.p.mech
        ay, az = L.advance_axis
        face_x = m.takeup_x - L.miter_R
        g = axis_x(miter_gear(m.miter_teeth, m.miter_m, m.miter_face), +1, face_x, ay, az)
        return g.union(self._shaft(face_x, -L.end_outer_x, ay, az, -1))

    def rewind_fork(self) -> cq.Workplane:
        """Crown wheel beyond the long spool end, two tines into the spool."""
        L, f, m = self.L, self.p.film, self.p.mech
        cx, cz = m.cassette_x, m.cassette_z
        rp = L.crown_rp
        crown = crown_gear(m.crown_teeth, m.crown_m, rp - 1.2, rp + 1.0, 1.2)
        crown = axis_y(crown, +1, cx, L.crown_face_y, cz)
        tip = L.crown_face_y + 2.5
        tines = cyl_y(f.spindle_bore_r - 0.25, L.crown_face_y, tip, cx, cz).cut(
            box(cx - 0.7, cx + 0.7, L.crown_face_y - 1, tip + 1, cz - 5, cz + 5))
        hub = cyl_y(1.8, L.crown_face_y - 1.2, self._wall_inner_y(-1, cz) + m.clearance, cx, cz)
        body = crown.union(tines).union(hub)
        return body.cut(cyl_y((m.axle_d + m.bore_clear) / 2, L.crown_face_y + 0.5, -45, cx, cz))

    def rewind_shaft(self) -> cq.Workplane:
        L, m = self.L, self.p.mech
        ry, rz = L.rewind_axis
        pin = axis_x(spur_gear(m.pinion_teeth, m.crown_m, 2.4), +1, m.cassette_x - 1.2, ry, rz)
        return pin.union(self._shaft(m.cassette_x + 1.2, L.end_outer_x, ry, rz, +1))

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
        L, m = self.L, self.p.mech
        if which == "advance":
            (y, z), x0, d = L.advance_axis, -L.end_outer_x, -1
        else:
            (y, z), x0, d = L.rewind_axis, L.end_outer_x, +1
        x0 += d * 0.6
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
        tines = (cq.Workplane("XY").circle(f.spindle_bore_r - 0.25).extrude(2.5)
                 .cut(box(-0.7, 0.7, -5, 5, -1, 5)).translate((0, 0, 2)))
        return disc.union(tines)

    # ---- body -------------------------------------------------------------------
    def _wall_inner_y(self, side: int, z: float) -> float:
        s, m = self.p.shell, self.p.mech
        return s.cover_centre_y + side * (self.L.side_wall_y(z) - m.clearance - m.wall)

    def end_plate(self, side: int) -> cq.Workplane:
        """End plate: cover outer outline + 1 mm, with the groove for the
        cover's end edge, a plug into the tunnel, and the roller brackets."""
        L, s, m = self.L, self.p.shell, self.p.mech
        outline = profile_polygon("cover_outer", 40.0, m.outline_offset)
        groove_out = profile_polygon("cover_outer", 40.0, m.groove_clear)
        groove_in = profile_polygon("cover_inner", 40.0, -m.groove_clear)
        x_in, x_bottom, x_out = L.end_inner_x, s.cover_end_x + m.groove_clear, L.end_outer_x
        plate = yz_prism(outline, x_in, x_out)
        groove = yz_prism(groove_out, x_in - 1, x_bottom).cut(yz_prism(groove_in, x_in - 2, x_bottom + 1))
        plate = plate.cut(groove)
        plate = plate.cut(box(x_in - 1, x_out + 1, -60, 60, -10, s.shell_top_z))
        if side < 0:
            plate = plate.mirror("YZ")
        # roller brackets hang down into the shell, both sides of the film
        rx, rz = L.roller_c if side > 0 else (-L.capstan_c[0], L.capstan_c[1])
        for sgn in (-1, 1):
            y0, y1 = sorted((sgn * L.bracket_y0, sgn * L.bracket_y1))
            br = box(side * (rx - 2.6), side * (s.wall_x - 0.35), y0, y1, 0.6, s.shell_top_z + 0.5)
            hole = (self.CAPSTAN_HUB_R + 0.15) if (side < 0 and sgn > 0) else (m.axle_d + m.bore_clear) / 2  # capstan hub bearing
            plate = plate.union(br.cut(cyl_y(hole, -45, 45, side * rx, rz)))
        return plate

    def body(self) -> cq.Workplane:
        L, s, f, m = self.L, self.p.shell, self.p.film, self.p.mech
        b = self.end_plate(-1).union(self.end_plate(+1))
        # side walls between the plugs, following the tunnel interior
        z0, z1 = s.shell_top_z, m.z_max
        yc = s.cover_centre_y
        for side in (-1, 1):
            outer0 = yc + side * (L.side_wall_y(z0) - m.clearance)
            outer1 = yc + side * (L.side_wall_y(z1) - m.clearance)
            inner0, inner1 = outer0 - side * m.wall, outer1 - side * m.wall
            poly = [(outer0, z0), (outer1, z1), (inner1, z1), (inner0, z0)]
            b = b.union(yz_prism(poly, -L.end_inner_x, L.end_inner_x))
        # keep everything inside the traced tunnel near the open ends
        tunnel_in = profile_polygon("cover_inner", 40.0, -m.clearance)
        x_ch = s.cover_end_x - s.cover_end_chamfer_len
        for side in (-1, 1):
            keep = yz_prism(tunnel_in, side * x_ch, side * L.end_inner_x)
            zone = box(side * x_ch, side * L.end_inner_x, -60, 60, s.shell_top_z, 60)
            b = b.cut(zone.cut(keep).cut(box(-60, 60, -60, 60, -10, s.shell_top_z)))
        # bearings and pockets
        ax = (m.axle_d + m.bore_clear) / 2
        b = b.cut(cyl_y(ax, -60, 60, m.takeup_x, m.takeup_z))
        b = b.cut(cyl_y(ax, -60, L.crown_face_y - 2, m.cassette_x, m.cassette_z))
        dx, dz = L.detent_c
        for sgn in (-1, 1):   # carrier pockets
            yy = yc + sgn * (L.side_wall_y(s.shell_top_z) - m.clearance - m.wall)
            b = b.cut(box(-3.15, 3.15, min(yy, yy + sgn * 1.0) - 2.2 if sgn < 0 else yy - 2.2,
                          yy + 1.0 if sgn > 0 else yy + 2.2, s.shell_top_z - 1, s.shell_top_z + 3.2))
        # detent wheel stub axle and pawl, from the -X end plate
        y0 = L.gear_y0
        stub = cyl_y(1.6, y0 + 2.9, y0 + 4.5, dx, dz)
        arm = box(dx - 1.0, -L.end_inner_x + 0.1, y0 + 4.3, y0 + 5.3, max(dz - 1.6, s.shell_top_z + 0.6), dz + 2.6)
        b = b.union(stub.union(arm).cut(cyl_y(ax, y0, y0 + 5.0, dx, dz)))
        pz = dz + 5.0 + 0.45
        beam = box(-L.end_inner_x + 0.1, dx + 3.0, y0 + 1.5, y0 + 2.7, pz, pz + 0.8)
        bump = (cq.Workplane("XZ").polyline([(dx - 0.9, pz), (dx + 0.9, pz), (dx, pz - 0.75)])
                .close().extrude(-1.2).translate((0, y0 + 1.5, 0)))
        b = b.union(beam).union(bump)
        # cassette short-end cradle on +Y (U open to the rear for drop-in)
        cx, cz = m.cassette_x, m.cassette_z
        y_c = f.cassette_half_len + 0.3
        wall_y = self._wall_inner_y(+1, cz)
        cradle = box(cx - 5.5, cx + 5.5, y_c, wall_y + 0.1, cz - 6, cz + 4)
        cradle = cradle.cut(cyl_y(f.hub_r + 0.3, y_c - 1, wall_y, cx, cz)).cut(
            box(cx - f.hub_r - 0.3, cx + f.hub_r + 0.3, y_c - 1, wall_y, cz, cz + 10))
        b = b.union(cradle)
        # shaft holes through the end plates
        ay, az = L.advance_axis
        ry, rz = L.rewind_axis
        b = b.cut(cyl_x(m.shaft_d / 2 + 0.15, -L.end_outer_x - 1, -L.end_inner_x + 1, ay, az))
        b = b.cut(cyl_x(m.shaft_d / 2 + 0.15, L.end_inner_x - 1, L.end_outer_x + 1, ry, rz))
        return b

    # ---- dummies (not printed) ----------------------------------------------------
    def dummy_cassette(self) -> cq.Workplane:
        f, m = self.p.film, self.p.mech
        cx, cz = m.cassette_x, m.cassette_z
        sg = self.L.spindle_sign
        c = cyl_y(f.cassette_r, -f.cassette_half_len, f.cassette_half_len, cx, cz)
        c = c.union(cyl_y(f.spindle_r, sg * f.cassette_half_len, sg * (f.cassette_half_len + f.spindle_len), cx, cz))
        c = c.union(cyl_y(f.hub_r, -sg * f.cassette_half_len, -sg * (f.cassette_half_len + f.hub_len), cx, cz))
        rx, rz = self.L.roller_c
        ang = math.degrees(math.atan2(self.L.back_run_z + 2 - cz, rx - 2 - cx))
        mouth = box(f.cassette_r - 2, f.cassette_r + f.mouth_depth, -f.cassette_half_len, f.cassette_half_len,
                    -f.mouth_width / 2, f.mouth_width / 2)
        return c.union(mouth.rotate((0, 0, 0), (0, 1, 0), -ang).translate((cx, 0, cz)))

    def dummy_takeup_roll(self) -> cq.Workplane:
        m = self.p.mech
        return cyl_y(self.L.takeup_full_r, -17.5, 17.5, m.takeup_x, m.takeup_z)

    def dummy_shell(self) -> cq.Workplane:
        """Rails A/B, shell walls up to the shell top, and the rear cover
        (outside the traced tunnel profile) as one obstacle solid."""
        s, m = self.p.shell, self.p.mech
        r = cq.Workplane("XY")
        for sg in (-1, 1):
            r = r.union(box(sg * (s.inner_rail_x - s.inner_rail_w / 2), sg * (s.inner_rail_x + s.inner_rail_w / 2),
                            -s.rail_half_len, s.rail_half_len, -1.0, 0.0))
            r = r.union(box(sg * (s.outer_rail_x - s.outer_rail_w / 2), sg * (s.outer_rail_x + s.outer_rail_w / 2),
                            -s.rail_half_len, s.rail_half_len, -1.0, s.outer_rail_step))
            r = r.union(box(sg * s.wall_x, sg * (s.wall_x + 3), -40, 40, -1.0, s.shell_top_z))
        x_ch = s.cover_end_x - s.cover_end_chamfer_len
        free = yz_prism(self.tunnel_mid_polygon(0.0), -x_ch, x_ch)
        for sg in (-1, 1):
            free = free.union(yz_prism(profile_polygon("cover_inner", 40.0, 0.0), sg * x_ch, sg * (s.cover_end_x + 1)))
        cover = box(-s.cover_end_x, s.cover_end_x, -45, 45, s.shell_top_z, 46).cut(free)
        return r.union(cover)

    def tunnel_mid_polygon(self, inset: float) -> list[tuple[float, float]]:
        """(y, z) interior of the cover tunnel away from its open ends."""
        s, L = self.p.shell, self.L
        yc, z0, z1 = s.cover_centre_y, s.shell_top_z - 0.5, s.cover_floor_z
        h0, h1 = L.side_wall_y(z0) - inset, L.side_wall_y(z1) - inset
        return [(yc - h0, z0), (yc - h1, z1 - inset), (yc + h1, z1 - inset), (yc + h0, z0)]

    # ---- collections ---------------------------------------------------------------
    def printed_parts(self) -> dict[str, cq.Workplane]:
        return {
            "body": self.body(),
            "pressure_plate": self.pressure_plate(),
            "plate_carrier": self.plate_carrier(),
            "plate_retainer": self.plate_retainer(),
            "capstan_roller": self.roller(-1),
            "capstan_gear": self.capstan_gear(),
            "idler_roller": self.roller(+1),
            "detent_wheel": self.detent_wheel(),
            "takeup_spool": self.takeup_spool(),
            "advance_shaft": self.advance_shaft(),
            "rewind_fork": self.rewind_fork(),
            "rewind_shaft": self.rewind_shaft(),
            "knob_advance": self.knob("advance"),
            "knob_rewind": self.knob("rewind"),
            "fork_test": self.fork_test().translate((0, 0, 60)),
        }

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
        return {
            "DUMMY_tooth_sweep": self.dummy_tooth_sweep(),
            "DUMMY_cassette": self.dummy_cassette(),
            "DUMMY_takeup_full": self.dummy_takeup_roll(),
            "DUMMY_shell_cover": self.dummy_shell(),
        }


# --------------------------------------------------------------------------- #
# Checks and export
# --------------------------------------------------------------------------- #

EXPECTED = {
    frozenset(p) for p in (
        ("pressure_plate", "plate_carrier"),           # spring preload
        ("takeup_spool", "advance_shaft"),             # miter mesh
        ("rewind_fork", "rewind_shaft"),               # crown/pinion mesh
        ("capstan_gear", "detent_wheel"),              # spur mesh
        ("capstan_gear", "capstan_roller"),            # glued on the hub
        ("plate_retainer", "pressure_plate"),          # glued on the post
        ("detent_wheel", "body"),                      # pawl preload
        ("takeup_spool", "DUMMY_takeup_full"),         # film on its spool
        ("rewind_fork", "DUMMY_cassette"),             # tines in the spool end
        ("knob_advance", "advance_shaft"),
        ("knob_rewind", "rewind_shaft"),
        ("body", "DUMMY_shell_cover"),                 # end plates sit in/over the cover ends
        ("capstan_roller", "DUMMY_tooth_sweep"),       # the teeth themselves
        ("plate_carrier", "body"),                     # carrier tabs in their pockets
    )
}


def interference_report(parts: dict[str, cq.Workplane], tol: float = 1e-3) -> list[dict]:
    solids = {k: v.val() for k, v in parts.items()}
    out = []
    for a, b in itertools.combinations(solids, 2):
        ba, bb = solids[a].BoundingBox(), solids[b].BoundingBox()
        if (ba.xmax < bb.xmin or bb.xmax < ba.xmin or ba.ymax < bb.ymin or bb.ymax < ba.ymin
                or ba.zmax < bb.zmin or bb.zmax < ba.zmin):
            continue
        v = solids[a].intersect(solids[b]).Volume()
        if v > tol:
            out.append({"a": a, "b": b, "volume_mm3": round(v, 3),
                        "expected": frozenset({a, b}) in EXPECTED})
    return out


def layout_report(p: Params) -> dict:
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


def export_all(out: Path, p: Params = Params()) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    (out / "stl").mkdir(exist_ok=True)
    for old in (out / "stl").glob("*.stl"):
        old.unlink()
    ins = Insert(p)
    parts, dummies = ins.printed_parts(), ins.dummies()
    for name, wp in parts.items():
        cq.exporters.export(wp, str(out / "stl" / f"{name}.stl"), tolerance=0.01, angularTolerance=0.1)
    assy = cq.Assembly(name="saburo")
    for name, wp in parts.items():
        col = (0.25, 0.25, 0.28) if name == "body" else (0.85, 0.55, 0.15)
        assy.add(wp, name=name, color=cq.Color(*col))
    for name, wp in dummies.items():
        assy.add(wp, name=name, color=cq.Color(0.3, 0.6, 0.9, 0.35))
    assy.save(str(out / "saburo_assembly.step"))
    checked = {k: v for k, v in parts.items() if k != "fork_test"}
    inter = interference_report({**checked, **dummies})
    # the end plates are meant to wrap the cover ends; everything of the body
    # inside the tunnel (|x| < cover_end_x - plug) must be clear of it
    L = Layout(p)
    inner_zone = box(-L.end_inner_x + 0.05, L.end_inner_x - 0.05, -60, 60, -5, 60)
    v = parts["body"].intersect(inner_zone).val().intersect(dummies["DUMMY_shell_cover"].val()).Volume()
    inter.append({"a": "body (inside tunnel)", "b": "DUMMY_shell_cover", "volume_mm3": round(v, 3),
                  "expected": v < 1e-3})
    report = {"params": asdict(p), "layout": layout_report(p), "interference": inter}
    (out / "report.json").write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    rep = export_all(HERE / "out")
    print(json.dumps(rep["layout"], indent=2))
    bad = [r for r in rep["interference"] if not r["expected"]]
    print(f"\nUnexpected interferences: {len(bad)}")
    for r in rep["interference"]:
        print(f"  {'ok ' if r['expected'] else '!! '}{r['a']:>18} x {r['b']:<20} {r['volume_mm3']:10.3f}")
