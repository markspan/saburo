# SPDX-License-Identifier: GPL-3.0-or-later
"""The back as it is, by the caliper, the photos and the answers of
2026-12-26: its film rails lie off the middle between its end walls, and its
two ends differ. The insert straddles those walls and presses the film on
those rails, so it has to suit both at once. (How the built parts lie in the
back is checked by ``python saburo.py``.)"""
import cadquery as cq
import pytest
from shapely.geometry import box as rect

from saburo import Insert, Params, box

P = Params()
INS = Insert(P)
L = INS.L


def share_in(solid: cq.Workplane, probe: cq.Workplane) -> float:
    """How much of ``probe`` lies in ``solid``: 0 for nothing, 1 for all."""
    return solid.intersect(probe).val().Volume() / probe.val().Volume()


def test_gaps_beside_the_film_rails():
    """Between a rail B and the end wall next to it: 4.15 at the dark slide's
    end (caliper), so 0.85 at the gears' end. The first model had 2.5 at both."""
    s = P.shell
    lo, hi = L.off_rails(s.outer_rail_x + s.outer_rail_w / 2)
    assert s.wall_x - hi == pytest.approx(4.15)
    assert s.wall_x + lo == pytest.approx(0.85)


def test_all_that_lies_on_the_film_rails_moves_with_them():
    """The pressure plate, its guide rails and the bars that hold it lie about
    the rails' middle, not the insert's."""
    for part in (INS.pressure_plate(), INS.pano_rail(), INS.plate_carrier(), INS.plate_retainer()):
        bounds = part.val().BoundingBox()
        assert (bounds.xmin + bounds.xmax) / 2 == pytest.approx(P.shell.rails_x, abs=1e-6)


def test_plate_finds_the_rails():
    """The guide rails on the plate go in between the two rails A. If those lie
    half a mm further along the film than measured, the plate still gives way
    that far, and still presses the film on both."""
    m = P.mech
    assert m.pano_end_gap + L.plate_play_x >= 0.5
    assert L.plate_on_rail - m.pano_end_gap >= 0.5


def test_each_end_of_the_back_has_its_own_things():
    """At the gears' end only: a post level with the rim, and a sloping wall on
    the latches' side. At the dark slide's end only: the leaf spring that holds
    the slide's pin, at most 2 above the floor there."""
    s, frame = P.shell, INS.dummy_frame(least=True)
    x, y, z = s.end_post_x, s.end_post_y, s.end_post_z
    slope = s.slope_z - s.slope_fall * (x - s.wall_x)
    things = {"post": (-1, box(x - 1, x + 1, y - 1, y + 1, s.end_rest_z + 0.1, z)),
              "slope": (-1, box(x - 1, x + 1, s.slope_y - 0.5, s.slope_y, s.end_rest_z + 0.1, slope - 1)),
              "leaf spring": (+1, box(s.leaf_x, s.slide_rim_x, -20, 20, s.end_rest_z + 0.1, s.leaf_top_z))}
    for name, (end, there) in things.items():
        other = there.mirror("YZ")
        at_x, at_minus_x = share_in(frame, there), share_in(frame, other)
        assert (at_x, at_minus_x)[::end] == pytest.approx((1.0, 0.0), abs=0.01), name
    assert z - s.end_rest_z == pytest.approx(5.0)
    assert s.leaf_top_z - s.end_rest_z == pytest.approx(2.0)


def test_nothing_presses_on_the_leaf_spring():
    """The leaf spring stands on edge right beside the floor that the end
    plate's seat stands on, and it has to give way when the dark slide's
    holder comes off. So the seat ends half a mm short of it (photos show its
    place to 0.2), and above it the insert stays 2.5 clear."""
    s, free = P.shell, L.end_front(+1)
    assert free.covers(rect(s.leaf_x - 0.5, -10, s.slide_rim_x, s.leaf_top_z + 0.5))
    assert free.covers(rect(s.leaf_x, -10, s.slide_rim_x, s.leaf_top_z + 2.5))


def test_the_gears_end_leaves_room_for_what_stands_there():
    """All that stands on the frame's floor at the gears' end, outside the end
    plate's seat, fits in the room that the end plate and its housing leave
    there; under the plain front line alone it would not."""
    s = P.shell
    outside = INS.dummy_frame(least=True).intersect(
        box(-s.floor_out_x, -(L.slot_x1 + P.mech.end_seat_w), -36, 36, s.end_rest_z + 0.01, 20))
    room = INS.frame_end_room(-1).mirror("YZ")
    line = box(-90, 0, -60, 60, -60, L.end_front(-1).bounds[3])
    assert outside.cut(room).val().Volume() == pytest.approx(0.0, abs=1e-3)
    assert outside.cut(line).val().Volume() > 10


@pytest.mark.parametrize("side", [1, -1], ids=["handle", "gears"])
def test_end_plate_spans_the_end_walls_corners(side):
    """The end walls stand 2 mm higher in their corners, beside the frame's
    long walls, than between them. The end plate's core, which goes over the
    wall, clears those too."""
    s, wall = P.shell, L.end_wall(side)
    assert wall.bounds[3] == pytest.approx(s.end_wall_corner_z)
    assert wall.intersection(rect(-20, 0, 20, 90)).bounds[3] == pytest.approx(s.end_wall_top_z)
    assert INS.end_plate_sections(side)["core"].distance(wall) >= 0.2


def test_stops_reach_the_frames_thicker_wall_ends():
    """The frame's long walls are thicker along a few mm only, and then come
    open corners: the stops lie against those few mm, for 2 mm at least, and
    the side wall that stops the insert the other way is of full thickness
    there."""
    s, m = P.shell, P.mech
    for end in (-1, 1):
        bounds = INS.frame_stops(end).val().BoundingBox()
        inner = min(abs(bounds.xmin), abs(bounds.xmax))
        assert inner <= s.frame_end_x and s.frame_end_out_x - m.stop_in_x >= 2.0
    wall = INS.frame_stop_section(-1).intersection(rect(-60, m.wall_z0, 60, s.frame_end_top_z))
    y0, z0, y1, z1 = wall.bounds
    assert wall.area == pytest.approx((y1 - y0) * (z1 - z0))
    assert y1 - y0 == pytest.approx(m.wall)
