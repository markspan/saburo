#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Saburo: technical drawings generator.
# Copyright (C) 2026 Mark Span
"""
Generate dimensioned technical drawings (A3 landscape PDF) for every printed
part of the Saburo insert, straight from the CadQuery model in saburo.py, so
the drawings always match the exported STLs.

Each sheet contains
* three orthographic views with hidden lines (HLR), each named by the side
  it is seen from, so there is no first/third-angle ambiguity;
* overall dimensions in every view;
* every cylindrical feature (bores, bosses, shafts) labelled H1, H2, ... in the
  view that looks along its axis, with a table of diameter, axis and centre
  position relative to the part datum;
* gear data for gear-carrying parts;
* the parameters of saburo.py that set the part's shape or position, by
  name and value (recorded while the part is built, so the list is exact),
  each tagged P1, P2, ... in the view that shows best where it acts. The
  place is found, not drawn by hand: the part is rebuilt with only that
  parameter nudged and compared with the original (``parameter_effect``);
  parameters that only move the whole part are marked "pos";
* an isometric view (not to scale) and a title block.

The last sheets list every parameter: name, value, unit, meaning (the
comment beside it in saburo.py) and the sheets of the parts it shapes.

Datum: the minimum corner of the part's bounding box. All table coordinates
are measured from it, in the assembly's axis directions (see README).

Parts are drawn in assembly coordinates (as the STLs are exported), so a
view "from -Y" of the body is the same view of the insert you would get
standing at -Y. Everything on a sheet is computed from the model; the only
hand-written content is ``part_meta`` (titles, materials, notes, gear data).

Usage: ``python drawings.py`` -> drawings/<part>.pdf and drawings/saburo_v2_drawings.pdf
"""
from __future__ import annotations

import datetime as dt
import itertools
import math
import multiprocessing
import textwrap
import time
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface
from OCP.GCPnts import GCPnts_QuasiUniformDeflection
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
from OCP.TopAbs import TopAbs_EDGE
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS

import cadquery as cq

from saburo import (
    ADVANCE_TURN,
    PRINT_CONE_K,
    Effect,
    Insert,
    Layout,
    ParamDoc,
    Params,
    parameter_docs,
    parameter_effect,
    recorded,
)

HERE = Path(__file__).resolve().parent
OUT = HERE / "drawings"

PAGE_W, PAGE_H = 420.0, 297.0          # A3 landscape, mm
MARGIN = 10.0                          # border, mm
TABLE_W = 112.0                        # right-hand column for tables, mm
TITLE_H = 34.0                         # title block height, mm
NOTE_CHARS = 80                        # note lines wrap at this width (fits the right-hand column)
MAX_CYL_ROWS = 22                      # bore/boss table rows before "... more, see the STEP file"
PARAM_ROW_H = 3.4                      # parameter list on a part sheet: row height, mm
PARAM_SHEET_ROW_H = 4.4                # the parameter sheets: row height, mm
PARAM_SHEET_TOP = PAGE_H - MARGIN - 8  # ... their heading, page y in mm
# ... rows per column: 8 mm stay free above the title block, 12 are for the column headers and the sheet index
PARAM_SHEET_ROWS = int((PARAM_SHEET_TOP - (MARGIN + TITLE_H + 8) - 12) / PARAM_SHEET_ROW_H)
TAG_COLOUR = "#1b7f3a"                 # parameter tags (bores and bosses are blue, the datum red)
TAG_CHAR_W, TAG_LINE_H = 1.05, 2.0     # a character's width and a line's height in tags and bore labels, mm
SCALES = [(10, 1), (5, 1), (4, 1), (2, 1), (1, 1), (1, 2), (1, 5)]   # largest that fits wins
LW_VIS, LW_HID, LW_THIN = 0.5, 0.25, 0.2   # points (approx. 0.18-0.35 mm)
TXT = 7.0                              # points (~2.5 mm)
ORD_MAX = 12                           # ordinate dimensions per view axis, at most
ORD_MERGE = 0.3                        # positions closer than this (mm) get one ordinate
ORD_MIN_AREA = 0.5                     # planar faces smaller than this (mm²) get none
ORD_GAP = 2.3                          # ordinate labels at least this far apart on the page, mm
ORD_ROW, ORD_TEXT = 2.5, 2.3           # an ordinate's jog starts this far off the view, its label this much further, mm

# Views: (name, direction from the part towards the eye, screen-x direction).
# Verified with an asymmetric test body: no view is mirrored.
VIEWS = [
    ("View from −Y", (0, -1, 0), (1, 0, 0)),       # eye at -Y: X right, Z up
    ("View from −Z (lens side)", (0, 0, -1), (1, 0, 0)),   # eye at -Z: X right, -Y up
    ("View from +X", (1, 0, 0), (0, 1, 0)),        # eye at +X: Y right, Z up
]
ISO = ("Isometric (not to scale)", (1, -1, 1), (1, 1, 0))


# --------------------------------------------------------------------------- #
# Part metadata
# --------------------------------------------------------------------------- #


@dataclass
class Gear:
    """Gear data printed on a sheet. ``note`` names the mating part."""

    kind: str                          # "spur" (the crown branch is kept for other gear kinds)
    teeth: int
    module: float                      # mm
    face: float                        # face width, mm
    note: str = ""

    def rows(self) -> list[tuple[str, str]]:
        """(label, value) rows for the gear table. All gears are 20 degree
        involute (or straight-flank crown teeth with 20 degree flanks)."""
        dp = self.teeth * self.module
        rows = [("Type", self.kind), ("Teeth", str(self.teeth)), ("Module", f"{self.module:g}"),
                ("Pressure angle", "20°"), ("Pitch Ø", f"{dp:.2f}")]
        if self.kind != "crown":
            rows.append(("Tip Ø", f"{dp + 2 * self.module:.2f}"))
        rows.append(("Face width", f"{self.face:g}"))
        if self.note:
            rows.append(("Mates with", self.note))
        return rows


@dataclass
class Meta:
    """Hand-written sheet content for one part (everything else is computed)."""

    title: str
    qty: int = 1
    material: str = "PETG, matte black"
    notes: list[str] = field(default_factory=list)       # one sentence each, wrapped on the sheet
    gears: list[Gear] = field(default_factory=list)


