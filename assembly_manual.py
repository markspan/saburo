#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Saburo: IKEA-style assembly manual generator.
# Copyright (C) 2026 Mark Span
"""
Generate a picture-first assembly manual (A4 landscape PDF) for the Saburo
insert, straight from the CadQuery model.

Every step shows the parts already fitted in grey and the new parts in black,
drawn at an exploded position with motion arrows to where they go. Hardware
(2 mm steel rod) is drawn at 1:1 on the parts page so it can be measured off
the printout. Captions are kept to a sentence or two.

Pages: cover, parts (with the rods at 1:1 and the tools), one page per
assembly step (``main`` lists them: the order matters, e.g. the take-up
spool goes in before its knob), film threading, fitting into the back. Rod lengths and positions come from ``Insert.rods()``, so the manual
cannot disagree with the model.

Drawings are hidden-line projections (OCCT HLR) of the real parts, scaled to
fit; there is no fixed scale except on the rods.

Usage: ``python assembly_manual.py`` -> manual/saburo_assembly_manual.pdf
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Rectangle
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape

import cadquery as cq

from drawings import _discretise
from saburo import ADVANCE_TURN, PRINT_COPIES, Insert, Params, Rod

HERE = Path(__file__).resolve().parent
OUT = HERE / "manual"
W, H = 297.0, 210.0                       # A4 landscape, mm
FONT = ["DejaVu Sans", "Noto Sans CJK JP"]
GREY, BLACK, GREEN, RED = "0.62", "0.05", "#1f9e4a", "#c0392b"


# --------------------------------------------------------------------------- #
# Projection
# --------------------------------------------------------------------------- #


def unit(v):
    """Vector scaled to length 1."""
    n = math.sqrt(sum(c * c for c in v))
    return tuple(c / n for c in v)


def cross(a, b):
    """Cross product of two 3-vectors."""
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


@dataclass(frozen=True)
class View:
    """Parallel projection: ``eye`` points from the model towards the viewer,
    ``up`` is the model direction that should point up on the page."""

    eye: tuple
    up: tuple = (0, 0, 1)

    @property
    def d(self):
        """Unit view direction (model towards the eye)."""
        return unit(self.eye)

    @property
    def x(self):
        """Unit page-right direction in model space."""
        return unit(cross(self.up, self.d))

    @property
    def y(self):
        """Unit page-up direction in model space."""
        return cross(self.d, self.x)

    def to2d(self, p):
        """Model point -> view-plane coordinates (same frame as ``lines``)."""
        return (sum(a * b for a, b in zip(p, self.x, strict=True)), sum(a * b for a, b in zip(p, self.y, strict=True)))

    def lines(self, shape: cq.Shape):
        """Visible edges of ``shape`` as 2D polylines (hidden edges dropped:
        an assembly picture reads better without them)."""
        ax = gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(*self.d), gp_Dir(*self.x))
        algo = HLRBRep_Algo()
        algo.Add(shape.wrapped)
        algo.Projector(HLRAlgo_Projector(ax))
        algo.Update()
        algo.Hide()
        h = HLRBRep_HLRToShape(algo)
        return _discretise(h.VCompound()) + _discretise(h.OutLineVCompound())


REAR = View((0.55, -0.85, 0.95))                 # looking into the open rear
FRONT = View((0.55, -0.85, -0.95), up=(0, 0, -1))  # insert upside down: lens side up


# --------------------------------------------------------------------------- #
# Page helpers
# --------------------------------------------------------------------------- #


class Page:
    """An A4 landscape page in millimetre coordinates (origin bottom left)."""

    def __init__(self):
        """Blank page: one full-page axes, 1 unit = 1 mm."""
        self.fig = plt.figure(figsize=(W / 25.4, H / 25.4))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, W)
        self.ax.set_ylim(0, H)
        self.ax.set_aspect("equal")
        self.ax.axis("off")

    def text(self, x, y, s, size=9, ha="left", va="baseline", weight="normal", color="k", z=7):
        """Text at (x, y) page mm; ``size`` in points; ``z`` stacks it above drawings."""
        self.ax.text(x, y, s, fontsize=size, ha=ha, va=va, weight=weight, color=color, family=FONT, zorder=z)

    def step_no(self, n, x=14, y=H - 26):
        """Big step number, top left."""
        self.text(x, y, str(n), size=44, weight="bold")

    def badge(self, x, y, n, r=3.6):
        """Circled part number (or rod letter)."""
        self.ax.add_patch(Circle((x, y), r, fc="white", ec="k", lw=0.8, zorder=5))
        self.text(x, y, str(n), size=8, ha="center", va="center_baseline", weight="bold", z=8)

    def arrow(self, a, b, color=BLACK, lw=0.8, dashed=True):
        """Motion arrow from a to b (page mm), dashed by default."""
        self.ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=9, lw=lw, color=color,
                                          ls=(0, (3, 2)) if dashed else "-", zorder=6))

    def save(self, pdf):
        """Append the page to the manual and free it."""
        pdf.savefig(self.fig)
        plt.close(self.fig)


class Scene:
    """Collects groups of shapes, projects them with one view and fits them
    into a box on the page with a common scale."""

    def __init__(self, view: View):
        """Empty scene projected with ``view``."""
        self.view = view
        self.groups: list[tuple[list, str, float]] = []      # (polylines, colour, line width)

    def add(self, shapes, color=GREY, lw=0.35):
        """Project shapes (Workplanes or Shapes) and keep them as one group."""
        lines = []
        for s in shapes:
            lines += self.view.lines(s.val() if isinstance(s, cq.Workplane) else s)
        self.groups.append((lines, color, lw))

    def draw(self, page: Page, box, arrows=(), badges=()):
        """Draw all groups fitted into ``box`` (x0, y0, x1, y1 page mm),
        plus motion ``arrows`` ((from, to) model points) and ``badges``
        ((model point, label)). Returns the scale used (page mm per mm)."""
        x0, y0, x1, y1 = box
        pts = [q for lines, *_ in self.groups for pl in lines for q in pl]
        pts += [self.view.to2d(p) for a in arrows for p in a] + [self.view.to2d(p) for p, _ in badges]
        xs, ys = [q[0] for q in pts], [q[1] for q in pts]
        s = min((x1 - x0) / (max(xs) - min(xs)), (y1 - y0) / (max(ys) - min(ys))) * 0.92
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        mx, my = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2

        def P(q):
            """View-plane point -> page mm."""
            return (cx + (q[0] - mx) * s, cy + (q[1] - my) * s)

        for lines, color, lw in self.groups:
            for pl in lines:
                xy = [P(q) for q in pl]
                page.ax.plot(*zip(*xy, strict=True), color=color, lw=lw, solid_capstyle="round")
        for a, b in arrows:
            page.arrow(P(self.view.to2d(a)), P(self.view.to2d(b)))
        for p, n in badges:                      # badge just beside the part, with a leader
            u, v = P(self.view.to2d(p))
            page.ax.plot([u, u + 6], [v, v + 6], color="k", lw=0.4, zorder=4)
            page.badge(u + 6, v + 6, n)
        return s


def moved(wp: cq.Workplane, v) -> cq.Workplane:
    """Part shifted by the explode vector ``v``."""
    return wp.translate(v)


def centre(wp: cq.Workplane):
    """Bounding-box centre of a part (anchor for its arrow and badge)."""
    c = wp.val().BoundingBox().center
    return (c.x, c.y, c.z)


def add(a, b, k=1.0):
    """a + k * b for 3-vectors."""
    return tuple(x + k * y for x, y in zip(a, b, strict=True))


# --------------------------------------------------------------------------- #
# Pages
# --------------------------------------------------------------------------- #


def cover_page(pdf, ins, parts):
    """Title page: the assembled insert seen from the rear."""
    pg = Page()
    sc = Scene(REAR)
    sc.add([w for k, w in parts.items() if k not in ("fork_test",)], color=BLACK, lw=0.4)
    sc.draw(pg, (60, 30, 240, 165))
    pg.text(W / 2, H - 28, "SABURŌ  三郎", size=34, ha="center", weight="bold")
    pg.text(W / 2, H - 40, "35 mm insert for the Bronica ETR E220 back", size=12, ha="center")
    pg.text(W / 2, 16, "Assembly  ·  v2  ·  GPL-3.0-or-later  ·  github.com/markspan/saburo",
            size=8, ha="center", color="0.35")
    pg.save(pdf)


# Part numbers on every badge, parts page order.
NUM = {"body": 1, "idler_roller": 2, "capstan_roller": 3, "capstan_gear": 4, "detent_wheel": 5,
       "takeup_spool": 6, "knob_advance": 7, "rewind_shaft": 8, "knob_rewind": 9,
       "cap_cassette": 10, "cap_takeup": 11, "plate_carrier": 12, "pressure_plate": 13,
       "plate_retainer": 14, "bow_spring": 15, "pano_rail": 16}


def base(name: str) -> str:
    """The part a name stands for: ``bow_spring_2`` is a copy of ``bow_spring``."""
    return name if name in NUM else name.rsplit("_", 1)[0]


def draw_glue(pg, x, y, k=1.0):
    """Tiny CA-glue tube pictogram."""
    pg.ax.add_patch(Rectangle((x, y), 7 * k, 3.2 * k, fc="white", ec="k", lw=0.7))
    pg.ax.add_patch(Polygon([(x + 7 * k, y + 0.6 * k), (x + 10 * k, y + 1.4 * k), (x + 10 * k, y + 1.8 * k),
                             (x + 7 * k, y + 2.6 * k)], closed=True, fc="k", lw=0))
    pg.ax.add_patch(Circle((x + 11.2 * k, y + 1.6 * k), 0.7 * k, fc=GREEN, lw=0))


def parts_page(pdf, ins, parts, rodlist):
    """Every printed part with its number and STL name, the steel rods drawn
    at 1:1 (measure them off the printout) and the tools."""
    pg = Page()
    pg.text(14, H - 18, "Parts", size=18, weight="bold")
    names = [k for k in NUM]
    cols = 4
    cw, ch = 48, 41
    for i, name in enumerate(names):
        c, r = i % cols, i // cols
        x0, y1 = 14 + c * cw, H - 26 - r * ch
        sc = Scene(REAR)
        sc.add([parts[name]], color=BLACK, lw=0.35)
        sc.draw(pg, (x0 + 4, y1 - ch + 8, x0 + cw - 4, y1 - 2))
        pg.badge(x0 + 4, y1 - 4, NUM[name])
        qty = PRINT_COPIES.get(name, (1, ""))[0]
        pg.text(x0 + cw - 4, y1 - ch + 6, f"{qty}×", size=9, ha="right", weight="bold")
        pg.text(x0 + 4, y1 - ch + 3, f"{name}.stl", size=5.5, color="0.4")
    # hardware column, 1:1
    hx = 14 + cols * cw + 10
    pg.text(hx, H - 18, "Ø2 steel rod  1:1", size=11, weight="bold")
    y = H - 30
    for rd in rodlist:
        pg.ax.add_patch(Rectangle((hx, y), rd.length, 2.0, fc="0.75", ec="k", lw=0.5))
        pg.text(hx, y + 3.4, f"{rd.key}   {rd.length:g} mm", size=8, weight="bold")
        y -= 13
    pg.text(hx, y + 2, "Check against a ruler: printed at 100 %.", size=6.5, color="0.35")
    # tools
    y -= 12
    pg.text(hx, y, "Tools", size=11, weight="bold")
    draw_glue(pg, hx, y - 10)
    pg.text(hx + 16, y - 9, "CA glue", size=8)
    pg.ax.add_patch(Rectangle((hx, y - 22), 12, 1.6, fc="0.4", lw=0))
    pg.text(hx + 16, y - 22, "Ø2 drill (clean holes)", size=8)
    pg.ax.add_patch(Rectangle((hx, y - 31.4), 12, 2.4, fc="0.4", lw=0))
    pg.text(hx + 16, y - 31, "Ø4.1 drill (ream both crank bearings)", size=8)
    pg.ax.plot([hx, hx + 4, hx + 8], [y - 42, y - 38, y - 42], color="k", lw=1.2)
    pg.ax.plot([hx + 1, hx + 7], [y - 44, y - 44], color="k", lw=1.2)
    pg.text(hx + 16, y - 43, "side cutter (rod)", size=8)
    pg.save(pdf)


@dataclass
class Step:
    """One assembly step: the parts it adds, where they come from, and the
    rods that go in with them."""

    n: int
    view: View
    new: list[tuple[str, tuple]]                    # (part name, explode vector, mm)
    rods: list[tuple[str, tuple, tuple]] = field(default_factory=list)   # (key, (x, y0, y1, z), explode)
    caption: str = ""                               # "\n" splits it into two lines
    glue: bool = False                              # show the glue pictogram


def step_page(pdf, ins, parts, done: list[str], step: Step, rodmap):
    """One step: parts already fitted (``done``) in grey, the step's new
    parts and rods in black at their exploded positions with arrows home,
    a box listing what the step needs, and the caption."""
    pg = Page()
    pg.step_no(step.n)
    sc = Scene(step.view)
    sc.add([parts[k] for k in done], color=GREY, lw=0.3)
    arrows, badges = [], []
    for name, ex in step.new:
        wp = parts[name]
        c = centre(wp)
        sc.add([moved(wp, ex)], color=BLACK, lw=0.55)
        if any(ex):
            arrows.append((add(c, ex, 0.75), add(c, ex, 0.12)))
        badges.append((add(c, ex), NUM[base(name)]))
    for key, (x, y0, y1, z), ex in step.rods:
        rod = cq.Workplane("XZ", origin=(0, max(y0, y1), 0)).center(x, z).circle(1.0).extrude(abs(y1 - y0))
        sc.add([moved(rod, ex)], color=BLACK, lw=0.55)
        mid = (x, (y0 + y1) / 2, z)
        arrows.append((add(mid, ex, 0.8), add(mid, ex, 0.15)))
        badges.append((add(add(mid, ex), (0, (y1 - y0) / 2 + 3 if ex[1] >= 0 else -(y1 - y0) / 2 - 3, 0)), key))
    sc.draw(pg, (40, 18, 230, H - 14), arrows=arrows, badges=badges)
    # needed-parts box: each part once, with how many (copies count with their part)
    counts: dict[str, int] = {}
    for name, _ in step.new:
        counts[base(name)] = counts.get(base(name), 0) + 1
    rows = len(counts) + len(step.rods)
    bx, by = 238, H - 16
    pg.ax.add_patch(Rectangle((bx, by - 10 - 9 * rows), 48, 12 + 9 * rows, fc="white", ec="k", lw=0.6))
    yy = by - 8
    for name, n in counts.items():
        pg.badge(bx + 7, yy + 1.5, NUM[name])
        pg.text(bx + 14, yy, f"{n}×", size=9, weight="bold")
        yy -= 9
    for key, *_ in step.rods:
        pg.badge(bx + 7, yy + 1.5, key)
        pg.text(bx + 14, yy, f"1×  Ø2 × {rodmap[key]:g}", size=8, weight="bold")
        yy -= 9
    if step.glue:
        draw_glue(pg, bx + 3, yy - 12, 1.2)
    if step.caption:
        pg.text(W / 2, 10, step.caption, size=9, ha="center", color="0.15")
    pg.save(pdf)


def film_page(pdf, ins, n):
    """Film threading schematic (XZ section through the film)."""
    L, p = ins.L, ins.p
    m, f = p.mech, p.film
    pg = Page()
    pg.step_no(n)
    s = 2.2
    ox, oy = W / 2, 48

    def P(x, z):
        """Model (x, z) -> page mm, at the schematic's scale."""
        return (ox + x * s, oy + z * s)

    # body outline (end plates and spool housings) and plate
    for sg in (-1, 1):
        x_in, x_out = sg * L.end_inner_x, sg * L.end_outer_x
        z_front = p.shell.end_rest_z + m.end_relief
        pg.ax.add_patch(Polygon([P(x_in, z_front), P(x_out, z_front),
                                 P(x_out, L.rear_z), P(x_in, L.rear_z)], closed=True, fc="0.88", ec="0.5", lw=0.5))
        hx, hz = L.cassette_c if sg > 0 else L.takeup_c
        pg.ax.add_patch(Circle(P(hx, hz), (L.cavity_r(sg) + m.wall) * s, fc="0.88", ec="0.5", lw=0.5))
        pg.ax.add_patch(Circle(P(hx, hz), L.cavity_r(sg) * s, fc="white", ec="0.5", lw=0.3))
    pg.ax.add_patch(Polygon([P(-m.plate_half_x, L.plate_z0), P(m.plate_half_x, L.plate_z0),
                             P(m.plate_half_x, L.plate_z1), P(-m.plate_half_x, L.plate_z1)], closed=True,
                            fc="0.2", lw=0))
    rx, rz = L.roller_c
    pg.ax.add_patch(Circle(P(rx, rz), m.roller_r * s, fc="0.8", ec="k", lw=0.6))
    kx, kz = L.capstan_c
    pg.ax.add_patch(Circle(P(kx, kz), L.sprocket_rhub * s, fc="0.8", ec="k", lw=0.6))
    for i in range(m.sprocket_teeth):                 # sprocket teeth (schematic)
        a = math.radians(360 * i / m.sprocket_teeth + 45)
        pg.ax.plot(*zip(P(kx + L.sprocket_rhub * math.cos(a), kz + L.sprocket_rhub * math.sin(a)),
                        P(kx + L.sprocket_tip_r * math.cos(a), kz + L.sprocket_tip_r * math.sin(a)), strict=True),
                   color="k", lw=2.0)
    cx, cz = L.cassette_c
    pg.ax.add_patch(Circle(P(cx, cz), f.cassette_r * s, fc="#cfe0f7", ec="k", lw=0.7))
    pg.ax.add_patch(Polygon([P(x, z) for x, z in L.lip_polygon], closed=True, fc="#cfe0f7", ec="k", lw=0.7))
    pg.text(*P(cx, cz - 1.5), "135", size=11, ha="center", weight="bold")
    tx, tz = L.takeup_c
    pg.ax.add_patch(Circle(P(tx, tz), m.takeup_core_r * s, fc="0.85", ec="k", lw=0.7))
    pg.badge(*P(tx, tz), NUM["takeup_spool"])
    pg.badge(*P(kx, kz), NUM["capstan_roller"])
    # film path (green), with direction arrows
    path = [P(x, z) for x, z in L.film_path()[0]]
    pg.ax.plot(*zip(*path, strict=True), color=GREEN, lw=2.2, solid_capstyle="round")
    fp = L.film_path()[0]                              # arrows along the computed path
    seg = [math.dist(fp[i], fp[i + 1]) for i in range(len(fp) - 1)]
    total, acc = sum(seg), 0.0
    marks = iter([0.08, 0.45, 0.93])
    nxt = next(marks)
    for i, d in enumerate(seg):
        if acc + d >= nxt * total and d > 0:
            a, b = P(*fp[i]), P(*fp[i + 1])
            ux, uy = (b[0] - a[0]) / (d * s), (b[1] - a[1]) / (d * s)
            pg.arrow((a[0] - 4 * ux, a[1] - 4 * uy + 3.5), (a[0] + 4 * ux, a[1] + 4 * uy + 3.5),
                     color=GREEN, lw=1.4, dashed=False)
            nxt = next(marks, None)
            if nxt is None:
                break
        acc += d
    pg.text(*P(0, -4.5), "emulsion → lens", size=8, ha="center", color="0.3")
    pg.text(*P(0, 44), "lens side ↓      rear ↑", size=8, ha="center", color="0.3")
    # sprocket setting pictogram, under the sprocket
    kx, _ = ins.L.capstan_c
    pg.text(*P(kx, -6.5), "click, then ↺ 1 turn", size=11, ha="center", weight="bold", color=GREEN)
    back, _, _ = ins.L.loading
    pg.text(W / 2, 20, "Door open, caps off. Pull the rewind knob out, drop the cassette in (lip down, inwards), "
            "push the knob in.", size=9, ha="center")
    pg.text(W / 2, 14, "Film down past the sprocket, leader pushed along the channel between plate and rails, round "
            "the idler; tongue into the take-up slot; wind one turn, still off the sprocket.", size=9, ha="center")
    pg.text(W / 2, 8, f"Turn the sprocket by hand to the click, then back one full turn ({back} teeth). "
            f"Seat both perforation rows on the teeth without turning it.", size=9, ha="center")
    pg.save(pdf)


