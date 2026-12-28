#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Saburo: IKEA-style assembly manual generator.
# Copyright (C) 2026 Mark Span
"""
Generate a picture-first assembly manual (A4 landscape PDF) for the Saburo
insert, straight from the CadQuery model.

Every step shows the parts already fitted in grey and the new parts in black,
drawn at an exploded position with motion arrows to where they go. What is
cut to length, steel rod and felt, is drawn at 1:1 so it can be measured off
the printout. Captions are kept to a sentence or two.

Pages: cover, parts (with the rods and the tools), one page per assembly
step, the light seals, film threading, fitting into the back. The steps, the
way each part comes in and the captions are in ``assembly.py``, which the
colour manual (``build_manual.py``) shares. Rods and felt come from
``Insert.rods`` and ``Insert.felt_strips``, so the manual cannot disagree
with the model.

Drawings are hidden-line projections (OCCT HLR) of the real parts, scaled to
fit; there is no fixed scale except on the rods and the felt.

Usage: ``python assembly_manual.py`` -> manual/saburo_assembly_manual.pdf
"""
from __future__ import annotations

import itertools
import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Rectangle

import cadquery as cq
from shapely.geometry import LineString, MultiLineString, Point
from shapely.geometry import box as rectangle
from shapely.ops import nearest_points

from assembly import NUMBERS, REAR_UP, SKIN_TOL, Assembly, Step, middle, part_of, rod_of
from drawings import Lines, project, project_together
from pictures import View
from saburo import ADVANCE_TURN, PRINT_COPIES, Insert, Params, Rod, at_side, felt_on, triangles

HERE = Path(__file__).resolve().parent
OUT = HERE / "manual"
W, H = 297.0, 210.0                       # A4 landscape, mm
FONT = ["DejaVu Sans", "Noto Sans CJK JP"]
GREY, BLACK, GREEN = "0.62", "0.05", "#1f9e4a"
BADGE_R = 3.6                                     # the circle round a part's number, mm
BADGE_END = 1.0                                   # the number points at the last so much of an end of its part, mm
BADGE_OFF = (8.5, 11.0, 13.5, 16.0, 18.5)         # ... and stands this far from there, the nearest free place, mm
BADGE_WAYS = (135, 180, 90, 225, 45, 0, 270, 315)     # ... in this direction, degrees, the best first: hardly an
#                                                 # arrow runs up and to the left
BADGE_GAP = 0.5                                   # ... at least this far from all else that it could cover, mm
STEP_BOX = (40.0, 18.0, 230.0, H - 14)            # the picture of a step on its page, mm
UNIT_BOX = (14.0, 24.0, 134.0, 172.0)             # ... that of a unit put together beforehand
BESIDE_UNIT = (140.0, 24.0, 285.0, 124.0)         # ... and that of the unit going in

