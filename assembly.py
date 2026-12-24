# SPDX-License-Identifier: GPL-3.0-or-later
#
# Saburo: the order in which the insert is put together.
# Copyright (C) 2026 Mark Span
"""
The assembly as data: what goes in at each step, the way it comes, where the
glue goes, and in a sentence or two what to know. Both manuals are drawn from
it, ``assembly_manual.py`` in black and white and ``build_manual.py`` in
colour, so they show the same steps under the same numbers.

An arrow in a manual is a promise that the part gets in that way. So
``blocked_ways`` follows every part along its way, past all that is there by
then, and lists what it would run into; the manuals are not drawn if there
is anything.

Directions are the assembly's (see README): the lens is at -Z, the open rear
at +Z, the knobs at -Y, the door's hinge at +Y, the take-up spool at -X and
the cassette at +X.
"""
from __future__ import annotations

import itertools
import math
from collections.abc import Iterator
from dataclasses import dataclass, field

import numpy as np
from embreex.mesh_construction import TriangleMesh
from embreex.rtcore_scene import EmbreeScene

import cadquery as cq

from light import triangle_normals
from pictures import View
from saburo import Insert, triangles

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

PROBES = 40.0           # rays per mm2 of a moving part's front (``in_the_way``)
GRAZE = 0.05            # ... faces that lean less than this towards the way only slide along
SHORT = 0.1             # mm: the check stops this far before the end of a leg, where parts may come to touch
TOUCH = 0.05            # mm2: less than this in the way is a corner that brushes past


def plus(a: Vec, b: Vec, k: float = 1.0) -> Vec:
    """a + k b."""
    return (a[0] + k * b[0], a[1] + k * b[1], a[2] + k * b[2])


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
    tilt_deg: float = 0.0               # up to the last stop their +Y end is tilted this much towards the lens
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

    def start(self, name: str) -> Vec:
        """Where a part comes from in the step's exploded picture: as far off
        as the unit it belongs to, and from there the way it goes into that."""
        own = [m.start for step in (*self.first, self) for m in step.moves if name in m.names]
        return tuple(np.sum(own, axis=0).tolist())

    def exploded(self, parts: dict[str, cq.Workplane]) -> dict[str, cq.Workplane]:
        """The new parts where the exploded picture shows them (``parts``:
        ``solids``)."""
        return {name: move.tilted(parts[name]).translate(self.start(name))
                for move in self.moves for name in move.names}

    def ways(self) -> list[tuple[Move, list[tuple[Vec, Vec]]]]:
        """Every move in the exploded picture, with its legs as offsets from
        the parts' place in the insert: a unit's own parts first come
        together where the unit starts from."""
        out = [(move, move.legs) for move in self.moves if move.way]
        for step in self.first:
            for move in step.moves:
                off = next(whole.start for whole in self.moves if move.names[0] in whole.names)
                if move.way:
                    out.append((move, [(plus(a, off), plus(b, off)) for a, b in move.legs]))
        return out