def part_meta(p: Params) -> dict[str, Meta]:
    """Title, material, notes and gear data for every printed part. Gear
    numbers come from ``p`` so they cannot drift from the model."""
    m, f = p.mech, p.film
    L = Layout(p)
    spur_cap = Gear("spur", m.roller_gear_teeth, m.roller_gear_m, 1.5, "detent wheel")
    spur_det = Gear("spur", L.detent_teeth, m.roller_gear_m, 1.5, "capstan gear")
    turns = {1: "anticlockwise", -1: "clockwise"}       # seen from outside (-Y)
    knob_cuts = (f"Outer face: arrow {m.knob_mark_d:g} deep, ring two thirds of that, V-grooves with their walls "
                 f"{math.degrees(math.atan(PRINT_CONE_K)):.0f} degrees off the face. Rim: {m.knob_flutes} flutes, "
                 f"{m.knob_flute_d:g} deep.")
    return {
        "body": Meta("Body (end plates, spool housings, side walls, brackets)", notes=[
            "Print rear down (flat rear plane on the bed). Supports only under the detent yoke arms, "
            "the pawl beam, the roller bracket tips and the side walls' feet near the ends.",
            f"Ream both crank bearings (bosses on the -Y walls) with a {m.shaft_ream_d:g} mm drill after printing.",
            (f"The capstan hub's bore bears over {m.hub_land:g} mm and opens in cones to both faces, so the "
             "sprocket can be tilted in: do not drill it out."),
            f"The pawl beam ({m.pawl_t:g} x {m.pawl_w:g}) must spring freely: clean the support off it.",
            "Each end plate straddles the back's 0.7 end wall: flange inside, wall in the 1.0 slot, plate outside "
            "on the shell. Hinge side open along the door. Check on the real back first.",
            (f"The tab on each inner flange, beside the end wall, stops {m.door_gap:g} from the frame's hinge-side wall "
             "and places the insert across the film. If the insert does not drop in, file the tabs' tips, never the "
             "seats."),
            "Cassette housing at +X, take-up housing at -X: each spool drops in from the rear; a cap closes it.",
            "Roller and wheel axles: Ø2 steel rod, each glued at one end only.",
            "Inside surfaces around the gate: flock or matte black paint."]),
        "pressure_plate": Meta("Pressure plate", notes=[
            "Print face-down on a smooth bed. Face flat within 0.05: the two ribs keep it so under the springs.",
            f"Both ends chamfered {m.plate_lead:g} x 45° on the film side: keep them smooth, the film turns away there.",
            f"Four grooves in the back, {m.bow_groove_d:g} deep: the bow springs' ends glue in here.",
            "Two posts: the plate cannot turn, so its notches stay on the sprocket teeth.",
            "As wide as the film plus 0.15 each side: the panoramic guide rails glue to its long edges.",
            "Matte black."]),
        "pano_rail": Meta("Panoramic guide rail", qty=2, notes=[
            "Print lying on the lip's front face (as the STL). Matte black.",
            "Glue to the plate's long edge, the hook resting on the plate's back, centred along the plate.",
            ("The flange guides the film's edge; the lip runs 0.3 in front of the film and masks the "
             "perforations: frame 55.8 (the shell's opening) x 24.5."),
            f"The film channel flares {m.pano_lead:g} over {m.pano_lead_len:g} at both ends: the leader's way in.",
            "Leave both rails off for the full 35 mm height, perforations included."]),
        "bow_spring": Meta("Bow spring (pressure plate): flat strip", qty=2, notes=[
            f"Print flat (as the STL), {m.bow_t / 0.1:.0f} layers of 0.1 mm: the layers run along the strip.",
            "Thickness sets the force (with its cube): do not print it thicker.",
            ("Bend it up and glue its ends flat into two of the plate's grooves, each end against "
             "the groove's outer end: the strip is long enough to stand up in place."),
            (f"Bent in place it rises {m.carrier_z0 + m.bow_preload - L.plate_z1:.2f} above the plate's back: "
             f"{m.bow_preload:g} more than the carrier, so the plate stays pressed.")]),
        "plate_carrier": Meta("Pressure plate carrier", notes=[
            "End tabs push into the side-wall pockets.",
            "The plate's posts slide in the two holes."]),
        "capstan_roller": Meta("Capstan sprocket (metering, +X end)", material="resin (or PETG, 0.2 mm nozzle)",
                               notes=["4 teeth per perforation row, 0.8 high, 1.5 x 2.2 at the base.",
                                      "Tooth rows centred 13.84 either side of the roller centre (27.68 apart).",
                                      "Runs on Ø2 steel rod B; its hub runs in the -Y bracket.",
                                      "Tooth spacing sets the frame pitch: print accurately."]),
        "capstan_gear": Meta("Capstan gear", material="PETG or resin",
                             notes=["Glued onto the capstan hub after the hub is through the bracket.",
                                    "Keep glue off the rod."], gears=[spur_cap]),
        "plate_retainer": Meta("Pressure plate retainer bar", notes=[
            "Glued onto both post tops, above the carrier. Keep glue off the carrier.",
            "Keeps the sprung plate captive when the insert is out of the back."]),
        "idler_roller": Meta("Idler roller (-X end, take-up side)", material="PETG or resin",
                             notes=["Runs on Ø2 steel rod A."]),
        "detent_wheel": Meta("Detent wheel (one notch = one frame)", material="PETG or resin",
                             notes=["Runs on pin C (Ø2 steel), held by the yoke on both sides.",
                                    ("Notch: V in the disc's rim, 0.8 deep, 1.1 wide at the rim; the pawl bump "
                                     "drops into it once per turn (one frame).")],
                             gears=[spur_det]),
        "takeup_spool": Meta("Take-up spool", material="PETG",
                             notes=["Print standing on its narrow end (the socket's).",
                                    f"Core Ø{2 * m.takeup_core_r:g}. Leader slot: {m.leader_slot_w:g} wide, "
                                    f"{2 * m.leader_slot_half_len:g} long. Push the tongue in, turn the knob: "
                                    "the first turn holds it.",
                                    "Its +Y stub turns in the blind hole in the housing's +Y wall; the advance "
                                    "knob's shaft glues into the D-socket at the other end."]),
        "knob_advance": Meta("Advance knob with shaft", notes=[
            "Print outer face down, shaft up.",
            ("Push the shaft through the take-up housing's boss into the spool's D-socket and glue it there, with "
             f"{m.axial_gap:g} (two sheets of paper) between neck and boss."),
            f"Arrow: winds the film on, {turns[ADVANCE_TURN]} seen from outside.",
            knob_cuts]),
        "rewind_shaft": Meta("Rewind shaft with tines", material="PETG or resin",
                             notes=["Print standing on the tines (brim). Check the tines with fork_test first.",
                                    "Goes in from inside the cassette housing, D-flat out through the boss.",
                                    (f"Pull the knob out {L.crank_pull:g} mm to load or unload the cassette; the "
                                     "collar stops it on the wall.")]),
        "knob_rewind": Meta("Rewind knob", notes=[
            "Print outer face down.",
            "Glue onto the rewind shaft's D-flat, outside the boss, until the shaft meets the socket's bottom.",
            f"Arrow: winds the film back into the cassette, {turns[-ADVANCE_TURN]} seen from outside.",
            knob_cuts]),
        "cap_cassette": Meta("Cassette housing cap", notes=[
            "Print rear face down (as the STL).",
            ("Rests on the chamfered step in the housing's opening: the light trap. Its inner tongue goes "
             "under the door's end lip, so it goes on and comes off only with the door open."),
            "Matte black; a thin felt strip on the step improves the seal."]),
        "cap_takeup": Meta("Take-up housing cap", notes=[
            "Print rear face down (as the STL).",
            ("Rests on the chamfered step in the housing's opening: the light trap. Its inner tongue goes "
             "under the door's end lip, so it goes on and comes off only with the door open.")]),
        "fork_test": Meta("Fork test piece", material="any",
                          notes=["Push into the long end of a cassette spool.",
                                 (f"Adjust Film.spindle_bore_r in saburo.py (now {f.spindle_bore_r:g}) until it "
                                  "fits snugly.")]),
    }


