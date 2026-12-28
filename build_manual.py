# SPDX-License-Identifier: GPL-3.0-or-later
#
# Saburo: building instructions in full colour.
# Copyright (C) 2026 Mark Span
"""
Building instructions in full colour, in the way of a construction toy's
booklet -> ``manual/saburo_build_manual.pdf`` (A4, landscape).

It shows the same steps under the same numbers as the black-and-white manual
(``assembly_manual.py``), because both are drawn from ``assembly.py``, but
with hardly a word: every part has a colour of its own (``COLOURS``), what is
new hovers where it comes from in a glowing band, a red arrow shows its way,
and a bottle and blue drops where the glue goes. What is put together
beforehand has its own yellow box.

How a page comes about. The pictures are seconds of work each, so a page
first only plans them (``Leaf.picture``, which gives a ``Shot`` that knows
where every point of the model comes on the page), and draws arrows and
labels over them right away. When all pages are planned, ``main`` has the
pictures taken on all processor cores, and ``Leaf.finish`` puts each one
under its page's drawing.

Usage: ``python build_manual.py`` (about five minutes on four cores), or
``python build_manual.py 60`` for a quick draft with pictures of 60 dots per
inch, to see how the pages are laid out.
"""
from __future__ import annotations

import itertools
import math
import sys
from collections.abc import Callable, Iterable, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from multiprocessing import get_context

import numpy as np
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path as Outline
from matplotlib.patheffects import withStroke
from PIL import Image
from shapely import affinity
from shapely.geometry import LineString, MultiPolygon, Point, Polygon
from shapely.geometry import box as rectangle
from shapely.ops import substring, unary_union

import cadquery as cq

from assembly import NUMBERS, OFF, REAR_UP, Assembly, Step, Vec, part_of, plus, rod_of
from assembly_manual import OUT, H, Page, W
from pictures import Box, Mesh, Piece, Shot, View, rgb, take
from saburo import ADVANCE_TURN, PRINT_COPIES, Felt, Insert, Params, Rod, belt_path, box, felt_on, triangles

# --------------------------------------------------------------------------- #
# Colours
# --------------------------------------------------------------------------- #

# One for each printed part, as far apart as sixteen can be; next to one
# another in the insert, parts differ in lightness as well as in hue. The
# real ones are all printed in matt black.
COLOURS = {
    "body": "#c4cbd1", "idler_roller": "#f47b20", "capstan_roller": "#0b5fb0", "detent_wheel": "#3fa535",
    "capstan_gear": "#f6d30e", "pressure_plate": "#6e7378", "pano_rail": "#f9b233", "bow_spring": "#e8481c",
    "plate_carrier": "#1d4f91", "plate_retainer": "#a4cd39", "takeup_spool": "#d9171d", "knob_advance": "#00a0dc",
    "knob_rewind": "#7b3f98", "rewind_fork": "#e5007d", "cap_cassette": "#d8b47c", "cap_takeup": "#009b8e",
}
STEEL, FELT, PAPER = "#c9ced3", "#3b4046", "#ffffff"
CASSETTE, CASSETTE_ENDS, FILM = "#f3efe2", "#3a3d42", "#9a5b33"
BACK, DOOR = "#5a6067", "#454a50"               # the camera's film back
COVER, PAGE, PANEL, PANEL_EDGE = "#1f7fc9", "#d9e6ef", "#ffffff", "#7f9bad"
TABLE, TABLE_EDGE = "#fdf1bd", "#c9a227"        # the box of what is put together beforehand
INK, FAINT, ARROW, TURN, GLUE, CLICK = "#15181c", "#51606b", "#e2001a", "#1b5fa8", "#0f8fd3", "#ffd800"

# --------------------------------------------------------------------------- #
# Page helpers
# --------------------------------------------------------------------------- #

EDGE = 10.0                 # mm: the page's margin
COLUMN = 88.0               # mm: width of the column at the left with the step's number and its boxes
ROUND = 2.5                 # mm: radius of a box's corners
ICON = (26.0, 21.0)         # mm: room for the picture of a part in a box
ICON_LARGEST = 1.5          # ... and small parts are shown at most this many times life size
DPI = 220.0                 # of the pictures
HALO = [withStroke(linewidth=4, foreground="white")]        # round text that stands in a picture


class Leaf(Page):
    """A page of the booklet: coloured paper, pictures that are taken later,
    and what is drawn over them."""

    def __init__(self, colour: str = PAGE):
        """A blank page."""
        super().__init__()
        self.colour = colour
        self.shots: list[Shot] = []
        self.ax.add_patch(Rectangle((0, 0), W, H, fc=colour, lw=0, zorder=-2))

    def area(self, shape: Polygon | MultiPolygon, colour: str, edge: str = "none", lw: float = 0.0,
             z: float = 6) -> None:
        """Fill an area (page mm)."""
        for part in getattr(shape, "geoms", (shape,)):
            self.ax.add_patch(PathPatch(outline(part), fc=colour, ec=edge, lw=lw, zorder=z))

    def panel(self, at: Box, colour: str = PANEL, edge: str = PANEL_EDGE) -> None:
        """A box with round corners."""
        self.area(rounded(at), colour, edge, 1.1, z=-1)

    def picture(self, pieces: Iterable[Piece], view: View, at: Box, background: str | None = None, **how) -> Shot:
        """Plan a picture in the box ``at`` (``how``: see ``Shot.fit``)."""
        self.shots.append(Shot.fit(pieces, view, at, background or self.colour, **how))
        return self.shots[-1]

    def window(self, pieces: Iterable[Piece], view: View, at: Box, background: str = PANEL, edge: str = PANEL_EDGE,
               **how) -> Shot:
        """A box with round corners that a picture fills."""
        self.area(rounded(at), "none", edge, 1.1, z=3)
        return self.picture(pieces, view, at, background, **how)

    def arrow(self, line: Sequence[tuple[float, float]], width: float = 2.6, colour: str = ARROW) -> None:
        """A fat arrow along the points of ``line``, with a white edge."""
        shape = arrow_shape(line, width)
        self.area(shape.buffer(0.7, join_style="mitre", mitre_limit=2.0), "white", z=6.0)
        self.area(shape, colour, z=6.1)

    def drop(self, x: float, y: float, size: float = 1.7, crossed: bool = False) -> None:
        """A drop of glue on (x, y); ``crossed`` out where none may come."""
        shape = Point(x, y).buffer(size).union(
            Polygon([(x - 0.86 * size, y + 0.5 * size), (x, y + 2.2 * size), (x + 0.86 * size, y + 0.5 * size)]))
        self.area(shape.buffer(0.6), "white", z=6.4)
        self.area(shape, "#9fb4c1" if crossed else GLUE, z=6.5)
        if crossed:
            self.cross(x, y + 0.4 * size, 1.7 * size)

    def cross(self, x: float, y: float, r: float) -> None:
        """A red cross, ``r`` each way from (x, y), over what is not to be done."""
        bars = unary_union([LineString([(x - r, y - k * r), (x + r, y + k * r)]) for k in (-1, 1)])
        self.area(bars.buffer(0.26 * r), "white", z=6.6)
        self.area(bars.buffer(0.15 * r), ARROW, z=6.7)

    def bottle(self, x: float, y: float, lean_deg: float = 48.0) -> None:
        """The bottle of thin glue, its nozzle at (x, y) with a drop, leaning
        over so much from lying to the right."""
        def turned(shape: Polygon) -> Polygon:
            """From lying along +X with the nozzle at the origin to its place."""
            return affinity.translate(affinity.rotate(shape, lean_deg, origin=(0, 0)), x, y)

        nozzle = Polygon([(0.9, 0.25), (4.4, 1.0), (4.4, -1.0), (0.9, -0.25)])
        cap, band = rectangle(4.4, -1.5, 5.6, 1.5), rectangle(7.4, -2.5, 11.8, 2.5)
        body = rectangle(5.6, -2.5, 13.4, 2.5).buffer(-0.8).buffer(0.8)
        self.area(turned(unary_union([nozzle, cap, body])).buffer(0.8), "white", z=6.4)
        for shape, colour in ((body, "#eef4f8"), (band, GLUE), (cap, "#0a5c8a"), (nozzle, "#0a5c8a")):
            self.area(turned(shape), colour, INK, 0.5, z=6.5)
        self.area(Point(x, y).buffer(1.6), "white", z=6.55)
        self.area(Point(x, y).buffer(1.1), GLUE, z=6.6)

    def click(self, x: float, y: float, words: str = "click") -> None:
        """A yellow star with what is to be heard there."""
        turn = np.linspace(0, 2 * math.pi, 29)[:-1]
        reach = np.where(np.arange(28) % 2, 0.74, 1.0)
        wide = 4.2 + 1.25 * len(words)
        star = Polygon(np.stack([x + wide * reach * np.cos(turn), y + 7.6 * reach * np.sin(turn)], axis=1))
        self.area(star.buffer(0.7, join_style="mitre", mitre_limit=2.0), "white", z=6.8)
        self.area(star, CLICK, INK, 0.8, z=6.9)
        self.text(x, y, words, size=13, weight="bold", ha="center", va="center_baseline", z=7.5)

    def frame(self, at: Box, colour: str = INK, lw: float = 1.2) -> None:
        """A line round a box."""
        self.area(rectangle(*at), "none", colour, lw, z=5)

    def label(self, x: float, y: float, text: str, colour: str, r: float = 2.7) -> None:
        """A number or letter in a coloured disc."""
        self.area(Point(x, y).buffer(r), colour, "white", 0.8, z=7)
        self.text(x, y, text, size=7.5, ha="center", va="center_baseline", weight="bold", color=ink_on(colour), z=8)

    def rod(self, x: float, y: float, rod: Rod) -> None:
        """A steel rod at life size, its left end at (x, y), and its length."""
        r = rod.d / 2
        for k, shade in enumerate(("#8c949b", "#aab2b8", "#dfe4e8", "#f7f9fa", "#c3cad0", "#949ca3")):
            self.ax.add_patch(Rectangle((x, y - r + k * rod.d / 6), rod.length, rod.d / 6, fc=shade, lw=0, zorder=4))
        self.ax.add_patch(Rectangle((x, y - r), rod.length, rod.d, fc="none", ec=INK, lw=0.6, zorder=5))
        self.text(x + rod.length / 2, y + r + 1.3, f"{rod.length:g}", size=8, ha="center", weight="bold")

    def strip(self, x: float, y: float, felt: Felt) -> None:
        """A strip of felt at life size, its lower left corner at (x, y), its
        size and how many."""
        self.ax.add_patch(Rectangle((x, y), felt.length, felt.width, fc=FELT, ec=INK, lw=0.6, zorder=4))
        self.text(x + felt.length + 3, y + felt.width / 2, f"{felt.count}x", size=12, weight="bold", va="center")
        self.text(x, y + felt.width + 1.4, f"{felt.width:g} × {felt.length:g}", size=8, weight="bold")

    def progress(self, share: float, number: int) -> None:
        """How far the booklet is, and the page's number."""
        x0, x1 = EDGE, W - EDGE - 14.0
        for end, colour in ((x1, "#ffffff"), (x0 + share * (x1 - x0), "#00a651")):
            if end > x0:
                self.area(LineString([(x0, 6), (end, 6)]).buffer(1.1), colour, z=3)
        self.text(W - EDGE, 4.6, str(number), size=12, ha="right", weight="bold")

    def finish(self, pdf: PdfPages, pictures: Iterable[np.ndarray]) -> None:
        """Put the pictures in, in the order they were planned, and add the
        page to the booklet. With at most 256 colours they take a third of
        the room. All get round corners, which only show in a ``window``."""
        for shot, pixels in zip(self.shots, pictures, strict=True):
            x0, y0, x1, y1 = shot.box
            few = Image.fromarray(pixels).quantize(256).convert("RGB")
            shown = self.ax.imshow(few, extent=(x0, x1, y0, y1), interpolation="none", zorder=0)
            shown.set_clip_path(outline(rounded(shot.box)), self.ax.transData)
        self.ax.set_xlim(0, W)
        self.ax.set_ylim(0, H)
        self.save(pdf)


