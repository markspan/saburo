# SPDX-License-Identifier: GPL-3.0-or-later
"""The light tracing in ``light.py`` against known solutions."""
import math

import numpy as np
import pytest

from light import (
    BATCHES,
    DULL,
    SHINY,
    SPEED_POINT,
    DarkBox,
    Finish,
    Fog,
    mirrored_share,
    quads_to_triangles,
    triangle_normals,
)

BLACK = Finish(0.0)     # swallows all light
SKY = 1000.0            # cd/m2


def quad(*corners: tuple[float, float, float]) -> np.ndarray:
    """One flat quad, its corners anticlockwise seen from the air."""
    return np.array([corners], dtype=float)


def box_inside(x: float, y: float, z: float, lids: bool = True) -> dict[str, np.ndarray]:
    """The inner faces of a box from the origin to (x, y, z), as quads by
    name; without ``lids`` open at z = 0 and at the far end."""
    faces = {
        "x0": quad((0, 0, 0), (0, y, 0), (0, y, z), (0, 0, z)), "x1": quad((x, 0, 0), (x, 0, z), (x, y, z), (x, y, 0)),
        "y0": quad((0, 0, 0), (0, 0, z), (x, 0, z), (x, 0, 0)), "y1": quad((0, y, 0), (x, y, 0), (x, y, z), (0, y, z)),
        "z0": quad((0, 0, 0), (x, 0, 0), (x, y, 0), (0, y, 0)), "z1": quad((0, 0, z), (0, y, z), (x, y, z), (x, 0, z))}
    return faces if lids else {name: q for name, q in faces.items() if name[0] != "z"}


def round_inside(radius: float, rows: int, columns: int) -> np.ndarray:
    """(rows, columns, 4, 3) flat quads of a sphere's inside, from pole to pole."""
    a = np.linspace(0, math.pi, rows + 1)[:, None]
    b = np.linspace(0, 2 * math.pi, columns + 1)[None]
    p = radius * np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a) * np.ones_like(b)], axis=-1)
    return np.stack([p[:-1, :-1], p[:-1, 1:], p[1:, 1:], p[1:, :-1]], axis=2)


def test_a_slit_passes_what_its_shape_lets_through():
    """Between two black plates ``g`` apart and ``l`` deep, light comes only
    straight through: the share sqrt(1 + (l / g)^2) - l / g of what falls on
    the slit (crossed strings), for a long slit."""
    g, deep, along = 1.0, 6.0, 1200.0
    walls = np.concatenate([quads_to_triangles(q) for q in box_inside(along, g, deep, lids=False).values()])
    film = quad((0, 0, 0), (along, 0, 0), (along, g, 0), (0, g, 0))
    mouth = quads_to_triangles(quad((0, 0, deep), (0, g, deep), (along, g, deep), (along, 0, deep)))
    fog = DarkBox(walls, film, [mouth]).fog(BLACK, rays=400_000, sky=SKY)
    assert fog.lux[0, 0] == pytest.approx(math.pi * SKY * (math.sqrt(1 + deep ** 2) - deep), rel=0.02)


def test_a_mouth_behind_another_changes_nothing():
    """Light counts at the first mouth that it crosses. A second one further
    down the same slit neither stops it nor counts it again."""
    g, deep, along = 1.0, 6.0, 1200.0
    walls = np.concatenate([quads_to_triangles(q) for q in box_inside(along, g, deep, lids=False).values()])
    film = quad((0, 0, 0), (along, 0, 0), (along, g, 0), (0, g, 0))
    outer, inner = (quads_to_triangles(quad((0, 0, z), (0, g, z), (along, g, z), (along, 0, z)))
                    for z in (deep, deep - 0.02))
    alone = DarkBox(walls, film, [outer]).fog(BLACK, rays=200_000, sky=SKY).lux[0, 0]
    first, second = DarkBox(walls, film, [outer, inner]).fog(BLACK, rays=200_000, sky=SKY).lux[:, 0]
    assert first == pytest.approx(alone, rel=0.02)
    assert second < 0.02 * alone


def test_light_that_bounces_in_a_sphere_ends_up_even():
    """In a dull sphere all light spreads evenly however often it bounces: each
    place gets the light that comes in, over the sphere's area, times
    1 / (1 - r (1 - f)), with r the share the wall throws back and f the
    film's and the mouth's share of the area, which throw back nothing."""
    skin = round_inside(10.0, 24, 48)
    film, mouth = skin[12], quads_to_triangles(skin[4, :1])
    rest = (skin[:4], skin[4, 1:], skin[5:12], skin[13:])
    walls = np.concatenate([part.reshape(-1, 4, 3) for part in rest])
    box = DarkBox(quads_to_triangles(walls), film, [mouth])
    r, way_in = 0.6, triangle_normals(mouth)[1].sum()
    whole = triangle_normals(quads_to_triangles(skin.reshape(-1, 4, 3)))[1].sum()
    swallowed = (box.cell_area.sum() + way_in) / whole
    lux = box.fog(Finish(r), rays=400_000, sky=SKY).lux[0]
    assert lux.mean() == pytest.approx(math.pi * SKY * way_in / whole / (1 - r * (1 - swallowed)), rel=0.02)
    assert lux.std() < 0.05 * lux.mean()