# --------------------------------------------------------------------------- #
# Geometry: hidden-line projection and feature extraction
# --------------------------------------------------------------------------- #


def _discretise(compound) -> list[list[tuple[float, float]]]:
    """Polylines (2D, view plane) of every edge in an HLR result compound,
    sampled to 5 µm deflection. Degenerate edges are skipped. Also used by
    the assembly manual."""
    out = []
    if compound is None or compound.IsNull():
        return out
    exp = TopExp_Explorer(compound, TopAbs_EDGE)
    while exp.More():
        edge = TopoDS.Edge_s(exp.Current())
        curve = BRepAdaptor_Curve(edge)
        try:
            disc = GCPnts_QuasiUniformDeflection(curve, 0.005)
            pts = [disc.Value(i) for i in range(1, disc.NbPoints() + 1)] if disc.IsDone() else []
        except Exception:   # degenerate edge
            pts = []
        if len(pts) >= 2:
            out.append([(q.X(), q.Y()) for q in pts])
        exp.Next()
    return out


def project(shape: cq.Shape, view_dir, x_dir) -> tuple[list, list]:
    """Visible and hidden 2D polylines of ``shape`` seen from ``view_dir``."""
    ax = gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(*view_dir), gp_Dir(*x_dir))
    algo = HLRBRep_Algo()
    algo.Add(shape.wrapped)
    algo.Projector(HLRAlgo_Projector(ax))
    algo.Update()
    algo.Hide()
    h = HLRBRep_HLRToShape(algo)
    vis = _discretise(h.VCompound()) + _discretise(h.OutLineVCompound())
    hid = _discretise(h.HCompound()) + _discretise(h.OutLineHCompound())
    return vis, hid


def to_view(p3, view_dir, x_dir) -> tuple[float, float]:
    """Assembly point -> 2D coordinates of a view (same frame as ``project``)."""
    z = view_dir
    x = x_dir
    y = (z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0])
    return (sum(a * b for a, b in zip(p3, x, strict=True)), sum(a * b for a, b in zip(p3, y, strict=True)))


@dataclass
class Cyl:
    """One cylindrical feature of a part, as listed in the bore/boss table."""

    diameter: float
    axis: tuple[int, int, int]
    centre: tuple[float, float, float]   # a point on the axis (assembly coords)
    kind: str                            # "bore" or "boss"
    span: tuple[float, float]            # extent along the axis
    count: int = 1                       # identical small features (e.g. knurl grooves) grouped
    tag: str = ""                        # H1, H2, ... largest diameter first


def cylinders(shape: cq.Shape) -> list[Cyl]:
    """Axis-aligned cylindrical faces, deduplicated (same Ø, axis line)."""
    found: list[Cyl] = []
    for f in shape.Faces():
        if f.geomType() != "CYLINDER":
            continue
        cyl = BRepAdaptor_Surface(f.wrapped).Cylinder()
        d = cyl.Axis().Direction()
        vec = (round(d.X()), round(d.Y()), round(d.Z()))
        if sum(abs(c) for c in vec) != 1 or abs(abs(d.X()) + abs(d.Y()) + abs(d.Z()) - 1) > 1e-6:
            continue
        axis = tuple(abs(c) for c in vec)
        loc = cyl.Location()
        r = cyl.Radius()
        if r < 0.45:
            continue
        # bore if the face normal points towards the axis
        c = f.positionAt(0.5, 0.5)          # a point on the surface (centre of mass may lie on the axis)
        n = f.normalAt(c)
        ax_pt = (loc.X(), loc.Y(), loc.Z())
        radial = [c.x - ax_pt[0], c.y - ax_pt[1], c.z - ax_pt[2]]
        k = axis.index(1)
        radial[k] = 0.0
        kind = "bore" if (n.x * radial[0] + n.y * radial[1] + n.z * radial[2]) < 0 else "boss"
        bb = f.BoundingBox()
        span = [(bb.xmin, bb.xmax), (bb.ymin, bb.ymax), (bb.zmin, bb.zmax)][k]
        centre = list(ax_pt)
        centre[k] = 0.0
        found.append(Cyl(round(2 * r, 2), axis, tuple(round(v, 2) for v in centre), kind, span))
    # merge: same Ø, same axis line, same kind -> one entry spanning all
    merged: list[Cyl] = []
    for c in found:
        for m in merged:
            if (m.diameter == c.diameter and m.axis == c.axis and m.kind == c.kind
                    and all(abs(a - b) < 0.02 for a, b in zip(m.centre, c.centre, strict=True))):
                m.span = (min(m.span[0], c.span[0]), max(m.span[1], c.span[1]))
                break
        else:
            merged.append(c)
    # group identical patterns (e.g. knurl grooves): same Ø, axis, kind, span
    grouped: list[Cyl] = []
    for c in merged:
        for g in grouped:
            if (g.diameter == c.diameter and g.axis == c.axis and g.kind == c.kind
                    and abs(g.span[0] - c.span[0]) < 0.02 and abs(g.span[1] - c.span[1]) < 0.02
                    and g.diameter < 2.0):
                g.count += 1
                break
        else:
            grouped.append(c)
    grouped.sort(key=lambda c: (-c.diameter, c.axis, c.centre))
    for i, c in enumerate(grouped, 1):
        c.tag = f"H{i}"
    return grouped


def view_axes(view_dir, x_dir) -> tuple[tuple, tuple]:
    """The 3D directions of a view's page-right and page-up axes."""
    z, x = view_dir, x_dir
    y = (z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0])
    return x, y


