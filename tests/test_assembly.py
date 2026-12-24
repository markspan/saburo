# SPDX-License-Identifier: GPL-3.0-or-later
"""The steps in ``assembly.py`` that both manuals show: they use every part
once, every part gets in the way its arrow says, and a wrong way is found.
The parts are built once for all of these tests, in a few seconds."""
import copy
import dataclasses
import itertools
import math
from collections import Counter

import pytest

from assembly import NUMBERS, OFF, TOUCH, Assembly, Move, in_the_way, part_of, rod_of, run_in
from saburo import PRINT_COPIES, Insert, Params, box, triangles

ARROW_MIN = 8.0         # mm: a shorter arrow hardly shows which way it goes


@pytest.fixture(scope="module")
def assembly() -> Assembly:
    """The insert's parts and the steps that put them together."""
    return Assembly(Insert(Params()))


def with_steps(assembly: Assembly, steps: list) -> Assembly:
    """The same parts, put together in other steps."""
    other = copy.copy(assembly)
    other.steps = steps
    return other


def test_every_part_goes_in_once(assembly):
    """The body lies ready; all other parts and rods come in at one step
    each, and what the steps ask for is what gets printed and cut."""
    used = [name for step in assembly.steps for name in step.new]
    assert sorted(["body", *used]) == sorted(assembly.parts)
    needs = sum((Counter(step.needs) for step in assembly.steps), Counter(body=1))
    assert {name: n for name, n in needs.items() if not rod_of(name)} == {
        name: PRINT_COPIES.get(name, (1, ""))[0] for name in NUMBERS}
    assert sorted(rod_of(name) for name in needs if rod_of(name)) == sorted(r.key for r in assembly.ins.rods())


def test_parts_are_numbered_in_the_order_of_the_steps(assembly):
    """Whoever lays the parts out by number finds each step's together."""
    numbers = [[NUMBERS[part_of(name)] for name in step.new if not rod_of(name)] for step in assembly.steps]
    assert all(max(now) < min(later) for now, later in itertools.pairwise(numbers))


def test_every_part_gets_in_the_way_its_arrow_shows(assembly):
    """No part runs into what is there by then."""
    assert assembly.blocked_ways() == {}


def test_a_wrong_way_is_found(assembly):
    """What an earlier manual showed: the idler roller and the click wheel
    from the rear, through the body. And the click wheel after the gear,
    whose teeth are then in its way."""
    roller, sprocket, wheel, gear = assembly.steps[:4]
    from_rear = [dataclasses.replace(step, moves=(Move(step.moves[0].names, ((0, 0, 24),)),))
                 for step in (roller, wheel)]
    found = with_steps(assembly, from_rear).blocked_ways()
    assert len(found) == 2 and min(found.values()) > 5 * TOUCH
    [(where, area)] = with_steps(assembly, [roller, sprocket, gear, wheel]).blocked_ways().items()
    assert "detent_wheel" in where and area > 5 * TOUCH


def test_a_unit_is_shown_whole(assembly):
    """What a step puts together beforehand is one picture on the table: all
    its parts, an arrow for each that comes in, the first one lying ready."""
    [step] = [step for step in assembly.steps if len(step.first) > 1]
    assert step.unit.new == step.whole.new and not step.unit.first
    assert step.unit.start(step.unit.new[0]) == (0, 0, 0)
    assert len(assembly.arrows(step.unit, [])) == sum(bool(move.way) for move in step.unit.moves) > 2


def test_every_arrow_is_long_enough_to_read(assembly):
    """Each move that has a way has an arrow, at least ``ARROW_MIN`` long."""
    for _, step, there in assembly.numbered():
        arrows = assembly.arrows(step, there)
        moves = [move for part in (step, *step.first) for move in part.moves if move.way]
        assert len(arrows) == len(moves)
        for line in arrows:
            assert sum(map(math.dist, line, line[1:])) >= ARROW_MIN


def test_a_peg_fits_its_hole_or_does_not():
    """A 2 x 2 peg from above into a 2.2 hole, a 1.8 one, and one that is
    wide enough but 0.5 to the side."""
    peg, way = triangles(box(-1, 1, -1, 1, 0, 5).val()), ((0, 0, 20), (0, 0, 0))
    block = box(-10, 10, -10, 10, -5, 5)

    def left(half: float, aside: float = 0.0) -> float:
        """What stands in the peg's way over a hole ``2 half`` wide."""
        hole = box(aside - half, aside + half, -half, half, -1, 6)
        return in_the_way(peg, triangles(block.cut(hole).val()), way)

    assert left(1.1) == 0
    assert left(0.9) == pytest.approx(4 - 1.8 ** 2, rel=0.1)
    assert left(1.1, aside=0.5) == pytest.approx(2 * 0.4, rel=0.1)


def test_an_arrow_ends_where_its_part_goes_in():
    """The peg's front hovers 20 above the bottom of its hole, whose mouth is
    15 below: there the arrow ends, and beside nothing at the way's end."""
    peg = triangles(box(-1, 1, -1, 1, 0, 5).val())
    block = box(-10, 10, -10, 10, -5, 5).cut(box(-1.1, 1.1, -1.1, 1.1, 0, 6))
    way = ((0, 0, 20), (0, 0, 0))
    start, end = run_in(peg, triangles(block.val()), way)
    assert start == pytest.approx((0, 0, 20)) and end == pytest.approx((0, 0, 5), abs=0.01)
    _, end = run_in(peg, triangles(box(5, 6, -1, 1, 0, 30).val()), way)
    assert end == pytest.approx((0, 0, 0), abs=0.01)
    assert OFF < ARROW_MIN / 4