def test_gloss_follows_fresnel():
    """Straight on, a smooth surface mirrors ((n - 1) / (n + 1))^2; along it,
    everything; and 9.2 % of even light for n = 1.5."""
    assert mirrored_share(np.array([1.0]), 1.5)[0] == pytest.approx(0.04)
    assert mirrored_share(np.array([1e-6]), 1.5)[0] == pytest.approx(1.0, abs=1e-4)
    share = np.sqrt((np.arange(100_000) + 0.5) / 100_000)                 # cosines of even light
    assert mirrored_share(share, 1.5).mean() == pytest.approx(0.092, abs=0.001)
    assert not mirrored_share(share, Finish(0.05).index).any()


def lux_through_a_slit(finish: Finish, *matt: str) -> float:
    """Light through a slit 1 mm wide, 30 deep and 200 long. Its walls have
    this finish, but for the ones that are matt (their names in
    ``box_inside``)."""
    faces = box_inside(200, 1, 30, lids=False)
    walls = np.concatenate([quads_to_triangles(q) for q in faces.values()])
    film = quad((0, 0, 0), (200, 0, 0), (200, 1, 0), (0, 1, 0))
    mouth = quads_to_triangles(quad((0, 0, 30), (0, 1, 30), (200, 1, 30), (200, 0, 30)))
    box = DarkBox(walls, film, [mouth], matt=np.repeat([name in matt for name in faces], 2))
    return box.fog(finish, rays=100_000).lux[0, 0]


def test_a_glossy_slit_passes_more():
    """The gloss that a glancing ray meets is why a print's shine counts."""
    assert lux_through_a_slit(SHINY) > 2 * lux_through_a_slit(DULL)


def test_felt_and_paint_stay_matt_between_shiny_walls():
    """A matt wall throws back as little as a dull one, however shiny the
    others are: with all its walls matt a slit passes just what a dull one
    does, with one of its two plates matt something in between."""
    dull, shiny = lux_through_a_slit(DULL), lux_through_a_slit(SHINY)
    assert lux_through_a_slit(SHINY, "x0", "x1", "y0", "y1") == pytest.approx(dull)
    assert 1.2 * dull < lux_through_a_slit(SHINY, "y0") < shiny / 1.2


def test_a_forgotten_opening_is_found():
    """In a closed box no light strays; with one wall left out it does, and
    the places it last left lie inside the box."""
    faces = box_inside(10, 10, 10)
    film = quad((2, 2, 1), (8, 2, 1), (8, 8, 1), (2, 8, 1))

    def strays(*left_out: str) -> np.ndarray:
        """Where light gets out of the box without these walls."""
        walls = np.concatenate([quads_to_triangles(q) for name, q in faces.items() if name not in left_out])
        return DarkBox(walls, film, [quads_to_triangles(faces["z1"])[:0]]).strays(rays=20_000)

    assert len(strays()) == 0
    out = strays("x1")
    assert len(out) > 1000 and (out > -1e-3).all() and (out < 10 + 1e-3).all()


def test_seconds_until_a_film_shows_it():
    """The least exposure a film of speed S shows is 0.8 / S lux seconds, at
    its brightest place, light from all openings together or from one."""
    lux = np.array([[0.0, 1e-3], [0.0, 1e-3], [1.5e-3, 0.0]])
    fog = Fog(lux, np.zeros((3, 2)), np.ones(2))
    assert fog.brightest == 1
    assert fog.seconds(400) == pytest.approx(SPEED_POINT / 400 / 2e-3)
    assert fog.seconds(400, mouth=2) == pytest.approx(SPEED_POINT / 400 / 1.5e-3)
    assert Fog(np.zeros((1, 2)), np.zeros((1, 2)), np.ones(2)).seconds(400) == math.inf


def test_one_ray_is_no_leak():
    """Light that came in one of the batches only is not sure to have landed
    on that cell, so only the film's mean counts it; light that came alike in
    all of them is."""
    one = np.zeros(BATCHES)
    one[3] = 1e-3
    area = np.array([1.0, 3.0])
    for batches, sure, most in ((one, 0.0, one.mean() / 4), (np.full(BATCHES, 1e-3), 1e-3, 1e-3)):
        lux, error = (np.array([[v, 0.0]]) for v in (batches.mean(), batches.std(ddof=1) / math.sqrt(BATCHES)))
        fog = Fog(lux, error, area)
        assert fog.sure()[0] == pytest.approx(sure, abs=1e-12)
        assert fog.most() == pytest.approx(most)