def stations(shape: cq.Shape, axis, cyls: list[Cyl], end_on: int, limit: int = ORD_MAX) -> list[float]:
    """Positions along ``axis`` (a signed unit 3-vector) worth an ordinate
    dimension: the part's two extremes, the centres of the cylinders seen
    end-on in this view (``end_on``: their axis index), and the planar faces
    square to ``axis``, largest first, up to ``limit`` in all. Positions
    closer than ``ORD_MERGE`` count as one."""
    def dot(p) -> float:
        return sum(a * b for a, b in zip(p, axis, strict=True))

    bb = shape.BoundingBox()
    corners = [dot(c) for c in ((bb.xmin, bb.ymin, bb.zmin), (bb.xmax, bb.ymax, bb.zmax))]
    must = [min(corners), max(corners)] + [dot(c.centre) for c in cyls if c.axis.index(1) == end_on]
    faces = []
    for f in shape.Faces():
        if f.geomType() != "PLANE":
            continue
        n = f.normalAt()
        if abs(n.x * axis[0] + n.y * axis[1] + n.z * axis[2]) > 0.999:
            c = f.Center()
            faces.append((f.Area(), dot((c.x, c.y, c.z))))
    out: list[float] = []

    def add(u: float) -> None:
        if all(abs(u - q) >= ORD_MERGE for q in out):
            out.append(u)

    for u in must:
        add(u)
    for area, u in sorted(faces, reverse=True):
        if len(out) >= limit or area < ORD_MIN_AREA:
            break
        add(u)
    return sorted(out)


def spread(xs: list[float], gap: float) -> list[float]:
    """Label positions for sorted ``xs``: as close to each as possible, at
    least ``gap`` apart (forward pass, then pulled back towards the marks)."""
    out: list[float] = []
    for x in xs:
        out.append(max(x, out[-1] + gap) if out else x)
    shift = (sum(out) - sum(xs)) / max(len(xs), 1)       # centre the clusters on their marks
    out = [o - shift for o in out]
    for i in range(1, len(out)):                         # keep the gap after centring
        out[i] = max(out[i], out[i - 1] + gap)
    return out


# --------------------------------------------------------------------------- #
# Sheet drawing primitives (page coordinates in mm)
# --------------------------------------------------------------------------- #


class Sheet:
    """An A3 page in millimetre coordinates (origin bottom left), with the
    drawing primitives the sheets need."""

    def __init__(self):
        """Blank sheet: one full-page axes, 1 unit = 1 mm."""
        self.fig = plt.figure(figsize=(PAGE_W / 25.4, PAGE_H / 25.4))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, PAGE_W)
        self.ax.set_ylim(0, PAGE_H)
        self.ax.set_aspect("equal")
        self.ax.axis("off")

    def line(self, pts, lw=LW_VIS, ls="-", color="k"):
        """Polyline through ``pts`` (page mm)."""
        xs, ys = zip(*pts, strict=True)
        self.ax.plot(xs, ys, lw=lw, ls=ls, color=color, solid_capstyle="round")

    def rect(self, x0, y0, x1, y1, lw=LW_VIS):
        """Axis-aligned rectangle outline."""
        self.line([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], lw=lw)

    def text(self, x, y, s, size=TXT, ha="left", va="baseline", rot=0, weight="normal", color="k"):
        """Text at (x, y) page mm; ``size`` in points."""
        self.ax.text(x, y, s, fontsize=size, ha=ha, va=va, rotation=rot, weight=weight, color=color,
                     family=["DejaVu Sans", "Noto Sans CJK JP"])   # CJK fallback for 三郎

    def arrow(self, tip, tail):
        """Thin dimension arrow, arrowhead at ``tip``."""
        self.ax.annotate("", xy=tip, xytext=tail,
                         arrowprops=dict(arrowstyle="-|>", lw=LW_THIN, color="k",
                                         shrinkA=0, shrinkB=0, mutation_scale=6))

    def dim_h(self, x0, x1, y_obj, y_dim, value):
        """Horizontal dimension between x0 and x1, objects at y_obj, line at y_dim."""
        g = 1.5 * (1 if y_dim > y_obj else -1)
        for x in (x0, x1):
            self.line([(x, y_obj + g * 0.5), (x, y_dim + g)], lw=LW_THIN)
        xm = (x0 + x1) / 2
        self.arrow((x0, y_dim), (xm, y_dim))
        self.arrow((x1, y_dim), (xm, y_dim))
        self.text(xm, y_dim + 0.8, f"{value:.2f}", ha="center", va="bottom")

    def dim_v(self, y0, y1, x_obj, x_dim, value):
        """Vertical dimension between y0 and y1, objects at x_obj, line at x_dim."""
        g = 1.5 * (1 if x_dim > x_obj else -1)
        for y in (y0, y1):
            self.line([(x_obj + g * 0.5, y), (x_dim + g, y)], lw=LW_THIN)
        ym = (y0 + y1) / 2
        self.arrow((x_dim, y0), (x_dim, ym))
        self.arrow((x_dim, y1), (x_dim, ym))
        self.text(x_dim - 0.8, ym, f"{value:.2f}", ha="right", va="center", rot=90)

    def ordinates_h(self, xs: list[float], values: list[float], y_obj: float, y_row: float) -> float:
        """Ordinate dimensions along page x above a view: a tick on the
        row at each mark, a jogged leader to its label, the value from the
        datum. Returns the y of the labels' top."""
        labels = spread(xs, ORD_GAP)
        for x, xl, v in zip(xs, labels, values, strict=True):
            self.line([(x, y_obj), (x, y_row), (xl, y_row + 1.6), (xl, y_row + 2.0)], lw=LW_THIN, color="0.25")
            self.text(xl, y_row + ORD_TEXT, f"{v:.2f}", size=TXT - 2, ha="center", va="bottom", rot=90)
        return y_row + ORD_TEXT + 6.0

    def ordinates_v(self, ys: list[float], values: list[float], x_obj: float, x_row: float) -> None:
        """Ordinate dimensions along page y to the right of a view."""
        labels = spread(ys, ORD_GAP)
        for y, yl, v in zip(ys, labels, values, strict=True):
            self.line([(x_obj, y), (x_row, y), (x_row + 1.6, yl), (x_row + 2.0, yl)], lw=LW_THIN, color="0.25")
            self.text(x_row + ORD_TEXT, yl, f"{v:.2f}", size=TXT - 2, ha="left", va="center")

    def table(self, x, y_top, title, rows, col_w=(48, 62), row_h=4.6, size=TXT - 0.5):
        """Titled table with one ruled line per row; every row has one cell
        per column width. Returns the y of the last rule."""
        self.text(x, y_top, title, weight="bold", size=TXT)
        y = y_top - 2.0
        for r in rows:
            y -= row_h
            cx = x
            for cell, w in zip(r, col_w, strict=True):
                self.text(cx + 0.8, y + 1.2, str(cell), size=size)
                cx += w
            self.line([(x, y), (x + sum(col_w), y)], lw=LW_THIN)
        return y

    def save(self, pdf: PdfPages, own: Path | PdfPages):
        """Append the sheet to the combined set and write it to its part's
        own PDF too: a new file, or one more page of an open one."""
        self.fig.savefig(own, format="pdf")
        pdf.savefig(self.fig)
        plt.close(self.fig)


# --------------------------------------------------------------------------- #
# One sheet per part
# --------------------------------------------------------------------------- #


