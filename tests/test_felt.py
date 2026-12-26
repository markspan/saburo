# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks of the light seals: the pieces of felt fill their recesses, each
stays on the part that carries it when a cap comes off, and the checks of the
model see what a gap in them would do. How much light gets in is traced by
``python saburo.py`` (``light_report``)."""
import dataclasses

import pytest
from shapely.geometry import LineString

import cadquery as cq
from saburo import LIGHT_JOINT, Insert, Params, open_joints, seal_report, step_assembly, yz_solid

P = Params()
INS = Insert(P)
L = INS.L
BOTH_ENDS = pytest.mark.parametrize("side", [1, -1], ids=["cassette", "take-up"])
PADS = "body, pads under the side strips"


def with_shell(**shell) -> Params:
    """The design for a back of which some measures are different."""
    return dataclasses.replace(P, shell=dataclasses.replace(P.shell, **shell))


def test_strips_cover_the_recesses():
    """The strips on the list for the two ends of the back are together as
    large as the recesses there with all that stands out of them, at the
    front and at the rear ends of the side strips, and hardly larger: nothing
    is missing."""
    strips = INS.felt_strips()
    ring = [q for q in strips if q.use not in (PADS, "round the take-up's cap")]
    assert len(ring) == len(strips) - 2
    m, (y0, _, y1, _) = P.mech, L.seal_ring.bounds
    filled = L.seal_ring.area + m.seal_press * (y1 - y0 + 2 * m.seal_side_w)
    assert 1.0 <= sum(q.count * q.width * q.length for q in ring) / (2 * filled) <= 1.03


def test_a_pad_fills_its_opening():
    """Beside the door each end of the back has two openings, and a side strip
    of felt has a pad in each. As cut it covers the step that shows its place,
    and goes past the opening by half a mm at most: there the end wall's corner
    and the door squeeze it to less than half its thickness."""
    [pad] = [q for q in INS.felt_strips() if q.use == PADS]
    steps = L.seal_pads().geoms
    assert pad.count == 2 * len(steps) == 4
    for step, opening in zip(steps, L.side_openings, strict=True):
        assert step.within(opening)
        (_, z0, _, z1), (_, low, _, high) = step.bounds, opening.bounds
        assert z1 - z0 <= pad.length <= high - low + 2 * 0.5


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
        "body/felt_body_pads_cassette", "body/felt_body_pads_takeup",
        "body/felt_body_cassette", "body/felt_body_takeup", "cap_cassette/felt_cap_cassette",
        "cap_takeup/felt_cap_takeup", "cap_takeup/felt_cap_takeup_round"}


def test_seal_check_needs_the_door_lip():
    """The felt meets the door's end lip with its edge as far out as the
    photo allows. With that edge a millimetre further out it would not, and
    the check says so."""
    out = P.shell.cover_lip_out
    assert seal_report(INS, INS.dummy_shell(out, least=True))["ok"]
    assert not seal_report(INS, INS.dummy_shell(out + 1.0, least=True))["ok"]


@BOTH_ENDS
def test_side_strips_press_into_the_backs_own_foam(side):
    """Beside the door the back shuts itself with foam that lies deeper than
    its end face. The pads lift the side strips past where that foam ends at
    the least, and no pad lies loose: strip, pad and step are one stack."""
    piece, s = INS.felt_pieces(side), P.shell
    reach = min(abs(x) for x in (piece["sides"].val().BoundingBox().xmin, piece["sides"].val().BoundingBox().xmax))
    assert reach <= s.corner_foam_x - 0.3
    pads = piece["pads"].val().BoundingBox()
    assert max(abs(pads.xmin), abs(pads.xmax)) == pytest.approx(L.seal_x - P.mech.seal_pad_step)


def test_seal_check_needs_the_pads():
    """Without pads that fill the openings beside the door, or with the back's
    own foam half a millimetre deeper than it is taken to be, the light has a
    way round the side strips, and the check says so."""
    out, short = P.shell.cover_lip_out, dataclasses.replace(P, mech=dataclasses.replace(P.mech, seal_pad_in=2.0))
    for other in (short, with_shell(corner_foam_x=P.shell.corner_foam_x - 0.5)):
        ins = Insert(other)
        assert not seal_report(ins, ins.dummy_shell(out, least=True))["ok"]


@BOTH_ENDS
def test_light_check_opens_every_joint(side):
    """Four strips make each ring, so it has four joints. In the light check
    each of them stands open, with a way in for the light across all of it:
    two are at the ends of the cap's strip."""
    joints = [LineString(line) for line in open_joints(INS, side)]
    assert len(joints) == 4
    assert all(line.length > LIGHT_JOINT for line in joints)
    assert sum(abs(line.centroid.y - L.seal_cap_z) < LIGHT_JOINT for line in joints) == 2