def finish_page(pdf, ins, parts, n):
    """Last page: the insert going into the shell, and the three things to
    remember (tape the gear slot, multiple-exposure mode, one click = one
    frame)."""
    pg = Page()
    pg.step_no(n)
    # left: insert going into the shell (schematic shell box + insert)
    sc = Scene(REAR)
    allp = [w for k, w in parts.items() if k != "fork_test"]
    sc.add([cq.Workplane("XY").box(91, 76, 2).translate((0, 1, -1.5))], color=GREY, lw=0.5)
    sc.add([moved(w, (0, 0, 30)) for w in allp], color=BLACK, lw=0.35)
    sc.draw(pg, (20, 40, 150, 175), arrows=[((0, 0, 50), (0, 0, 12))])
    pg.text(85, 32, "shell (E220)", size=8, ha="center", color="0.35")
    # right: three pictograms
    x = 175
    pg.ax.add_patch(Rectangle((x, 140), 30, 10, fc="0.15", lw=0))
    pg.ax.add_patch(Rectangle((x + 8, 141), 14, 8, fc="white", ec="k", lw=0.5, hatch="////"))
    pg.text(x + 36, 143, "tape the gear slot", size=9)
    pg.text(x, 108, "×2", size=24, weight="bold")
    pg.text(x + 36, 112, "camera: multiple-exposure", size=9)
    advance = "↺" if ADVANCE_TURN > 0 else "↻"        # as the arrow on the advance knob
    pg.text(x, 74, f"{advance}  ✓", size=22, weight="bold", color=GREEN)
    pg.text(x + 36, 78, "one click = one frame", size=9)
    pg.text(W / 2, 20, "Insert on the rails, end walls in the end-plate slots. Load (previous page), put both caps on,",
            size=9, ha="center")
    pg.text(W / 2, 14, "close the door: its end lips swing into the slots and hold the caps down.", size=9, ha="center")
    _, clicks, _ = ins.L.loading
    pg.text(W / 2, 8, f"Then wind {clicks} clicks: the next frame is the first clean one.", size=9, ha="center")
    pg.save(pdf)