def choose_scale(extents: list[tuple[float, float]], cell_w: float, cell_h: float) -> tuple[int, int]:
    """Largest standard scale (num, den) at which every view's (width,
    height) fits its cell; one scale for all three views on a sheet."""
    for num, den in SCALES:
        s = num / den
        if all(w * s <= cell_w and h * s <= cell_h for w, h in extents):
            return num, den
    return SCALES[-1]


def value_text(d: ParamDoc) -> str:
    """A parameter value with its unit when that is not mm (counts bare)."""
    return f"{d.value:g}" + ("" if d.unit in ("mm", "") else f" {d.unit}")


def sheet_ranges(numbers: list[int]) -> str:
    """Sheet numbers as compact ranges: [1, 2, 3, 5] -> "1-3, 5"."""
    out, run = [], []
    for n in numbers:
        if run and n != run[-1] + 1:
            out.append(f"{run[0]}-{run[-1]}" if len(run) > 1 else str(run[0]))
            run = []
        run.append(n)
    if run:
        out.append(f"{run[0]}-{run[-1]}" if len(run) > 1 else str(run[0]))
    return ", ".join(out)


def draw_param_list(sh: Sheet, x: float, y_top: float, params: list[ParamDoc], param_sheets: str,
                    tags: dict[str, str]) -> float:
    """List the part's parameters (tag, name and value) in two columns
    under ``y_top`` in the right-hand column, as far down as the sheet
    allows; anything that does not fit is left to the ``param_sheets``.
    ``tags`` maps a parameter to its view tag ("P3") or "pos". Returns the
    y below the list."""
    sh.text(x, y_top, "Parameters (saburo.py)", weight="bold")
    y_top -= 3.4
    sh.text(x, y_top, f"P1, P2...: where it acts, tagged in the views  ·  pos: only positions the part  ·  "
            f"mm unless marked  ·  all on sheets {param_sheets}", size=TXT - 2.4, color="0.35")
    room = int((y_top - 2.0 - (MARGIN + 2.0)) / PARAM_ROW_H)            # rows that fit
    shown = params if len(params) <= 2 * room else params[:2 * room - 1]
    per_col = max(1, math.ceil((len(shown) + (len(shown) < len(params))) / 2))
    col_w = TABLE_W / 2
    for i, d in enumerate(shown):
        col, row = divmod(i, per_col)
        xx, yy = x + col * col_w, y_top - 2.0 - (row + 1) * PARAM_ROW_H
        sh.text(xx + 0.6, yy + 0.9, tags.get(d.name, ""), size=TXT - 1.8, weight="bold",
                color=TAG_COLOUR if tags.get(d.name, "pos") != "pos" else "0.45")
        sh.text(xx + 6.6, yy + 0.9, d.name, size=TXT - 1.8)
        sh.text(xx + col_w - 2.5, yy + 0.9, value_text(d), size=TXT - 1.8, ha="right")
        sh.line([(xx, yy), (xx + col_w - 1.5, yy)], lw=LW_THIN * 0.6, color="0.65")
    if len(shown) < len(params):
        i = len(shown)
        col, row = divmod(i, per_col)
        sh.text(x + col * col_w + 0.6, y_top - 2.0 - (row + 1) * PARAM_ROW_H + 0.9,
                f"... {len(params) - len(shown)} more on sheets {param_sheets}", size=TXT - 1.8, color="0.35")
    return y_top - 2.0 - per_col * PARAM_ROW_H


def draw_title_block(sh: Sheet, x1: float, title: str, file_label: str, scale_label: str,
                     sheet_no: int, n_sheets: int) -> None:
    """Title block along the bottom of the sheet, from the left border to x1."""
    tb_x0, tb_y0, tb_y1 = MARGIN, MARGIN, MARGIN + TITLE_H
    sh.rect(tb_x0, tb_y0, x1, tb_y1, lw=0.6)
    sh.line([(tb_x0, tb_y0 + TITLE_H / 2), (x1, tb_y0 + TITLE_H / 2)], lw=LW_THIN)
    cols = [tb_x0, tb_x0 + 120, tb_x0 + 175, tb_x0 + 215, x1]
    for xc in cols[1:-1]:
        sh.line([(xc, tb_y0), (xc, tb_y1)], lw=LW_THIN)
    hi, lo = tb_y0 + TITLE_H * 0.75, tb_y0 + TITLE_H * 0.25

    def cell(i, yy, label, value, size=TXT + 1, weight="normal"):
        """Title-block field: small grey label above its value."""
        sh.text(cols[i] + 1.5, yy + 4.5, label, size=TXT - 2, color="0.35")
        sh.text(cols[i] + 1.5, yy - 3.0, value, size=size, weight=weight)

    cell(0, hi, "Part", title, size=TXT + 2, weight="bold")
    cell(0, lo, "File", file_label, size=TXT)
    cell(1, hi, "Scale", scale_label, size=TXT + 1)
    cell(1, lo, "Units / tolerance", "mm  ·  ±0.2 unless noted", size=TXT - 0.5)
    cell(2, hi, "Sheet", f"{sheet_no} / {n_sheets}")
    cell(2, lo, "Date", dt.date.today().isoformat(), size=TXT)
    cell(3, hi, "Author", "Mark Span", size=TXT)
    cell(3, lo, "License", "GPL-3.0-or-later", size=TXT - 0.5)


def best_view(bbox: tuple[float, ...], part_areas: list[float]) -> int:
    """Index (into VIEWS) of the view to tag a region in.

    A region thinner than 0.5 mm is a face that moved: it is shown edge-on,
    so the view says where along the part it sits, in the larger of the two
    views that have the thin axis in their plane (``part_areas``: the part's
    projected area per view). Any other region goes to the view that shows
    its bounding box largest.
    """
    dims = [bbox[k + 3] - bbox[k] for k in range(3)]
    thin = min(range(3), key=lambda k: dims[k])
    if dims[thin] < 0.5:
        return max((i for i, v in enumerate(VIEWS) if abs(v[1][thin]) < 0.5), key=lambda i: part_areas[i])
    corners = [(x, y, z) for x in (bbox[0], bbox[3]) for y in (bbox[1], bbox[4]) for z in (bbox[2], bbox[5])]

    def area(i: int) -> float:
        """Area of the region's bounding box seen in view i."""
        pts = [to_view(c, VIEWS[i][1], VIEWS[i][2]) for c in corners]
        return (max(q[0] for q in pts) - min(q[0] for q in pts)) * (max(q[1] for q in pts) - min(q[1] for q in pts))

    return max(range(len(VIEWS)), key=area)


