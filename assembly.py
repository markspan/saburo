# SPDX-License-Identifier: GPL-3.0-or-later
#
# Saburo: the order in which the insert is put together.
# Copyright (C) 2026 Mark Span
"""
The assembly as data: what goes in at each step, the way it comes, where the
glue goes, and in a sentence or two what to know. Both manuals are drawn from
it, ``assembly_manual.py`` in black and white and ``build_manual.py`` in
colour, so they show the same steps under the same numbers.

``steps`` is that data. ``Assembly`` puts it together with the parts
themselves: what is there before a step, where its new parts hover, and where
the arrows run.

An arrow in a manual is a promise that the part gets in that way. So
``Assembly.blocked_ways`` follows every part along its way, past all that is
there by then, and lists what it would run into; the manuals are not drawn if
there is anything.

Directions are the assembly's (see README): the lens is at -Z, the open rear
at +Z, the knobs at -Y, the door's hinge at +Y, the take-up spool at -X and
the cassette at +X.
"""
from __future__ import annotations

import itertools
import math
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass, field, replace

import numpy as np
from embreex.mesh_construction import TriangleMesh
from embreex.rtcore_scene import EmbreeScene

import cadquery as cq

from light import triangle_normals
from pictures import View
from saburo import GEAR_FACE, Insert, triangles

Vec = tuple[float, float, float]

# How the insert lies while it is put together. Turned over about its long
# side, so the cassette's end is on the right in both.
REAR_UP = View((0.42, -0.62, 1.0))                  # on its front: a look into the open rear, the knobs near
LENS_UP = View((0.42, 0.62, -1.0), up=(0, 0, -1))   # on its rear: a look at the film side, the hinge side near

# The number of each printed part in both manuals: the order in which they are needed.
NUMBERS = {name: n for n, name in enumerate((
    "body", "idler_roller", "capstan_roller", "detent_wheel", "capstan_gear", "pressure_plate", "pano_rail",
    "bow_spring", "plate_carrier", "plate_retainer", "takeup_spool", "knob_advance", "knob_rewind", "rewind_fork",
    "cap_cassette", "cap_takeup"), 1)}

PROBES = 100.0          # rays per mm2 of a moving part's front (``in_the_way``)
GRAZE = 0.05            # ... faces that lean less than this towards the way only slide along
SHORT = 0.1             # mm: the check stops this far before the end of a leg, where parts may come to touch
TOUCH = 0.2             # mm2: less than this in the way is a corner that brushes past (as the sprocket's does, by
                        # 0.04); a wrong way shows 2 or more
BESIDE = 1.0            # mm: an arrow ends where its part comes this close beside something (``run_in``)
OFF = 1.5               # mm: how far an arrow stays off its part, and off where it ends
SKIN_TOL = 0.02         # mm: how closely the triangles follow the parts


def plus(a: Vec, b: Vec, k: float = 1.0) -> Vec:
    """a + k b."""
    return (a[0] + k * b[0], a[1] + k * b[1], a[2] + k * b[2])


def between(a: Vec, b: Vec, share: float) -> Vec:
    """The point ``share`` of the way from a to b."""
    return plus(a, plus(b, a, -1), share)


def middle(points: np.ndarray) -> Vec:
    """The middle of the box round some points, or round triangles."""
    points = points.reshape(-1, 3)
    return tuple(((points.min(axis=0) + points.max(axis=0)) / 2).tolist())


def part_of(name: str) -> str:
    """The part a name stands for: ``bow_spring_2`` is a copy of ``bow_spring``."""
    return name if name in NUMBERS else name.rsplit("_", 1)[0]


def rod_of(name: str) -> str | None:
    """The letter of the steel rod a name stands for, None for a printed part."""
    return name[-1] if name.startswith("rod_") else None


