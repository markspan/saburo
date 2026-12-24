# SPDX-License-Identifier: GPL-3.0-or-later
"""The colour manual (``build_manual.py``) before its pictures are taken: the
colours, the arrows, the film with its perforations, and that everything on
a page is on the page. ``python build_manual.py`` itself takes minutes."""
import itertools
import math

import numpy as np
import pytest
from embreex.mesh_construction import TriangleMesh
from embreex.rtcore_scene import EmbreeScene
from shapely.geometry import LineString, Point
from shapely.geometry import box as rectangle

from assembly import NUMBERS, Assembly
from assembly_manual import H, W
from build_manual import (
    COLOURS,
    Kit,
    arrow_shape,
    back_page,
    contrast,
    felt_page,
    film_mesh,
    film_pages,
    grid,
    ink_on,
    step_pages,
)
from pictures import rgb
from saburo import Insert, Params

FILM = Params().film


@pytest.fixture(scope="module")
def kit() -> Kit:
    """The coloured pieces, built once."""
    return Kit(Assembly(Insert(Params())))


def oklab(colour: str) -> np.ndarray:
    """A colour in OKLab, times 100, where distances are what the eye sees."""
    c = rgb(colour)
    light = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    lms = np.cbrt(np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
                            [0.0883024619, 0.2817188376, 0.6299787005]]) @ light)
    return 100 * np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
                           [0.0259040371, 0.7827717662, -0.8086757660]]) @ lms


def test_every_part_has_a_colour_of_its_own():
    """All parts have one, no two look alike, and their numbers read on it."""
    assert list(COLOURS) == list(NUMBERS)
    assert min(math.dist(oklab(a), oklab(b)) for a, b in itertools.combinations(COLOURS.values(), 2)) > 6
    assert min(contrast(ink_on(colour), colour) for colour in COLOURS.values()) >= 4.5


@pytest.mark.parametrize("line", [
    [(0, 0), (30, 0)],
    [(0, 0), (0, -20), (12, -20)],
    [(10 * math.cos(a), 10 * math.sin(a)) for a in np.linspace(0, 4.8, 40)],
    [(0, 0), (3, 0)],
], ids=["straight", "bent", "round", "short"])
def test_an_arrow_follows_its_line_and_ends_at_its_tip(line):
    """In one piece from the first point to the last, and nowhere wider than
    its head."""
    width = 2.0
    shape = arrow_shape(line, width)
    assert shape.geom_type == "Polygon" and shape.is_valid
    assert shape.distance(Point(line[0])) < 1.1 and shape.exterior.distance(Point(line[-1])) < 1e-6
    assert LineString(line).buffer(1.25 * width + 0.01).contains(shape)


def test_film_has_its_perforations():
    """Straight film, ten perforations long: two rows of 2.8 x 2 holes at the
    film's pitch, one of them where it was asked for; cut lengthwise it
    keeps one row."""
    ins, length = Insert(Params()), 10 * FILM.perf_pitch
    mesh = film_mesh(ins, [(0.0, 0.0), (length, 0.0)], hole_at=3.0, y0=-90.0)

    def area(triangles: np.ndarray) -> float:
        """Of all triangles together."""
        a, b, c = np.moveaxis(triangles, 1, 0)
        return float(np.linalg.norm(np.cross(b - a, c - a), axis=1).sum() / 2)

    def film_at(x: float, y: float) -> bool:
        """Whether there is film at (x, y)."""
        scene = EmbreeScene()
        TriangleMesh(scene, mesh.triangles.astype(np.float32))
        return bool(scene.run(np.array([[x, y, 5]], np.float32), np.array([[0, 0, -1]], np.float32),
                              query="OCCLUDED")[0] >= 0)

    assert area(mesh.triangles) == pytest.approx(FILM.width * length - 2 * 10 * FILM.perf_h * 2.0)
    for n in (0, 4):
        x = 3.0 + n * FILM.perf_pitch
        assert not film_at(x, FILM.perf_row_y) and not film_at(x, -FILM.perf_row_y) and film_at(x, 0.0)
        assert film_at(x + FILM.perf_pitch / 2, FILM.perf_row_y)
    half = film_mesh(ins, [(0.0, 0.0), (length, 0.0)], hole_at=3.0, y0=0.0)
    assert area(half.triangles) == pytest.approx(area(mesh.triangles) / 2)


def test_the_film_lies_on_the_teeth(kit):
    """Seen from outside, the lowest tooth on the cassette's side stands in a
    perforation in both rows, with film between them."""
    (kx, kz), diagonal = kit.ins.L.capstan_c, np.array([1, 0, -1]) / math.sqrt(2)
    scene = EmbreeScene()
    TriangleMesh(scene, kit.film(kit.film_line()).mesh.triangles.astype(np.float32))
    starts = np.array([np.array([kx, y, kz]) + 4.5 * diagonal for y in (-FILM.perf_row_y, 0, FILM.perf_row_y)])
    covered = scene.run(starts.astype(np.float32), np.tile(-diagonal, (3, 1)).astype(np.float32),
                        dists=np.full(3, 2.5, np.float32), query="OCCLUDED") >= 0
    assert covered.tolist() == [False, True, False]


def test_the_tongue_ends_in_the_slot(kit):
    """The film's end lies in the take-up's slot, on its middle, and touches
    the core nowhere else."""
    L, m = kit.ins.L, kit.ins.p.mech
    (tx, tz), line = L.takeup_c, LineString(kit.tongue_line())
    slot = rectangle(tx + m.leader_slot_offset - m.leader_slot_w / 2, tz - 20,
                     tx + m.leader_slot_offset + m.leader_slot_w / 2, tz + 20)
    core = Point(tx, tz).buffer(m.takeup_core_r - 0.05, 64)
    in_core = line.intersection(core)
    assert in_core.length > 5.0 and slot.buffer(-FILM.thickness / 2).contains(in_core)


def test_a_grid_fills_its_box():
    """Six boxes, in reading order, a gap between them."""
    boxes = grid((10, 20, 100, 80), 3, 2, gap=3.0)
    assert boxes[0][3] == boxes[2][3] == 80 and boxes[3][1] == 20 and boxes[5][2] == pytest.approx(100)
    for a, b in itertools.combinations([rectangle(*at) for at in boxes], 2):
        assert a.distance(b) >= 3.0 - 1e-9


def test_everything_stays_on_the_page(kit):
    """No picture runs off its page or half over another one: they lie beside
    each other, or one within the other."""
    leaves = [leaf for n, step, there in kit.assembly.numbered() for leaf in step_pages(kit, n, step, there, False)]
    leaves += [felt_page(kit, 9), *film_pages(kit, 10), back_page(kit, 11)]
    page = rectangle(0, 0, W, H)
    for leaf in leaves:
        boxes = [rectangle(*shot.box) for shot in leaf.shots]
        assert boxes and all(page.contains(at) for at in boxes)
        for a, b in itertools.combinations(boxes, 2):
            assert a.intersection(b).area < 1e-6 or a.contains(b) or b.contains(a)