def main() -> None:
    """Build the manual. The step list below is the assembly order."""
    OUT.mkdir(exist_ok=True)
    ins = Insert(Params())
    parts = ins.assembled_parts()
    rodlist = ins.rods()
    rodmap = {r.key: r.length for r in rodlist}
    rod = {r.key: r for r in rodlist}

    def place(r: Rod, explode: tuple) -> tuple:
        """A rod as a step entry: its key, axis segment and explode vector."""
        return (r.key, (r.x, r.y0, r.y1, r.z), explode)

    g = ins.L.gear_side
    steps = [
        Step(1, REAR, [("idler_roller", (0, 0, 22))], rods=[place(rod["A"], (0, 40, 0))],
             caption="Idler roller between the -X brackets, rod A through both. Glue the rod in one bracket only.",
             glue=True),
        Step(2, REAR, [("capstan_roller", (0, 0, 22)), ("capstan_gear", (0, g * 26, 8))],
             rods=[place(rod["B"], (0, -g * 44, 0))],
             caption="Tilt the sprocket: hub into the -Y bracket first, then swing the other end in past its "
                     "bracket. Rod B in from that side.\n"
                     "Glue rod B in that bracket and the gear on the hub, nowhere else.", glue=True),
        Step(3, REAR, [("detent_wheel", (0, 0, 20))], rods=[place(rod["C"], (0, -g * 22, 0))],
             caption="Wheel between the two arms. Lay pin C in the groove beside the stop bar and push it home "
                     "until it stops.\nGlue it in the near arm. The wheel meshes with the sprocket gear.", glue=True),
        Step(4, REAR, [("takeup_spool", (0, 0, 34)), ("knob_advance", (0, -24, 0))],
             caption="Ream the -X boss with the 4.1 drill. Spool into its housing, then towards +Y onto its stub.\n"
                     "Knob's shaft through the boss into the spool's socket: glue it there, with "
                     f"{ins.p.mech.axial_gap:g} mm (two sheets of paper) between knob and boss.", glue=True),
        Step(5, REAR, [("rewind_shaft", (0, 0, 30)), ("knob_rewind", (0, -22, 0))],
             caption="Ream the +X boss. Shaft into the cassette housing, flat end out through the boss.\n"
                     "Glue the knob on the flat, outside, as far as it goes. Pulled out, it frees the cassette.",
             glue=True),
        Step(6, FRONT, [("pressure_plate", (0, 0, -30)), ("pano_rail", (0, 14, -36)), ("pano_rail_2", (0, -14, -36)),
                        ("bow_spring", (0, 0, -20)), ("bow_spring_2", (0, 0, -20)),
                        ("plate_carrier", (0, 0, -10)), ("plate_retainer", (0, 0, 6))],
             caption="Glue a guide rail on each long edge of the plate, its hook on the plate's back. Bend each spring\n"
                     "strip up, glue its ends in two grooves. Posts through the carrier, glue the bar on the posts, "
                     "carrier tabs into the wall pockets.", glue=True),
        Step(7, REAR, [("cap_cassette", (0, 0, 24)), ("cap_takeup", (0, 0, 24))],
             caption="Try both caps: each drops into its housing's opening and rests on the step.\n"
                     "Keep them off for loading; they go on before the door closes."),
    ]
    order = ["body"]
    with PdfPages(OUT / "saburo_assembly_manual.pdf") as pdf:
        cover_page(pdf, ins, parts)
        parts_page(pdf, ins, ins.printed_parts(), rodlist)   # as printed: the springs flat
        for st in steps:
            step_page(pdf, ins, parts, order, st, rodmap)
            order = order + [n for n, _ in st.new]
            print(f"  step {st.n}")
        film_page(pdf, ins, len(steps) + 1)
        finish_page(pdf, ins, parts, len(steps) + 2)
    print(f"wrote {OUT / 'saburo_assembly_manual.pdf'}")
    for r in rodlist:
        print(f"  rod {r.key}: {r.length:g} mm  ({r.use})")


if __name__ == "__main__":
    main()