Spot = tuple[float, float]                        # a place on the page, or in the plane of a view, mm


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

    def text(self, x, y, s, size=9, ha="left", va="baseline", weight="normal", color="k", z=7, **more):
        """Text at (x, y) page mm; ``size`` in points; ``z`` stacks it above
        drawings; ``more`` goes to matplotlib."""
        self.ax.text(x, y, s, fontsize=size, ha=ha, va=va, weight=weight, color=color, family=FONT, zorder=z, **more)

    def step_no(self, n, x=14, y=H - 26):
        """Big step number, top left."""
        self.text(x, y, str(n), size=44, weight="bold")

    def badge(self, x, y, n, r=BADGE_R):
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
    """Collects groups of shapes, draws the lines that can be seen of them
    from one side and fits them into a box on the page."""

    @dataclass(frozen=True)
    class Group:
        """Shapes that are drawn alike."""

        shapes: list[cq.Shape]
        color: str
        lw: float                           # points
        marked: bool                        # shows through all the others, and hides nothing
        numbers: Sequence[int | str]        # one for each shape, to point at it; or none

    def __init__(self, view: View):
        """Empty scene, to be seen from ``view``."""
        self.view = view
        self.groups: list[Scene.Group] = []

    def add(self, parts: Iterable[cq.Workplane], color: str = GREY, lw: float = 0.35, marked: bool = False,
            numbers: Sequence[int | str] = ()) -> None:
        """Parts to be drawn alike. Together with all others in the scene they
        hide what lies behind them: an assembly picture reads better so.
        What is ``marked`` shows through them all, and hides nothing. The
        ``numbers``, one for each part, get a circle and point at it."""
        self.groups.append(self.Group([part.val() for part in parts], color, lw, marked, numbers))

    def lines(self) -> list[tuple[Group, list[Lines]]]:
        """What can be seen of each group, shape by shape. What is marked
        comes last, to be drawn over the others."""
        solid, marked = ([group for group in self.groups if group.marked == which] for which in (False, True))
        seen = iter(project_together([s for group in solid for s in group.shapes], self.view.d, self.view.x))
        return [*((group, [next(seen) for _ in group.shapes]) for group in solid),
                *((group, [project(s, self.view.d, self.view.x)[0] for s in group.shapes]) for group in marked)]

    def draw(self, page: Page, box, arrows=()) -> float:
        """Draw all groups fitted into ``box`` (x0, y0, x1, y1 page mm), their
        numbers, and motion ``arrows`` (lines of model points, the head at the
        last). Returns the scale used (page mm per mm)."""
        x0, y0, x1, y1 = box
        groups = self.lines()
        pts = [q for _, shapes in groups for lines in shapes for pl in lines for q in pl]
        pts += [self.view.to2d(p) for a in arrows for p in a]
        xs, ys = [q[0] for q in pts], [q[1] for q in pts]
        s = min((x1 - x0) / (max(xs) - min(xs)), (y1 - y0) / (max(ys) - min(ys))) * 0.92
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        mx, my = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2

        def P(q: Spot) -> Spot:
            """View-plane point -> page mm."""
            return (cx + (q[0] - mx) * s, cy + (q[1] - my) * s)

        for group, shapes in groups:
            for pl in itertools.chain.from_iterable(shapes):
                xy = [P(q) for q in pl]
                page.ax.plot(*zip(*xy, strict=True), color=group.color, lw=group.lw, solid_capstyle="round")
        ways = [[P(self.view.to2d(p)) for p in line] for line in arrows]
        for *bends, back, tip in ways:
            page.ax.plot(*zip(*bends, back, strict=True), color=BLACK, lw=0.8, ls=(0, (3, 2)), zorder=6)
            page.arrow(back, tip)
        numbered = [(P(numbered_end(part, seen, self.view)), number) for group, shapes in groups if group.numbers
                    for part, seen, number in zip(group.shapes, shapes, group.numbers, strict=True)]
        spots = badge_spots([end for end, _ in numbered], ways)
        for (end, number), spot in zip(numbered, spots, strict=True):
            page.ax.plot(*zip(end, spot, strict=True), color="k", lw=0.4, zorder=4)
            page.badge(*spot, number)
        return s


def numbered_end(part: cq.Shape, seen: Lines, view: View) -> Spot:
    """Where a part's number points, in the view's plane: on the lines that
    can be ``seen`` of it, nearest to the middle of one end of the part, the
    -X end or, if it is longer that way, the +Y end. Parts that come in one
    above the other so get their numbers side by side."""
    corners = triangles(part, SKIN_TOL).reshape(-1, 3)
    long_x, long_y, _ = np.ptp(corners, axis=0)
    outward = corners[:, 1] if long_y > long_x else -corners[:, 0]
    end = middle(corners[outward > outward.max() - BADGE_END])
    on_part, _ = nearest_points(MultiLineString(seen), Point(view.to2d(end)))
    return (on_part.x, on_part.y)