def free_spot(ax: float, ay: float, w: float, h: float, taken: list[tuple], cell: tuple) -> tuple:
    """A box (x0, y0, x1, y1) of size w x h near the point (ax, ay), inside
    ``cell`` and clear of every box in ``taken``; tries rings of growing
    radius. Falls back to the first try."""
    tries = [(ax + r * math.cos(math.radians(a)), ay + r * math.sin(math.radians(a)))
             for r in (4.0, 6.5, 9.0, 12.0, 15.0) for a in (45, 135, 315, 225, 90, 270, 0, 180)]
    for x, y in tries:
        box = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
        inside = cell[0] <= box[0] and box[2] <= cell[2] and cell[1] <= box[1] and box[3] <= cell[3]
        clear = not any(box[0] < t[2] and t[0] < box[2] and box[1] < t[3] and t[1] < box[3] for t in taken)
        if inside and clear:
            return box
    x, y = tries[0]
    return (x - w / 2, y - h / 2, x + w / 2, y + h / 2)


def draw_tags(sh: Sheet, effects: dict[str, Effect], tags: dict[str, str], views: list[tuple],
              part_areas: list[float], labels: list[tuple]) -> None:
    """Green tag per parameter region: a dot where it acts, a leader and the
    tag, placed in the view that shows the region best (``views``: per VIEWS
    entry, its page mapping and cell box; ``part_areas``: the part's
    projected area per view) and clear of the other tags and of ``labels``,
    page boxes (x0, y0, x1, y1) that are written on already."""
    taken = list(labels)
    for name, tag in tags.items():
        if tag == "pos":
            continue
        spots: list[tuple[int, float, float]] = []
        for centre, bbox in effects[name].regions:
            i = best_view(bbox, part_areas)
            P, cell = views[i]
            ax, ay = P(to_view(centre, VIEWS[i][1], VIEWS[i][2]))
            if any(v == i and math.dist((ax, ay), (sx, sy)) < 4 for v, sx, sy in spots):
                continue                 # mirror pair seen end-on: one label is enough
            spots.append((i, ax, ay))
            w, h = TAG_CHAR_W * len(tag) + 1.0, 2.6
            box = free_spot(ax, ay, w, h, taken, cell)
            taken.append(box)
            bx, by = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
            sh.line([(ax, ay), (bx, by)], lw=LW_THIN, color=TAG_COLOUR)
            sh.ax.plot([ax], [ay], marker="o", ms=1.4, color=TAG_COLOUR, zorder=5)
            sh.ax.text(bx, by, tag, fontsize=TXT - 2, ha="center", va="center", color=TAG_COLOUR,
                       weight="bold", family=["DejaVu Sans"],
                       bbox={"boxstyle": "round,pad=0.15", "fc": "white", "ec": TAG_COLOUR, "lw": 0.3}, zorder=6)


def placer(cx: float, cy: float, mx: float, my: float, scale: float):
    """Map view coordinates to page mm: the view point (mx, my) lands on the
    page point (cx, cy), at ``scale``."""
    return lambda q: (cx + (q[0] - mx) * scale, cy + (q[1] - my) * scale)