def luminance(colour: str) -> float:
    """How bright a colour looks, 0 to 1 (WCAG's relative luminance)."""
    red, green, blue = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb(colour).tolist())
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(a: str, b: str) -> float:
    """The contrast of two colours, 1 to 21 (WCAG): small text needs 4.5."""
    low, high = sorted((luminance(a), luminance(b)))
    return (high + 0.05) / (low + 0.05)


def ink_on(colour: str) -> str:
    """Black or white, whichever reads best on ``colour``."""
    return max((INK, "#ffffff"), key=lambda ink: contrast(ink, colour))


def arrow_shape(line: Sequence[tuple[float, float]], width: float) -> Polygon:
    """A fat arrow along the points of ``line``, its tip on the last one."""
    path = LineString(line)
    neck = max(path.length - 2.0 * width, 0.0)
    root, tip = np.array(path.interpolate(neck).coords[0]), np.array(line[-1])
    way = (tip - root) / max(math.dist(tip, root), 1e-9)
    side = 1.25 * width * np.array([-way[1], way[0]])
    head = Polygon([root + side, tip, root - side])
    if not neck:
        return head
    return head.union(substring(path, 0, neck).buffer(width / 2, cap_style="flat", join_style="mitre"))


def outline(shape: Polygon) -> Outline:
    """The outline of an area and of the holes in it, for matplotlib."""
    rings = (shape.exterior, *shape.interiors)
    return Outline.make_compound_path(*(Outline(np.asarray(ring.coords)) for ring in rings))


def rounded(at: Box) -> Polygon:
    """A box with round corners."""
    return rectangle(*at).buffer(-ROUND).buffer(ROUND)


def grid(at: Box, columns: int, rows: int, gap: float = 3.0) -> list[Box]:
    """Equal boxes that fill ``at``, in reading order."""
    x0, y0, x1, y1 = at
    wide, high = (x1 - x0 + gap) / columns, (y1 - y0 + gap) / rows
    return [(x0 + c * wide, y1 - (r + 1) * high + gap, x0 + (c + 1) * wide - gap, y1 - r * high)
            for r in range(rows) for c in range(columns)]


def inside(at: Box, by: float = 2.0) -> Box:
    """The box, ``by`` smaller all round."""
    return (at[0] + by, at[1] + by, at[2] - by, at[3] - by)


