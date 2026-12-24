# SPDX-License-Identifier: GPL-3.0-or-later
#
# Saburo: shaded colour pictures of solids.
# Copyright (C) 2026 Mark Span
"""
Shaded colour pictures of solids, in the way of a construction toy's building
instructions: bright colours, soft light, a dark line along every edge, and a
glowing band round what is new. Triangles in, pixels out; no CAD and no
Saburo parameters.

A picture is planned first and taken later. ``Shot.fit`` places the pieces in
a box on a page, which is quick, and ``Shot.on_page`` then says where any
point of the model comes: so arrows and labels are drawn on top without
looking at the pixels. ``take`` works those out, which takes seconds, so the
shots of a whole booklet can be shared out over the processor's cores.

How ``take`` works: parallel rays through a grid of points, ``FINE`` times as
fine as the pixels, find which piece is seen there, how far off it is and
which way its surface faces. From that follow

* the light: a lamp at the upper left, and a sky all round of which other
  pieces may hide a part. So corners and pockets come out darker, and a part
  seems to stand in front of what is behind it;
* the lines: where neighbouring points show two pieces, a step in depth or a
  crease. The facets of a round face meet at less than ``CREASE_DEG``: they
  are shaded as one, and get no line;
* the band: every point near a new piece.
"""
from __future__ import annotations

import math
from collections.abc import Iterable, Iterator
from dataclasses import dataclass

import numpy as np
from embreex.mesh_construction import TriangleMesh
from embreex.rtcore_scene import EmbreeScene
from scipy import ndimage

from light import triangle_normals

FINE = 3                            # points per pixel, each way
TILE = 256                          # pixels: a picture is worked out in squares of this side, to save memory
CREASE_DEG = 28.0                   # flat faces that meet at less than this are facets of a round one
STEP = 0.3                          # mm: a difference in depth from which a line is drawn
OUTLINE_W, CREASE_W = 0.20, 0.11    # mm on the page: lines round a piece, and along its creases
BAND_W = 0.8                        # mm on the page: the band round new pieces
LINE_COLOUR, BAND_COLOUR = "#15181c", "#ffb800"
LAMP = (-0.44, 0.72, 0.54)          # towards the lamp: to the right, up and towards the eye, as seen
SHADE = 0.42                        # brightness of a face that gets no light at all, so that no pocket is black
LAMP_SHARE, SKY_SHARE = 0.40, 0.27  # ... and what lamp and sky add to one that gets all of theirs
SKY_POINTS = 72                     # the sky's light comes from this many directions all round
SKY_REACH = 22.0                    # mm: what stands further off hides none of it
GLOSS, SHARPNESS = 0.55, 24.0       # the lamp's reflection in metal: how strong, how narrow

Point = tuple[float, float, float]
Box = tuple[float, float, float, float]     # x0, y0, x1, y1


def unit(v: Iterable[float]) -> np.ndarray:
    """A vector made 1 long."""
    v = np.asarray(tuple(v), float)
    return v / np.linalg.norm(v)


def rgb(colour: str) -> np.ndarray:
    """(red, green, blue), 0 to 1, of "#rrggbb"."""
    return np.array([int(colour[i:i + 2], 16) for i in (1, 3, 5)]) / 255


@dataclass(frozen=True)
class View:
    """Parallel projection: ``eye`` points from the model towards the viewer,
    ``up`` is the model direction that points up on the page."""

    eye: Point
    up: Point = (0.0, 0.0, 1.0)

    @property
    def d(self) -> tuple[float, ...]:
        """Towards the eye, 1 long."""
        return tuple(unit(self.eye).tolist())

    @property
    def x(self) -> tuple[float, ...]:
        """To the right on the page, 1 long, in model directions."""
        return tuple(unit(np.cross(self.up, self.d)).tolist())

    @property
    def y(self) -> tuple[float, ...]:
        """Up on the page, 1 long, in model directions."""
        return tuple(np.cross(self.d, self.x).tolist())

    def to2d(self, p: Point) -> tuple[float, float]:
        """Where a model point is seen: mm to the right and up."""
        return float(np.dot(p, self.x)), float(np.dot(p, self.y))


