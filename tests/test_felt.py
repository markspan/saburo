# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks of the light seals: the pieces of felt fill their recesses, each
stays on the part that carries it when a cap comes off, and the checks of the
model see what a gap in them would do. How much light gets in is traced by
``python saburo.py`` (``light_report``)."""
import dataclasses
import math

import pytest
from shapely.geometry import LineString
from shapely.geometry import box as rect
from shapely.ops import unary_union

import cadquery as cq
from saburo import (
    CAPS,
    LIGHT_JOINT,
    LIGHT_LIFT,
    Insert,
    Params,
    box,
    caps_lifted,
    cut_through,
    open_joints,
    seal_report,
    step_assembly,
    yz_solid,
)

P = Params()
INS = Insert(P)
L = INS.L
BOTH_ENDS = pytest.mark.parametrize("side", [1, -1], ids=["cassette", "take-up"])
PADS = "pads under the side strips"


def with_shell(**shell) -> Params:
    """The design for a back of which some measures are different."""
    return dataclasses.replace(P, shell=dataclasses.replace(P.shell, **shell))


def test_strips_go_all_the_way_round():
    """At each end of the back the strips close a ring: nothing of the end
    plate shows between two that meet. And what the list says to cut is as
    large as those rings, or a little larger: nothing is missing."""
    cut = sum(q.count * q.width * q.length for q in INS.felt_strips() if q.use != PADS)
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
def test_a_cap_takes_its_own_piece_of_felt_along(side):
    """The strip along the back's rear edge goes on in one piece over body and
    cap, and is cut once, where the cap ends. So the cap's piece ends where
    the cap does, there is nothing that sticks on both, and nothing on the body
    is in the cap's way out."""
    pieces, (lo, hi) = INS.seal_pieces(side), INS.cap_ends(side)
    cap, rear = pieces["cap"], pieces["rear"].geoms
    assert (cap.bounds[0], cap.bounds[2]) == (lo, hi)
    assert len(rear) == 2
    assert unary_union([cap, *rear]).geom_type == "Polygon"
    for strip in (*rear, *pieces["sides"].geoms, pieces["front"]):
        assert strip.bounds[2] <= lo or strip.bounds[0] >= hi or strip.bounds[3] <= cap.bounds[1]


@BOTH_ENDS
def test_a_strip_is_cut_at_the_edge_of_the_cap(side):
    """Behind its piece of felt the cap is solid, but for the room at its sides
    (``Mech.cap_gap``): the knife goes down along the cap, into that room."""
    lo, hi = INS.cap_ends(side)
    behind = yz_solid(INS.seal_pieces(side)["cap"], side * L.seal_x, side * (L.seal_x + 0.01))
    backed = INS.cap(side).intersect(behind).val().BoundingBox()
    room = P.mech.cap_gap
    assert lo + 0.9 * room < backed.ymin < lo + 1.5 * room
    assert hi - 1.5 * room < backed.ymax < hi - 0.9 * room


@BOTH_ENDS
def test_a_side_strip_ends_under_the_one_at_the_rear(side):
    """The strip at the rear runs on over the ends of both side strips: a
    joint there is as long as those are wide, and lies level."""
    pieces = INS.seal_pieces(side)
    for strip in pieces["sides"].geoms:
        joint = strip.intersection(pieces["rear"])
        assert joint.length > 0.8 * P.mech.seal_wide_w
        assert joint.bounds[1] == joint.bounds[3] == L.seal_rear_z


@BOTH_ENDS
def test_a_cap_rests_on_its_step_alone(side):
    """Level with the rear plane a cap touches the body, and does not cut into
    it. A hair higher it is clear of it all round, so nothing but the sloping
    step holds it up, and there is as much room at its sides as it says."""
    cap, body = INS.cap(side).val(), INS.body().val()
    assert cap.BoundingBox().zmax == pytest.approx(L.rear_z)
    assert cap.distance(body) == pytest.approx(0, abs=1e-6)
    assert cap.intersect(body).Volume() == pytest.approx(0, abs=1e-3)
    lift = P.mech.cap_gap / 2
    assert cap.translate(cq.Vector(0, 0, lift)).distance(body) == pytest.approx(lift / math.sqrt(2), abs=0.01)


@BOTH_ENDS
def test_a_cap_slides_to_the_middle_of_its_opening(side):
    """A cap that is put in to one side stands on its step there, and nowhere
    else, higher by as much as it is out of the middle: so it slides back."""
    cap, body, off = INS.cap(side).val(), INS.body().val(), 0.8 * P.mech.cap_gap
    for way in ((off, 0), (-off, 0), (0, off), (0, -off)):
        aside = cap.translate(cq.Vector(*way, 0))
        assert aside.intersect(body).Volume() > 0.1
        assert aside.translate(cq.Vector(0, 0, off + 0.01)).intersect(body).Volume() == pytest.approx(0, abs=1e-3)