def draw_part(name: str, wp: cq.Workplane, meta: Meta, sheet_no: int, n_sheets: int,
              pdf: PdfPages, params: list[ParamDoc], param_sheets: str, effects: dict[str, Effect]) -> None:
    """Draw one part's sheet and save it (own PDF plus combined set).

    Sheet layout: the drawing area (left) is split 2 x 2. Three orthographic
    views fill three cells, all at one scale, each with overall dimensions,
    the datum (red circle) and the tags of the bores and bosses seen end-on;
    the isometric fills the fourth cell, scaled to fit. The right-hand column
    holds the part table, gear data, the bore/boss table, the notes and the
    part's parameters (``params``, the full list being on sheets
    ``param_sheets``), tagged in the views where ``effects`` says they act;
    the title block runs along the bottom of the drawing area.
    """
    shape = wp.val()
    bb = shape.BoundingBox()
    datum = (bb.xmin, bb.ymin, bb.zmin)
    cyls = cylinders(shape)

    projs = []
    for vname, vdir, xdir in VIEWS:
        vis, hid = project(shape, vdir, xdir)
        pts = [q for pl in vis + hid for q in pl]
        xs, ys = [q[0] for q in pts], [q[1] for q in pts]
        projs.append((vname, vdir, xdir, vis, hid, (min(xs), max(xs), min(ys), max(ys))))

    area_w = PAGE_W - 2 * MARGIN - TABLE_W - 4
    area_h = PAGE_H - 2 * MARGIN - TITLE_H - 4
    cell_w, cell_h = area_w / 2 - 22, area_h / 2 - 22
    num, den = choose_scale([(e[1] - e[0], e[3] - e[2]) for *_, e in projs], cell_w, cell_h)
    s = num / den

    sh = Sheet()
    sh.rect(MARGIN, MARGIN, PAGE_W - MARGIN, PAGE_H - MARGIN, lw=0.8)
    cells = [(0, 1), (0, 0), (1, 1)]     # (col, row) for the three views; iso in (1, 0)
    x_area0, y_area0 = MARGIN + 2, MARGIN + TITLE_H + 2
    view_maps = []                       # per view: page mapping and cell box, for the tags
    labels: list[tuple] = []             # page boxes of the bores' and bosses' labels: the tags keep clear
    for (vname, vdir, xdir, vis, hid, ext), (col, row) in zip(projs, cells, strict=True):
        P = placer(x_area0 + (col + 0.5) * area_w / 2 + 8, y_area0 + (row + 0.5) * area_h / 2 + 4,
                   (ext[0] + ext[1]) / 2, (ext[2] + ext[3]) / 2, s)
        view_maps.append((P, (x_area0 + col * area_w / 2, y_area0 + row * area_h / 2,
                              x_area0 + (col + 1) * area_w / 2, y_area0 + (row + 1) * area_h / 2)))
        for pl in hid:
            sh.line([P(q) for q in pl], lw=LW_HID, ls=(0, (3, 1.5)), color="0.35")
        for pl in vis:
            sh.line([P(q) for q in pl], lw=LW_VIS)
        x0, y0 = P((ext[0], ext[2]))
        x1, y1 = P((ext[1], ext[3]))
        sh.dim_h(x0, x1, y0, y0 - 8, ext[1] - ext[0])
        sh.dim_v(y0, y1, x0, x0 - 8, ext[3] - ext[2])
        # ordinate dimensions from the datum: faces square to each view axis
        # and the centres of the bores and bosses seen end-on
        k = [abs(c) for c in vdir].index(1)
        du, dv = to_view(datum, vdir, xdir)
        ax_h, ax_v = view_axes(vdir, xdir)
        us = stations(shape, ax_h, cyls, k)
        vs = stations(shape, ax_v, cyls, k)
        y_top = sh.ordinates_h([P((u, 0))[0] for u in us], [abs(u - du) for u in us], y1 + 0.8, y1 + ORD_ROW)
        sh.ordinates_v([P((0, v))[1] for v in vs], [abs(v - dv) for v in vs], x1 + 0.8, x1 + ORD_ROW)
        sh.text((x0 + x1) / 2, y_top + 1.5, vname, ha="center", weight="bold")
        # label cylindrical features seen end-on in this view, with their Ø;
        # concentric ones share one cross and stack their labels. A label goes
        # to the left of its cross if it would reach the ordinates' on the right
        marks: list[tuple[float, float, list[str]]] = []
        for c in cyls:
            if c.axis.index(1) != k:
                continue
            u, v = P(to_view(c.centre, vdir, xdir))
            for mu, mv, lines in marks:
                if math.dist((u, v), (mu, mv)) < 1.0:
                    lines.append(f"{c.tag} Ø{c.diameter:.2f}")
                    break
            else:
                marks.append((u, v, [f"{c.tag} Ø{c.diameter:.2f}"]))
        for u, v, lines in marks:
            sh.line([(u - 1.2, v), (u + 1.2, v)], lw=LW_THIN, color="tab:blue")
            sh.line([(u, v - 1.2), (u, v + 1.2)], lw=LW_THIN, color="tab:blue")
            width = TAG_CHAR_W * max(map(len, lines))
            left = u + 0.8 if u + 0.8 + width < x1 + ORD_ROW + ORD_TEXT else u - 0.8 - width
            sh.ax.text(left, v + 0.8, "\n".join(lines), fontsize=TXT - 2, ha="left", va="bottom",
                       color="tab:blue", family=["DejaVu Sans"], linespacing=1.1,
                       bbox={"boxstyle": "square,pad=0.1", "fc": "white", "ec": "none", "alpha": 0.8}, zorder=4)
            labels.append((left, v + 0.8, left + width, v + 0.8 + TAG_LINE_H * len(lines)))
        # datum marker
        dux, duy = P(to_view(datum, vdir, xdir))
        sh.ax.plot([dux], [duy], marker="o", ms=2.5, mfc="white", mec="tab:red", mew=0.6)

    # isometric
    ivis, _ = project(shape, ISO[1], ISO[2])
    pts = [q for pl in ivis for q in pl]
    xs, ys = [q[0] for q in pts], [q[1] for q in pts]
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    si = min(cell_w / max(w, 1e-6), cell_h / max(h, 1e-6)) * 0.9
    cx = x_area0 + 1.5 * area_w / 2 + 8
    cy = y_area0 + 0.5 * area_h / 2 + 4
    mx, my = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    for pl in ivis:
        sh.line([(cx + (q[0] - mx) * si, cy + (q[1] - my) * si) for q in pl], lw=LW_VIS * 0.8)
    sh.text(cx, cy - cell_h / 2 - 8, ISO[0], ha="center", weight="bold")

    # right-hand column: tables
    tx = PAGE_W - MARGIN - TABLE_W
    sh.line([(tx - 2, MARGIN), (tx - 2, PAGE_H - MARGIN)], lw=0.6)
    y = PAGE_H - MARGIN - 6
    rows = [("Overall X × Y × Z", f"{bb.xlen:.2f} × {bb.ylen:.2f} × {bb.zlen:.2f}"),
            ("Datum (red ○) in assembly", f"({datum[0]:.2f}, {datum[1]:.2f}, {datum[2]:.2f})"),
            ("Quantity", str(meta.qty)), ("Material", meta.material)]
    y = sh.table(tx, y, "Part", rows) - 6
    for g in meta.gears:
        y = sh.table(tx, y, "Gear data", g.rows()) - 6
    if cyls:
        crow = [("Tag", "Ø", "Axis", "Kind", "Centre from datum", "Length")]
        for c in cyls[:MAX_CYL_ROWS]:
            k = c.axis.index(1)
            rel = [c.centre[i] - datum[i] for i in range(3)]
            rel_s = ", ".join("-" if i == k else f"{rel[i]:.2f}" for i in range(3))
            n = f" ×{c.count}" if c.count > 1 else ""
            crow.append((c.tag, f"{c.diameter:.2f}{n}", "XYZ"[k], c.kind, f"({rel_s})", f"{c.span[1] - c.span[0]:.2f}"))
        y = sh.table(tx, y, "Cylindrical features (bores and bosses)", crow,
                     col_w=(9, 16, 9, 11, 47, 18), size=TXT - 1.3) - 2
        if len(cyls) > MAX_CYL_ROWS:
            sh.text(tx, y - 3, f"... {len(cyls) - MAX_CYL_ROWS} more, see the STEP file", size=TXT - 1.5)
            y -= 6
        sh.text(tx, y - 3, "Centre: (X, Y, Z) of the axis from the datum; - = along the axis.", size=TXT - 1.8)
        y -= 9
    if meta.notes:
        sh.text(tx, y - 2, "Notes", weight="bold")
        y -= 3
        for n in meta.notes:
            for k, line in enumerate(textwrap.wrap(n, NOTE_CHARS)):
                y -= 4.4 if k == 0 else 3.6
                sh.text(tx + 1, y, ("• " if k == 0 else "   ") + line, size=TXT - 1.3)

    tags, n = {}, 0
    for d in params:                     # P1, P2, ... in list order; "pos" for pure moves
        kind = effects[d.name].kind
        if kind == "regions":
            n += 1
            tags[d.name] = f"P{n}"
        elif kind == "position":
            tags[d.name] = "pos"
    draw_tags(sh, effects, tags, view_maps, [(e[1] - e[0]) * (e[3] - e[2]) for *_, e in projs], labels)
    if params:
        draw_param_list(sh, tx, y - 6, params, param_sheets, tags)

    draw_title_block(sh, tx - 2, meta.title, f"{name}.stl  ·  saburo.py  ·  Saburō v2 (三郎)",
                     f"{num}:{den}  (on A3)", sheet_no, n_sheets)
    tb_x0, tb_y1 = MARGIN, MARGIN + TITLE_H
    sh.text(tb_x0 + 1.5, tb_y1 + 2.5,
            "Views are named by the side they are seen from (assembly axes: X film path, Y across film, "
            "Z to the rear). Hidden edges dashed. Ordinate dimensions (above and right of each view) are from the "
            "datum (red ○). Generated from the CAD model: dimensions are model values.",
            size=TXT - 1.8, color="0.3")
    sh.save(pdf, OUT / f"{name}.pdf")


ParamRow = tuple[str, ParamDoc | None]      # one row of a parameter sheet: a section's title, or a parameter


def parameter_sheets(docs: list[ParamDoc]) -> list[list[list[ParamRow]]]:
    """What goes on the parameter sheets: per sheet its columns (two at
    most), per column its rows. The list runs on over as many sheets as it
    needs; a column never ends with the title of the next section."""
    columns: list[list[ParamRow]] = [[]]
    section = None
    for d in docs:
        rows: list[ParamRow] = [("", d)]
        if d.section != section:
            section = d.section
            rows.insert(0, (section, None))
        if len(columns[-1]) + len(rows) > PARAM_SHEET_ROWS:
            columns.append([])
        columns[-1] += rows
    return [columns[i:i + 2] for i in range(0, len(columns), 2)]


