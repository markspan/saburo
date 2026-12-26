# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks of the light seals: the pieces of felt fill their recesses, each
stays on the part that carries it when a cap comes off, and the checks of the
model see what a gap in them would do. How much light gets in is traced by
``python saburo.py`` (``light_report``)."""
import dataclasses

import pytest
from shapely.geometry import LineString
from shapely.ops import unary_union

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


def test_strips_go_all_the_way_round():
    """At each end of the back the strips close a ring: nothing of the end
    plate shows between two that meet. And what the list says to cut is as
    large as those rings, or a little larger: nothing is missing."""
    cut = sum(q.count * q.width * q.length for q in INS.felt_strips() if q.use not in (PADS, "round the take-up's cap"))
    laid = 0.0
    for side in (1, -1):
        ring = unary_union([strip.buffer(1e-6) for strip in INS.seal_pieces(side).values()])
        assert ring.geom_type == "Polygon" and len(ring.interiors) == 1
        laid += ring.area
    assert 1.0 <= cut / laid <= 1.1


@BOTH_ENDS
def test_a_strip_lies_in_its_recess(side):
    """All strips lie in the recess for the felt, and the front one against the
    frame's end wall: at the gears' end from the floor up, at the dark slide's
    end higher, because the foot below it is too narrow for a recess."""
    recess, pieces = L.seal_ring(side), INS.seal_pieces(side)
    assert all(strip.buffer(-1e-6).within(recess) for strip in pieces.values())
    low, high = pieces["front"].bounds[1::2]
    assert high <= P.shell.end_wall_top_z + P.mech.door_gap + 1e-9
    assert (low == P.shell.end_rest_z) == (side < 0)


@BOTH_ENDS
def test_a_joint_at_the_front_comes_out_round_a_corner(side):
    """The front strip lies in between the side ones, which go down as far as
    it does. So a joint there runs along the back's end, up from the foot, and
    not across it to where the film can be seen: the first drawing of the
    narrow strip had it so, and the light check found light on the film
    within a second."""
    pieces = INS.seal_pieces(side)
    y0, low, y1, _ = pieces["front"].bounds
    for strip, y in zip(sorted(pieces["sides"].geoms, key=lambda q: q.centroid.x), (y0, y1), strict=True):
        joint = strip.intersection(LineString([(y, -10), (y, 10)]).buffer(1e-6))
        assert joint.bounds[1] == pytest.approx(low) and joint.area > 0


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
        assert joint.length > 0.8 * P.mech.seal_wide_w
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
    """Four strips make each ring, so it has four joints: two at the ends of
    the cap's strip, two at those of the front one. In the light check each of
    them stands open, with a way in for the light across all of it."""
    joints = [LineString(line) for line in open_joints(INS, side)]
    assert len(joints) == 4
    assert all(line.length > LIGHT_JOINT for line in joints)
    heights = [line.centroid.y for line in joints]
    assert sum(abs(z - L.seal_cap_z) < LIGHT_JOINT for z in heights) == 2
    assert sum(z == pytest.approx(L.seal_front_z(side)[0]) for z in heights) == 2
