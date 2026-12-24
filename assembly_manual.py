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

import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Rectangle

import cadquery as cq

from assembly import NUMBERS, REAR_UP, Step, Vec, blocked_ways, part_of, plus, rod_of, solids, steps
from drawings import project
from pictures import View
from saburo import ADVANCE_TURN, PRINT_COPIES, Insert, Params, Rod

HERE = Path(__file__).resolve().parent
OUT = HERE / "manual"
W, H = 297.0, 210.0                       # A4 landscape, mm
FONT = ["DejaVu Sans", "Noto Sans CJK JP"]
GREY, BLACK, GREEN = "0.62", "0.05", "#1f9e4a"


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
        """Project Workplanes and keep their visible edges as one group
        (hidden ones are dropped: an assembly picture reads better without)."""
        lines = [line for s in shapes for line in project(s.val(), self.view.d, self.view.x)[0]]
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


def centre(wp: cq.Workplane) -> Vec:
    """Bounding-box centre of a part (anchor for its arrow and badge)."""
    return wp.val().BoundingBox().center.toTuple()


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
                                  (m.shaft_ream_d, "ream the knob shafts' holes: body,\nspool, fork and both knobs"))):
        pg.ax.add_patch(Rectangle((hx, y - 20 - 10 * k), 12, d, fc="0.4", lw=0))
        pg.text(hx + 16, y - 20 - 10 * k + d / 2, f"Ø{d:g} drill: {use}", size=8, va="center")
    pg.ax.plot([hx, hx + 4, hx + 8], [y - 43, y - 39, y - 43], color="k", lw=1.2)
    pg.ax.plot([hx + 1, hx + 7], [y - 45, y - 45], color="k", lw=1.2)
    pg.text(hx + 16, y - 44, "small saw or cutting disc (rod), file", size=8)
    pg.text(hx + 16, y - 53, "knife and ruler (felt)", size=8)
    pg.save(pdf)


def step_page(pdf, parts: dict[str, cq.Workplane], rods: dict[str, Rod], done: list[str], step: Step, n: int):
    """Step ``n``: what is there already (``done``) in grey, what is new in
    black where it comes from, with arrows along its way, a box listing what
    the step needs, and the caption. ``parts``: ``assembly.solids``."""
    pg = Page()
    pg.step_no(n)
    sc = Scene(step.view)
    sc.add([parts[name] for name in done], color=GREY, lw=0.3)
    held = step.exploded(parts)
    sc.add(held.values(), color=BLACK, lw=0.55)
    arrows, badges = [], []
    for move, legs in step.ways():
        for a, b in legs:                               # an arrow over most of each leg
            end, back = plus(centre(parts[move.names[0]]), b), plus(a, b, -1)
            arrows.append((plus(end, back, 0.78), plus(end, back, 0.12)))
    for name in step.new:
        at, rod = centre(held[name]), rod_of(name)
        badges.append((plus(at, (0, rods[rod].length / 2, 0)) if rod else at, rod or NUMBERS[part_of(name)]))
    sc.draw(pg, (40, 18, 230, H - 14), arrows=arrows, badges=badges)
    # what the step needs: each part once, with how many (copies count with their part)
    counts: dict[str, int] = {}
    for name in step.new:
        if not rod_of(name):
            counts[part_of(name)] = counts.get(part_of(name), 0) + 1
    needed = [rods[rod_of(name)] for name in step.new if rod_of(name)]
    rows = len(counts) + len(needed)
    bx, by = 238, H - 16
    pg.ax.add_patch(Rectangle((bx, by - 10 - 9 * rows), 48, 12 + 9 * rows, fc="white", ec="k", lw=0.6))
    yy = by - 8
    for name, count in counts.items():
        pg.badge(bx + 7, yy + 1.5, NUMBERS[name])
        pg.text(bx + 14, yy, f"{count}×", size=9, weight="bold")
        yy -= 9
    for rod in needed:
        pg.badge(bx + 7, yy + 1.5, rod.key)
        pg.text(bx + 14, yy, f"1×  Ø{rod.d:g} × {rod.length:g}", size=8, weight="bold")
        yy -= 9
    if step.glue or step.first:
        draw_glue(pg, bx + 3, yy - 12, 1.2)
    pg.text(W / 2, 10, step.caption, size=9, ha="center", color="0.15")
    pg.save(pdf)


def felt_page(pdf, ins, parts, n):
    """The light seals: where the felt goes (green, on the body with its
    caps) and the strips to cut, at 1:1."""
    pg = Page()
    pg.step_no(n)
    sc = Scene(REAR_UP)
    sc.add([parts[k] for k in ("body", "cap_cassette", "cap_takeup")], color=GREY, lw=0.3)
    sc.add(ins.felt().values(), color=GREEN, lw=0.9)
    sc.draw(pg, (14, 34, 200, H - 14))
    x, y = 212, H - 34
    pg.text(x, y + 14, "Black felt, 1 mm, self-adhesive  1:1", size=10, weight="bold")
    for strip in ins.felt_strips():
        draw_strip(pg, x, y - strip.width, strip.length, strip.width,
                   f"{strip.count}×   {strip.width:g} × {strip.length:g}", strip.use)
        y -= 22
    pg.text(W / 2, 22, "Each end plate has a shallow recess all round, on the side that faces the back's end. Side and "
            "front strips first: they meet without a gap.", size=9, ha="center", color="0.15")
    pg.text(W / 2, 16, "Then put the cap in and stick the rear strip over plate and cap in one piece. Cut it through "
            "1 mm outside the cap, on both sides.", size=9, ha="center", color="0.15")
    pg.text(W / 2, 10, "The last strip goes in the groove round the take-up's cap. Paint every edge of the caps matt "
            "black: light creeps in along shiny ones.", size=9, ha="center", color="0.15")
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
    pg.ax.add_patch(Polygon([P(x, z) for x, z in L.lip_polygon()], closed=True, fc="#cfe0f7", ec="k", lw=0.7))
    pg.text(*P(cx, cz - 1.5), "135", size=11, ha="center", weight="bold")
    tx, tz = L.takeup_c
    pg.ax.add_patch(Circle(P(tx, tz), m.takeup_core_r * s, fc="0.85", ec="k", lw=0.7))
    pg.badge(*P(tx, tz), NUMBERS["takeup_spool"])
    pg.badge(*P(kx, kz), NUMBERS["capstan_roller"])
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
    """Build the manual, if every part gets in the way its arrow shows."""
    OUT.mkdir(exist_ok=True)
    ins = Insert(Params())
    parts, rods = solids(ins), {r.key: r for r in ins.rods()}
    printed = {name: part for name, part in parts.items() if not rod_of(name)}
    if blocked := blocked_ways(ins, parts):
        raise SystemExit(f"parts that do not get in as shown (mm2 in the way): {blocked}")
    done, order = ["body"], steps(ins)
    with PdfPages(OUT / "saburo_assembly_manual.pdf") as pdf:
        cover_page(pdf, ins, printed)
        parts_page(pdf, ins, ins.printed_parts(), rods.values())        # as printed: the springs flat
        for n, step in enumerate(order, 1):
            step_page(pdf, parts, rods, done, step, n)
            done += step.new
            print(f"  step {n}")
        felt_page(pdf, ins, parts, len(order) + 1)
        film_page(pdf, ins, len(order) + 2)
        finish_page(pdf, ins, printed, len(order) + 3)
    print(f"wrote {OUT / 'saburo_assembly_manual.pdf'}")
    for r in rods.values():
        print(f"  rod {r.key}: Ø{r.d:g} x {r.length:g} mm  ({r.use})")


if __name__ == "__main__":
    main()