def badge_spots(ends: list[Spot], arrows: Iterable[list[Spot]] = ()) -> list[Spot]:
    """Where to put the numbers that point at ``ends``, one for each (page
    mm): near by, and if possible up and to the left. No number covers
    another one, its pointer or the end of that, nor any of the ``arrows``
    (lines of page points)."""
    keep_free, placed = [LineString(line) for line in arrows], []
    for i, end in enumerate(ends):
        others = [Point(other) for j, other in enumerate(ends) if j != i]
        spots = [Point(end[0] + off * math.cos(math.radians(way)), end[1] + off * math.sin(math.radians(way)))
                 for off in BADGE_OFF for way in BADGE_WAYS]

        def is_free(spot: Point, pointer: LineString, others=others) -> bool:
            """Does a number here, with its pointer, cover nothing?"""
            return (all(spot.distance(thing) > BADGE_R + BADGE_GAP for thing in (*keep_free, *others))
                    and all(spot.distance(number) > 2 * BADGE_R + BADGE_GAP for number in placed)
                    and all(pointer.distance(number) > BADGE_R + BADGE_GAP for number in placed))

        spot = next((spot for spot in spots if is_free(spot, LineString([end, spot]))), spots[0])
        keep_free.append(LineString([end, spot]))
        placed.append(spot)
    return [(spot.x, spot.y) for spot in placed]


# --------------------------------------------------------------------------- #
# Pages
# --------------------------------------------------------------------------- #


def cover_page(pdf, ins, parts):
    """Title page: the assembled insert seen from the rear."""
    pg = Page()
    sc = Scene(REAR_UP)
    sc.add(parts.values(), color=BLACK, lw=0.4)
    sc.draw(pg, (60, 30, 240, 165))
    pg.text(W / 2, H - 28, "SABURŌ  三郎", size=34, ha="center", weight="bold")
    pg.text(W / 2, H - 40, "35 mm insert for the Bronica ETR E220 back", size=12, ha="center")
    pg.text(W / 2, 16, "Assembly  ·  v2  ·  GPL-3.0-or-later  ·  github.com/markspan/saburo",
            size=8, ha="center", color="0.35")
    pg.save(pdf)


def draw_glue(pg, x, y, k=1.0):
    """Tiny CA-glue tube pictogram."""
    pg.ax.add_patch(Rectangle((x, y), 7 * k, 3.2 * k, fc="white", ec="k", lw=0.7))
    pg.ax.add_patch(Polygon([(x + 7 * k, y + 0.6 * k), (x + 10 * k, y + 1.4 * k), (x + 10 * k, y + 1.8 * k),
                             (x + 7 * k, y + 2.6 * k)], closed=True, fc="k", lw=0))
    pg.ax.add_patch(Circle((x + 11.2 * k, y + 1.6 * k), 0.7 * k, fc=GREEN, lw=0))


def draw_strip(pg, x, y, length, width, label, use=""):
    """A piece to cut, at 1:1 with its lower left corner at (x, y): its size
    above it, what it is for beside that."""
    pg.ax.add_patch(Rectangle((x, y), length, width, fc="0.75", ec="k", lw=0.5))
    pg.text(x, y + width + 1.4, label, size=8, weight="bold")
    pg.text(x + 29, y + width + 1.4, use, size=6.5, color="0.35")


