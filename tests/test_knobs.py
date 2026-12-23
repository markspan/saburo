# SPDX-License-Identifier: GPL-3.0-or-later
"""The two knobs: room round them, the way their arrows point, how they fit
their shafts and print. Builds both knobs (a few seconds)."""
import itertools
import math

import cadquery as cq
import pytest

from saburo import (
    ADVANCE_TURN,
    LATCH_FINGER,
    PRINT_POSE,
    Insert,
    Layout,
    Params,
    box,
    cyl_y,
    on_bed,
    print_overhangs,
    v_triangle,
)

P = Params()
L = Layout(P)
INS = Insert(P)
CENTRE = {"advance": L.takeup_c, "rewind": L.cassette_c}
KNOBS = {which: INS.knob(which) for which in CENTRE}
LEATHER = 1.0       # mm: the faux leather on the door, taken thick (it starts about 3 mm in from the door's ends)


def test_rims_clear_the_door_and_the_latches():
    """The rims reach in over the door's ends, clear of the leather on it,
    and leave a fingertip room on the latches' pads."""
    m = P.mech
    assert L.door_out_y - L.knob_rim_y >= LEATHER + m.clearance
    for _, z in CENTRE.values():
        assert z - m.knob_r >= P.shell.latch_top_z + LATCH_FINGER


def test_necks_stay_outside_the_door():
    """Only the rims reach over the door: between the bosses and the rims
    each knob is no wider than its boss, which stands outside the door's end."""
    for which, (x, z) in CENTRE.items():
        behind_rim = KNOBS[which].intersect(box(x - 20, x + 20, L.knob_y0, L.knob_rim_y + 0.01, z - 20, z + 20))
        bb = behind_rim.val().BoundingBox()
        assert max(bb.xlen, bb.zlen) == pytest.approx(2 * L.boss_r, abs=1e-3)
    assert L.spool_x - L.boss_r > P.shell.cover_end_x


def test_the_advance_turns_both_spools_the_same_way():
    """``ADVANCE_TURN`` is the way the film goes round both spools as it
    travels: off the cassette's at the lip, onto the take-up's core."""
    path, _ = L.film_path()
    for (cx, cz), ((x0, z0), (x1, z1)) in ((L.cassette_c, path[:2]), (L.takeup_c, path[-2:])):
        turn = (x0 - cx) * (z1 - z0) - (z0 - cz) * (x1 - x0)      # > 0: anticlockwise about the spool
        assert math.copysign(1, turn) == ADVANCE_TURN


@pytest.mark.parametrize("which", KNOBS)
def test_arrow_points_the_way_the_knob_winds(which):
    """Seen from outside (x to the right, z up) an arrow over the top ends at
    the left if it runs anticlockwise. Its head takes away more than its
    tail, so that side of the face is the lighter one."""
    x, z = CENTRE[which]
    face = KNOBS[which].intersect(box(x - 20, x + 20, L.knob_y1, L.knob_y1 + P.mech.knob_mark_d, z - 20, z + 20))
    left, right = (face.intersect(box(x, x + side * 20, L.knob_y1 - 1, L.knob_y0, z - 20, z + 20)).val().Volume()
                   for side in (-1, 1))
    turn = ADVANCE_TURN if which == "advance" else -ADVANCE_TURN
    assert abs(left - right) > 0.5
    assert (left < right) == (turn > 0)


def test_rewind_shaft_bottoms_in_its_knob():
    """The shaft reaches the bottom of the knob's socket and no further, and
    the face over it is thicker than the arrow is deep."""
    shaft = INS.rewind_shaft()
    assert shaft.val().BoundingBox().ymin == pytest.approx(L.knob_socket_y, abs=1e-3)
    assert shaft.intersect(KNOBS["rewind"]).solids().size() == 0
    assert L.knob_socket_y - L.knob_y1 > P.mech.knob_mark_d + 0.4


def test_shafts_compare_with_their_nudged_copies():
    """A shaft with a disc on it lies wholly inside the same one with a
    thicker disc. With the shaft joined from a round and a D-shaped piece
    OpenCASCADE found nothing in common (see ``Insert._d_shaft``)."""
    thin, thick = (INS._d_shaft(0, 5, 10, 0, 0).union(cyl_y(8, 0, -t, 0, 0)).val() for t in (5.0, 5.1))
    assert thin.intersect(thick).Volume() == pytest.approx(thin.Volume())


@pytest.mark.parametrize("which", KNOBS)
def test_knobs_print_face_down_without_support(which):
    """One valid solid, nothing overhanging in its print pose, and a face
    left whole by the flutes: they run out on its chamfer."""
    knob = KNOBS[which]
    assert knob.val().isValid() and len(knob.val().Solids()) == 1
    assert print_overhangs(on_bed(knob, PRINT_POSE[f"knob_{which}"]).val(), (0, 0, 1)) == []
    assert P.mech.knob_edge > P.mech.knob_flute_d


def test_the_edge_of_the_face_prints_as_two_lines():
    """Face down on the bed, the strip outside the ring stands on its own for
    the first layers: narrower than two lines (0.42 mm each) it may let go."""
    face = KNOBS["rewind"].faces("<Y").edges("%CIRCLE").vals()
    inner, outer = sorted({round(e.radius(), 3) for e in face})[-2:]
    assert outer == pytest.approx(P.mech.knob_r - P.mech.knob_edge) and outer - inner >= 2 * 0.42


def test_v_triangle_is_a_pyramid():
    """The cut's volume above and below the face, against a 3-4-5 triangle's
    (inscribed circle radius 1, area 6)."""
    cut = v_triangle([(0, 0), (4, 0), (0, 3)])
    in_face = cut.intersect(cq.Solid.makeBox(10, 10, 10, cq.Vector(-5, -5, -10)))
    depth = -cut.BoundingBox().zmin
    assert cut.isValid() and in_face.Volume() == pytest.approx(6 * depth / 3, rel=1e-6)
    steep = [math.degrees(math.acos(abs(f.normalAt().z))) for f in cut.Faces() if abs(f.normalAt().z) < 0.999]
    assert len(steep) == 3 and all(a == pytest.approx(b) for a, b in itertools.pairwise(steep)) and steep[0] > 45