def solids(ins: Insert) -> dict[str, cq.Workplane]:
    """All that is put together, in its place: every printed part with its
    copies, and the steel rods (``rod_A`` to ``rod_E``)."""
    return {**ins.assembled_parts(), **ins.hardware()}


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
    edge, foot = (L.plate_z0 + L.plate_z1) / 2, m.plate_half_x - m.bow_end_in - m.bow_foot_len / 2

    def along_hub(out: float, off: float = 0.0) -> Vec:
        """The tilted sprocket, ``out`` mm out of its bearing and ``off`` mm off the insert."""
        a = math.radians(tilt)
        return (0.0, out * math.cos(a), -out * math.sin(a) - off)

    return [
        Step((Move(("idler_roller",), ((0, 0, -24),)),
              Move(("rod_A",), ((0, 50, 0),))),
             "Lay the body on its rear, lens side up. Idler roller between the brackets at the take-up end, rod A "
             "through both.\nGlue the rod in one bracket only: the roller turns on it.",
             lens_up=True, glue={"body": ((rx, bracket, rz),)}),
        Step((Move(("capstan_roller",), (along_hub(8.0, 24.0), along_hub(8.0), along_hub(0.6)), tilt,
                   (kx, -(L.bracket_y0 + bracket) / 2, kz)),
              Move(("rod_B",), ((0, 52, 0),))),
             "Tilt the sprocket: its hub into the bracket on the knobs' side first, then swing the other end in past "
             "its bracket.\nRod B in from the hinge side. Glue it in the bracket there, nowhere else.",
             lens_up=True, glue={"body": ((kx, bracket, kz),)}),
        Step((Move(("detent_wheel",), ((-20, 0, -24),)),
              Move(("rod_C",), ((0, 24, 0),))),
             "Click wheel between its two arms, from the lens side. Lay pin C in the groove beside the stop bar and "
             "push it home until it stops.\nGlue it in the near arm only.",
             lens_up=True, glue={"body": ((pin.x, max(pin.y0, pin.y1), pin.z),)}),
        Step((Move(("capstan_gear",), ((0, -28, 0),)),),
             "Gear on the end of the sprocket's hub, its teeth between those of the wheel. Glue it on the hub;\n"
             "keep the glue off the rod and the bracket. Turn the sprocket: the wheel clicks once a turn.",
             lens_up=True, glue={"capstan_roller": ((kx, L.gear_side * L.gear_y0, kz),)}),
        Step((Move(("pressure_plate", "pano_rail", "pano_rail_2", "bow_spring", "bow_spring_2", "plate_carrier",
                    "plate_retainer"), ((0, 0, -34),)),),
             "Glue a guide rail on each long edge of the plate, its hook on the plate's back. Bend each spring strip "
             "up, glue its ends in two grooves.\nPosts through the carrier, glue the bar on the posts. Push the "
             "carrier's tabs into the pockets in the side walls.",
             lens_up=True, first=(
                 Step((Move(("pressure_plate",)), Move(("pano_rail",), ((0, 14, 0),)),
                       Move(("pano_rail_2",), ((0, -14, 0),))),
                      "The rails on the plate's long edges.",
                      glue={"pressure_plate": tuple((x, y, edge) for x in (-15, 15)
                                                    for y in (-m.plate_half_y, m.plate_half_y))}),
                 Step((Move(("bow_spring", "bow_spring_2"), ((0, 0, 12),)),),
                      "The springs in the plate's grooves.",
                      glue={"pressure_plate": tuple((x, y, L.plate_z1) for x in (-foot, foot)
                                                    for y in (-m.bow_y, m.bow_y))}),
                 Step((Move(("plate_carrier",), ((0, 0, 24),), presses=("bow_spring", "bow_spring_2")),),
                      "The carrier over the posts, without glue."),
                 Step((Move(("plate_retainer",), ((0, 0, 40),)),),
                      "The bar on the posts.",
                      glue={"pressure_plate": tuple((0, y, ins.retainer_z0) for y in (-m.post_y, m.post_y))}))),
        Step((Move(("takeup_spool",), ((0, 0, 40),)),
              Move(("rod_D", "knob_advance"), ((0, -72, 0),))),
             f"Turn the insert over. Ream the boss, the spool and the knob with {ream}. Glue the knob on rod D. Spool "
             "into its housing,\nrod through the boss and the spool into the far wall. "
             f"With {m.axial_gap:g} mm (two sheets of paper) between knob and boss, let a drop of thin glue run into "
             "the small hole in the spool.",
             glue={"takeup_spool": ((tx - m.takeup_core_r, 0, tz),)},
             first=(Step((Move(("knob_advance",)), Move(("rod_D",), ((0, 24, 0),))), "Rod D in the knob.",
                         glue={"knob_advance": ((tx, L.knob_y0, tz),)}),)),
        Step((Move(("rod_E", "knob_rewind"), ((0, -44, 0),)),
              Move(("rewind_fork",), ((0, 14, 34), (0, 14, 0)))),
             f"Ream the other boss, the fork and the knob with {ream}. Glue the knob on rod E; the rod through the "
             "boss.\nFrom inside, glue the fork on it, level with the bottom of its slot. Pulled out, the knob frees "
             "the cassette.",
             glue={"rewind_fork": ((cx, L.fork_y[0], cz),)},
             first=(Step((Move(("knob_rewind",)), Move(("rod_E",), ((0, 20, 0),))), "Rod E in the knob.",
                         glue={"knob_rewind": ((cx, L.knob_y0, cz),)}),)),
        Step((Move(("cap_cassette",), ((0, 0, 26),)), Move(("cap_takeup",), ((0, 0, 26),))),
             "Try both caps: each drops into its housing's opening and rests on the step.\n"
             "Keep them off for loading; they go on before the door closes."),
    ]


# --------------------------------------------------------------------------- #
# Can every part get in?
# --------------------------------------------------------------------------- #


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
    scene = EmbreeScene(robust=True)
    TriangleMesh(scene, target.astype(np.float32))
    met = scene.run((points + 1e-3 * way).astype(np.float32), np.tile(way.astype(np.float32), (n, 1)),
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


def blocked_ways(ins: Insert, parts: dict[str, cq.Workplane]) -> dict[str, float]:
    """Every leg of a way in ``steps`` on which a part would run into what is
    there by then, with how much of it (mm2, ``in_the_way``): empty if the
    manuals keep their promise. ``parts``: ``solids``. The last leg of a
    tilted part is a swing, which is not followed: the bearing it turns in
    allows that (``Layout.hub_tilt_deg``)."""
    mesh = {name: triangles(solid.val(), 0.02) for name, solid in parts.items()}

    def follow(n: str, step: Step, there: list[str]) -> Iterator[tuple[str, float]]:
        """One step's legs, with what it adds to ``there``."""
        on_table: list[str] = []
        for sub in step.first:
            yield from follow(f"{n}, beforehand", sub, on_table)
        for move in step.moves:
            held = np.concatenate([triangles(move.tilted(parts[k]).val(), 0.02) if move.tilt_deg else mesh[k]
                                   for k in move.names])
            legs = move.legs[:-1] if move.tilt_deg else move.legs
            for leg in legs if there else ():
                fixed = np.concatenate([mesh[k] for k in there if k not in move.presses])
                yield f"step {n}: {', '.join(move.names)} from {leg[0]}", in_the_way(held, fixed, leg)
            there += move.names

    there = ["body"]
    found = [hit for n, step in enumerate(steps(ins), 1) for hit in follow(str(n), step, there)]
    return {leg: round(area, 2) for leg, area in found if area > TOUCH}
