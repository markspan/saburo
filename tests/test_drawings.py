# SPDX-License-Identifier: GPL-3.0-or-later
"""What ``python drawings.py`` works out before it draws: which positions it
measures, the parameter sheets' layout, where a parameter acts and where its
tag goes. The script itself takes minutes, so these are checked here on their
own."""
import dataclasses
import itertools
import math

import cadquery as cq
import pytest

from drawings import (
    ISO,
    MARGIN,
    ORD_APART,
    ORD_MAX,
    PAGE_H,
    PAGE_W,
    PARAM_SHEET_ROWS,
    VIEWS,
    Meta,
    Sheet,
    draw_part,
    draw_tags,
    free_spot,
    mm,
    parameter_sheets,
    part_builder,
    project,
    project_together,
    stations,
    view_axes,
)
from saburo import (
    Effect,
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


def test_nothing_is_measured_twice():
    """Each of the three axes gets its sizes and positions in one view only."""
    measured = [tuple(map(abs, axis)) for view in VIEWS
                for axis, gives in zip(view_axes(view.eye, view.right), view.measured, strict=True) if gives]
    assert sorted(measured) == [(0, 0, 1), (0, 1, 0), (1, 0, 0)]


def test_only_a_few_positions_are_measured():
    """A stair of nine steps, the higher the wider: the ``ORD_MAX`` widest
    treads that are not next to an end of the part. The floor of a small
    notch does not count."""
    treads, x, block = [1, 2, 3, 4, 5, 6, 7, 8, 9], 0.0, None
    for k, wide in enumerate(treads):
        step = box(x, 46.0, 0, 10, 2.0 * k, 2.0 * k + 2.0)
        x, block = x + wide, step if block is None else block.union(step)
    heights = stations(block.val(), (0, 0, 1))
    assert heights == [10.0, 12.0, 14.0, 16.0]
    assert len(heights) == ORD_MAX and min(heights) > ORD_APART * 18 and max(heights) < (1 - ORD_APART) * 18
    assert stations(box(0, 40, 0, 40, 0, 10).cut(box(0, 2, 0, 2, 5, 11)).val(), (0, 0, 1)) == []


def test_measurements_have_no_idle_digits():
    """One digit after the point, and none where it is a zero."""
    assert [mm(v) for v in (5.0, 24.44, 0.96, 120.0)] == ["5", "24.4", "1", "120"]


def test_round_faces_have_no_lines_between_their_facets():
    """A prism of 48 sides shows its outline and its ends, as a cylinder
    does; one of 8 sides is meant to have edges, and shows them."""
    def drawn(sides: int) -> tuple[int, float]:
        """How many visible lines run along the prism seen from the side, and
        how wide it is drawn."""
        prism = cq.Workplane("XY").polygon(sides, 20).extrude(30).val()
        lines, _ = project(prism, (1, 0, 0), (0, 1, 0))
        along = [line for line in lines if max(q[1] for q in line) - min(q[1] for q in line) > 29]
        ends = [q[0] for line in lines for q in line]
        return len(along), max(ends) - min(ends)

    assert drawn(48) == (2, pytest.approx(20, abs=0.05))
    assert drawn(8)[0] > 3


@pytest.mark.parametrize("size", [9.3, 46.0, 93.0])
def test_labels_stay_on_the_sheet(size, monkeypatch):
    """A part that only just fits at its scale (10:1, 2:1, 1:1): everything
    written round its views is inside the frame, and nothing touches the
    views' titles."""
    drawn: list[Sheet] = []
    monkeypatch.setattr(Sheet, "save", lambda sheet, pdf, own: drawn.append(sheet))
    step = box(0, 0.6, 0, 0.5, 0, 0.5).union(box(0, 0.2, 0, 0.5, 0, 1)).val().scale(size)
    draw_part("step", cq.Workplane(obj=step), Meta("Step"), 1, 1, None, [], "", {})
    [sheet] = drawn
    page, to_mm = sheet.fig.canvas.get_renderer(), sheet.ax.transData.inverted()
    boxes = {text: text.get_window_extent(page).transformed(to_mm) for text in sheet.ax.texts if text.get_text()}
    for text, at in boxes.items():
        assert MARGIN < at.x0 and at.x1 < PAGE_W - MARGIN and MARGIN < at.y0 and at.y1 < PAGE_H - MARGIN, text
    titles = [text for text in boxes if text.get_text() in {view.name for view in (*VIEWS, ISO)}]
    assert len(titles) == 4
    assert not [(a, b) for a in titles for b in boxes if a is not b and boxes[a].overlaps(boxes[b])]


def test_a_part_hides_what_lies_behind_it():
    """Seen from -Y: a small block right behind a big one cannot be seen, one
    that sticks out above it shows only there. On its own each shows whole."""
    def heights(lines: list) -> tuple[float, float]:
        """The lowest and the highest place that a part's lines reach."""
        up = [q[1] for line in lines for q in line]
        return min(up), max(up)

    front = box(0, 20, 0, 1, 0, 10).val()
    hidden, higher = box(5, 15, 3, 4, 2, 8).val(), box(5, 15, 3, 4, 2, 14).val()
    lens = (0, -1, 0), (1, 0, 0)
    seen = project_together([front, hidden, higher], *lens)
    assert heights(seen[0]) == pytest.approx((0, 10)) and seen[1] == []
    assert heights(seen[2]) == pytest.approx((10, 14))
    assert heights(project(higher, *lens)[0]) == pytest.approx((2, 14))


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


def test_a_tag_hides_no_dot():
    """Two parameters act close together, the second just where the tag of
    the first would go: that tag moves on, so that both dots show."""
    effects = [Effect("regions", ((centre, (*centre, *centre)),), 1.0) for centre in ((0, 0, 0), (2.8, 0, 2.8))]
    sheet, views = Sheet(), [(lambda q: q, (-100, -100, 100, 100))] * len(VIEWS)
    assert draw_tags(sheet, effects, views, [400, 200, 200], []) == ["P1", "P2"]
    dots = [line.get_xydata()[0] for line in sheet.ax.lines if line.get_marker() == "o"]
    assert [tuple(dot) for dot in dots] == [(0, 0), (2.8, 2.8)]
    for tag in sheet.ax.texts:
        x, y = tag.get_position()
        assert not any(abs(u - x) < 1.55 and abs(v - y) < 1.3 for u, v in dots)


def test_what_acts_all_over_a_part_gets_no_tag():
    """On a 40 x 20 x 10 block: a parameter that changes all of it is only
    listed, one that acts at a corner or moves one end is tagged, in order."""
    everywhere, corner, end = (Effect("regions", ((centre, reach),), size) for centre, reach, size in (
        ((20, 10, 5), (0, 0, 0, 40, 20, 10), 9.0), ((38, 18, 8), (36, 16, 6, 40, 20, 10), 5.0),
        ((40, 10, 5), (40, 0, 0, 40.1, 20, 10), 1.0)))
    views = [(lambda q: q, (-100, -100, 100, 100))] * len(VIEWS)
    assert draw_tags(Sheet(), [everywhere, corner, end], views, [400, 800, 200], []) == ["", "P1", "P2"]