def parts_page(pdf, ins, parts, rodlist):
    """Every printed part with its number and STL name, the steel rods drawn
    at 1:1 (measure them off the printout) and the tools."""
    pg = Page()
    pg.text(14, H - 18, "Parts", size=18, weight="bold")
    names = list(NUMBERS)
    cols = 4
    cw, ch = 48, 41
    for i, name in enumerate(names):
        c, r = i % cols, i // cols
        x0, y1 = 14 + c * cw, H - 26 - r * ch
        sc = Scene(REAR_UP)
        sc.add([parts[name]], color=BLACK, lw=0.35)
        sc.draw(pg, (x0 + 4, y1 - ch + 8, x0 + cw - 4, y1 - 2))
        pg.badge(x0 + 4, y1 - 4, NUMBERS[name])
        qty = PRINT_COPIES.get(name, (1, ""))[0]
        pg.text(x0 + cw - 4, y1 - ch + 6, f"{qty}×", size=9, ha="right", weight="bold")
        pg.text(x0 + 4, y1 - ch + 3, f"{name}.stl", size=5.5, color="0.4")
    # hardware column, 1:1
    hx = 14 + cols * cw + 10
    pg.text(hx, H - 18, "Steel rod  1:1", size=11, weight="bold")
    y = H - 30
    for rd in rodlist:
        draw_strip(pg, hx, y, rd.length, rd.d, f"{rd.key}   Ø{rd.d:g} × {rd.length:g}", rd.use)
        y -= 13
    pg.text(hx, y + 4, "Check against a ruler: printed at 100 %.", size=6.5, color="0.35")
    # tools
    y -= 10
    pg.text(hx, y, "Tools", size=11, weight="bold")
    draw_glue(pg, hx, y - 10)
    pg.text(hx + 16, y - 9, "thin superglue (CA)", size=8)
    m = ins.p.mech
    for k, (d, use) in enumerate(((m.axle_d, "clean the axles' holes"),
                                  (m.shaft_ream_d, "ream the knob shafts'\nholes: body, spool, fork, knobs"))):
        pg.ax.add_patch(Rectangle((hx, y - 20 - 10 * k), 12, d, fc="0.4", lw=0))
        pg.text(hx + 16, y - 20 - 10 * k + d / 2, f"Ø{d:g} drill: {use}", size=8, va="center")
    pg.ax.plot([hx, hx + 4, hx + 8], [y - 43, y - 39, y - 43], color="k", lw=1.2)
    pg.ax.plot([hx + 1, hx + 7], [y - 45, y - 45], color="k", lw=1.2)
    pg.text(hx + 16, y - 44, "small saw or cutting disc (rod), file", size=8)
    pg.text(hx + 16, y - 53, "knife and ruler (felt)", size=8)
    pg.text(hx + 16, y - 63, "matt black paint (edges and steps\nof the caps and their openings)", size=8, va="center")
    pg.save(pdf)


def draw_step(pg: Page, assembly: Assembly, there: list[str], step: Step, box, numbered: bool = True) -> None:
    """The picture of a step in ``box`` (page mm): what is ``there`` already
    in grey, what is new in black where it comes from, with arrows along its
    way and, unless it is one unit, the numbers of its parts."""
    sc, new = Scene(step.view), assembly.exploded(step)
    sc.add([assembly.parts[name] for name in there], color=GREY, lw=0.3)
    sc.add(new.values(), color=BLACK, lw=0.55,
           numbers=[rod_of(name) or NUMBERS[part_of(name)] for name in new] if numbered else ())
    sc.draw(pg, box, arrows=assembly.arrows(step, there))


def step_page(pdf, assembly: Assembly, rods: dict[str, Rod], there: list[str], step: Step, n: int):
    """Step ``n``: its picture (``draw_step``), a box listing what it needs,
    and the caption. A unit of several parts that is put together
    beforehand gets a picture of its own, in a frame."""
    pg = Page()
    pg.step_no(n)
    if len(step.first) > 1:
        x0, y0, x1, y1 = UNIT_BOX
        pg.ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="none", ec="k", lw=0.6))
        draw_step(pg, assembly, [], step.unit, (x0 + 5, y0 + 2, x1 - 2, y1 - 5))
        draw_step(pg, assembly, there, step.whole, BESIDE_UNIT, numbered=False)
    else:
        draw_step(pg, assembly, there, step, STEP_BOX)
    bx, by, rows = 238, H - 16, len(step.needs)
    pg.ax.add_patch(Rectangle((bx, by - 10 - 9 * rows), 48, 12 + 9 * rows, fc="white", ec="k", lw=0.6))
    yy = by - 8
    for name, count in step.needs.items():
        rod = rods.get(rod_of(name))
        pg.badge(bx + 7, yy + 1.5, rod.key if rod else NUMBERS[name])
        pg.text(bx + 14, yy, f"{count}×" + (f"  Ø{rod.d:g} × {rod.length:g}" if rod else ""), size=9, weight="bold")
        yy -= 9
    if step.glue or step.first:
        draw_glue(pg, bx + 3, yy - 12, 1.2)
    pg.text(W / 2, 10, step.caption, size=9, ha="center", color="0.15")
    pg.save(pdf)