@dataclass(frozen=True, eq=False)
class Mesh:
    """A solid's skin: triangles, and at each of their corners the direction
    that the smooth face there looks to."""

    triangles: np.ndarray           # (n, 3, 3)
    normals: np.ndarray             # (n, 3, 3)

    @classmethod
    def of(cls, triangles: np.ndarray) -> Mesh:
        """The mesh of these triangles. A corner's direction is the mean of
        the triangles round that point, each by its angle there, but only of
        those within ``CREASE_DEG`` of its own triangle: so round faces
        come out round and edges stay sharp."""
        flat, _ = triangle_normals(triangles)
        side = np.roll(triangles, -1, axis=1) - triangles
        side /= np.maximum(np.linalg.norm(side, axis=2, keepdims=True), 1e-12)
        angle = np.arccos(np.clip(-(side * np.roll(side, 1, axis=1)).sum(axis=2), -1, 1)).ravel()
        _, point = np.unique(np.round(triangles.reshape(-1, 3), 4), axis=0, return_inverse=True)
        point = point.ravel()
        # every pair of corners (a, b) at one point: b runs through all those that share a's
        order, count = np.argsort(point, kind="stable"), np.bincount(point)
        first = np.cumsum(count) - count
        a = np.repeat(np.arange(len(point)), count[point])
        nth = np.arange(len(a)) - np.repeat(np.cumsum(count[point]) - count[point], count[point])
        b = order[first[point[a]] + nth]
        near = (flat[a // 3] * flat[b // 3]).sum(axis=1) > math.cos(math.radians(CREASE_DEG))
        a, b = a[near], b[near]
        total = np.stack([np.bincount(a, angle[b] * flat[b // 3, k], len(point)) for k in range(3)], axis=1)
        length = np.linalg.norm(total, axis=1, keepdims=True)
        smooth = np.where(length > 1e-9, total / np.maximum(length, 1e-9), np.repeat(flat, 3, axis=0))
        return cls(triangles, smooth.reshape(-1, 3, 3))

    def moved(self, by: Point) -> Mesh:
        """The mesh, moved."""
        return Mesh(self.triangles + np.asarray(by, float), self.normals)


@dataclass(frozen=True, eq=False)
class Piece:
    """One solid in a picture."""

    mesh: Mesh
    colour: str                     # "#rrggbb"
    new: bool = False               # gets the glowing band
    metal: bool = False             # mirrors the lamp


@dataclass(frozen=True, eq=False)
class Shot:
    """A picture to be taken: the pieces, from where they are seen, and where
    on the page they come."""

    pieces: tuple[Piece, ...]
    view: View
    box: Box                        # the picture's place on the page, mm
    scale: float                    # page mm per model mm
    centre: tuple[float, float]     # what is seen (``View.to2d``) in the middle of the box
    background: str = "#ffffff"

    @classmethod
    def fit(cls, pieces: Iterable[Piece], view: View, box: Box, background: str = "#ffffff",
            also: Iterable[Point] = (), focus: Iterable[Point] = (), margin: float = 2.0,
            largest: float = math.inf) -> Shot:
        """The shot that fills ``box``, ``margin`` mm clear all round, with
        the pieces and the points ``also`` (where arrows go); or with just
        the points ``focus``, so that the pieces may run out of the
        picture. At most ``largest`` times life size."""
        pieces, focus = tuple(pieces), np.asarray(list(focus), float).reshape(-1, 3)
        shown = focus if len(focus) else np.concatenate(
            [np.asarray(list(also), float).reshape(-1, 3), *(piece.mesh.triangles.reshape(-1, 3) for piece in pieces)])
        seen = shown @ np.array([view.x, view.y]).T
        low, high = seen.min(axis=0), seen.max(axis=0)
        room = np.array([box[2] - box[0], box[3] - box[1]]) - 2 * margin
        scale = float(min((room / np.maximum(high - low, 1e-6)).min(), largest))
        return cls(pieces, view, box, scale, tuple(((low + high) / 2).tolist()), background)

    def on_page(self, point: Point) -> tuple[float, float]:
        """Where a model point comes on the page, mm."""
        u, v = self.view.to2d(point)
        x0, y0, x1, y1 = self.box
        return (x0 + x1) / 2 + (u - self.centre[0]) * self.scale, (y0 + y1) / 2 + (v - self.centre[1]) * self.scale

    def window(self, close: Shot) -> Box:
        """The part of this picture that ``close``, taken from the same side,
        shows: a box on this one's page."""
        half = [(close.box[k + 2] - close.box[k]) / 2 / close.scale for k in (0, 1)]
        middle = [(self.box[k] + self.box[k + 2]) / 2 + (close.centre[k] - self.centre[k]) * self.scale
                  for k in (0, 1)]
        return (middle[0] - half[0] * self.scale, middle[1] - half[1] * self.scale,
                middle[0] + half[0] * self.scale, middle[1] + half[1] * self.scale)


def sky_directions(n: int) -> np.ndarray:
    """``n`` directions spread evenly all round (a Fibonacci spiral)."""
    k = np.arange(n) + 0.5
    z, turn = 1 - 2 * k / n, k * math.pi * (3 - math.sqrt(5))
    r = np.sqrt(1 - z * z)
    return np.stack([r * np.cos(turn), r * np.sin(turn), z], axis=1)


@dataclass(frozen=True, eq=False)
class Seen:
    """What a grid of rays meets: the first surface behind each point."""

    piece: np.ndarray               # (rows, columns): index of the piece, -1 for none
    depth: np.ndarray               # (rows, columns): mm from where the rays start
    normal: np.ndarray              # (rows, columns, 3): the smooth face's direction, turned to the eye
    slope: np.ndarray               # (rows, columns, 2): the depth's growth to the right and down, mm per mm


class Stage:
    """The pieces of a shot, ready for rays."""

    def __init__(self, shot: Shot):
        """Put every piece's triangles in one scene."""
        self.shot = shot
        self.triangles = np.concatenate([p.mesh.triangles for p in shot.pieces])
        self.normals = np.concatenate([p.mesh.normals for p in shot.pieces])
        self.piece = np.repeat(np.arange(len(shot.pieces)), [len(p.mesh.triangles) for p in shot.pieces])
        self.axes = np.array([shot.view.x, shot.view.y, shot.view.d])
        self.front = float((self.triangles @ self.axes[2]).max()) + 5.0       # the rays start on this plane
        self.scene = EmbreeScene(robust=True)
        TriangleMesh(self.scene, self.triangles.astype(np.float32))
        self.lamp = unit(LAMP) @ self.axes
        self.sky = sky_directions(SKY_POINTS)
        self.colours = np.array([rgb(p.colour) for p in shot.pieces])
        self.metal = np.array([p.metal for p in shot.pieces])
        self.new = np.array([p.new for p in shot.pieces])

    def look(self, right: np.ndarray, up: np.ndarray) -> tuple[Seen, np.ndarray]:
        """What the points at these places (``View.to2d``) show, one column
        for each of ``right`` and one row for each of ``up``, and the
        points themselves on the surfaces, (rows, columns, 3)."""
        x, y, d = self.axes
        start = (right[None, :, None] * x + up[:, None, None] * y + self.front * d).reshape(-1, 3)
        rays = np.broadcast_to((-d).astype(np.float32), start.shape).copy()
        hit = self.scene.run(start.astype(np.float32), rays, query="INTERSECT", output=1)
        triangle = hit["primID"]
        some = np.maximum(triangle, 0)
        u, v = hit["u"][:, None], hit["v"][:, None]
        a, b, c = np.moveaxis(self.normals[some], 1, 0)
        normal = (1 - u - v) * a + u * b + v * c
        normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-9)
        normal *= np.where(normal @ d < 0, -1.0, 1.0)[:, None]
        flat = np.where(triangle[:, None] >= 0, hit["Ng"], d)
        facing = flat @ d
        facing = np.where(np.abs(facing) < 1e-6 * np.linalg.norm(flat, axis=1), np.inf, facing)
        slope = np.stack([flat @ x / facing, -(flat @ y) / facing], axis=1)
        depth = np.where(triangle >= 0, hit["tfar"], 1e6)
        shape = (len(up), len(right))
        seen = Seen(np.where(triangle >= 0, self.piece[some], -1).reshape(shape), depth.reshape(shape),
                    normal.reshape(*shape, 3), slope.reshape(*shape, 2))
        return seen, (start - depth[:, None] * d).reshape(*shape, 3)

    def open_sky(self, points: np.ndarray, normals: np.ndarray) -> np.ndarray:
        """Share of the sky's light that reaches each point: a direction
        counts by its cosine to the normal, unless something stands before
        it within ``SKY_REACH``."""
        light, most = np.zeros(len(points)), np.full(len(points), 1e-9)
        start = (points + 2e-3 * normals + 2e-3 * self.axes[2]).astype(np.float32)
        for way in self.sky:
            cosine = normals @ way
            lit = np.flatnonzero(cosine > 0.03)
            rays = np.broadcast_to(way.astype(np.float32), (len(lit), 3)).copy()
            hidden = self.scene.run(start[lit], rays, dists=np.full(len(lit), SKY_REACH, np.float32),
                                    query="OCCLUDED") >= 0
            most[lit] += cosine[lit]
            light[lit] += cosine[lit] * ~hidden
        return light / most

    def shade(self, seen: Seen, sky: np.ndarray) -> np.ndarray:
        """(rows, columns, 3): the colours, lit by lamp and sky; the
        background where there is no piece."""
        lamp = np.maximum(seen.normal @ self.lamp, 0.0)
        glance = np.maximum(seen.normal @ unit(self.lamp + self.axes[2]), 0.0) ** SHARPNESS
        gloss = np.where(self.metal[seen.piece], GLOSS * glance, 0.0)
        light = SHADE + LAMP_SHARE * lamp + SKY_SHARE * sky
        out = self.colours[seen.piece] * light[..., None] + gloss[..., None]
        out[seen.piece < 0] = rgb(self.shot.background)
        return np.clip(out, 0.0, 1.0)


def lines(seen: Seen, pitch: float) -> tuple[np.ndarray, np.ndarray]:
    """Where lines run on a grid of points ``pitch`` mm apart: (rows,
    columns) masks of the points beside an outline and beside a crease."""
    outline, crease = (np.zeros(seen.piece.shape, bool) for _ in range(2))
    for axis in (1, 0):                                         # each point and the next: to the right, then down
        a, b = ((slice(None, -1), slice(1, None)) if axis == 0 else
                ((slice(None), slice(None, -1)), (slice(None), slice(1, None))))
        steep = np.minimum(*(np.abs(seen.slope[k][..., 1 - axis]) for k in (a, b))) * pitch
        jump = np.abs(seen.depth[a] - seen.depth[b]) > STEP + 2 * steep
        round_it = (seen.piece[a] != seen.piece[b]) | jump
        bend = (seen.normal[a] * seen.normal[b]).sum(axis=-1) < math.cos(math.radians(CREASE_DEG))
        along_it = bend & ~round_it & (seen.piece[a] >= 0)
        for k in (a, b):
            outline[k] |= round_it
            crease[k] |= along_it
    return outline, crease


def widened(mask: np.ndarray, by: float) -> np.ndarray:
    """The points of a mask and those within ``by`` grid steps of it."""
    return mask | (ndimage.distance_transform_edt(~mask) <= by) if mask.any() else mask


def _tiles(rows: int, columns: int) -> Iterator[tuple[slice, slice]]:
    """The squares that a picture is worked out in."""
    for r in range(0, rows, TILE):
        for c in range(0, columns, TILE):
            yield slice(r, min(r + TILE, rows)), slice(c, min(c + TILE, columns))


def take(shot: Shot, dpi: float = 220.0) -> np.ndarray:
    """The picture that ``shot`` plans, for a page printed at ``dpi``: (rows,
    columns, 3) bytes, filling ``shot.box``."""
    stage = Stage(shot)
    fine = dpi / 25.4 * FINE                                    # points per mm on the page
    rows, columns = (round((shot.box[k + 2] - shot.box[k]) * dpi / 25.4) for k in (1, 0))
    pad = FINE * math.ceil(((BAND_W + OUTLINE_W) * fine + 2) / FINE)        # whole pixels, so that lines and band run on
    line, band = rgb(LINE_COLOUR), rgb(BAND_COLOUR)
    out = np.empty((rows, columns, 3), np.uint8)
    for r, c in _tiles(rows, columns):
        right = (np.arange(c.start * FINE - pad, c.stop * FINE + pad) + 0.5) - columns * FINE / 2
        down = (np.arange(r.start * FINE - pad, r.stop * FINE + pad) + 0.5) - rows * FINE / 2
        seen, points = stage.look(shot.centre[0] + right / fine / shot.scale,
                                  shot.centre[1] - down / fine / shot.scale)
        if (seen.piece < 0).all():
            out[r, c] = np.round(255 * rgb(shot.background))
            continue
        # the sky's light at the middle of each pixel, for all of its points
        middle = np.s_[FINE // 2::FINE, FINE // 2::FINE]
        there = seen.piece[middle] >= 0
        sky = np.ones(there.shape)
        sky[there] = stage.open_sky(points[middle][there], seen.normal[middle][there])
        sky = sky.repeat(FINE, axis=0).repeat(FINE, axis=1)[:seen.piece.shape[0], :seen.piece.shape[1]]
        picture = stage.shade(seen, sky)
        outline, crease = lines(seen, 1 / fine / shot.scale)
        new = (seen.piece >= 0) & stage.new[seen.piece]
        picture[widened(crease, CREASE_W / 2 * fine - 1)] = line
        picture[widened(outline, OUTLINE_W / 2 * fine - 1)] = line
        if new.any():
            off = ndimage.distance_transform_edt(~new)
            picture[(off > OUTLINE_W / 2 * fine) & (off <= (OUTLINE_W / 2 + BAND_W) * fine)] = band
        inner = picture[pad:picture.shape[0] - pad, pad:picture.shape[1] - pad]
        blocks = inner.reshape(r.stop - r.start, FINE, c.stop - c.start, FINE, 3)
        out[r, c] = np.round(255 * blocks.mean(axis=(1, 3)))
    return out