@dataclass(frozen=True)
class Move:
    """Parts and rods that go in together, as one, and the way they come."""

    names: tuple[str, ...]              # as in ``solids``
    way: tuple[Vec, ...] = ()           # the stops on the way, as offsets from their place: the start first
    tilt_deg: float = 0.0               # up to the last stop their +Y end is tilted this much towards the lens, or
                                        # away from it (below 0); from there they swing home
    pivot: Vec = (0.0, 0.0, 0.0)        # ... about a line along X through this point
    presses: tuple[str, ...] = ()       # springs that they push down on the way

    @property
    def start(self) -> Vec:
        """Where they come from, as an offset from their place."""
        return self.way[0] if self.way else (0.0, 0.0, 0.0)

    @property
    def legs(self) -> list[tuple[Vec, Vec]]:
        """The straight stretches of the way, from the start to their place."""
        return list(itertools.pairwise((*self.way, (0.0, 0.0, 0.0))))

    def tilted(self, solid: cq.Workplane) -> cq.Workplane:
        """One of the parts as it is held on the way, not yet moved."""
        if not self.tilt_deg:
            return solid
        x, y, z = self.pivot
        return solid.rotate((x, y, z), (x + 1, y, z), -self.tilt_deg)


@dataclass(frozen=True)
class Step:
    """One step: what goes in, in this order, and what to know."""

    moves: tuple[Move, ...]
    caption: str                        # "\n" splits it into two lines
    lens_up: bool = False               # the insert lies on its rear, the lens side up; else the open rear is up
    glue: dict[str, tuple[Vec, ...]] = field(default_factory=dict)  # drops of thin superglue: on which part, where
    dry: dict[str, tuple[Vec, ...]] = field(default_factory=dict)   # ... and where none may come
    first: tuple[Step, ...] = ()        # put together beforehand, on the table: what one of the moves then brings in

    @property
    def view(self) -> View:
        """From where the step is shown."""
        return LENS_UP if self.lens_up else REAR_UP

    @property
    def new(self) -> list[str]:
        """The parts and rods that this step needs."""
        made = [name for step in self.first for name in step.new]
        return made + [name for move in self.moves for name in move.names if name not in made]

    @property
    def needs(self) -> dict[str, int]:
        """What to lay ready: how many of each part, and the rods."""
        return dict(Counter(name if rod_of(name) else part_of(name) for name in self.new))

    @property
    def whole(self) -> Step:
        """The step once what it needs beforehand has been put together."""
        return replace(self, first=())

    @property
    def unit(self) -> Step:
        """What is put together beforehand, all of it as one step on the table."""
        return Step(tuple(move for step in self.first for move in step.moves), "", self.first[0].lens_up)

    def start(self, name: str) -> Vec:
        """Where a part comes from in the step's exploded picture: as far off
        as the unit it belongs to, and from there the way it goes into that."""
        own = [m.start for step in (*self.first, self) for m in step.moves if name in m.names]
        return tuple(np.sum(own, axis=0).tolist())


