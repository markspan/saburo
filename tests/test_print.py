# SPDX-License-Identifier: GPL-3.0-or-later
"""The two checks that look at the built parts the way a printer and a hand
do: no wall is too thin to be printed, and nothing comes out of its place by
itself. Each is tried on a shape whose answer is known, and on a fault that a
version of this design had. (``python saburo.py`` runs both on every part.)"""
import dataclasses

import pytest

import cadquery as cq
from saburo import (
    NOSE_BEARING_MIN,
    NOZZLE,
    PRINT_POSE,
    Insert,
    Params,
    box,
    hold_report,
    layer,
    on_bed,
    thin_walls,
    triangles,
    yz_prism,
)

P = Params()


def variant(**mech) -> Insert:
    """The insert with some ``Mech`` values changed."""
    return Insert(dataclasses.replace(P, mech=dataclasses.replace(P.mech, **mech)))


def test_a_layer_is_what_a_slicer_cuts():
    """A block with a hole through it, and a pillar in that hole: a layer has
    both, and not what lies between them."""
    part = box(0, 10, 0, 10, 0, 5).cut(box(2, 8, 2, 8, -1, 6)).union(box(4, 6, 4, 6, 0, 5))
    cut = layer(triangles(part.val()), 2.3)
    assert cut.area == pytest.approx(100 - 36 + 4)
    assert len(cut.geoms) == 2


@pytest.mark.parametrize(("part", "nozzle", "thin"), [
    (box(0, 20, 0, 0.9, 0, 5), 0.4, False), (box(0, 20, 0, 0.7, 0, 5), 0.4, True),
    (box(0, 20, 0, 0.7, 0, 5), 0.2, False), (box(0, 20, 0, 0.7, 0, 0.7), 0.4, False),
    (yz_prism([(0, 0), (6, 0), (3, 3)], 0, 20), 0.4, False)],
    ids=["two lines wide", "less", "less, with a finer nozzle", "hardly a layer", "the edge of a slope"])
def test_a_thin_wall_is_found(part, nozzle, thin):
    """Two printed lines make a wall. Less does not, unless it is only a layer
    or two high, as where two slopes of 45 degrees meet."""
    assert bool(thin_walls(part, nozzle)) == thin


def test_wall_check_catches_the_first_foot():
    """At the dark slide's end the insert stands on a foot 1.1 wide. The first
    recess for the felt went down into it, and left an edge of 0.6 mm over the
    whole width of the back. The wall check finds that one, and nothing now."""
    def found(ins: Insert) -> list[dict]:
        """The thin walls of the end plate there, as the body prints."""
        return thin_walls(on_bed(ins.end_plate(+1).cut(ins.seal_recess(+1)), PRINT_POSE["body"]), NOZZLE)

    assert found(Insert(P)) == []
    x0, y0, x1, y1 = found(variant(seal_slim_w=4.0))[0]["box"]
    assert x1 - x0 == pytest.approx(0.6, abs=0.05) and y1 - y0 > 60


def test_hold_check_catches_a_loose_carrier():
    """The pressure plate's springs push on the carrier, and in the first
    version nothing kept that in: its ends only lay in the side walls. With a
    nose in a window at each end it cannot go anywhere; without, it can."""
    def held(ins: Insert) -> dict:
        """What holds the carrier between the side walls."""
        return hold_report({"body": ins.side_walls(8.0), "plate_carrier": ins.plate_carrier()}, {"plate_carrier": ()})

    now, flat = held(Insert(P)), held(variant(carrier_nose=0.0))
    assert now["ok"] and min(now["noses_bear_mm2"].values()) >= NOSE_BEARING_MIN
    assert not flat["ok"]
    assert "plate_carrier +Z" in flat["loose"] and "plate_carrier -Z" in flat["loose"]


def test_hold_check_knows_what_has_to_come_out():
    """A cap that lies in an opening may leave it to the rear, and has to: a
    roof over it is a fault too."""
    ring, cap = box(-9, 9, -9, 9, 0, 5).cut(box(-5, 5, -5, 5, 1, 6)), box(-4.9, 4.9, -4.9, 4.9, 1, 5)
    roof: cq.Workplane = box(-9, 9, -9, 9, 5.1, 6)
    carrier = Insert(P).plate_carrier().translate((0, 0, 50))
    for body, stuck in ((ring, []), (ring.union(roof), ["cap_cassette +Z"])):
        found = hold_report({"body": body, "cap_cassette": cap, "plate_carrier": carrier}, {"cap_cassette": ()})
        assert (found["loose"], found["stuck"]) == ([], stuck)