def draw_parameters(docs: list[ParamDoc], sheets_using: dict[str, list[int]], names: list[str],
                    n_sheets: int, pdf: PdfPages) -> None:
    """The parameter sheets, after the part sheets (``names``, in sheet
    order): every parameter in saburo.py, grouped as in the source, with
    value, unit, meaning and the sheets of the parts it shapes or places."""
    sheets = parameter_sheets(docs)
    index = "   ".join(f"{i} {n}" for i, n in enumerate(names, 1))
    index += f"   {sheet_ranges([len(names) + i for i in range(1, len(sheets) + 1)])} parameters"
    with PdfPages(OUT / "parameters.pdf") as own:
        for i, columns in enumerate(sheets, 1):
            title = f"Parameters, {i} of {len(sheets)}"
            sh = Sheet()
            sh.rect(MARGIN, MARGIN, PAGE_W - MARGIN, PAGE_H - MARGIN, lw=0.8)
            sh.text(MARGIN + 3, PARAM_SHEET_TOP + 2, f"{title} (saburo.py)", size=TXT + 3, weight="bold")
            sh.text(PAGE_W - MARGIN - 3, PARAM_SHEET_TOP + 2, "Change a value in saburo.py and rebuild: every sheet, "
                    "STL and check follows. Sheets: the parts it shapes or places.", size=TXT - 1, ha="right",
                    color="0.3")
            for x, rows in zip((MARGIN + 3, PAGE_W / 2 + 2), columns, strict=False):        # the last may have one
                draw_parameter_column(sh, x, rows, sheets_using)
            y = PARAM_SHEET_TOP - 8 - PARAM_SHEET_ROWS * PARAM_SHEET_ROW_H - 5
            sh.text(MARGIN + 3, y, f"Sheet index:   {index}", size=TXT - 1.5)
            sh.text(MARGIN + 3, y - 4, "\"not on a part\": read only by the dummies, the checks or the report. "
                    "python saburo.py fails if a parameter is read by nothing.", size=TXT - 1.8, color="0.3")
            draw_title_block(sh, PAGE_W - MARGIN, title, "saburo.py: Shell, Film, Mech  ·  Saburō v2 (三郎)",
                             "none", len(names) + i, n_sheets)
            sh.save(pdf, own)


def draw_parameter_column(sh: Sheet, x: float, rows: list[ParamRow], sheets_using: dict[str, list[int]]) -> None:
    """One column of a parameter sheet from page x on: its header, then a
    line for each section title and parameter."""
    widths = (36, 14, 13, 99, 32)                       # name, value, unit, meaning, sheets
    offsets = (0, *itertools.accumulate(widths[:-1]))
    y = PARAM_SHEET_TOP - 8
    for label, dx in zip(("Name", "Value", "Unit", "Meaning", "Sheets"), offsets, strict=True):
        sh.text(x + dx + 0.8, y + PARAM_SHEET_ROW_H + 0.6, label, size=TXT - 1, weight="bold")
    for title, d in rows:
        if d is None:
            sh.text(x + 0.8, y + 1.0, title, size=TXT - 0.5, weight="bold")
        else:
            used = sheets_using[d.name]
            cells = (d.name.split(".", 1)[1], f"{d.value:g}", d.unit, d.meaning,
                     sheet_ranges(used) if used else "not on a part")
            for text, dx in zip(cells[:-1], offsets[:-1], strict=True):
                sh.text(x + dx + 0.8, y + 1.0, text, size=TXT - 1.3)
            sh.text(x + offsets[-1] + 0.8, y + 1.0, cells[-1], size=TXT - 1.3, color="k" if used else "0.35")
        sh.line([(x, y), (x + sum(widths), y)], lw=LW_THIN * 0.6, color="0.65")
        y -= PARAM_SHEET_ROW_H


def part_builder(name: str) -> Callable[[Insert], cq.Workplane]:
    """How part ``name`` is built for its sheet (the fork test at its own
    origin, every other part in assembly position)."""
    if name == "fork_test":
        return lambda ins: ins.fork_test()
    return lambda ins: ins.part_builders()[name]()


_BUILT: dict[str, cq.Shape] = {}      # per worker process: parts as built, by name


def analyse(job: tuple[str, str]) -> tuple[str, str, Effect]:
    """Where parameter ``job[1]`` acts on part ``job[0]``. Runs in a worker
    process; each worker builds a part once and keeps it."""
    part, name = job
    p = Params()
    if part not in _BUILT:
        _BUILT[part] = part_builder(part)(Insert(p)).val()
    return part, name, parameter_effect(p, name, part_builder(part), _BUILT[part])


def main() -> None:
    """Draw every printed part (fork test at its own origin) and the
    parameter sheets, into drawings/<part>.pdf, drawings/parameters.pdf and
    the combined drawings/saburo_v2_drawings.pdf. Which parameters a part
    reads comes from building it through ``recorded``; where each acts
    comes from ``parameter_effect``, one job per part parameter, in
    parallel on all cores."""
    OUT.mkdir(exist_ok=True)
    p = Params()
    meta, docs = part_meta(p), parameter_docs(p)
    names = list(Insert(p).part_builders())
    parts, used = {}, {}
    for name in names:
        parts[name], used[name] = recorded(p, part_builder(name))
    jobs = [(name, param) for name in names for param in sorted(used[name])]
    effects: dict[str, dict[str, Effect]] = {name: {} for name in names}
    # Fresh ("spawn") workers: a forked copy of this process would inherit
    # OpenCASCADE's thread pool in a broken state and can hang.
    start = time.time()
    with ProcessPoolExecutor(mp_context=multiprocessing.get_context("spawn")) as pool:
        for k, (name, param, effect) in enumerate(pool.map(analyse, jobs), 1):
            effects[name][param] = effect
            if k % 25 == 0 or k == len(jobs):
                print(f"  analysed {k}/{len(jobs)} part parameters ({time.time() - start:.0f} s)", flush=True)
    n_sheets = len(names) + len(parameter_sheets(docs))         # the parameter sheets come last
    param_sheets = sheet_ranges(list(range(len(names) + 1, n_sheets + 1)))
    sheets_using = {d.name: [i for i, n in enumerate(names, 1) if d.name in used[n]] for d in docs}
    with PdfPages(OUT / "saburo_v2_drawings.pdf") as pdf:
        for i, name in enumerate(names, 1):
            draw_part(name, parts[name], meta[name], i, n_sheets, pdf,
                      [d for d in docs if d.name in used[name]], param_sheets, effects[name])
            print(f"  {i:2d}/{n_sheets} {name}")
        draw_parameters(docs, sheets_using, names, n_sheets, pdf)
        print(f"  {param_sheets}/{n_sheets} parameters")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