def steps(ins: Insert) -> list[Step]:
    """The assembly, from the empty body to the insert without its felt. The
    order matters: the click wheel passes the sprocket's place only while the
    gear is off, and the plate goes in while the insert still lies on its
    rear."""
    L, m = ins.L, ins.p.mech
    (rx, rz), (kx, kz), (tx, tz), (cx, cz) = L.roller_c, L.capstan_c, L.takeup_c, L.cassette_c
    pin = next(rod for rod in ins.rods() if rod.key == "C")
    bracket = L.bracket_y1
    ream = f"the {m.shaft_ream_d:g} drill"
    tilt = L.hub_tilt_deg[0] + 1.0
    # The carrier's end on the hinge side goes in first: tilted, as far from its window as its nose is long, and then
    # across into it. Straight in, both noses would have to spread the side walls at once.
    hook, hook_deg = (0.0, ins.carrier_wall_y(+1), ins.carrier_sill_z), -10.0
    off_window, in_window = -(m.carrier_nose + m.carrier_play + 0.2), -0.1
    # where the plate and what goes on it are glued: everything there counts from the rails' middle
    middle_x, edge_z = ins.p.shell.rails_x, (L.plate_z0 + L.plate_z1) / 2
    guides_x, feet_x = L.off_rails(15.0), L.off_rails(m.bow_half_x + m.bow_foot_len / 2)

    def along_hub(out: float, off: float = 0.0) -> Vec:
        """The tilted sprocket, ``out`` mm out of its bearing and ``off`` mm off the insert."""
        a = math.radians(tilt)
        return (0.0, out * math.cos(a), -out * math.sin(a) - off)

    return [
        Step((Move(("idler_roller",), ((0, 0, -24),)),
              Move(("rod_A",), ((0, 62, 0),))),
             "Lay the body on its rear, lens side up. Idler roller between the brackets at the take-up end, rod A "
             "through both.\nGlue the rod in one bracket only: the roller turns on it.",
             lens_up=True, glue={"body": ((rx, bracket, rz),)}, dry={"body": ((rx, -bracket, rz),)}),
        Step((Move(("capstan_roller",), (along_hub(8.0, 24.0), along_hub(8.0), along_hub(0.6)), tilt,
                   (kx, -(L.bracket_y0 + bracket) / 2, kz)),
              Move(("rod_B",), ((0, 68, 0),))),
             "Tilt the sprocket: its hub into the bracket on the knobs' side first, then swing the other end in past "
             "its bracket.\nRod B in from the hinge side, until it is level with the bracket there. Glue it in that "
             "bracket, nowhere else.",
             lens_up=True, glue={"body": ((kx, bracket, kz),)}, dry={"body": ((kx, -bracket, kz),)}),
        Step((Move(("detent_wheel",), ((-20, 0, -24),)),
              Move(("rod_C",), ((0, 24, 0),))),
             "Click wheel between its two arms, from the lens side. Lay pin C in the groove beside the stop bar and "
             "push it home until it stops.\nGlue it in the near arm only.",
             lens_up=True, glue={"body": ((pin.x, max(pin.y0, pin.y1), pin.z),)}),
        Step((Move(("capstan_gear",), ((0, -28, 0),)),),
             "Gear on the end of the sprocket's hub: both have a flat, so it cannot turn there. Its teeth go between "
             "those of the wheel.\nGlue it on, and keep the glue off the bracket. Turn the sprocket: the wheel clicks "
             "once a turn.",
             lens_up=True, glue={"capstan_roller": ((kx, L.gear_side * (L.gear_y0 + GEAR_FACE / 2),
                                                     kz - m.capstan_seat_r),)}),
        Step((Move(("pressure_plate", "pano_rail", "pano_rail_2", "bow_spring", "bow_spring_2", "plate_carrier",
                    "plate_retainer"),
                   ((0, off_window, -34), (0, off_window, -0.1), (0, in_window, -0.1)), hook_deg, hook),),
             "Glue a guide rail on each long edge of the plate, its hook on the plate's back. Bend each spring strip "
             "up, glue its ends in two grooves.\nPosts through the carrier, glue the bar on the posts. Hook the "
             "carrier's end on the hinge side into the window in the side wall. Press its other end in until it "
             "clicks.",
             lens_up=True, first=(
                 Step((Move(("pressure_plate",)), Move(("pano_rail",), ((0, 14, 0),)),
                       Move(("pano_rail_2",), ((0, -14, 0),))),
                      "The rails on the plate's long edges.",
                      glue={"pressure_plate": tuple((x, y, edge_z) for x in guides_x
                                                    for y in (-m.plate_half_y, m.plate_half_y))}),
                 Step((Move(("bow_spring", "bow_spring_2"), ((0, 0, 18),)),),
                      "The springs in the plate's grooves.",
                      glue={"pressure_plate": tuple((x, y, L.plate_z1) for x in feet_x
                                                    for y in (-m.bow_y, m.bow_y))}),
                 Step((Move(("plate_carrier",), ((0, 0, 24),), presses=("bow_spring", "bow_spring_2")),),
                      "The carrier over the posts, without glue."),
                 Step((Move(("plate_retainer",), ((0, 0, 40),)),),
                      "The bar on the posts.",
                      glue={"pressure_plate": tuple((middle_x, y, ins.retainer_z0)
                                                    for y in (-m.post_y, m.post_y))}))),
        Step((Move(("takeup_spool",), ((0, 0, 44),)),
              Move(("rod_D", "knob_advance"), ((0, -72, 0),))),
             f"Turn the insert over. Ream the boss, the spool and the knob with {ream}. Glue the knob on rod D. Spool "
             "into its housing,\nrod through the boss and the spool into the far wall. "
             f"With {m.axial_gap:g} mm (two sheets of paper) between knob and boss, let a drop of thin glue run into "
             "the small hole in the spool.",
             glue={"takeup_spool": ((tx - m.takeup_core_r, 0, tz),)},
             first=(Step((Move(("knob_advance",)), Move(("rod_D",), ((0, 24, 0),))), "Rod D in the knob.",
                         glue={"knob_advance": ((tx, L.knob_y0, tz),)}),)),
        Step((Move(("rod_E", "knob_rewind"), ((0, -40, 0),)),
              Move(("rewind_fork",), ((0, 14, 34), (0, 14, 0)))),
             f"Ream the other boss, the fork and the knob with {ream}. Glue the knob on rod E; the rod through the "
             "boss.\nFrom inside, glue the fork on it, level with the bottom of its slot. Pulled out, the knob frees "
             "the cassette.",
             glue={"rewind_fork": ((cx, L.fork_y[0], cz),)},
             first=(Step((Move(("knob_rewind",)), Move(("rod_E",), ((0, 20, 0),))), "Rod E in the knob.",
                         glue={"knob_rewind": ((cx, L.knob_y0, cz),)}),)),
        Step((Move(("cap_cassette",), ((0, 0, 38),)), Move(("cap_takeup",), ((0, 0, 38),))),
             "Try both caps: each drops into its housing's opening and rests on the step.\n"
             "Keep them off for loading; they go on before the door closes."),
    ]


