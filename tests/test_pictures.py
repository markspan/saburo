# SPDX-License-Identifier: GPL-3.0-or-later
"""The colour pictures of ``pictures.py``, taken of a few small solids: what
is where on the page, what hides what, and which edges get a line."""
import dataclasses

import numpy as np
import pytest

from pictures import BAND_COLOUR, LINE_COLOUR, Mesh, Piece, Shot, View, rgb, take
from saburo import box, cyl_y, triangles

DPI = 100.0
PAPER = "#ffffff"
RED, BLUE = "#e02020", "#2040e0"
ABOVE = View((0, 0, 1), up=(0, 1, 0))               # X to the right, Y up


def piece(solid, colour: str = RED, **how) -> Piece:
    """A solid in a colour."""
    return Piece(Mesh.of(triangles(solid.val())), colour, **how)


def pixel(shot: Shot, picture: np.ndarray, point: tuple[float, float, float]) -> np.ndarray:
    """The colour (0 to 1) that ``picture`` has where ``shot`` says a point of
    the model comes on the page."""
    x, y = shot.on_page(point)
    return picture[int((shot.box[3] - y) * DPI / 25.4), int((x - shot.box[0]) * DPI / 25.4)] / 255


def share(picture: np.ndarray, colour: str) -> float:
    """How much of the picture has this very colour."""
    return float((np.abs(picture / 255 - rgb(colour)).max(axis=2) < 0.02).mean())


def test_a_point_comes_where_the_shot_says():
    """Two blocks side by side, on a page box that does not start at zero:
    each colour is where its block should be, and paper between them."""
    shot = Shot.fit([piece(box(0, 10, 0, 10, 0, 10)), piece(box(20, 30, 0, 10, 0, 10), BLUE)], ABOVE,
                    (40, 30, 100, 70), PAPER)
    picture = take(shot, DPI)
    assert picture.shape == (round(40 * DPI / 25.4), round(60 * DPI / 25.4), 3)
    red, paper, blue = (pixel(shot, picture, (x, 5, 10)) for x in (5, 15, 25))
    assert red[0] > 2 * red[1:].max() and blue[2] > 2 * blue[:2].max()
    assert paper == pytest.approx((1, 1, 1))


def test_what_lies_behind_is_hidden():
    """A small blue block under a red one does not show from above, but does
    from below."""
    pieces = [piece(box(0, 10, 0, 10, 5, 10)), piece(box(3, 7, 3, 7, 0, 4), BLUE)]
    for view, shows in ((ABOVE, False), (View((0, 0, -1), up=(0, 1, 0)), True)):
        shot = Shot.fit(pieces, view, (0, 0, 40, 40), PAPER)
        at = pixel(shot, take(shot, DPI), (5, 5, 5))
        assert (at[2] > at[0]) == shows


def test_only_what_is_new_glows():
    """The band runs round a new piece, outside it, and round no other."""
    old, new = piece(box(0, 10, 0, 10, 0, 10)), piece(box(20, 30, 0, 10, 0, 10), BLUE, new=True)
    shot = Shot.fit([old, new], ABOVE, (0, 0, 60, 40), PAPER, margin=4.0)
    picture = take(shot, DPI)
    glow = np.abs(picture / 255 - rgb(BAND_COLOUR)).max(axis=2) < 0.1
    columns = np.flatnonzero(glow.any(axis=0)) * 25.4 / DPI
    edges = [shot.on_page((x, 0, 0))[0] for x in (20, 30)]
    assert edges[0] - 1.5 < columns.min() < edges[0] and edges[1] < columns.max() < edges[1] + 1.5
    assert share(take(dataclasses.replace(shot, pieces=(old,)), DPI), BAND_COLOUR) == 0


def test_a_line_runs_along_edges_and_not_between_facets():
    """A block seen from a corner has a dark line where two faces meet; a
    cylinder, which is all facets, has none across its side."""
    corner = View((1, -1, 0))
    shot = Shot.fit([piece(box(0, 10, 0, 10, 0, 10))], corner, (0, 0, 40, 40), PAPER)
    assert pixel(shot, take(shot, DPI), (10, 0, 5)).max() < rgb(LINE_COLOUR).max() + 0.25
    shot = Shot.fit([piece(cyl_y(5, 0, 10, 0, 0))], View((1, 0, 0)), (0, 0, 40, 40), PAPER)
    picture = take(shot, DPI)
    across = [pixel(shot, picture, (5, 5, z))[0] for z in np.linspace(-3.5, 3.5, 60)]
    assert min(across) > 0.4 and np.abs(np.diff(across)).max() < 0.06


def test_a_close_up_shows_its_window():
    """The box that ``window`` marks on the overview is what the close-up
    shows: its corners are the close-up's corners."""
    pieces = [piece(box(0, 60, 0, 30, 0, 10))]
    whole = Shot.fit(pieces, ABOVE, (10, 10, 90, 60), PAPER)
    close = Shot.fit(pieces, ABOVE, (100, 20, 160, 80), PAPER, focus=[(5, 5, 10), (15, 15, 10)], margin=5.0)
    x0, y0, x1, y1 = whole.window(close)
    half = 30 / close.scale                                     # mm of the model from the close-up's middle to its edge
    assert (x0, y0) == pytest.approx(whole.on_page((10 - half, 10 - half, 10)))
    assert (x1, y1) == pytest.approx(whole.on_page((10 + half, 10 + half, 10)))
    assert close.scale == pytest.approx(5.0)


def test_small_parts_are_not_blown_up():
    """``largest`` caps the scale; without it the piece fills its box."""
    small = [piece(box(0, 2, 0, 2, 0, 2))]
    assert Shot.fit(small, ABOVE, (0, 0, 44, 44), PAPER).scale == pytest.approx(20.0)
    assert Shot.fit(small, ABOVE, (0, 0, 44, 44), PAPER, largest=1.5).scale == pytest.approx(1.5)