def felt_page(pdf, ins, parts, n):
    """The light seals: where the felt goes (green), on the body and on the
    caps that hover over it with their own pieces, and the strips to cut, at
    1:1."""
    pg = Page()
    pg.step_no(n)
    sc, felt, up = Scene(REAR_UP), ins.felt(), (0.0, 0.0, 22.0)
    for name in ("body", "cap_cassette", "cap_takeup"):         # each with the felt that it carries
        off = (0.0, 0.0, 0.0) if name == "body" else up
        sc.add([parts[name].translate(off)], color=GREY, lw=0.3)
        sc.add([piece.translate(off) for piece in felt_on(name, felt).values()], color=GREEN, lw=0.9, marked=True)
    sc.draw(pg, (14, 34, 200, H - 14))
    x, y, m = 212, H - 34, ins.p.mech
    pg.text(x, y + 14, f"Black felt, {m.felt_t:g} mm, self-adhesive  1:1", size=10, weight="bold")
    for strip in ins.felt_strips():
        draw_strip(pg, x, y - strip.width, strip.length, strip.width,
                   f"{strip.count}×   {strip.width:g} × {strip.length:g}", strip.use)
        y -= 21
    for k, line in enumerate((
            "First paint matt black: the edges of both caps with their sloping step, and in the body the edges and "
            "steps that they lie on. Light creeps in along shiny ones.",
            "Put the caps in. A pad on each of the four small steps in the recess that faces the back's end; a strip "
            "along the rear edge, in one piece over body and cap.",
            "Cut that one straight down along both edges of the cap: from now on the cap takes its own piece along, "
            "and nothing is cut again.",
            "The side strips go from there down over the pads, the front strip in between them. Trim the side strips "
            "level with the end plate's edge.",
            "The gears' end takes the longer side strips and the wide front one: they stand out "
            f"{m.seal_press:g} mm at the front, where the back's floor presses them in.")):
        pg.text(W / 2, 32 - 6 * k, line, size=9, ha="center", color="0.15")
    pg.save(pdf)