# --------------------------------------------------------------------------- #
# Ways past what is there
# --------------------------------------------------------------------------- #


def _scene(target: np.ndarray) -> EmbreeScene:
    """The ``target`` triangles, ready for rays."""
    scene = EmbreeScene(robust=True)
    TriangleMesh(scene, target.astype(np.float32))
    return scene


def _probe(front: np.ndarray, target: np.ndarray, way: np.ndarray, reach: float) -> float:
    """mm2 of the ``front`` triangles' faces towards ``way``, seen along it,
    from which a ray that way meets the ``target`` triangles within
    ``reach`` mm. The rays start at random points, ``PROBES`` per mm2."""
    normals, areas = triangle_normals(front)
    lean = normals @ way
    ahead = lean > GRAZE
    seen = areas[ahead] * lean[ahead]
    n = max(4000, round(PROBES * seen.sum()))
    rng = np.random.default_rng(0)
    corner = front[ahead][rng.choice(ahead.sum(), n, p=seen / seen.sum())]
    u, v = rng.random((2, n))
    u, v = np.where(u + v > 1, (1 - u, 1 - v), (u, v))
    points = corner[:, 0] + u[:, None] * (corner[:, 1] - corner[:, 0]) + v[:, None] * (corner[:, 2] - corner[:, 0])
    met = _scene(target).run((points + 1e-3 * way).astype(np.float32), np.tile(way.astype(np.float32), (n, 1)),
                             dists=np.full(n, reach, np.float32), query="OCCLUDED") >= 0
    return float(met.mean() * seen.sum())


def in_the_way(moving: np.ndarray, fixed: np.ndarray, leg: tuple[Vec, Vec]) -> float:
    """How much stands in the way of the triangles ``moving`` along ``leg``
    (its two ends, as offsets from where they are given): mm2, seen along
    the leg. What would meet does so whichever of the two moves, so rays
    go both ways: from the moving part ahead, and from what is fixed back,
    which also finds a thin bar between two rays."""
    a, b = np.asarray(leg, float)
    length = float(np.linalg.norm(b - a))
    way = (b - a) / length
    return max(_probe(moving + a, fixed, way, length - SHORT), _probe(fixed, moving + a, -way, length - SHORT))


def run_in(moving: np.ndarray, fixed: np.ndarray, leg: tuple[Vec, Vec]) -> tuple[Vec, Vec]:
    """The part of ``leg`` that an arrow can show: from the middle of the
    front of the triangles ``moving`` to where that front is when they come
    ``BESIDE`` something fixed, as a rod does at the mouth of its hole, or
    else at the leg's end."""
    a, b = np.asarray(leg, float)
    length = float(np.linalg.norm(b - a))
    way = (b - a) / length
    points = np.unique(np.round(moving.reshape(-1, 3), 3), axis=0) + a
    centre = middle(moving) + a
    ahead = (points - centre) @ way
    out = points - centre - ahead[:, None] * way
    out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)
    met = _scene(fixed).run((points + BESIDE * out).astype(np.float32), np.tile(way.astype(np.float32), (len(out), 1)),
                            query="DISTANCE")
    front = centre + ahead.max() * way
    return tuple(front.tolist()), tuple((front + min(float(met.min()), length) * way).tolist())


