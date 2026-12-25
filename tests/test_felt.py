# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks of the light seals: the strips of felt fill their recesses, each
stays on the part that carries it when a cap comes off, and the checks of the
model see what a gap in them would do. How much light gets in is traced by
``python saburo.py`` (``light_report``)."""
import pytest
from shapely.geometry import LineString

import cadquery as cq
from saburo import LIGHT_JOINT, Insert, Params, open_joints, seal_report, step_assembly, yz_solid

P = Params()
INS = Insert(P)
L = INS.L
BOTH_ENDS = pytest.mark.parametrize("side", [1, -1], ids=["cassette", "take-up"])


def test_strips_cover_the_recesses():
    """The strips on the list for the two ends of the back are together as
    large as the recesses there, and hardly larger: nothing is missing."""
    strips = INS.felt_strips()
    ring = [q for q in strips if q.use != "round the take-up's cap"]
    assert len(ring) == len(strips) - 1
    assert 1.0 <= sum(q.count * q.width * q.length for q in ring) / (2 * L.seal_ring.area) <= 1.03


@BOTH_ENDS
def test_a_cap_comes_off_without_cutting_felt(side):
    """The felt along the back's rear edge is one piece. It lies on the ends
    of both side strips, in level joints that the cap presses shut, and above
    all other felt: nothing that stays on the body is in the cap's way out."""
    pieces = INS.seal_pieces(side)
    cap, sides = pieces["cap"], pieces["sides"].geoms
    assert cap.geom_type == "Polygon"
    assert len(sides) == 2
    for strip in sides:
        joint = cap.intersection(strip)
        assert joint.length > 0.8 * P.mech.seal_side_w
        assert joint.bounds[1] == joint.bounds[3] == L.seal_cap_z
    assert all(strip.bounds[3] <= cap.bounds[1] for strip in (*sides, pieces["front"]))


@BOTH_ENDS
def test_a_cap_backs_its_strip_from_end_to_end(side):
    """Behind that strip the cap is solid all the way, from the tip of one
    arm to the tip of the other."""
    behind = yz_solid(INS.seal_pieces(side)["cap"], side * L.seal_x, side * (L.seal_x + 0.5))
    assert INS.cap(side).intersect(behind).val().Volume() == pytest.approx(behind.val().Volume())


@BOTH_ENDS
def test_a_cap_never_rests_on_its_arms(side):
    """The arms stay clear of the groove they lie in when the cap shifts any
    way, or down, by almost the room that they have there."""
    arms, room = INS.cap_arms(side), P.mech.cap_arm_gap
    groove, shift = INS.cap_arms(side, gap=room), 0.95 * room
    assert room > P.mech.cap_gap
    for way in ((shift, 0, 0), (-shift, 0, 0), (0, shift, 0), (0, -shift, 0), (0, 0, -shift)):
        assert arms.translate(way).cut(groove).val().Volume() == pytest.approx(0, abs=1e-6)


def test_hiding_a_part_hides_its_felt():
    """In the STEP file every piece of felt hangs under the part that carries
    it, so that a viewer that hides a cap hides the cap's felt with it."""
    parts = dict.fromkeys(INS.part_builders(), cq.Workplane("XY").box(1, 1, 1))
    whole = step_assembly(parts, rods={}, felt=INS.felt(), dummies={})
    assert {name for name in whole.objects if "/" in name} == {
        "body/felt_body_cassette", "body/felt_body_takeup", "cap_cassette/felt_cap_cassette",
        "cap_takeup/felt_cap_takeup", "cap_takeup/felt_cap_takeup_round"}


def test_seal_check_needs_the_door_lip():
    """The felt meets the door's end lip with its edge as far out as the
    photo allows. With that edge a millimetre further out it would not, and
    the check says so."""
    out = P.shell.cover_lip_out
    assert seal_report(INS, INS.dummy_shell(out))["ok"]
    assert not seal_report(INS, INS.dummy_shell(out + 1.0))["ok"]


@BOTH_ENDS
def test_light_check_opens_every_joint(side):
    """Four strips make each ring, so it has four joints. In the light check
    each of them stands open, with a way in for the light across all of it:
    two are at the ends of the cap's strip."""
    joints = [LineString(line) for line in open_joints(INS, side)]
    assert len(joints) == 4
    assert all(line.length > LIGHT_JOINT for line in joints)
    assert sum(abs(line.centroid.y - L.seal_cap_z) < LIGHT_JOINT for line in joints) == 2
