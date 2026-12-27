# SPDX-License-Identifier: GPL-3.0-or-later
#
# Saburo: daylight that leaks into a closed box.
# Copyright (C) 2026 Mark Span
"""
How much daylight reaches the film in a closed box through its narrow gaps,
and how long until the film shows it. Triangles in, lux out (mm, cd/m2, lux);
no CAD and no Saburo parameters, so ``saburo.py`` can check a design with it
and the tests can check it against known solutions.

The method is Monte Carlo ray tracing in three dimensions:

* Every opening is covered by a *mouth*, a few triangles that light has to
  cross on its way in. Rays set off inwards from random points on it, as many
  each way as an even sky sends through it. One mouth may lie behind another:
  light counts at the first that it crosses, and goes on through the next.
* Where a ray meets a wall it goes on in a new direction with the few percent
  that a black wall throws back (``Finish``). Some walls are matt whatever the
  others are like: felt, paint.
* Most rays soon go out again the way they came. Each of those still inside
  then goes on as several, which share its light and go their own ways: so
  even far inside a labyrinth there are always enough to count.
* It ends on the film, which counts it, or on its way out through a mouth, or
  when next to nothing of it is left.

A mouth that nobody thought of would be a leak that nobody sees. So
``DarkBox.strays`` looks for them: it sends light from the film round the box
with walls that swallow nothing, and lists where any gets out other than
through a mouth.

Accuracy: a gap's width counts to the second or third power and the walls'
blackness once per bounce, so read the times as "about", within a factor of
three or so for given walls. The two finishes, dull and shiny, bracket what a
black print does.
"""
from __future__ import annotations

import math
import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import numpy as np
from embreex.mesh_construction import TriangleMesh
from embreex.rtcore_scene import EmbreeScene

SKY = 3000.0            # cd/m2: open shade, or an overcast sky (the sun's light is ten times as much)
SPEED_POINT = 0.8       # lux s: ISO x the least exposure that a film shows (ISO 6)
CLEAR = 2e-4            # mm: rays start this far off the surface they leave, so they do not meet it again
FADED = 1e-9            # share of its light at which a ray is dropped: a million such rays would not show
MAX_BOUNCES = 60        # ... and the most walls it may meet
MAX_SPLIT = 8           # a ray goes on as this many at most from one wall
OUTSIDE_BOUNCES = 3     # light may reach a mouth by this many bounces off the outside
RAYS_AT_ONCE = 200_000  # rays traced together: what fits the processor's cache
BATCHES = 8             # parts that every count is split in; their spread gives its error


@dataclass(frozen=True)
class Finish:
    """What a wall throws back of the light that falls on it."""

    diffuse: float      # share thrown back evenly in all directions
    index: float = 1.0  # refractive index of a glossy skin, which mirrors by Fresnel's law; 1: no gloss


DULL = Finish(0.05)         # matt black: a dull print, felt, paint
SHINY = Finish(0.04, 1.55)  # black plastic, as smooth as glass: at a glancing angle it is a mirror


@dataclass(frozen=True)
class Fog:
    """Daylight on the film (``DarkBox.fog``), per mouth and film cell."""

    lux: np.ndarray     # (mouths, cells)
    error: np.ndarray   # (mouths, cells): its standard error
    area: np.ndarray    # (cells,): mm2

    def sure(self, mouth: int | None = None) -> np.ndarray:
        """Lux on every film cell, through one mouth or all of them together,
        less its standard error: what has come for sure. A single ray that
        found a way through counts for nothing; a leak sends many."""
        if mouth is not None:
            return self.lux[mouth] - self.error[mouth]
        return self.lux.sum(axis=0) - np.sqrt((self.error ** 2).sum(axis=0))

    def most(self, mouth: int | None = None) -> float:
        """Lux where the film is brightest, as far as the count can tell: the
        brightest cell's (``sure``), or the film's mean if that is more. The
        mean counts every ray, so it shows a leak whose light lands all over
        the film, too thinly for any one cell to be sure of it."""
        everywhere = self.lux.sum(axis=0) if mouth is None else self.lux[mouth]
        return float(max(self.sure(mouth).max(), np.average(everywhere, weights=self.area)))

    @property
    def brightest(self) -> int:
        """The film cell that gets the most light."""
        return int(self.sure().argmax())

    def seconds(self, iso: float, mouth: int | None = None) -> float:
        """How long until a film of speed ``iso`` shows the light where it is
        brightest (``mouth``: ``most``); inf if none has come."""
        lux = self.most(mouth)
        return SPEED_POINT / iso / lux if lux > 0 else math.inf