@BOTH_ENDS
def test_paint_covers_edges_and_step(side):
    """The gap round a cap runs along its edges and its sloping step, and
    they get paint, outside the slot. So the paint goes from below that step,
    where the cap is narrower on all its three free sides, up to the rear
    plane, but not onto the cap's rear face. In the body it covers the step
    that the cap lies on, all along."""
    cap, zone = INS.cap(side).val(), INS.paint_zone(side).val().BoundingBox()
    outside_slot = rect(zone.xmin, zone.ymin, zone.xmax, zone.ymax)
    below, above = (cut_through([cap], "Z", z).intersection(outside_slot).bounds
                    for z in (zone.zmin - 0.01, L.rear_z - 0.01))
    free_sides = (1, 2, 3) if side > 0 else (0, 1, 3)              # of (x0, y0, x1, y1)
    assert [abs(above[k] - below[k]) for k in free_sides] == pytest.approx([P.mech.cap_step] * 3, abs=0.02)
    assert 0 < L.rear_z - zone.zmax < 0.1
    middle = INS.cap_step_z(side) + P.mech.cap_step / 2
    step = LineString(INS.drop_outline(side, P.mech.cap_step / 2)).intersection(outside_slot.buffer(-0.01))
    painted = cut_through([INS.body().intersect(INS.paint_zone(side)).val()], "Z", middle)
    assert step.buffer(0.02).intersection(painted).area == pytest.approx(step.length * 0.02, rel=0.1)


@BOTH_ENDS
def test_the_gap_beside_a_lid_is_as_deep_as_the_lid(side):
    """Light that creeps in round a cap comes out where the gap beside its lid
    ends, in sight of the film. So what the lid rests on goes down as far as
    the lid does. (With both 2.5 further up, as until 2026-12-28, about a
    hundred times as much light came through between shiny walls.)"""
    inside = box(side * L.lid_in_x, side * L.end_inner_x, -60, 60, 0, 60)
    lid, shoulders = (part.intersect(inside).val().BoundingBox() for part in (INS.cap(side), INS.lid_shoulders(side)))
    assert lid.zmin == pytest.approx(L.lid_z0) == pytest.approx(shoulders.zmin)
    assert L.rear_z - L.lid_z0 > P.mech.lid_t


def test_hiding_a_part_hides_its_felt():
    """In the STEP file every piece of felt hangs under the part that carries
    it, so that a viewer that hides a cap hides the cap's felt with it."""
    parts = dict.fromkeys(INS.part_builders(), cq.Workplane("XY").box(1, 1, 1))
    whole = step_assembly(parts, rods={}, felt=INS.felt(), dummies={})
    assert {name for name in whole.objects if "/" in name} == {
        "body/felt_body_pads_cassette", "body/felt_body_pads_takeup",
        "body/felt_body_cassette", "body/felt_body_takeup", "cap_cassette/felt_cap_cassette",
        "cap_takeup/felt_cap_takeup"}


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
    """The felt at each end has six joints: two at the ends of the front strip,
    and at the rear two over the side ones and two where it is cut beside the
    cap. In the light check each of them stands open, with a way in for the
    light across all of it."""
    joints = [LineString(line) for line in open_joints(INS, side)]
    assert len(joints) == 6
    assert all(line.length > LIGHT_JOINT for line in joints)
    heights = [line.centroid.y for line in joints]
    assert sum(z == pytest.approx(L.seal_front_z(side)[0]) for z in heights) == 2
    assert sum(abs(z - L.seal_rear_z) < LIGHT_JOINT for z in heights) == 2
    cuts = sorted(line.centroid.x for line in joints if line.centroid.y == pytest.approx(L.rear_z))
    assert cuts == pytest.approx(INS.cap_ends(side), abs=LIGHT_JOINT)


def test_light_check_lifts_both_caps_with_their_felt():
    """In the light check both caps stand a little off their steps, as on a
    rough print, and the felt on them goes along. All else stays in place."""
    pieces = {**{name: INS.cap(side) for name, side in zip(CAPS, (1, -1), strict=True)}, **INS.felt()}
    before, after = ({name: wp.val().BoundingBox() for name, wp in group.items()}
                     for group in (pieces, caps_lifted(pieces)))
    risen = {name for name in pieces if after[name].zmin - before[name].zmin == pytest.approx(LIGHT_LIFT)}
    assert risen == {*CAPS, "felt_cap_cassette", "felt_cap_takeup"}
    assert all(after[name].zmin == before[name].zmin for name in pieces if name not in risen)