def corners(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> list[Vec]:
    """The corners of a box in the model: what a close-up has to show."""
    return list(itertools.product((x0, x1), (y0, y1), (z0, z1)))


def ring(centre: Vec, r: float, start: float, sweep: float) -> list[Vec]:
    """Points on a circle round an axis along Y, over ``sweep`` degrees from
    the angle ``start`` on: seen from the knobs' side with the rear up, 0 is
    at the right, and a positive sweep runs anticlockwise."""
    turn = np.radians(np.linspace(start, start + sweep, 40))
    return [(centre[0] + r * math.cos(a), centre[1], centre[2] + r * math.sin(a)) for a in turn.tolist()]


# --------------------------------------------------------------------------- #
# What the pictures show
# --------------------------------------------------------------------------- #

ICON_VIEWS = {              # the parts that show best from elsewhere than ``REAR_UP``
    "rewind_fork": View((0.55, 0.85, 0.6)),
    "idler_roller": View((0.6, -0.8, 0.5)),
}


def mesh(solid: cq.Workplane, tol: float = 0.02) -> Mesh:
    """A solid's skin, for pictures."""
    return Mesh.of(triangles(solid.val(), tol))


def drill(d: float, x: float, z: float, tip: float, towards: int) -> cq.Workplane:
    """A twist drill that lies along Y, its tip at y = ``tip``, pointing to
    +Y or -Y (``towards``)."""
    r, length = d / 2, 9 * d + 12
    blank = cq.Workplane("XZ").polyline([(0, 0), (r, 0.6 * r), (r, length), (0, length)]).close().revolve(
        360, (0, 0, 0), (0, 1, 0))
    flutes = cq.Workplane("XY").pushPoints([(1.05 * r, 0), (-1.05 * r, 0)]).circle(0.62 * r).twistExtrude(
        0.62 * length, 360 * 0.62 * length / (6 * d))
    return blank.cut(flutes).rotate((0, 0, 0), (1, 0, 0), 90 * towards).translate((x, tip, z))


def film_mesh(ins: Insert, line: Sequence[tuple[float, float]], hole_at: float, y0: float) -> Mesh:
    """Film along a line of (x, z) points, with its two rows of perforations:
    one of them ``hole_at`` mm along the line. Only what lies above
    ``y0``."""
    f, hole = ins.p.film, 2.0                               # mm: a perforation's size the way the film runs (KS)
    points, first = np.array(line), hole_at - hole / 2
    run = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
    pitches = np.arange(first % f.perf_pitch - f.perf_pitch, run[-1], f.perf_pitch)
    steps = (*np.linspace(0, hole, 3), *np.linspace(hole, f.perf_pitch, 4)[1:-1])
    cuts = np.concatenate([[0.0, run[-1]], *(pitches + step for step in steps)])
    cuts = np.unique(np.round(cuts[(cuts >= 0) & (cuts <= run[-1])], 6))
    where = np.stack([np.interp(cuts, run, points[:, k]) for k in (0, 1)], axis=1)
    rows = [side * (f.perf_row_y + k * f.perf_h / 2) for side, k in ((-1, 1), (-1, -1), (1, -1), (1, 1))]
    across = np.maximum([-f.width / 2, *rows, f.width / 2], y0)
    out = []
    for (a, b), (p, q) in zip(itertools.pairwise(cuts), itertools.pairwise(where), strict=True):
        in_hole = ((a + b) / 2 - first) % f.perf_pitch < hole
        for k, (y1, y2) in enumerate(itertools.pairwise(across)):
            if y2 > y1 and not (in_hole and k in (1, 3)):
                c = [(p[0], y1, p[1]), (q[0], y1, q[1]), (q[0], y2, q[1]), (p[0], y2, p[1])]
                out += [(c[0], c[1], c[2]), (c[0], c[2], c[3])]
    return Mesh.of(np.array(out))


class Kit:
    """All that the pictures show, as coloured pieces: the insert, and what
    goes with it."""

    def __init__(self, assembly: Assembly):
        """Every part and rod in its place, in its colour."""
        self.assembly = assembly
        self.ins: Insert = assembly.ins
        self.rods = {rod.key: rod for rod in self.ins.rods()}
        self._meshes = {name: Mesh.of(skin) for name, skin in assembly.skins.items()}
        self._felt = {name: mesh(piece) for name, piece in self.ins.felt().items()}
        self.printed = {name: mesh(part) for name, part in self.ins.printed_parts().items()}

    @staticmethod
    def paint(name: str, skin: Mesh, new: bool = False) -> Piece:
        """A piece in the colour of the part or rod ``name``."""
        steel = rod_of(name) is not None
        return Piece(skin, STEEL if steel else COLOURS[part_of(name)], new, metal=steel)

    def put(self, names: Iterable[str], by: Vec = (0.0, 0.0, 0.0), new: bool = False) -> list[Piece]:
        """Parts and rods in their place, or ``by`` beside it."""
        return [self.paint(name, self._meshes[name].moved(by), new) for name in names]

    def sealed(self, names: Iterable[str], by: Vec = (0.0, 0.0, 0.0), new: bool = False) -> list[Piece]:
        """The same, and the felt on them: once it is on, it stays."""
        names = list(names)
        return self.put(names, by, new) + [Piece(skin.moved(by), FELT, new)
                                           for name in names for skin in felt_on(name, self._felt).values()]

    def without(self, *names: str) -> list[str]:
        """Every part and rod but these."""
        return [name for name in self.assembly.parts if name not in names]

    def hovering(self, step: Step) -> list[Piece]:
        """What a step brings, where it hovers."""
        return [self.paint(name, mesh(part), new=True) for name, part in self.assembly.exploded(step).items()]

    def cut(self, names: Iterable[str], keep: cq.Workplane) -> list[Piece]:
        """What parts and rods have in the block ``keep``: a look inside."""
        return [self.paint(name, mesh(solid)) for name in names
                if (solid := self.assembly.parts[name].intersect(keep)).solids().size()]

    def cassette(self, by: Vec = (0.0, 0.0, 0.0), new: bool = False, keep: cq.Workplane | None = None) -> list[Piece]:
        """The largest 135 cassette, its shell between two dark ends."""
        size, rim = self.ins.L.cassette(), 1.4
        whole = self.ins.dummy_cassette()
        shell = box(-90, 90, size.flat_end_y + rim, size.long_end_y - rim, -90, 90)
        parts = ((whole.intersect(shell), CASSETTE), (whole.cut(shell), CASSETTE_ENDS))
        return [Piece(mesh(part.intersect(keep) if keep else part).moved(by), colour, new) for part, colour in parts]

    def film_line(self, turns: float = 0.0, off_teeth: bool = False) -> list[tuple[float, float]]:
        """The film's line from the cassette's mouth to the take-up, as (x, z)
        points, and ``turns`` more round that. ``off_teeth``: held outside the
        sprocket's teeth."""
        L = self.ins.L
        line = L.film_path(sprocket_r=L.sprocket_tip_r if off_teeth else None)[0]
        (tx, tz), (x, z) = L.takeup_c, line[-1]
        start, r = math.atan2(z - tz, x - tx), math.hypot(x - tx, z - tz)
        for turn in np.linspace(0, turns, round(48 * turns) + 1)[1:].tolist():
            a, out = start + ADVANCE_TURN * 2 * math.pi * turn, r + turn * self.ins.p.film.thickness
            line.append((tx + out * math.cos(a), tz + out * math.sin(a)))
        return line

    def tongue_line(self) -> list[tuple[float, float]]:
        """The same, off the teeth, with the film's end in the take-up's
        slot."""
        L, m, t2 = self.ins.L, self.ins.p.mech, self.ins.p.film.thickness / 2
        (tx, tz), (rx, _), r = L.takeup_c, L.roller_c, m.roller_r + t2
        gate = [(x, z) for x, z in self.film_line(off_teeth=True) if x > rx + r]
        slot, deep = tx + m.leader_slot_offset, math.sqrt(m.takeup_core_r ** 2 - m.leader_slot_offset ** 2)
        ends = [((slot, tz + share * deep), 0.0, 1) for share in (-1.0, 0.6)]
        return gate[:-1] + belt_path([(gate[-1], 0.0, 1), (L.roller_c, r, -1), *ends], 24, 1)[0]

    def film(self, line: Sequence[tuple[float, float]], length: float = math.inf, by: Vec = (0.0, 0.0, 0.0),
             new: bool = False, y0: float = -90.0) -> Piece:
        """The first ``length`` mm of film along ``line``, above ``y0``. Where
        it wraps the sprocket, a perforation lies over the lowest tooth on
        the cassette's side."""
        (kx, kz), r, path = self.ins.L.capstan_c, self.ins.L.sprocket_rp, LineString(line)
        hole_at = path.project(Point(kx + r * math.sqrt(0.5), kz - r * math.sqrt(0.5)))
        part = line if length > path.length else substring(path, 0, length).coords
        return Piece(film_mesh(self.ins, part, hole_at, y0).moved(by), FILM, new)

    def back(self, open_deg: float) -> list[Piece]:
        """The camera's film back without its own insert, the door ``open_deg``
        open: what the model knows of it, not its looks."""
        ins = self.ins
        y, z = ins.hinge_axis
        frame, whole = ins.dummy_frame(least=True), ins.dummy_shell(least=True)
        door = whole.cut(frame)
        return [Piece(mesh(frame.intersect(box(-90, 90, -40, 41, -9, 60))), BACK)] + [
            Piece(mesh(solid.rotate((0, y, z), (1, y, z), -ins.p.shell.hinge_side * open_deg)), colour, metal=steel)
            for solid, colour, steel in ((door, DOOR, False), (ins.dummy_door_springs(), STEEL, True))]


# --------------------------------------------------------------------------- #
# Before the first step
# --------------------------------------------------------------------------- #


def cover_page(kit: Kit) -> Leaf:
    """The insert as it will be, and what it takes."""
    leaf = Leaf(COVER)
    beside = (-38.0, -74.0, -14.0)
    leaf.picture([*kit.put(kit.without()), *kit.cassette(by=beside), kit.film(kit.film_line(), 30.0, beside)],
                 View((0.5, -0.8, 0.85)), (72, 6, W - 6, H - 22))
    leaf.text(16, H - 36, "SABURŌ", size=56, weight="bold", color="white")
    leaf.text(16, H - 58, "三郎", size=36, weight="bold", color="white")
    leaf.text(16, H - 71, "35 mm insert for the\nBronica ETR E220 film back", size=13, color="white", va="top")
    copies = sum(PRINT_COPIES.get(name, (1, ""))[0] for name in NUMBERS)
    felts = sum(felt.count for felt in kit.ins.felt_strips())
    for k, (count, what) in enumerate(((copies, "printed parts"), (len(kit.rods), "steel rods"),
                                       (felts, "pieces of felt"))):
        y = 46 - 13 * k
        leaf.area(Point(23, y).buffer(5.4), "white", z=3)
        leaf.text(23, y, str(count), size=14, weight="bold", ha="center", va="center_baseline", color=COVER)
        leaf.text(31, y, what, size=12, va="center_baseline", color="white")
    return leaf


def strip_list(leaf: Leaf, at: Box, strips: Sequence[Felt]) -> None:
    """The strips of felt to cut, at life size, spread evenly over a box from
    its top down."""
    apart = (at[3] - at[1]) / len(strips)
    for k, felt in enumerate(strips):
        leaf.strip(at[0], at[3] - 5.0 - apart * k - felt.width, felt)


def print_page(kit: Kit) -> Leaf:
    """Every printed part, as it comes off the printer, with its number, its
    file and how many."""
    leaf = Leaf()
    leaf.text(EDGE, H - 23, "Print", size=34, weight="bold")
    boxes = grid((EDGE, 14, W - EDGE, H - 31), 6, 3)
    for at, name in zip(boxes, NUMBERS, strict=False):
        leaf.panel(at)
        leaf.picture([kit.paint(name, kit.printed[name])], ICON_VIEWS.get(name, REAR_UP),
                     (at[0] + 2, at[1] + 12, at[2] - 2, at[3] - 2), PANEL, margin=1.0, largest=ICON_LARGEST)
        leaf.text(at[0] + 3.5, at[1] + 5.6, f"{PRINT_COPIES.get(name, (1, ''))[0]}x", size=13, weight="bold")
        leaf.text(at[0] + 3.5, at[1] + 2.2, f"{name}.stl", size=6.5, color=FAINT)
        leaf.label(at[2] - 6, at[1] + 6.5, str(NUMBERS[name]), COLOURS[name], r=3.4)
    x, y = boxes[len(NUMBERS)][0] + 2, boxes[len(NUMBERS)][3] - 5
    for k, line in enumerate((
            "All of it in matt black: here the colours\nonly tell the parts apart.",
            "In out/stl, one file each, or all together\nin out/saburo_plate.stl. README.md says\nhow. "
            "First of all fit_gauge.stl: the back's\ndoor has to shut over it.",
            "The words to every step are in the other\nmanual, under the same number:\n"
            "saburo_assembly_manual.pdf.")):
        leaf.text(x, y - (0, 12, 31)[k], line, size=8.5, va="top")
    return leaf


def cut_page(kit: Kit) -> Leaf:
    """What is cut to length, at life size, and the tools."""
    leaf = Leaf()
    leaf.text(EDGE, H - 23, "Cut", size=34, weight="bold")
    leaf.text(W - EDGE, H - 21, "1:1", size=22, weight="bold", ha="right")
    left, right = grid((EDGE, 62, W - EDGE, H - 31), 2, 1)
    for at in (left, right):
        leaf.panel(at)
    for k, rod in enumerate(kit.rods.values()):
        y = left[3] - 16 - 20 * k
        leaf.label(left[0] + 10, y, rod.key, STEEL, r=3.4)
        leaf.rod(left[0] + 20, y, rod)
        leaf.text(left[0] + 92, y, f"Ø{rod.d:g} steel", size=10, va="center")
    strip_list(leaf, (right[0] + 12, right[1] + 12, right[2], right[3] - 6), kit.ins.felt_strips())
    leaf.text(right[0] + 12, right[1] + 7, f"felt, {kit.ins.p.mech.felt_t:g} mm, black, self-adhesive", size=10)
    # the tools, and a line to check the printer with
    tools = (EDGE, 14, W - EDGE, 59)
    leaf.panel(tools)
    m = kit.ins.p.mech
    for k, d in enumerate((m.shaft_ream_d, m.axle_d)):
        at = (EDGE + 4, 38 - 21 * k, EDGE + 66, 57 - 21 * k)
        leaf.picture([Piece(mesh(drill(d, 0, 0, 0, 1)), STEEL, metal=True)], View((0.9, -0.35, 0.5)), at, PANEL,
                     largest=1.0)
        leaf.text(at[2] + 2, (at[1] + at[3]) / 2, f"Ø{d:g}", size=13, weight="bold", va="center")
    leaf.bottle(EDGE + 96, 24, 70)
    leaf.text(EDGE + 108, 34, "thin superglue", size=10)
    leaf.text(EDGE + 150, 52, "fine saw, file, sharp knife, ruler,\nmatt black paint, small brush", size=10, va="top",
              linespacing=1.6)
    x, y = EDGE + 150, 24
    leaf.ax.plot([x, x + 100], [y, y], color=INK, lw=1.4)
    for k in range(11):
        leaf.ax.plot([x + 10 * k] * 2, [y, y + (4 if k % 5 else 6)], color=INK, lw=1.0)
    leaf.text(x + 50, y - 5.5, "100 mm if the page is printed at full size", size=9, ha="center")
    return leaf


@dataclass(frozen=True)
class Hole:
    """A hole along Y to drill out, on its axis from where the drill goes in
    to its end."""

    d: float                    # of the drill
    x: float
    z: float
    y0: float
    y1: float


def drilling(leaf: Leaf, at: Box, pieces: Iterable[Piece], holes: Iterable[Hole], view: View,
             off: float = 12.0) -> None:
    """A panel with parts, and before each hole a drill, ``off`` mm away; a
    dashed line shows how far it goes in."""
    drills = []
    for hole in holes:
        way = 1 if hole.y1 > hole.y0 else -1
        drills.append(Piece(mesh(drill(hole.d, hole.x, hole.z, hole.y0 - way * off, way)), STEEL, metal=True))
    shot = leaf.window([*pieces, *drills], view, at, margin=5.0)
    for hole in holes:
        way = 1 if hole.y1 > hole.y0 else -1
        start, mouth, end = (shot.on_page((hole.x, y, hole.z)) for y in (hole.y0 - way * (off - OFF), hole.y0, hole.y1))
        leaf.ax.plot(*zip(mouth, end, strict=True), color=ARROW, lw=1.3, ls=(0, (3, 2)), zorder=5.9)
        leaf.arrow([start, mouth], width=2.0)
    small = min(hole.d for hole in holes)
    leaf.area(Point(at[0] + 9, at[3] - 9).buffer(6.4), INK, z=7)
    leaf.text(at[0] + 9, at[3] - 9, f"{small:g}", size=13, weight="bold", ha="center", va="center_baseline",
              color="white", z=8)


def drill_page(kit: Kit) -> Leaf:
    """The holes that turn or take a rod are drilled out before anything goes
    together."""
    leaf = Leaf()
    L, m = kit.ins.L, kit.ins.p.mech
    (tx, tz), (cx, cz), (rx, rz), (kx, kz), (dx, dz) = L.takeup_c, L.cassette_c, L.roller_c, L.capstan_c, L.detent_c
    big, small = m.shaft_ream_d, m.axle_d
    leaf.text(EDGE, H - 23, "Drill", size=34, weight="bold")
    boxes = grid((EDGE, 14, W - EDGE, H - 31), 3, 2)
    lens_up = kit.assembly.steps[0].view
    # for the knobs' shafts
    drilling(leaf, boxes[0], kit.put(["body"]), [Hole(big, tx, tz, L.boss_y1, L.takeup_wall_y + m.takeup_bearing),
                                                 Hole(big, cx, cz, L.boss_y1, L.fork_room_y)], REAR_UP, off=20)
    drilling(leaf, boxes[1], kit.put(["takeup_spool"]), [Hole(big, tx, tz, -m.takeup_half_len, m.takeup_half_len)],
             REAR_UP)
    drilling(leaf, boxes[2], kit.put(["rewind_fork"]), [Hole(big, cx, cz, *L.fork_y[:2])], REAR_UP)
    near = (-44.0, 0.0, 0.0)                                                # the knobs, nearer to one another
    drilling(leaf, boxes[3], [*kit.put(["knob_advance"]), *kit.put(["knob_rewind"], by=near)],
             [Hole(big, x, z, L.knob_y0, L.knob_socket_y) for x, z in ((tx, tz), (cx + near[0], cz))],
             View((0.5, 0.75, 0.6)))
    # for the axles
    drilling(leaf, boxes[4], kit.put(["body"]), [Hole(small, rx, rz, L.bracket_y1, -L.bracket_y1),
                                                 Hole(small, kx, kz, L.bracket_y1, L.bracket_y0)], lens_up, off=16)
    aside = (-dx, 0.0, 0.0)                                                 # the wheel, clear of the sprocket
    drilling(leaf, boxes[5], [*kit.put(["idler_roller", "capstan_roller"]), *kit.put(["detent_wheel"], by=aside)],
             [Hole(small, rx, rz, L.bracket_y0, -L.bracket_y0), Hole(small, kx, kz, L.bracket_y0, -L.capstan_bore_y),
              Hole(small, 0.0, dz, -L.gear_y0, -L.wheel_y1)], lens_up)
    return leaf


# --------------------------------------------------------------------------- #
# The steps
# --------------------------------------------------------------------------- #

CLOSE = 50.0                # mm: a step whose new parts and their ways are smaller than this gets a close-up
CLOSE_ROUND = 24.0          # mm on the page: how much of what is round them it shows
AFTER = 54.0                # mm: height of the boxes in the left column
RIGHT = (EDGE + COLUMN + 5.0, 12.0, W - EDGE, H - 8.0)      # the page beside that column


def step_number(leaf: Leaf, n: int) -> None:
    """The step's number, at the top left."""
    leaf.text(EDGE, H - 27, str(n), size=52, weight="bold")


def small_number(leaf: Leaf, at: Box, n: int) -> None:
    """The number of one picture of a step, at the top left of its box."""
    leaf.text(at[0] + 4, at[3] - 9, str(n), size=20, weight="bold", path_effects=HALO)


def icon(leaf: Leaf, kit: Kit, name: str, x: float, y: float, count: int) -> None:
    """A part as printed, with its number and how many; lower left corner at
    (x, y)."""
    at = (x, y + 5.5, x + ICON[0], y + 5.5 + ICON[1])
    leaf.picture([kit.paint(name, kit.printed[name])], ICON_VIEWS.get(name, REAR_UP), at, PANEL, margin=1.0,
                 largest=ICON_LARGEST)
    leaf.text(x + 3, y + 1.5, f"{count}x", size=12, weight="bold")
    leaf.label(x + ICON[0] - 5, y + 3.2, str(NUMBERS[name]), COLOURS[name])


def parts_box(leaf: Leaf, kit: Kit, needs: dict[str, int], top: float) -> Box:
    """What a step needs, at the left under ``top``: pictures of the parts,
    and the rods at life size. Returns the box."""
    printed, rods = [k for k in needs if not rod_of(k)], [kit.rods[rod_of(k)] for k in needs if rod_of(k)]
    columns = min(len(printed), int((COLUMN - 4) // (ICON[0] + 1)))
    rows, pitch = math.ceil(len(printed) / columns), ICON[1] + 8.5
    wide = max(columns * (ICON[0] + 1) + 5, *(rod.length + 18 for rod in rods), 34.0)
    at = (EDGE, top - 4 - rows * pitch - len(rods) * 11, EDGE + wide, top)
    leaf.panel(at)
    for k, name in enumerate(printed):
        icon(leaf, kit, name, EDGE + 3 + k % columns * (ICON[0] + 1), top - 2 - (k // columns + 1) * pitch, needs[name])
    for k, rod in enumerate(rods):
        y = at[1] + 5 + 11 * (len(rods) - 1 - k)
        leaf.label(EDGE + 7, y, rod.key, STEEL)
        leaf.rod(EDGE + 13, y, rod)
    return at


def glue_marks(leaf: Leaf, shot: Shot, step: Step, arrows: list[LineString]) -> None:
    """The bottle at the first place that a step's glue goes to, leaning away
    from the ``arrows``, drops at the others, and crossed-out ones where none
    may come."""
    def places(where: dict[str, tuple[Vec, ...]]) -> list[tuple[float, float]]:
        """On the page, on the parts where they hover."""
        return [shot.on_page(plus(point, step.start(name) if name in step.new else (0.0, 0.0, 0.0)))
                for name, points in where.items() for point in points]

    for k, (x, y) in enumerate(sorted(places(step.glue), key=lambda at: -at[0] - at[1])):
        if k:
            leaf.drop(x, y)
            continue

        def room(lean: float, x: float = x, y: float = y) -> float:
            """How far the bottle's far end stays off the nearest arrow."""
            a = math.radians(lean)
            end = Point(x + 11 * math.cos(a), y + 11 * math.sin(a))
            return min((line.distance(end) for line in arrows), default=0.0)

        leaf.bottle(x, y, max((48, 132, 75, 105), key=room))
    for at in places(step.dry):
        leaf.drop(*at, crossed=True)


def scene(leaf: Leaf, kit: Kit, step: Step, there: list[str], view: View, at: Box, background: str,
          edge: str = "none", glue: bool = True, **how) -> Shot:
    """The picture of a step: what is ``there``, what is new where it hovers,
    the arrows and the glue."""
    arrows = kit.assembly.arrows(step, there)
    shot = leaf.window([*kit.put(there), *kit.hovering(step)], view, at, background, edge,
                       also=itertools.chain(*arrows), **how)
    lines = [[shot.on_page(point) for point in line] for line in arrows]
    for line in lines:
        leaf.arrow(line)
    if glue:
        glue_marks(leaf, shot, step, [LineString(line) for line in lines])
    return shot


def close_up(kit: Kit, step: Step) -> np.ndarray:
    """The points that a step's picture has to show if its new parts are
    small: those of the parts, where they hover and in their place. None for
    the other steps, which show the whole insert."""
    held = [triangles(part.val(), 0.1) for part in kit.assembly.exploded(step).values()]
    points = np.concatenate([*held, *(kit.assembly.skins[name] for name in step.new)]).reshape(-1, 3)
    return points if np.ptp(points, axis=0).max() < CLOSE else points[:0]


def turn_over(leaf: Leaf, x: float, y: float, r: float = 7.0) -> None:
    """The sign that the insert is turned over: two arrows chasing each other
    round (x, y)."""
    leaf.area(rounded((x - 1.7 * r, y - 1.7 * r, x + 1.7 * r, y + 1.7 * r)), PANEL, PANEL_EDGE, 1.1, z=5)
    for start in (15, 195):
        turn = np.radians(np.linspace(start, start + 135, 30))
        leaf.arrow(list(zip(x + r * np.cos(turn), y + r * np.sin(turn), strict=True)), width=2.4, colour=TURN)


SHAFT_UP = View((0.22, -0.25, 1.0), up=(-1, 0, 0))      # onto a knob's shaft from the rear, the knob at the left


def spool_glued(leaf: Leaf, kit: Kit, at: Box) -> None:
    """The take-up and its shaft cut open, ready for the glue: two sheets of
    paper between knob and body set the play."""
    ins, L = kit.ins, kit.ins.L
    x, z = L.takeup_c
    paper = box(x - 4, x + 14, L.knob_y0, L.boss_y1, z - 5, z + 12)
    shot = leaf.window([*kit.cut(["body", "takeup_spool"], box(-90, 90, -90, 90, -90, z)),
                        *kit.put(["rod_D", "knob_advance"]), Piece(mesh(paper), PAPER, new=True)], SHAFT_UP, at,
                       focus=corners(x - 13, x + 12, L.knob_y0 - 8, L.takeup_wall_y + 5, z, z), margin=5.0)
    leaf.bottle(*shot.on_page((x - ins.p.mech.takeup_core_r, 0, z)), 62)
    tip = shot.on_page((x + 14, L.knob_y0, z + 6))
    leaf.ax.plot([tip[0], tip[0] + 5], [tip[1], at[1] + 7], color=INK, lw=0.8, zorder=6)
    leaf.text(tip[0] + 6, at[1] + 5.2, "2 sheets of paper", size=9, weight="bold", path_effects=HALO)


def fork_glued(leaf: Leaf, kit: Kit, at: Box) -> None:
    """The rewind knob's shaft cut free, ready for the glue: the fork sits
    on it as far as the bottom of its slot."""
    L = kit.ins.L
    x, z = L.cassette_c
    shot = leaf.window([*kit.cut(["body"], box(-90, 90, -90, 90, -90, z)),
                        *kit.put(["rod_E", "knob_rewind", "rewind_fork"])], SHAFT_UP, at,
                       focus=corners(x - 10, x + 10, L.knob_y0 - 8, 8, z, z), margin=4.0)
    leaf.bottle(*shot.on_page((x, L.fork_y[1], z)), 48)


def between_walls(leaf: Leaf, kit: Kit, at: Box, unit: dict[str, cq.Workplane]) -> Shot:
    """The ``unit`` that hangs on the carrier, in its place or on its way
    there, between the side walls: a slice across the insert, half the carrier
    and as much beside it, seen from the cassette's end with the lens side
    up. So the hinge side is at the left."""
    ins, m, x = kit.ins, kit.ins.p.mech, kit.ins.p.shell.rails_x
    slab = box(x - 2 * m.carrier_half_x, x, -90, 90, -90, 90)
    walls = [ins.carrier_wall_y(side) + side * 2 * m.wall for side in (-1, 1)]
    new = [kit.paint(name, mesh(part.intersect(slab)), new=True) for name, part in unit.items()]
    return leaf.window([*kit.cut(["body"], slab), *new], View((1.0, 0.0, -0.1), up=(0, 0, -1)), at,
                       focus=corners(x, x, *walls, -10, ins.carrier_z1 + 11), margin=2.0)


def carrier_hooked(leaf: Leaf, kit: Kit, at: Box) -> None:
    """The carrier's nose on the hinge side is in the window there; now a
    push on its other end, beside the plate."""
    [move] = [move for step in kit.assembly.steps for move in step.moves if "plate_carrier" in move.names]
    held = {name: move.tilted(kit.assembly.parts[name]).translate(move.way[-1]) for name in move.names}
    shot = between_walls(leaf, kit, at, held)
    y, z = kit.ins.carrier_wall_y(kit.ins.L.gear_side) + 3.5, held["plate_carrier"].val().BoundingBox().zmin
    leaf.arrow([shot.on_page((kit.ins.p.shell.rails_x, y, z - off)) for off in (8.5, 0.5)])


def carrier_clicked(leaf: Leaf, kit: Kit, at: Box) -> None:
    """Both noses are in their windows: that other one clicked in."""
    [names] = [move.names for step in kit.assembly.steps for move in step.moves if "plate_carrier" in move.names]
    shot = between_walls(leaf, kit, at, {name: kit.assembly.parts[name] for name in names})
    x, y = shot.on_page((kit.ins.p.shell.rails_x, kit.ins.carrier_wall_y(kit.ins.L.gear_side), kit.ins.carrier_z1))
    leaf.click(x - 15, y - 8.5)


STILL_TO_DO: dict[str, tuple[Callable[[Leaf, Kit, Box], None], ...]] = {      # by the part that a step brings
    "plate_carrier": (carrier_hooked, carrier_clicked), "takeup_spool": (spool_glued,), "rewind_fork": (fork_glued,)}


def step_pages(kit: Kit, n: int, step: Step, there: list[str], turned: bool) -> list[Leaf]:
    """Step ``n``: at the left its number, what it needs, what is put
    together beforehand and what is still to do afterwards; at the right the
    insert with what is new. A unit of many parts gets a page of its own
    first. The pictures of a step that takes more than one are numbered.
    ``turned``: the insert has been turned over since the last step."""
    leaves = [Leaf()]
    step_number(leaves[0], n)
    if turned:
        turn_over(leaves[0], EDGE + COLUMN - 12, H - 20)
    parts = parts_box(leaves[0], kit, step.needs, H - 36)
    left, low = parts[2] + 5, parts[1] - 4
    boxes = [(EDGE, low - AFTER, EDGE + COLUMN, low)]
    if len(step.first) > 1:                                     # two by two on this page; the insert on the next
        boxes = grid(RIGHT, 2, 2)
        leaves.append(Leaf())
        step_number(leaves[1], n)
        left, low = EDGE, H - 36                                # nothing in that one's left column yet
    elif step.first:
        left, low = RIGHT[0], low - AFTER - 3
    on_table: list[str] = []
    for k, (sub, at) in enumerate(zip(step.first, boxes, strict=False), 1):
        scene(leaves[0], kit, sub, on_table, REAR_UP, at, TABLE, TABLE_EDGE, margin=4.0)
        small_number(leaves[0], at, k)
        on_table += sub.new
    leaf = leaves[-1]
    after = next((STILL_TO_DO[name] for name in step.new if name in STILL_TO_DO), ())
    if after:
        left, k = RIGHT[0], len(step.first) + 1
        leaf.text(left, H - 17, str(k), size=20, weight="bold")
        for draw in after:
            k, at, low = k + 1, (EDGE, low - AFTER, EDGE + COLUMN, low), low - AFTER - 3
            draw(leaf, kit, at)
            small_number(leaf, at, k)
    if len(near := close_up(kit, step.whole)):
        shot = scene(leaf, kit, step.whole, there, step.view, RIGHT, PANEL, PANEL_EDGE, focus=near, margin=CLOSE_ROUND)
        whole = leaf.picture(kit.put(there), step.view, (EDGE, low - AFTER, EDGE + COLUMN, low))
        leaf.frame(whole.window(shot), ARROW, 1.6)              # where in the insert that is
    else:
        scene(leaf, kit, step.whole, there, step.view, (left, *RIGHT[1:]), PAGE, glue=not after)
    return leaves


# --------------------------------------------------------------------------- #
# Felt, film, and into the camera's back
# --------------------------------------------------------------------------- #


def knife(leaf: Leaf, x: float, y: float) -> None:
    """A knife with its point at (x, y)."""
    def turned(shape: Polygon) -> Polygon:
        """From lying along +X with its point at the origin to its place."""
        return affinity.translate(affinity.rotate(shape, 62, origin=(0, 0)), x, y)

    blade = Polygon([(0, 0), (6.0, 1.7), (7.5, 1.7), (7.5, -0.5), (1.3, -0.5)])
    grip = rectangle(7.5, -1.3, 19, 2.1).buffer(-0.7).buffer(0.7)
    leaf.area(turned(unary_union([blade, grip])).buffer(0.7), "white", z=6.4)
    leaf.area(turned(blade), "#dfe5ea", INK, 0.6, z=6.5)
    leaf.area(turned(grip), ARROW, INK, 0.6, z=6.5)


def brush(leaf: Leaf, x: float, y: float) -> None:
    """A brush with black paint, its tip at (x, y)."""
    def turned(shape: Polygon) -> Polygon:
        """From lying along +X with its tip at the origin to its place."""
        return affinity.translate(affinity.rotate(shape, 48, origin=(0, 0)), x, y)

    hair = Polygon([(0, 0), (3, 1.5), (7, 1.7), (7, -1.7), (3, -1.5)])
    collar, grip = rectangle(7, -1.9, 11, 1.9), Polygon([(11, 1.5), (26, 0.8), (26, -0.8), (11, -1.5)])
    leaf.area(turned(unary_union([hair, collar, grip])).buffer(0.7), "white", z=6.4)
    for shape, colour in ((hair, INK), (collar, STEEL), (grip, "#c98d4e")):
        leaf.area(turned(shape), colour, INK, 0.6, z=6.5)


def felt_page(kit: Kit, n: int) -> Leaf:
    """The light seals. First the caps' edges get their paint, and so do the
    steps in the body that they lie on. Then there is a picture for every line
    of the cutting list, in the order in which the pieces go on, with their
    size and how often it is to be done; what goes on at both ends is shown at
    the take-up's. The strip at the rear goes over body and cap in one piece
    and is cut once, along the cap: from then on the cap takes its own piece
    along."""
    leaf = Leaf()
    step_number(leaf, n)
    ins, L, m, strips = kit.ins, kit.ins.L, kit.ins.p.mech, kit.ins.felt_strips()
    leaf.panel((EDGE, 55.0, EDGE + COLUMN, H - 36))
    strip_list(leaf, (EDGE + 5, 55.0, EDGE + COLUMN, H - 41), strips)
    boxes = grid(RIGHT, 3, 3)

    def strip(solid: cq.Workplane, by: Vec = (0.0, 0.0, 0.0)) -> Piece:
        """Strips in their place, or new ``by`` beside it."""
        return Piece(mesh(solid).moved(by), FELT, new=any(by))

    def times(k: int, count: int) -> None:
        """How often the k-th picture is to be done."""
        leaf.text(boxes[k][2] - 4, boxes[k][3] - 9, f"{count}x", size=16, weight="bold", ha="right", path_effects=HALO)

    def words(k: int, text: str, up: float = 3.5, right: bool = False) -> None:
        """A few words at the bottom of the k-th picture, ``up`` from its edge."""
        leaf.text(boxes[k][2] - 4 if right else boxes[k][0] + 5, boxes[k][1] + up, text, size=9, weight="bold",
                  ha="right" if right else "left", path_effects=HALO)

    def shown(k: int, pieces: list[Piece], view: View, focus: Iterable[Vec] = (), places: Sequence[Vec] = (),
              off: Vec = (0.0, 0.0, 0.0), felt: Felt | None = None, **how) -> Shot:
        """The k-th picture, an arrow to each of ``places`` from ``off``, where
        a piece of ``felt`` goes."""
        shot = leaf.window(pieces, view, boxes[k], focus=focus, **how)
        small_number(leaf, boxes[k], k + 1)
        for place in places:
            leaf.arrow([shot.on_page(plus(place, off, share)) for share in (0.9, 0.1)])
        if felt:
            times(k, felt.count // len(places))
            words(k, f"{felt.width:g} × {felt.length:g}", right=True)
        return shot

    end, caps, up = kit.without("cap_cassette", "cap_takeup"), ["cap_cassette", "cap_takeup"], (0.0, 0.0, 16.0)
    x, top, y_mid, half = L.seal_x, L.rear_z, sum(L.seal_y) / 2, m.seal_wide_w / 2
    # the paint: on a cap, which lies on its rear face as it was printed, and below it in the body, where that cap goes
    leaf.panel(boxes[0])
    small_number(leaf, boxes[0], 1)
    rim, (x0, y0, x1, y1) = ins.paint_zone(+1), boxes[0]
    between = y0 + 35                                       # mm on the page: the cap above it, the body below
    lid = kit.assembly.parts["cap_cassette"]
    opening = kit.assembly.parts["body"].intersect(box(36, 90, -90, 90, -90, 90))
    for name, part, view, at in (
            ("cap_cassette", lid, View((0.75, -0.6, -0.6), up=(0, 0, -1)), (x0 + 10, between, x1 - 17, y1 - 2)),
            ("body", opening, View((-0.3, -0.35, 1.0)), (x0 + 2, y0 + 7, x1 - 6, between))):
        shot = leaf.picture([kit.paint(name, mesh(part.cut(rim))), Piece(mesh(part.intersect(rim)), INK)], view, at,
                            PANEL, margin=0.5)
    edge = rim.val().BoundingBox()                          # the brush is at the last one: the body
    brush(leaf, *shot.on_page((edge.xmax - m.cap_step / 2, y_mid, edge.zmin + m.cap_step / 2)))
    times(0, len(caps))
    words(0, "edges and steps matt black")
    # the pads, on the inner side of the end plates
    pads, rear, sides_gears, sides_slide, front_gears, front_slide = strips
    away, forward = 17.0, (0.0, 0.0, -14.0)
    plate, steps = kit.cut(end, box(-90, 5 - x, -90, 90, -90, 90)), [q.centroid for q in L.seal_pads().geoms]
    shown(1, [*plate, strip(ins.felt_pieces(-1)["pads"], (away, 0.0, 0.0))], View((0.8, -0.5, 0.45)),
          corners(-x, away - x, -36, 38, -2, 20), [(-x, q.x, q.y) for q in steps], (away, 0.0, 0.0), pads, margin=5.0)
    # across the rear of body and cap, and the cuts along the cap
    pieces, seen = ins.felt_pieces(-1), View((0.62, -0.5, 0.8))
    closed, whole = [*kit.put([*end, *caps]), strip(pieces["pads"])], pieces["rear"].union(pieces["cap"])
    shown(2, [*closed, strip(whole, up)], seen, corners(-x - 12, 20 - x, -36, 38, 16, top + 22),
          [(-x, y_mid, top)], up, rear)
    words(2, "level with\nthe rear")
    shot = shown(3, [*closed, strip(pieces["rear"]), strip(pieces["cap"])], seen,
                 corners(-x - 6, 12 - x, *ins.cap_ends(-1), top - 10, top + 31))
    for y in ins.cap_ends(-1):
        knife(leaf, *shot.on_page((-x, y, top)))
    times(3, 2 * len(caps))
    words(3, "straight down,\nalong the cap")
    # down the sides and across the front
    for k, side, down, front in ((4, -1, sides_gears, front_gears), (5, +1, sides_slide, front_slide)):
        pieces, inward = ins.felt_pieces(side), (-side * away, 0.0, 0.0)
        near = sorted((side * (x + 12), side * (x - 20)))
        there = [*kit.put([*end, *caps]), *(strip(pieces[name]) for name in ("pads", "rear", "cap"))]
        shown(k, [*there, strip(pieces["sides"], inward)], View((-side * 0.62, -0.5, 0.8)),
              corners(*near, -36, 38, 4, top), [(side * x, y, 20.0) for y in (L.seal_y[0] - half, L.seal_y[1] + half)],
              inward, down)
        # beside the lower end of the strip in front, which is what they are about
        words(k, "trim level with\nthe body's edge", up=10, right=side < 0)
        shown(k + 2, [*there, strip(pieces["sides"]), strip(pieces["front"], forward)],
              View((-side * 0.62, 0.5, -0.8), up=(0, 0, -1)), corners(*near, -36, 38, -10, 10),
              [(side * x, y_mid, sum(L.seal_front_z(side)) / 2)], forward, front)
    # a cap comes off with its own piece
    shot = shown(8, [*kit.sealed(end), *kit.sealed(caps[1:], up, new=True)], seen,
                 corners(-x - 12, 20 - x, -36, 38, 16, top + 18))
    leaf.arrow([shot.on_page(plus((-x, y_mid, top), up, share)) for share in (0.1, 0.9)])
    times(8, len(caps))
    return leaf


def round_axis(leaf: Leaf, shot: Shot, centre: Vec, r: float, start: float, sweep: float, words: str = "") -> None:
    """An arrow round an axis along Y (``ring``), and in its middle how far."""
    leaf.arrow([shot.on_page(point) for point in ring(centre, r, start, sweep)], width=2.0, colour=TURN)
    if words:
        leaf.text(*shot.on_page(centre), words, size=14, weight="bold", ha="center", va="center_baseline", color=TURN,
                  path_effects=HALO)


def film_pages(kit: Kit, n: int) -> list[Leaf]:
    """Loading a film: first the cassette, and the film to the take-up; then
    the film on the sprocket, set so that the least of it is lost
    (``Layout.loading``)."""
    leaves = [Leaf(), Leaf()]
    ins, L, m = kit.ins, kit.ins.L, kit.ins.p.mech
    (cx, cz), (tx, tz), pull = L.cassette_c, L.takeup_c, (0.0, -L.crank_pull, 0.0)
    knob, face = ["knob_rewind", "rod_E", "rewind_fork"], L.knob_y0 - m.knob_t - m.knob_neck_t
    rest = kit.without("cap_cassette", "cap_takeup", *knob)
    at_end = corners(cx - 19, cx + 11, face - 22, 33, cz - 14, L.rear_z)
    left = 40.0
    top, below = (left, 112.0, W - EDGE, H - 8.0), (left, 12.0, W - EDGE, 109.0)
    boxes = [*grid(top, 3, 1), (left, below[1], W - EDGE - 80, below[3]), (W - EDGE - 77, *below[1:]),
             *grid(top, 2, 1), below]
    for leaf in leaves:
        step_number(leaf, n)

    def shown(k: int, pieces: list[Piece], view: View, focus: Iterable[Vec], **how) -> tuple[Leaf, Shot]:
        """The k-th picture, and the page it is on."""
        leaf = leaves[k >= 5]
        shot = leaf.window(pieces, view, boxes[k], focus=focus, **how)
        small_number(leaf, boxes[k], k + 1)
        return leaf, shot

    # the knob out, the cassette in, the knob in again until its fork drops over the bar
    out = plus((cx, face, cz), pull)
    leaf, shot = shown(0, [*kit.sealed(rest), *kit.put(knob, by=pull, new=True)], REAR_UP, at_end)
    leaf.arrow([shot.on_page(plus(out, (0, -y, 0))) for y in (2, 15)])
    hover = (0.0, 0.0, 40.0)
    _, shot = shown(1, [*kit.sealed(rest), *kit.put(knob, by=pull), *kit.cassette(by=hover, new=True),
                        kit.film(kit.film_line(), 16.0, hover)], REAR_UP,
                    corners(cx - 16, cx + 11, face - 9, 33, cz - 8, cz + 40 + 10))
    leaf.arrow([shot.on_page(plus((cx, 0, cz), hover, share)) for share in (0.75, 0.2)])
    far = shot.on_page(plus((cx, ins.p.film.spindle_y, cz + 6), hover))
    leaf.text(far[0] - 2, far[1] + 3, "long end", size=10, weight="bold", ha="right", path_effects=HALO)
    _, shot = shown(2, [*kit.sealed(rest), *kit.put(knob, by=pull, new=True), *kit.cassette()], REAR_UP, at_end)
    leaf.arrow([shot.on_page(plus(out, (0, -y, 0))) for y in (17, 5)])
    round_axis(leaf, shot, plus(out, (0, 5, 0)), m.knob_r + 4, 215, -290)
    corner = (boxes[2][2] - 38, boxes[2][1] + 3, boxes[2][2] - 3, boxes[2][1] + 33)
    leaf.window([*kit.cassette(keep=box(-90, 90, -90, 90, -90, cz)), *kit.put(["rod_E"]),
                 *kit.put(["rewind_fork"], new=True)], SHAFT_UP, corner,
                focus=corners(cx - 7, cx + 7, L.fork_y[0] - 6, -8, cz, cz), margin=1.0)
    # the film through the channel to the idler, its tongue into the take-up's slot, and one turn
    keep, low = box(-90, 90, -17.6, 90, -90, 90), View((0.12, -1.0, 0.5))
    line = kit.tongue_line()
    to_idler = LineString(line).length - 14.0
    _, shot = shown(3, [*kit.cut(rest, keep), *kit.cassette(keep=keep), kit.film(line, to_idler, new=True)], low,
                    corners(-L.end_outer_x, L.end_outer_x, -17, 4, -1, L.rear_z))
    leaf.arrow([shot.on_page((x, -18, 0)) for x in (17, -9)])
    inside_spool = box(-90, 90, m.takeup_glue_d, 90, -90, 90)
    _, shot = shown(4, [*kit.cut(rest, inside_spool), kit.film(line, new=True, y0=m.takeup_glue_d)],
                    View((0.12, -1.0, 0.3)), corners(tx - 11, tx + 17, 0, 0, -2, tz + 12))
    round_axis(leaf, shot, (tx, 0, tz), m.takeup_core_r + 4.5, -60, 300 * ADVANCE_TURN, "1x")
    # the sprocket: on to the click, and one turn back
    (kx, kz), (dx, dz), side = L.capstan_c, L.detent_c, L.gear_side
    y_cut = side * (L.pawl_y[0] + 0.4)                          # through the pawl and the wheel's notch
    keep, straight = box(-90, 90, y_cut, 90, -90, 90), View((0.08, -1.0, 0.2))
    near = corners(dx - 9, kx + 5, y_cut, y_cut, -1, dz + 11)
    off_teeth = kit.film(kit.film_line(turns=1.0, off_teeth=True))
    works = [*kit.cut([name for name in rest if name != "detent_wheel"], keep), *kit.cassette(), off_teeth]
    back = 360.0 * m.roller_gear_teeth / L.detent_teeth         # the wheel turns the other way, this much
    wheel = kit.assembly.parts["detent_wheel"]
    for k, turned in enumerate((wheel, wheel.rotate((dx, 0, dz), (dx, 1, dz), -ADVANCE_TURN * back)), 5):
        leaf, shot = shown(k, [*works, Piece(mesh(turned.intersect(keep)), COLOURS["detent_wheel"])], straight, near)
        way = -ADVANCE_TURN if k == 5 else ADVANCE_TURN         # winding on turns it against the spools
        round_axis(leaf, shot, (kx, y_cut, kz), 6.0, 90 - way * 30, way * 290, "" if k == 5 else "1x")
        if k == 5:
            x, y = shot.on_page((dx, y_cut, dz + m.detent_disc_r + 1))
            leaf.click(x, y + 13)
    # the film on its teeth
    leaf, shot = shown(7, [*kit.sealed(rest), *kit.cassette(), kit.film(kit.film_line(turns=1.0), new=True)],
                       View((0.5, 0.2, -1.0), up=(1, 0, 0)), corners(kx - 8, kx + 6, -20, 20, 0, 0))
    turn_over(leaf, below[2] - 13, below[3] - 13, r=6.0)
    return leaves


def hint(leaf: Leaf, at: Box, words: str) -> tuple[float, float]:
    """A box in the left column with a few words at its right. Returns the
    middle of the room for a sign at its left."""
    leaf.panel(at)
    y = (at[1] + at[3]) / 2
    leaf.text(at[0] + 36, y, words, size=10, weight="bold", va="center", linespacing=1.35)
    return at[0] + 18, y


def back_page(kit: Kit, n: int) -> Leaf:
    """Into the camera's back, and ready."""
    leaf = Leaf()
    step_number(leaf, n)
    ins, L, m, boxes = kit.ins, kit.ins.L, kit.ins.p.mech, grid(RIGHT, 2, 2)
    insert, caps = kit.without("cap_cassette", "cap_takeup"), ["cap_cassette", "cap_takeup"]
    film = [*kit.cassette(), kit.film(kit.film_line(turns=1.0))]

    def shown(k: int, pieces: list[Piece]) -> Shot:
        """The k-th picture."""
        shot = leaf.window(pieces, REAR_UP, boxes[k], margin=5.0)
        small_number(leaf, boxes[k], k + 1)
        return shot

    lift, opened = (0.0, 0.0, 52.0), kit.back(110)
    held = [Piece(piece.mesh.moved(lift), piece.colour, True, piece.metal) for piece in (*kit.sealed(insert), *film)]
    shot = shown(0, [*opened, *held])
    leaf.arrow([shot.on_page((0, 0, z)) for z in (48, 8)])
    shot = shown(1, [*opened, *kit.sealed(insert), *film, *kit.sealed(caps, by=(0, 0, 34), new=True)])
    for x, _ in (L.takeup_c, L.cassette_c):
        leaf.arrow([shot.on_page((x, 0, L.rear_z + z)) for z in (24, 2)])
    shot = shown(2, [*kit.back(62), *kit.sealed([*insert, *caps]), *film])
    (hy, hz), side = ins.hinge_axis, ins.p.shell.hinge_side
    swing = np.radians(np.linspace(58, 20, 20))                     # of the door's far edge, on its way down
    leaf.arrow([shot.on_page((0, hy - side * 84 * math.cos(a), hz + 84 * math.sin(a))) for a in swing.tolist()])
    shot = shown(3, [*kit.back(0), *kit.sealed([*insert, *caps])])
    (tx, tz), face = L.takeup_c, L.knob_y0 - m.knob_t - m.knob_neck_t
    round_axis(leaf, shot, (tx, face, tz), m.knob_r + 5, 130, 290 * ADVANCE_TURN)
    _, clicks, _ = L.loading
    x, y = shot.on_page((tx, face, tz))
    leaf.click(x + 24, y - 15, f"{clicks}x click")
    # what else to know
    rows = grid((EDGE, 12, EDGE + COLUMN, H - 36), 1, 4)
    x, y = hint(leaf, rows[0], "Before the first film:\nblack tape over the\nslot for the gear\nin the camera's back")
    leaf.area(rectangle(x - 13, y - 8, x + 13, y + 8), BACK, INK, 0.8, z=4)
    leaf.area(rectangle(x - 3, y - 6, x + 3, y + 6), "white", INK, 0.6, z=4.1)
    leaf.area(affinity.rotate(rectangle(x - 10, y - 4.5, x + 9, y + 4.5), 12), INK, "white", 0.8, z=4.2)
    x, y = hint(leaf, rows[1], "Camera on\nmultiple exposure")
    frame = rectangle(x - 12, y - 8, x + 5, y + 3)
    for k, colour in enumerate((PANEL, COLOURS["pano_rail"])):              # two pictures, one half over the other
        leaf.area(affinity.translate(frame, 7 * k, 5 * k), colour, INK, 1.4, z=4 + k / 10)
    x, y = hint(leaf, rows[2], "From then on:\none click,\none picture")
    leaf.click(x, y, "1x click")
    x, y = hint(leaf, rows[3], "Film full: rewind until\nit turns freely, then\ndoor open, cap off,\n"
                               "knob out, cassette out")
    knob = leaf.picture(kit.put(["knob_rewind"]), View((0.0, -1.0, 0.12)), (x - 12, y - 12, x + 12, y + 12), PANEL,
                        margin=4.0)
    round_axis(leaf, knob, (L.cassette_c[0], face, L.cassette_c[1]), m.knob_r + 2.6, 215, -290 * ADVANCE_TURN)
    return leaf


def main() -> None:
    """Plan the pages, have their pictures taken, and write the booklet."""
    kit = Kit(Assembly(Insert(Params())))
    if blocked := kit.assembly.blocked_ways():
        raise SystemExit(f"parts that do not get in as shown (mm2 in the way): {blocked}")
    leaves = [cover_page(kit), print_page(kit), cut_page(kit), drill_page(kit)]
    up = True
    for n, step, there in kit.assembly.numbered():
        leaves += step_pages(kit, n, step, there, turned=up and not step.lens_up)
        up = step.lens_up
    leaves += [felt_page(kit, n + 1), *film_pages(kit, n + 2), back_page(kit, n + 3)]
    for number, leaf in enumerate(leaves[1:], 2):
        leaf.progress(number / len(leaves), number)
    print(f"{len(leaves)} pages, {sum(len(leaf.shots) for leaf in leaves)} pictures")
    OUT.mkdir(exist_ok=True)
    dpi = float(sys.argv[1]) if len(sys.argv) > 1 else DPI
    with (ProcessPoolExecutor(mp_context=get_context("spawn")) as pool,
          PdfPages(OUT / "saburo_build_manual.pdf") as pdf):
        taken = [[pool.submit(take, shot, dpi) for shot in leaf.shots] for leaf in leaves]
        for leaf, pictures in zip(leaves, taken, strict=True):
            leaf.finish(pdf, [picture.result() for picture in pictures])
    print(f"wrote {OUT / 'saburo_build_manual.pdf'}")


if __name__ == "__main__":
    main()