def triangle_normals(tri: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(unit normals, areas) of (n, 3, 3) triangles; a normal points to where
    the corners run anticlockwise."""
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    twice = np.linalg.norm(cross, axis=1)
    return cross / np.maximum(twice, 1e-30)[:, None], twice / 2


def quads_to_triangles(quads: np.ndarray) -> np.ndarray:
    """(2 n, 3, 3) triangles of (n, 4, 3) quads: quad i is triangles 2 i and 2 i + 1."""
    return quads[:, [[0, 1, 2], [0, 2, 3]]].reshape(-1, 3, 3)


def scatter(normal: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Random directions off surfaces with these normals, as a dull surface
    sends its light out: by the cosine to the normal."""
    n = len(normal)
    r, phi = np.sqrt(rng.random(n)), 2 * np.pi * rng.random(n)
    a, b, c = r * np.cos(phi), r * np.sin(phi), np.sqrt(1 - r * r)
    x, y, z = normal.T
    sign = np.where(z < 0, -1.0, 1.0)                       # two directions square to the normal, without branches
    k = -1.0 / (sign + z)                                    # (Duff and others, JCGT 6-1, 2017)
    m = x * y * k
    return np.stack([a * (1 + sign * x * x * k) + b * m + c * x,
                     a * sign * m + b * (sign + y * y * k) + c * y,
                     -a * sign * x - b * y + c * z], axis=1)


def mirrored_share(cosine: np.ndarray, index: float) -> np.ndarray:
    """Share of unpolarised light that a smooth surface mirrors, by its
    cosine to the normal (Fresnel)."""
    if index == 1.0:
        return np.zeros_like(cosine)
    inside = np.sqrt(1 - (1 - cosine ** 2) / index ** 2)
    across = (cosine - index * inside) / (cosine + index * inside)
    along = (inside - index * cosine) / (inside + index * cosine)
    return (across ** 2 + along ** 2) / 2


class DarkBox:
    """A closed box to follow light in."""

    def __init__(self, walls: np.ndarray, film: np.ndarray, mouths: list[np.ndarray], matt: np.ndarray | None = None):
        """``walls``: (n, 3, 3) triangles of everything solid, their corners
        anticlockwise seen from the air. Solids may touch or overlap.
        ``film``: (m, 4, 3) cells, flat quads that swallow the light on both
        faces. ``mouths``: for each opening its (k, 3, 3) triangles, corners
        anticlockwise seen from inside the box. ``matt``: (n,) whether a wall
        is ``DULL``, whatever finish the light is followed with; none is, if
        left out."""
        cells = quads_to_triangles(film)
        self.cell_area = triangle_normals(cells)[1].reshape(-1, 2).sum(axis=1)
        self.mouths = mouths
        everything = np.concatenate([walls, cells, *mouths])
        self._normal = triangle_normals(everything)[0]
        self._film0, self._mouth0 = len(walls), len(walls) + len(cells)
        self._film = film
        self._matt = np.zeros(len(walls), bool) if matt is None else matt
        self._scene = EmbreeScene(robust=True)
        TriangleMesh(self._scene, everything.astype(np.float32))

    def _next(self, at: np.ndarray, way: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Follow rays to what they meet: its triangle (-1: nothing), the
        place, and the surface's normal there."""
        hit = self._scene.run(at.astype(np.float32), way.astype(np.float32), output=1)
        met = hit["primID"]
        return met, at + way * hit["tfar"][:, None], self._normal[met]

    def _next_inside(self, at: np.ndarray, way: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """``_next`` for light that is in the box: only from inside does it
        meet a mouth. One that it crosses inwards lies behind the mouth that it
        came in by, and does not stop it."""
        met, at, normal = self._next(at, way)
        while len(inwards := np.flatnonzero((met >= self._mouth0) & ((way * normal).sum(axis=1) > 0))):
            beyond = at[inwards] + way[inwards] * CLEAR
            met[inwards], at[inwards], normal[inwards] = self._next(beyond, way[inwards])
        return met, at, normal

    def _on_wall(self, met: np.ndarray, way: np.ndarray, normal: np.ndarray) -> np.ndarray:
        """Which rays met a wall from its air side. One that meets a wall
        from behind had started inside a solid, where another one touches it."""
        return (met >= 0) & (met < self._film0) & ((way * normal).sum(axis=1) < 0)

    def _bounce(self, met: np.ndarray, at: np.ndarray, way: np.ndarray, normal: np.ndarray, finish: Finish,
                rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Off the walls that rays have ``met``: where they start again, which
        way, and the share of their light that goes along."""
        cosine, matt = -(way * normal).sum(axis=1), self._matt[met]
        mirrored = np.where(matt, 0.0, mirrored_share(np.clip(cosine, 0, 1), finish.index))      # DULL has no gloss
        kept = mirrored + np.where(matt, DULL.diffuse, finish.diffuse) * (1 - mirrored)
        out = scatter(normal, rng)
        mirror = rng.random(len(way)) * kept < mirrored
        out[mirror] = way[mirror] + 2 * cosine[mirror, None] * normal[mirror]
        return at + normal * CLEAR, out, kept

    def _daylight(self, at: np.ndarray, way: np.ndarray, finish: Finish, rng: np.random.Generator) -> np.ndarray:
        """How bright it is outside, seen from ``at`` along ``way``, in shares
        of the sky: 1 for the sky, less off the box's own outside, 0 from
        inside a solid or another mouth."""
        light, share, rays = np.zeros(len(at)), np.ones(len(at)), np.arange(len(at))
        for _ in range(OUTSIDE_BOUNCES + 1):
            met, at, normal = self._next(at, way)
            light[rays[met < 0]] = share[met < 0]
            on = self._on_wall(met, way, normal)
            at, way, kept = self._bounce(met[on], at[on], way[on], normal[on], finish, rng)
            rays, share = rays[on], share[on] * kept
        return light

    def _batch(self, mouth: int, finish: Finish, rays: int, seed: int) -> np.ndarray:
        """Share of the light an open sky would send into a mouth that lands
        on each film cell, from ``rays`` rays."""
        rng = np.random.default_rng((seed, mouth))
        tri = self.mouths[mouth]
        normal, area = triangle_normals(tri)
        pick = rng.choice(len(tri), rays, p=area / area.sum())
        u, v = np.sqrt(rng.random((rays, 1))), rng.random((rays, 1))
        corner = tri[pick]
        at = corner[:, 0] * (1 - u) + corner[:, 1] * (u * (1 - v)) + corner[:, 2] * (u * v)
        normal = normal[pick]
        way = scatter(normal, rng)
        # as many rays go in as there is light where they come from
        lit = rng.random(rays) < self._daylight(at - normal * CLEAR, -way, finish, rng)
        at, way, share = (at + normal * CLEAR)[lit], way[lit], np.ones(int(lit.sum()))
        landed = np.zeros(len(self._film))
        for _ in range(MAX_BOUNCES):
            met, at, normal = self._next_inside(at, way)
            on_film = (met >= self._film0) & (met < self._mouth0)
            landed += np.bincount((met[on_film] - self._film0) // 2, share[on_film], len(landed))
            on = np.flatnonzero(self._on_wall(met, way, normal) & (share > FADED))
            if not len(on):
                break
            copies = max(1, min(MAX_SPLIT, rays // len(on)))
            on = np.repeat(on, copies)
            at, way, kept = self._bounce(met[on], at[on], way[on], normal[on], finish, rng)
            share = share[on] / copies * kept
        return landed / rays

    def fog(self, finish: Finish, rays: int = 1_600_000, sky: float = SKY, seed: int = 1) -> Fog:
        """Daylight on every film cell, with ``rays`` rays through each
        mouth, under an even sky of ``sky`` cd/m2."""
        per_batch = max(1, math.ceil(rays / BATCHES / RAYS_AT_ONCE))
        jobs = [(mouth, batch, part) for mouth in range(len(self.mouths)) for batch in range(BATCHES)
                for part in range(per_batch)]
        size = math.ceil(rays / BATCHES / per_batch)
        with ThreadPoolExecutor(os.cpu_count()) as pool:
            done = pool.map(lambda j: self._batch(j[0], finish, size, seed + j[1] * per_batch + j[2]), jobs)
            landed = np.zeros((len(self.mouths), BATCHES, len(self._film)))
            for (mouth, batch, _), share in zip(jobs, done, strict=True):
                landed[mouth, batch] += share / per_batch
        mouth_area = np.array([triangle_normals(tri)[1].sum() for tri in self.mouths])
        lux = landed * (math.pi * sky * mouth_area)[:, None, None] / self.cell_area
        return Fog(lux.mean(axis=1), lux.std(axis=1, ddof=1) / math.sqrt(BATCHES), self.cell_area)

    def strays(self, rays: int = 200_000, bounces: int = 40, seed: int = 1) -> np.ndarray:
        """Where light gets out other than through a mouth: (n, 3) last
        places it left from, none if the walls and the mouths close the box.

        Rays start on both faces of the film and wander, thrown back whole
        by every wall, for ``bounces`` walls or until they leave."""
        def wander(part: int) -> np.ndarray:
            """One share of the rays."""
            rng = np.random.default_rng((seed, part))
            count = math.ceil(rays / parts)
            tri = quads_to_triangles(self._film)
            normal, area = triangle_normals(tri)
            pick = rng.choice(len(tri), count, p=area / area.sum())
            face = normal[pick] * rng.choice((-1.0, 1.0), count)[:, None]
            at, way, out = tri[pick].mean(axis=1) + face * CLEAR, scatter(face, rng), []
            for _ in range(bounces):
                met, there, normal = self._next(at, way)
                out.append(at[met < 0])
                on_film = (met >= self._film0) & (met < self._mouth0)
                normal[on_film] *= -np.sign((way[on_film] * normal[on_film]).sum(axis=1))[:, None]
                on = on_film | self._on_wall(met, way, normal)
                at = there[on] + normal[on] * CLEAR
                way = scatter(normal[on], rng)
            return np.concatenate(out)

        parts = max(1, math.ceil(rays / RAYS_AT_ONCE))
        with ThreadPoolExecutor(os.cpu_count()) as pool:
            return np.concatenate(list(pool.map(wander, range(parts))))