class Assembly:
    """The insert's parts in their places, and the steps that bring them
    there."""

    def __init__(self, ins: Insert):
        """Build the parts: every printed one with its copies, and the steel
        rods (``rod_A`` to ``rod_E``)."""
        self.ins = ins
        self.parts: dict[str, cq.Workplane] = {**ins.assembled_parts(), **ins.hardware()}
        self.skins = {name: triangles(part.val(), SKIN_TOL) for name, part in self.parts.items()}
        self.steps = steps(ins)

    def numbered(self) -> Iterator[tuple[int, Step, list[str]]]:
        """Every step, with its number and the names of what is there already."""
        there = ["body"]
        for n, step in enumerate(self.steps, 1):
            yield n, step, list(there)
            there += step.new

    def exploded(self, step: Step) -> dict[str, cq.Workplane]:
        """The new parts where the step's exploded picture shows them."""
        return {name: move.tilted(self.parts[name]).translate(step.start(name))
                for move in step.moves for name in move.names}

    def _held(self, move: Move) -> np.ndarray:
        """The skin of what a move brings, as it is held on the way, but not
        yet moved."""
        return np.concatenate([triangles(move.tilted(self.parts[name]).val(), SKIN_TOL) if move.tilt_deg
                               else self.skins[name] for name in move.names])

    def _fixed(self, there: list[str], move: Move) -> np.ndarray:
        """The skin of what stands beside the way of a move."""
        return np.concatenate([self.skins[name] for name in there if name not in move.presses])

    def arrows(self, step: Step, there: list[str]) -> list[list[Vec]]:
        """The arrows of a step's exploded picture, each as the line that it
        follows: from just before a part to where it goes in, round the
        corners if its way has any. ``there``: what is there already."""
        out, there = [], list(there)
        for move in step.moves:
            legs = [leg for leg in move.legs if math.dist(*leg) > 2 * OFF]
            if legs and there:
                held = self._held(move)
                start, end = run_in(held, self._fixed(there, move), legs[0])
                off = OFF / math.dist(start, end)
                line = [between(start, end, off)]
                if len(legs) == 1:
                    line.append(between(start, end, 1 - off))
                else:                                   # the middle of the part, past the corners to its place
                    line += [plus(middle(held), stop) for _, stop in legs]
                out.append(line)
            there += move.names
        for n, sub in enumerate(step.first):            # what is put together beforehand, where its unit hovers
            on_table = [name for done in step.first[:n] for name in done.new]
            off = next(whole.start for whole in step.moves if sub.new[0] in whole.names)
            out += [[plus(point, off) for point in line] for line in self.arrows(sub, on_table)]
        return out

    def blocked_ways(self) -> dict[str, float]:
        """Every leg of a way on which a part would run into what is there by
        then, with how much of it (mm2, ``in_the_way``): empty if the
        manuals keep their promise. The last leg of a tilted part is a
        swing, which is not followed. For the sprocket the bearing it turns
        in allows that (``Layout.hub_tilt_deg``); the carrier's other end
        clicks in past a wall that gives way (``spring_report``)."""

        def follow(n: str, step: Step, there: list[str]) -> Iterator[tuple[str, float]]:
            """One step's legs, with what it adds to ``there``."""
            on_table: list[str] = []
            for sub in step.first:
                yield from follow(f"{n}, beforehand", sub, on_table)
            for move in step.moves:
                legs = move.legs[:-1] if move.tilt_deg else move.legs
                for leg in legs if there else ():
                    yield (f"step {n}: {', '.join(move.names)} from {leg[0]}",
                           in_the_way(self._held(move), self._fixed(there, move), leg))
                there += move.names

        there = ["body"]
        found = [hit for n, step in enumerate(self.steps, 1) for hit in follow(str(n), step, there)]
        return {leg: round(area, 2) for leg, area in found if area > TOUCH}
