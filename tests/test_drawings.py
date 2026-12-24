# SPDX-License-Identifier: GPL-3.0-or-later
"""What ``python drawings.py`` works out before it draws: the parameter
sheets' layout, where a parameter acts and where its tag goes. The script
itself takes minutes, so these are checked here on their own."""
import dataclasses
import itertools
import math

import cadquery as cq
import pytest

from drawings import PARAM_SHEET_ROWS, free_spot, parameter_sheets, part_builder
from saburo import (
    Insert,
    Layout,
    Params,
    _face_keys,
    _middle,
    _movement,
    _solid_regions,
    box,
    cyl_y,
    parameter_docs,
    parameter_effect,
)

P = Params()
L = Layout(P)
DOCS = parameter_docs(P)


def section(title: str, n: int) -> list:
    """``n`` parameters under one section title."""
    return [dataclasses.replace(DOCS[0], section=title)] * n


def test_every_parameter_has_its_row():
    """The sheets list each parameter once, in source order, in at most two
    columns that end above the title block."""
    sheets = parameter_sheets(DOCS)
    columns = list(itertools.chain.from_iterable(sheets))
    assert [d for rows in columns for _, d in rows if d is not None] == DOCS
    assert all(1 <= len(sheet) <= 2 for sheet in sheets)
    assert all(0 < len(rows) <= PARAM_SHEET_ROWS for rows in columns)


def test_a_section_title_stays_with_its_parameters():
    """A title that would end a column moves on with its first parameter;
    one that still has room for a parameter below it stays."""
    [[left, right]] = parameter_sheets(section("first", PARAM_SHEET_ROWS - 2) + section("second", 3))
    assert len(left) == PARAM_SHEET_ROWS - 1 and right[0] == ("second", None)
    [[left, right]] = parameter_sheets(section("first", PARAM_SHEET_ROWS - 3) + section("second", 3))
    assert len(left) == PARAM_SHEET_ROWS and left[-2] == ("second", None) and right[0][1] is not None


def test_a_longer_list_takes_more_sheets():
    """However many parameters the model gets, none is left out."""
    long = DOCS * 3
    sheets = parameter_sheets(long)
    assert len(sheets) > len(parameter_sheets(DOCS))
    assert sum(d is not None for sheet in sheets for rows in sheet for _, d in rows) == len(long)


def test_a_ring_is_shown_by_a_point_in_its_material():
    """A tag points at what changed, not at the hole in its middle."""
    ring = cyl_y(5, 0, 1, 2, 0).cut(cyl_y(4, -1, 2, 2, 0)).val().Solids()[0]
    assert _middle(ring).toTuple() == pytest.approx((2, 0.5, 4.5))
    assert _middle(cyl_y(5, 0, 1, 2, 0).val()).toTuple() == pytest.approx((2, 0.5, 0))


def test_a_failed_comparison_is_noticed():
    """A part and its nudged copy differ in a small region; if they seem to
    have nothing in common, the comparison failed and gives no regions."""
    cube = box(0, 1, 0, 1, 0, 1).val()
    [(middle, _, volume)] = _solid_regions(cube, box(0, 1.1, 0, 1, 0, 1).val())
    assert middle.x == pytest.approx(1.05) and volume == pytest.approx(0.1)
    assert _solid_regions(cube, cube.translate(cq.Vector(5, 0, 0))) is None


def test_a_part_that_grows_has_not_moved():
    """A block with a boss on one end, moved on, longer at that end (most of
    its faces go along) and longer at both ends."""
    def block(x0: float, x1: float) -> cq.Shape:
        """The block from x0 to x1, its boss beyond that."""
        return box(x0, x1, 0, 2, 0, 3).union(box(x1 - 0.1, x1 + 0.5, 0.5, 1.5, 1, 2)).val()

    base = block(0, 1)
    assert _movement(base, base.translate(cq.Vector(0.1, 0, -0.2))).toTuple() == pytest.approx((0.1, 0, -0.2))
    for grown in (block(0, 1.1), block(-0.1, 1.1)):
        assert _movement(base, grown).toTuple() == (0, 0, 0)


def test_a_part_that_also_moves_is_tagged_where_it_changes():
    """More wall round the knob shafts' bearings puts the advance knob
    further out and widens its neck, higher teeth lift the sprocket: the tags
    belong on the neck and on the two rows of teeth."""
    def places(part: str, name: str) -> list[tuple[float, float, float]]:
        """Where parameter ``name`` acts on ``part``, in assembly coordinates."""
        build = part_builder(part)
        return [at for at, _ in parameter_effect(P, name, build, build(Insert(P)).val()).regions]

    [(x, y, z)] = places("knob_advance", "mech.bearing_wall")
    assert math.dist((x, z), L.takeup_c) == pytest.approx(L.boss_r, abs=0.11) and L.knob_rim_y < y < L.knob_y0
    rows = sorted(y for _, y, _ in places("capstan_roller", "mech.tooth_h"))
    assert rows == pytest.approx([-P.film.perf_row_y, P.film.perf_row_y], abs=0.1)


def test_faces_are_recognised_whatever_the_last_bits_say():
    """Centres and areas at half a hundredth or thousandth, a hair to either side."""
    block = box(0, 0.01, 0, 0.35, 0, 0.35).val()
    for hair in (1e-9, -1e-9):
        assert _face_keys(block.translate(cq.Vector(hair, hair, hair))) == _face_keys(block)
        assert _face_keys(box(0, 0.01, 0, 0.35, 0, 0.35 + hair).val()) == _face_keys(block)


def test_tags_keep_clear_of_the_bore_labels():
    """The first free place round the point, past a label and another tag."""
    label, tag, cell = (0.8, 0.8, 10.0, 6.0), (-5.0, 1.5, -1.0, 4.1), (-20, -20, 20, 20)
    x0, y0, x1, y1 = free_spot(0, 0, 3.0, 2.6, [label, tag], cell)
    for bx0, by0, bx1, by1 in (label, tag):
        assert x1 <= bx0 or bx1 <= x0 or y1 <= by0 or by1 <= y0
    assert (x1 - x0, y1 - y0) == pytest.approx((3.0, 2.6))