def film_page(pdf, ins, n):
    """Film threading schematic (XZ section through the film)."""
    L, p = ins.L, ins.p
    m, f = p.mech, p.film
    pg = Page()
    pg.step_no(n)
    s = 2.2
    ox, oy = W / 2, 60

    def P(x, z):
        """Model (x, z) -> page mm, at the schematic's scale."""
        return (ox + x * s, oy + z * s)

    # body outline (end plates and spool housings) and plate
    for sg in (-1, 1):
        plate = rectangle(L.end_inner_x, p.shell.end_rest_z, L.end_outer_x, L.rear_z).difference(L.end_front(sg))
        pg.ax.add_patch(Polygon([P(x, z) for x, z in at_side(plate, sg).exterior.coords], closed=True,
                                fc="0.88", ec="0.5", lw=0.5))
        hx, hz = L.cassette_c if sg > 0 else L.takeup_c
        pg.ax.add_patch(Circle(P(hx, hz), (L.cavity_r(sg) + m.wall) * s, fc="0.88", ec="0.5", lw=0.5))
        pg.ax.add_patch(Circle(P(hx, hz), L.cavity_r(sg) * s, fc="white", ec="0.5", lw=0.3))
    x0, x1 = L.off_rails(L.plate_half_x)
    pg.ax.add_patch(Polygon([P(x0, L.plate_z0), P(x1, L.plate_z0), P(x1, L.plate_z1), P(x0, L.plate_z1)],
                            closed=True, fc="0.2", lw=0))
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
    pg.ax.add_patch(Polygon([P(x, z) for x, z in L.lip_polygon()], closed=True, fc="#cfe0f7", ec="k", lw=0.7))
    pg.text(*P(cx, cz - 1.5), "135", size=11, ha="center", weight="bold")
    tx, tz = L.takeup_c
    pg.ax.add_patch(Circle(P(tx, tz), m.takeup_core_r * s, fc="0.85", ec="k", lw=0.7))
    pg.badge(*P(tx, tz), NUMBERS["takeup_spool"])
    pg.badge(*P(kx, kz), NUMBERS["capstan_roller"])
    # film path (green), with arrows beside it: under the gate, and right of the take-up's core
    path = LineString([P(x, z) for x, z in L.film_path()[0]])
    pg.ax.plot(*path.xy, color=GREEN, lw=2.2, solid_capstyle="round")
    for share, beside in ((0.33, 3.5), (0.93, -3.5)):
        along = path.offset_curve(beside)
        a, b = (along.interpolate(share * along.length + d).coords[0] for d in (-5, 5))
        pg.arrow(a, b, color=GREEN, lw=1.4, dashed=False)
    pg.text(*P(p.shell.rails_x, -4.5), "emulsion → lens", size=8, ha="center", color="0.3")
    pg.text(*P(0, 44), "lens side ↓      rear ↑", size=8, ha="center", color="0.3")
    # sprocket setting pictogram, under the sprocket
    kx, _ = ins.L.capstan_c
    pg.text(*P(kx, -6.5), "click, then ↺ 1 turn", size=11, ha="center", weight="bold", color=GREEN)
    back, _, _ = ins.L.loading
    pg.text(W / 2, 20, "Door open, caps off. Pull the rewind knob out. Cassette in: lip down and inwards, long spool "
            "end towards the hinge. Push the knob in, turning it until the fork drops over the bar.",
            size=9, ha="center")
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
    sc = Scene(REAR_UP)
    sc.add([cq.Workplane("XY").box(91, 76, 2).translate((0, 1, -1.5))], color=GREY, lw=0.5)
    sc.add([w.translate((0, 0, 30)) for w in parts.values()], color=BLACK, lw=0.35)
    sc.draw(pg, (20, 40, 150, 175), arrows=[[(0, 0, 50), (0, 0, 12)]])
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
    pg.text(W / 2, 14, "close the door: its end lips swing into the slots, and its two springs hold the caps down.",
            size=9, ha="center")
    _, clicks, _ = ins.L.loading
    pg.text(W / 2, 8, f"Then wind {clicks} clicks: the next frame is the first clean one.", size=9, ha="center")
    pg.save(pdf)


def main() -> None:
    """Build the manual, if every part gets in the way its arrow shows."""
    OUT.mkdir(exist_ok=True)
    ins = Insert(Params())
    assembly, rods = Assembly(ins), {r.key: r for r in ins.rods()}
    printed = {name: part for name, part in assembly.parts.items() if not rod_of(name)}
    if blocked := assembly.blocked_ways():
        raise SystemExit(f"parts that do not get in as shown (mm2 in the way): {blocked}")
    with PdfPages(OUT / "saburo_assembly_manual.pdf") as pdf:
        cover_page(pdf, ins, printed)
        parts_page(pdf, ins, ins.printed_parts(), rods.values())        # as printed: the springs flat
        for n, step, there in assembly.numbered():
            step_page(pdf, assembly, rods, there, step, n)
            print(f"  step {n}")
        felt_page(pdf, ins, assembly.parts, n + 1)
        film_page(pdf, ins, n + 2)
        finish_page(pdf, ins, printed, n + 3)
    print(f"wrote {OUT / 'saburo_assembly_manual.pdf'}")
    for r in rods.values():
        print(f"  rod {r.key}: Ø{r.d:g} x {r.length:g} mm  ({r.use})")


if __name__ == "__main__":
    main()
