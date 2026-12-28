# SPDX-License-Identifier: GPL-3.0-or-later
"""Fast checks of the Saburo layout and supports: numbers only, no CAD
booleans, a few seconds. The geometric checks (interference, cassette
path and stops) run with ``python saburo.py``, which exits 1 on failure."""
import dataclasses
import inspect
import itertools
import math
import re

import cadquery as cq
import pytest
from shapely.geometry import LineString, Point, Polygon
from shapely.geometry import box as rect
from shapely.ops import unary_union

from saburo import (
    CASSETTE_SIZES,
    CORNER_SEGS,
    GEAR_FACE,
    LIP_BESIDE_MIN,
    LIP_SPARE_MIN,
    LID_PRESS_MIN,
    Insert,
    Layout,
    Params,
    _areas,
    _load_profile,
    box,
    corner_fill,
    cut_through,
    cyl_y,
    gauge_report,
    lid_report,
    lip_report,
    mesh_report,
    offset_outline,
    overlap,
    parameter_docs,
    parameter_effect,
    play_report,
    recorded,
    rounded_outline,
    spring_report,
    support_report,
    without_thin,
)

P = Params()
L = Layout(P)


def variant(**mech) -> Params:
    """The design with some ``Mech`` values changed."""
    return dataclasses.replace(P, mech=dataclasses.replace(P.mech, **mech))


def other_back(**shell) -> Params:
    """The design for a back of which some measures are different."""
    return dataclasses.replace(P, shell=dataclasses.replace(P.shell, **shell))


def by_part(report: list[dict]) -> dict[str, dict]:
    """A report's rows by the part they are about."""
    return {r["part"]: r for r in report}


def test_one_click_is_one_frame():
    """The detent clicks once per 13 perforations: 61.75 mm, one frame."""
    assert L.detent_teeth == 39
    assert L.frame_pitch == pytest.approx(61.75)


@pytest.mark.parametrize("size", CASSETTE_SIZES)
def test_a_tooth_always_holds_the_film(size):
    """The film wraps the sprocket about one tooth pitch, and a tooth holds
    it a little before and after that too: together more than a pitch, with
    margin, so a tooth in each row always does."""
    _, wrap = L.film_path(mouth=L.mouth(size))
    assert wrap + 2 * L.tooth_reach_deg >= 360 / P.mech.sprocket_teeth + 15


@pytest.mark.parametrize("r", mesh_report(P), ids=lambda r: r["pair"])
def test_gear_pair_can_mesh(r):
    """Each gear pair's axes and pitch geometry allow it to drive."""
    assert r["ok"], r["detail"]


@pytest.mark.parametrize("r", support_report(P), ids=lambda r: r["part"])
def test_support_within_limits(r):
    """Bearing play, plate rotation and pin support meet the design rules."""
    assert r["ok"], r


@pytest.mark.parametrize("r", spring_report(P), ids=lambda r: r["part"])
def test_springs_within_limits(r):
    """Bow springs, pressure plate and pawl meet their force, strain and
    flatness limits."""
    assert r["ok"], r


def test_spring_check_catches_the_first_v2_springs():
    """0.8 mm bow springs on a plate without ribs pressed about 11 to 16 N,
    were strained past 2 % and could bow the plate by 0.3 mm; the 0.8 x 1.2
    pawl clicked with 0.14 N. The check must reject all three."""
    old = by_part(spring_report(variant(bow_t=0.8, plate_rib_h=1e-6, pawl_t=0.8, pawl_w=1.2)))
    assert not any(old[part]["ok"] for part in ("bow springs", "pressure plate", "pawl"))
    assert max(map(abs, old["pressure plate"]["bow_mm"])) > 0.2


def test_spring_check_counts_what_the_carrier_gives_way():
    """The first carrier was 2.5 thick. The bows bent it, which took a third
    off their force, and the check did not know. The one of now stays
    straight."""
    now, thin = (by_part(spring_report(p))["bow springs"] for p in (P, variant(carrier_t=2.5)))
    assert now["carrier_bends_mm"] <= 0.05 < 0.2 < thin["carrier_bends_mm"]
    assert max(thin["force_both_N"]) < 0.75 * max(now["force_both_N"])


def test_rod_b_ends_inside_the_sprocket():
    """Rod B carries the sprocket over almost its whole length and stops short
    of the bottom of its bore: what is beyond, the hub through the bracket and
    the seat for the gear, is solid."""
    ins, [rod] = Insert(P), [rod for rod in Insert(P).rods() if rod.key == "B"]
    sprocket = ins.roller(-1)
    end, bottom = sorted((rod.y0, rod.y1))[0], L.gear_side * L.capstan_bore_y
    assert bottom < end < bottom + 1.5
    assert rod.length > 0.9 * (2 * L.bracket_y0)
    (x, z), m = L.capstan_c, P.mech
    hub = cyl_y(m.capstan_seat_r * 0.6, L.gear_side * (L.gear_y0 + GEAR_FACE), bottom, x, z)
    assert sprocket.intersect(hub).val().Volume() == pytest.approx(hub.val().Volume())


def test_the_capstan_gear_cannot_slip():
    """The gear goes on the end of the hub with a little room for the glue. A
    flat on both keeps it from turning there: as loose as it is, it stops
    within 5 degrees."""
    ins, (x, z) = Insert(P), L.capstan_c
    hub, gear = ins.roller(-1), ins.capstan_gear()

    def cut(deg: float) -> float:
        """mm3 in which the two meet with the gear turned."""
        return overlap(gear.rotate((x, 0, z), (x, 1, z), deg).val(), hub.val())

    assert cut(0) == pytest.approx(0, abs=1e-6)
    assert min(cut(-10), cut(10)) > 0.005


def test_sprocket_goes_in_between_its_brackets():
    """The hub's bearing lets the sprocket tilt far enough to pass the other
    bracket; a straight bore through the whole bracket would trap it."""
    needed, allowed = L.hub_tilt_deg
    assert allowed >= needed + 2.0
    needed, allowed = Layout(variant(hub_land=L.bracket_y1 - L.bracket_y0)).hub_tilt_deg
    assert allowed < needed


def test_pawl_runs_on_the_disc_only():
    """The pawl beam stands clear of the detent wheel's gear, which is
    larger than the disc and turns beside it, and its bump still covers at
    least half the disc's rim."""
    m = P.mech
    y0, _ = L.pawl_y
    assert y0 >= L.gear_y0 + GEAR_FACE + m.clearance - 1e-9
    assert L.wheel_y1 - y0 >= m.detent_disc_t / 2
    assert L.detent_teeth * m.roller_gear_m / 2 > m.detent_disc_r          # the gear does stand higher


def test_film_passes_the_take_up_end_plate():
    """On its way from the idler up to the take-up the film comes no nearer
    than ``clearance`` to the -X flange, core empty or roll full. (In the
    first v2 it scraped along it, emulsion side, with the core empty.)"""
    m, f = P.mech, P.film
    flange = Insert(P).end_plate_sections(-1)["flange"]
    for roll in (m.takeup_core_r, L.takeup_full_r):
        path, _ = L.film_path(roll_r=roll)
        up = LineString(path[:-8])                    # without the quarter turn on the roll, in the open housing
        near = up.buffer(f.thickness / 2 + 0.95 * m.clearance).intersection(
            rect(-L.slot_x0, L.roller_c[1], -L.end_inner_x, L.takeup_c[1]))
        _, z0, _, z1 = near.bounds                    # where the film is that close to the flange's plane
        strip = rect(-f.width / 2, z0, f.width / 2, z1)
        assert flange.intersection(strip).area == pytest.approx(0.0, abs=1e-6)


def test_flange_carries_the_roller_brackets():
    """Behind each roller bracket the inner flange comes down over (nearly)
    the bracket's whole height, not just its top corner."""
    for side in (-1, 1):
        flange = Insert(P).end_plate_sections(side)["flange"]
        for y0, y1 in ((-L.bracket_y1, -L.bracket_y0), (L.bracket_y0, L.bracket_y1)):
            bracket = rect(y0, L.bracket_z0, y1, P.mech.wall_z0)
            assert flange.intersection(bracket).area >= 0.95 * bracket.area


def test_rewind_pull_frees_the_cassette():
    """Pulled out, the rewind fork's tips lie no further in than the end of
    the cassette's room, and its back has not met the bore's bottom yet."""
    back, _, tips = L.fork_y
    assert tips - L.crank_pull <= L.drum_room_y[0] + 1e-9
    assert back - L.crank_pull > L.fork_room_y


def test_a_real_cassette_lies_between_the_limits():
    """A cassette measured with a caliper (2026-12-24: long spool end 11.0
    across; 28 from its lip's outer corner through the middle to its far
    side) against the largest and the smallest one modelled."""
    def corner_to_far_side(size: str) -> float:
        """The same reading, taken on the model."""
        c = L.cassette(size)
        return math.hypot(c.r, c.lip_end) + c.r

    assert 11.0 / 2 < P.film.spindle_r
    assert corner_to_far_side("smallest") < 28 < corner_to_far_side("largest")


def test_fork_suits_every_spool():
    """The rewind fork goes into the narrowest hole, over the thickest bar,
    and its tips stay short of the hole's bottom."""
    f, m = P.film, P.mech
    assert m.fork_r + 0.2 <= f.spool_hole_r
    assert m.fork_slot_w - f.spool_bar_t >= 0.3
    assert m.fork_slot_w / 2 + 2.0 < m.fork_r                       # a tine is 2 mm thick or more
    assert L.fork_y[2] < -f.spool_hole_y


def test_spools_sit_outside_the_door():
    """The bearing of each knob's shaft and the pocket for the cassette's long
    spool end stand outside the slot, so the shafts and the knobs' necks
    clear the door's end. (The knobs' rims: ``test_knobs.py``.)"""
    m = P.mech
    for side in (-1, 1):
        assert abs(L.spool_c(side)[0]) - L.boss_r >= L.slot_x1 - 1e-9
    assert L.cassette_c[0] - P.film.spindle_r - m.clearance > L.slot_x1
    door_out = -_load_profile("cover_outer")[:, 1].min()
    assert -L.knob_y0 >= door_out + m.clearance - 1e-9


def test_cassette_passes_the_door_end_opening():
    """Where the largest cassette crosses the door's end (|x| up to the slot's
    inner face), its section lies in what the swinging door leaves free."""
    ins = Insert(P)
    s, m, c = P.shell, P.mech, L.cassette()
    lo, hi = L.frame_end_y
    free = Polygon(ins.swing_clear_inside(m.door_gap)).union(
        rect(lo + m.door_gap, L.core_z0, hi - m.door_gap, s.cover_rim_z + 1.0))
    cx, cz = L.cassette_c
    half = math.sqrt(c.r ** 2 - (cx - L.slot_x0) ** 2)
    assert rect(c.flat_end_y, cz - half, c.long_end_y, cz + half).within(free)


@pytest.mark.parametrize("size", CASSETTE_SIZES)
def test_film_leaves_the_lip_almost_straight(size):
    """The film turns at most 20 degrees as it leaves the cassette's lip for
    the sprocket, and the lip lies clear of the sprocket's teeth. (With the
    cassette's shell turned against its stops: ``cassette_report``.)"""
    assert L.mouth_turn_deg(size) <= 20.0
    assert Polygon(L.lip_polygon(size)).distance(Point(*L.capstan_c)) >= L.sprocket_tip_r + 0.75


def test_every_rod_has_a_length_and_a_place_for_glue():
    """Three 2 mm axles and the two knobs' 4 mm shafts, each with a cut length
    and the place where it is glued."""
    rods = Insert(P).rods()
    assert {r.key: r.d for r in rods} == {"A": 2.0, "B": 2.0, "C": 2.0, "D": 4.0, "E": 4.0}
    assert all(r.length > 0 and r.glue for r in rods)


def corner_area(r: float) -> float:
    """What lies between a square corner and its round of radius ``r``, made
    of ``CORNER_SEGS`` chords (with a true arc: (1 - pi / 4) r^2)."""
    return r ** 2 * (1 - CORNER_SEGS / 2 * math.sin(math.pi / 2 / CORNER_SEGS))


def test_rounded_corners():
    """A square loses that much at each of its four corners; an L with only
    its inside corner rounded gains it there. A side too short for its two
    rounds is refused."""
    square = Polygon(rounded_outline(rect(0, 0, 10, 10), 2.0, 1.0))
    assert 100 - square.area == pytest.approx(4 * corner_area(2.0))
    ell = rect(0, 0, 10, 10).difference(rect(5, 5, 20, 20))
    inside_only = Polygon(rounded_outline(ell, 1e-6, 2.0))
    assert inside_only.area - ell.area == pytest.approx(corner_area(2.0))
    with pytest.raises(ValueError, match="no room"):
        rounded_outline(rect(0, 0, 10, 3), 2.0, 1.0)


def test_offset_outline():
    """A rectangle moved out grows by that much on every side, and one that
    would turn inside out is refused."""
    outline = [(0.0, 0.0), (10.0, 0.0), (10.0, 4.0), (0.0, 4.0)]
    assert Polygon(offset_outline(outline, 1.0)).equals(rect(-1, -1, 11, 5))
    with pytest.raises(ValueError, match="vanishes"):
        offset_outline(outline, -2.5)


def test_corner_fill_rounds_an_inside_corner():
    """Between the two walls that meet there it fills the corner behind the
    round; the rest of it lies inside the walls."""
    fill = corner_fill((0.0, 0.0), (1, 0), (0, 1), 2.0)
    assert fill.intersection(rect(0, 0, 9, 9)).area == pytest.approx(corner_area(2.0))


def test_every_parameter_has_a_unit_and_a_meaning():
    """The parameter sheet shows each comment from saburo.py: none may be blank."""
    docs = parameter_docs(P)
    fields = sum(len(dataclasses.fields(group)) for group in (P.shell, P.film, P.mech))
    assert len(docs) == len({d.name for d in docs}) == fields
    for d in docs:
        assert d.meaning, f"{d.name} has no comment in saburo.py"
        assert d.unit in ("mm", "deg", "modules", ""), d


def test_a_long_comment_starts_with_a_whole_sentence():
    """The parameter sheet and the report have one line for each parameter.
    Where its comment goes on below in saburo.py, they show the first line:
    that has to do without the rest."""
    goes_on = 0
    for group in (P.shell, P.film, P.mech):
        for line, below in itertools.pairwise(inspect.getsource(type(group)).splitlines()):
            if re.match(r"\s+\w+: .*#", line) and re.match(r"\s{20,}#", below):
                goes_on += 1
                assert line.endswith("."), f"breaks off: {line.strip()}"
    assert goes_on, "no long comment found: does this test still look in the right place?"


def test_recorder_sees_what_a_part_reads():
    """Building the plate retainer reads the post positions, not the gears."""
    _, used = recorded(P, lambda ins: ins.plate_retainer())
    assert {"mech.post_y", "mech.post_r", "mech.retainer_t"} <= used
    assert not any(name.startswith("mech.roller_gear") for name in used)


def test_parameter_effect_finds_where_a_value_acts():
    """Nudging post_r changes the retainer bar at both post holes; the
    carrier thickness only moves the bar."""
    def build(ins):
        """The part under test."""
        return ins.plate_retainer()

    base = build(Insert(P)).val()
    holes = parameter_effect(P, "mech.post_r", build, base)
    assert holes.kind == "regions"
    assert sorted(round(abs(centre[1])) for centre, _ in holes.regions) == [14, 14]
    assert parameter_effect(P, "mech.carrier_t", build, base).kind == "position"


def test_a_derived_number_counts_for_the_parameters_behind_it():
    """Some measures of the back follow from others, like the door's floor
    from its lip. Who uses such a number uses those parameters."""
    _, used = recorded(P, lambda ins: ins.L.rear_z)
    assert set(used) == {"shell.cover_lip_z", "shell.cover_lip_h", "mech.wall_top_gap"}


def _door_sweep(ins: Insert, lips: bool = True) -> Polygon:
    """The door's end swept through its opening arc, as one 2D (y, z)
    region: its sheet and, unless told otherwise, its lip, as far in as that
    may be."""
    _, face = ins.door_wall_section()
    if lips:
        _, lip = ins.door_section(lip_in=ins.p.shell.cover_lip_in)
        face = _areas(lip.union(face))
    return unary_union(list(ins.door_swing(face, ins.swing_step_deg(face)).values()))


def test_core_stays_clear_of_the_swinging_door():
    """The end plates' core lies inside the door's end opening and outside
    everything the door's end sweeps while it opens, by at least the door gap."""
    ins = Insert(P)
    core = Polygon(ins.swing_clear_inside(P.mech.door_gap))
    inside, _ = ins.door_section(lip_in=P.shell.cover_lip_in)
    assert core.within(inside)
    assert core.distance(_door_sweep(ins)) >= P.mech.door_gap - 0.11   # 0.1 simplification


@pytest.mark.parametrize("y", [34.2, 35.0])
@pytest.mark.parametrize("z", [7.5, 8.4])
def test_door_swings_clear_wherever_its_hinge_may_be(y, z):
    """The two photos of the shut back leave the hinge's pin some room
    (``Shell.hinge_y``, ``Shell.hinge_z``). Wherever in there it is, the door
    meets neither what stands in its end opening nor what stands behind it."""
    ins, door = Insert(P), Insert(other_back(hinge_y=y, hinge_z=z))
    assert not Polygon(ins.swing_clear_inside(P.mech.door_gap)).intersects(_door_sweep(door))
    assert not Polygon(ins.swing_clear_behind(P.mech.door_gap)).intersects(_door_sweep(door, lips=False))


def test_the_frames_wall_is_no_part_of_the_lip():
    """Low on the latches' side the pencil tracing shows the end of the
    frame's wall, which stands in front of the door's lip. The model's lip goes
    straight down there. That is still nearer to the insert than the photos
    have it."""
    traced = Polygon(L.door_profile("cover_inner"))
    inside, _ = Insert(P).door_section()
    low, wide = LineString([(-60, 11.0), (0, 11.0)]), LineString([(-60, 17.5), (0, 17.5)])
    assert traced.intersection(low).bounds[0] > traced.intersection(wide).bounds[0] + 1.0
    assert inside.intersection(low).bounds[0] == pytest.approx(inside.intersection(wide).bounds[0])
    assert P.shell.cover_lip_latch_y < inside.intersection(low).bounds[0]


def test_the_shut_doors_height_is_one_caliper_reading():
    """The back shut and empty (2026-12-28): the door's outside stands 42.0
    behind M2, and the edge of its end lip 5.0 less. The tracing, which hangs
    on that edge, has the outside there too. A pen line runs about 0.4 outside
    it."""
    s = P.shell
    assert s.cover_lip_z == pytest.approx(42.0 - 5.0 + s.end_rest_z)
    traced = max(z for _, z in L.door_profile("cover_outer"))
    assert traced - 0.4 == pytest.approx(42.0 + s.end_rest_z, abs=0.2)


def test_the_whole_door_moves_with_its_lip():
    """What was measured on the door itself keeps its place on it, and the
    insert's rear follows."""
    def heights(layout: Layout) -> list[float]:
        """The door's floor, rim, springs and tracings, and the insert's rear."""
        s = layout.p.shell
        traced = [z for name in ("cover_inner", "cover_outer") for _, z in layout.door_profile(name)]
        return [s.cover_floor_z, s.cover_rim_z, s.door_spring_z, layout.rear_z, *traced]

    higher = Layout(other_back(cover_lip_z=P.shell.cover_lip_z + 1.0))
    assert heights(higher) == pytest.approx([z + 1.0 for z in heights(L)])


def test_the_doors_springs_press_wherever_the_door_may_be():
    """They hold the caps and the insert down. With the shut door as far back
    as it may be (``Shell.cover_lip_out``) they still press; made to press less,
    they might not, and the check says so."""
    caps = {name: Insert(P).cap(side) for name, side in (("cap_cassette", 1), ("cap_takeup", -1))}
    springs = Insert(P).dummy_door_springs()
    assert lid_report(Insert(P), caps, springs)["ok"]
    loose = P.shell.cover_lip_out + LID_PRESS_MIN - 0.02
    assert not lid_report(Insert(variant(lid_press=loose)), caps, springs)["ok"]


def test_grooves_are_deeper_than_the_lips_stand_out():
    """The door's end lips stand out 2.1 from its inside floor, and that floor
    cannot come further down than onto the insert's rear. So with grooves that
    much deeper no lip can ever stand on one, wherever the shut door is."""
    groove = L.rear_z - Polygon(Insert(P).swing_clear_inside(P.mech.door_gap)).bounds[3]
    assert groove >= P.shell.cover_floor_z - P.shell.cover_lip_z + LIP_SPARE_MIN


def under_the_lips(ins: Insert) -> dict[str, cq.Workplane]:
    """What the door's end lips meet of the insert: its end plates, in place
    of the body, and both caps."""
    ends = ins.end_plate(-1).union(ins.end_plate(+1)).cut(ins.lip_room(-1)).cut(ins.lip_room(+1))
    return {"body": ends, "cap_cassette": ins.cap(+1), "cap_takeup": ins.cap(-1)}


def test_lip_check_catches_shallow_grooves():
    """Until 2026-12-27 those grooves, across both caps and the end plates
    beside them, were 1.9 deep. Pushed back against the door by its springs,
    the insert would have come to stand on the lips. The check says so. It
    does not take a part for clear that stands in a lip already."""
    ins = Insert(P)
    now, then = under_the_lips(ins), under_the_lips(Insert(other_back(cover_lip_in=0.0)))
    assert lip_report(ins, now)["ok"]
    assert min(lip_report(ins, then)["lip_room_mm"].values()) < LIP_SPARE_MIN
    assert not lip_report(ins, {name: part.translate((0, 0, 2.0)) for name, part in now.items()})["ok"]


def test_lips_go_in_without_rubbing():
    """By the door's length and its sheet, both measured, its lips stand 73.0
    apart: as far as the slots' inner faces. The frame's walls, 73.1 apart,
    went over those in the first print. For the lips the slot is wider. The
    check wants that at every place they pass, in body and caps."""
    ins, snug = Insert(P), Insert(variant(door_lip_gap=0.0))
    assert 2 * L.lip_x[0] == pytest.approx(73.0) == pytest.approx(2 * L.slot_x0)
    report = lip_report(ins, under_the_lips(ins))
    assert not report["too_near_mm3"] and min(report["beside_mm"].values()) >= LIP_BESIDE_MIN
    rubbing = lip_report(snug, under_the_lips(snug))
    assert not rubbing["ok"] and set(rubbing["too_near_mm3"]) == set(rubbing["lip_room_mm"])


def test_the_tongue_in_the_cassettes_cap_is_thick_enough():
    """Under the groove for the door's end lip the cassette's room comes close
    to its outer corner. All that holds the two halves of the cap together is
    the tongue between them. Thanks to the fillet in that corner it is about
    0.8 thick, and as it prints four layers or more."""
    def tongue(p: Params) -> float:
        """Its least thickness, in the middle of the cap."""
        ins = Insert(p)
        cap = cut_through([ins.cap(+1).val()], "Y", 0.0)
        groove = rect(ins.L.slot_x0, ins.L.core_z0, ins.L.slot_x1, ins.L.rear_z).difference(cap)
        above = [q for q in groove.geoms if q.bounds[3] > ins.L.rear_z - 0.01]
        return unary_union(above).distance(Point(*ins.L.cassette_c).buffer(ins.L.cavity_r(+1), CORNER_SEGS * 8))

    assert tongue(P) >= 0.75 > tongue(variant(door_lip_fillet=0.0)) + 0.1


@pytest.mark.parametrize("side", [1, -1], ids=["cassette", "take-up"])
def test_a_bevel_leads_the_lip_into_its_groove(side):
    """Along its inner side the groove has the lip's room (``door_lip_gap``)
    from top to bottom, and its edge is bevelled where the lip comes in."""
    section, lead = cut_through([Insert(P).cap(side).val()], "Y", 0.0), P.mech.door_lip_lead
    floor, wall = Polygon(Insert(P).swing_clear_inside(P.mech.door_gap)).bounds[3], L.slot_x0 - P.mech.door_lip_gap

    def inner_edge(z: float) -> float:
        """How far out the cap reaches at this height, up to the groove."""
        across = section.intersection(LineString([(0, z), (side * (L.slot_x0 + 0.1), z)]))
        return max(map(abs, (across.bounds[0], across.bounds[2])))

    assert inner_edge(L.rear_z - 0.001) == pytest.approx(wall - lead, abs=0.01)
    for z in (L.rear_z - lead - 0.01, floor + 0.01):
        assert inner_edge(z) == pytest.approx(wall, abs=0.01)


def test_thin_parts_go_and_nothing_grows():
    """What is left of an area keeps its square corners, loses what is too
    thin, and never sticks out: a pointed corner did, over the groove."""
    block, fin = rect(0, 0, 10, 10), rect(10, 4, 14, 4.5)
    assert without_thin(block.union(fin), 1.0).symmetric_difference(block).area == pytest.approx(0, abs=1e-6)
    wedge = Polygon([(0, 0), (10, 0), (0, 3)])
    left = without_thin(wedge, 1.0)
    assert left.difference(wedge).area == pytest.approx(0, abs=1e-6)
    assert 0.8 * wedge.area < left.area < wedge.area


def test_swing_check_catches_a_plain_offset_core():
    """A core that only follows the traced opening (the first v1 design)
    hooks under the door's inward steps: the sweep must cut into it."""
    ins = Insert(P)
    naive = Polygon(L.door_profile("cover_inner", -P.mech.door_gap))
    assert naive.intersection(_door_sweep(ins)).area > 0.5


def test_end_plate_straddles_the_end_wall():
    """The 0.7 end wall (frame wall and door lip) sits in the slot, the
    flange inside it and the outer plate outside, the door's end in the slot."""
    L, s, m = Layout(P), P.shell, P.mech
    assert L.slot_x0 <= s.wall_x and L.slot_x1 >= s.wall_x + s.end_wall_t
    assert L.slot_x1 - L.slot_x0 == pytest.approx(m.slot_w)
    assert L.slot_x0 - L.end_inner_x == pytest.approx(m.flange_t)
    assert L.slot_x1 > s.cover_end_x          # the door's end stays in the slot


def test_end_plate_reaches_the_shell():
    """The outer plate comes down to M2 (its seat; ``end_plate`` relieves
    the rest), the flange reaches the rear plane and stays above the M3
    strips, and the core stays above the frame's end wall."""
    for side in (-1, 1):
        sec = Insert(P).end_plate_sections(side)
        assert sec["plate"].bounds[1] == pytest.approx(P.shell.end_rest_z)
        assert sec["flange"].bounds[3] == pytest.approx(L.rear_z)
        assert sec["flange"].bounds[1] >= P.shell.strip_z
        assert sec["core"].bounds[1] >= P.shell.end_wall_top_z


def test_frame_matches_the_caliper():
    """The back's frame as measured on 2026-12-23: 62.3 between the long
    walls, 58.0 between their ends, the hinge-side one 20 high, and the
    original's stepped front edge (64.2 of 72.7). Two readings that are not
    inputs must fit it: the
    original's rollers, 60.3 outside to outside (R3), centred like the back
    itself; and the film rollers' slots beside the window, 2.6 to 2.9 in a
    photo.
    (With E read as the distance from the window's edge both walls came out
    3 mm off, and neither fits.)"""
    s = P.shell
    lo, hi = L.frame_y
    assert hi - lo == pytest.approx(62.3)
    assert L.frame_end_y[1] - L.frame_end_y[0] == pytest.approx(58.0)
    assert L.frame_wall_top_z[1] - s.strip_z == pytest.approx(20.0)
    assert lo < s.cover_centre_y - 60.3 / 2 and s.cover_centre_y + 60.3 / 2 < hi
    assert 2.3 <= hi - s.strip_w_hinge - s.aperture_half_y <= 3.2
    y0, y1 = L.end_recess_y
    assert y1 - y0 <= 64.2


def test_end_plates_go_into_the_frame_like_the_original():
    """Beside the step nothing of an end plate comes lower than the
    original's flat front edge: the frame may be solid up to there."""
    s, (y0, y1) = P.shell, L.end_recess_y
    beside = unary_union([rect(-60, -10, y0, s.end_rest_z + s.end_step_h),
                          rect(y1, -10, 60, s.end_rest_z + s.end_step_h)])
    for side in (-1, 1):
        assert Insert(P).end_plate_sections(side)["plate"].distance(beside) >= 0.2


def test_frame_ends_match_the_tracing():
    """The long walls are thicker at the back's ends (photos, 2026-12-23).
    A reading that is not an input must fit the width left there: the tracing
    of the door's open end, made with the door shut, whose lowest part
    follows the frame's walls. A pen line runs about 0.4 inside the edge. The
    original's rollers, 60.3 outside to outside, fit between the walls only
    further in."""
    s = P.shell
    lo, hi = L.frame_end_y
    traced = _load_profile("cover_inner")
    walls = traced[traced[:, 0] + s.cover_lip_z < s.frame_end_top_z]
    assert hi - lo == pytest.approx((walls[:, 2] - walls[:, 1]).mean() + 2 * 0.4, abs=0.6)
    assert hi - lo < 60.3 < s.frame_in_w
    assert L.frame_y[0] < lo and hi < L.frame_y[1]


def test_flange_and_stops_clear_the_wall_ends():
    """Flange and stops go down between the thicker ends of the frame's long
    walls, clear of the rounded corners and the floor there. Together they
    are narrow enough for an opening 0.9 narrower than measured, since the
    walls lean and only their open ends were measured."""
    s, m, ins = P.shell, P.mech, Insert(P)
    lo, hi = L.frame_end_y
    tab, wall = ins.frame_stop_section(+1), ins.frame_stop_section(-1)
    assert tab.distance(L.frame_end_walls) == pytest.approx(m.door_gap, abs=0.01)      # its arcs are chords
    assert wall.distance(L.frame_end_walls) == pytest.approx(m.stop_gap, abs=0.01)
    assert tab.bounds[2] == pytest.approx(hi - m.door_gap)
    for side in (-1, 1):
        flange = ins.end_plate_sections(side)["flange"]
        assert flange.distance(L.frame_end_walls) >= m.stop_gap - 0.01
        assert flange.bounds[1] >= s.frame_end_floor_z + m.end_relief - 1e-9
        low = flange.union(wall).intersection(rect(-60, -10, 60, s.frame_end_top_z))
        assert hi - lo - (tab.bounds[2] - low.bounds[0]) >= 0.9


def test_fit_gauge_goes_in_only_where_the_insert_does():
    """The gauge passes in the back as modelled, and its check fails when the
    ends of the frame's walls stand closer than its stops were made for. A
    gauge with the shallow groove of before 2026-12-27 fails too: the door's
    lip, where the lowest reading has it, would stand on that."""
    ins = Insert(P)
    gauge, shallow = (Insert(p).fit_gauge() for p in (P, other_back(cover_lip_in=0.0)))
    assert gauge_report(ins, gauge)["ok"]
    assert not gauge_report(Insert(other_back(frame_end_w=56.8)), gauge)["ok"]
    assert not gauge_report(ins, shallow)["ok"]


def test_fit_gauge_prints_without_supports():
    """On its rear plane nothing in it hangs over but the floor of the groove
    for the door's lip, 1.2 mm wide, which bridges."""
    overhang = gauge_report(Insert(P), Insert(P).fit_gauge())["overhang_mm2"]
    assert overhang <= (P.mech.slot_w + P.mech.door_lip_gap) * 50


def test_play_check_needs_the_stops():
    """With the stops the frame alone places the insert before the door
    closes. The same body without them slides, and the check says so. (Until
    2026-12-23 nothing stopped it towards the hinge.) So it does with stops
    that begin where the frame's thicker wall ends stop: past those the frame
    has open corners. (Until 2026-12-26 they stood there.)"""
    ins, s = Insert(P), P.shell
    hx, x_open = s.hinge_free_half_x, s.frame_end_out_x
    ends = ins.end_plate(-1).union(ins.end_plate(+1)).cut(box(-hx, hx, L.hinge_line_y, 60, -10, 60))
    stops = ins.frame_stops(-1).union(ins.frame_stops(+1))
    held = play_report(ins, {"body": ends.union(stops)})
    assert held["open"]["ok"]
    assert held["open"]["towards_hinge"]["mm"] == pytest.approx(P.mech.door_gap, abs=0.02)
    in_the_corners = stops.cut(box(-x_open, x_open, -60, 60, -10, 60))
    for body in (ends, ends.union(in_the_corners)):
        assert not play_report(ins, {"body": body})["open"]["ok"]


def test_hinge_side_stays_inside_the_hinge_line():
    """Along the door the hinge-side wall stands inside the hinge line. The
    wall round the cassette's room goes past it, but only where the hinge
    leaves room for that. (The body as a whole is checked against
    DUMMY_hinge_space by ``python saburo.py``.)"""
    for z in (P.mech.wall_z0, L.rear_z):
        assert L.wall_outer_y(+1, z) <= L.hinge_line_y - P.mech.clearance + 1e-9
    assert L.end_y1(-1) <= L.hinge_line_y < L.end_y1(+1) <= P.shell.hinge_end_y - P.mech.clearance


def test_flanges_lie_flush_with_the_side_wall():
    """Above the frame's walls the flanges end exactly where the -Y side wall
    does. A step of a few hundredths between them would be a sliver in the
    body, and stray short lines in every drawing."""
    ins = Insert(P)
    low = P.shell.frame_end_top_z + P.mech.stop_gap
    wall = ins.side_wall_band(P.mech.wall_z0, L.rear_z)
    flanges = [ins.end_plate_sections(side)["flange"] for side in (-1, 1)]
    for k in range(1, 100):
        z = low + (L.rear_z - low) * k / 100
        level = LineString([(-60, z), (60, z)])
        edges = [part.intersection(level).bounds[0] for part in (wall, *flanges)]
        assert max(edges) - min(edges) < 1e-6, z


def test_leader_slot_takes_a_tongue():
    """The take-up leader slot is within the ISO 1019 slot widths and takes
    the tongue at least 8 mm deep and at least a full tongue wide."""
    m = P.mech
    outer = abs(m.leader_slot_offset) + m.leader_slot_w / 2
    assert 0.7 <= m.leader_slot_w <= 1.5
    depth = math.sqrt(m.takeup_core_r ** 2 - m.leader_slot_offset ** 2) + \
        math.sqrt(m.takeup_core_r ** 2 - outer ** 2) - 1.2
    assert depth >= 8.0
    assert 2 * m.leader_slot_half_len >= 30.0
    assert m.takeup_half_len - m.leader_slot_half_len >= 1.5     # end walls hold the core together


def test_loading_rule_leaves_frame_one_clean():
    """The README's loading rule (sprocket back one turn from the click, then
    the stated clicks) brings fresh film past the fogged run, with a few mm
    to spare but less than a whole frame wasted, and matches the README."""
    back, clicks, margin = L.loading
    assert back == P.mech.sprocket_teeth
    assert 2.0 <= margin < L.frame_pitch
    assert (back, clicks) == (4, 2)
    assert L.fog_run == pytest.approx(75.75, abs=0.05)
    assert margin == pytest.approx(5.0, abs=0.05)


def test_every_part_has_a_print_pose():
    """Every printed part has a pose to go on the bed in (STLs are written
    in it), and every pose is one of the six axis directions."""
    from saburo import PRINT_POSE, PRINT_POSES
    assert set(PRINT_POSE) == set(Insert(P).part_builders())
    assert set(PRINT_POSE.values()) <= set(PRINT_POSES)


def test_pack_plate_keeps_parts_apart_and_on_the_bed():
    """The plate packer leaves the gap between parts and from the edges,
    turns parts only by 90 degrees, packs tighter than one row per part,
    and refuses what does not fit."""
    from saburo import PRINT_GAP, pack_plate
    sizes = {"a": (90, 75), "b": (60, 35), "c": (16, 16), "d": (12, 12), "e": (50, 6), "f": (48, 8)}
    pos = pack_plate(sizes, (220, 220), PRINT_GAP)
    rects = {n: (x, y, *(sizes[n][::-1] if t else sizes[n])) for n, (x, y, t) in pos.items()}
    for x, y, w, d in rects.values():
        assert x >= PRINT_GAP - 1e-9 and y >= PRINT_GAP - 1e-9
        assert x + w + PRINT_GAP <= 220 + 1e-9 and y + d + PRINT_GAP <= 220 + 1e-9
    for (ax, ay, aw, ad), (bx, by, bw, bd) in itertools.combinations(rects.values(), 2):
        apart_x = ax + aw + PRINT_GAP <= bx + 1e-9 or bx + bw + PRINT_GAP <= ax + 1e-9
        apart_y = ay + ad + PRINT_GAP <= by + 1e-9 or by + bd + PRINT_GAP <= ay + 1e-9
        assert apart_x or apart_y
    used = (max(x + w for x, _, w, _ in rects.values()) - PRINT_GAP) * \
        (max(y + d for _, y, _, d in rects.values()) - PRINT_GAP)
    total = sum(w * d for w, d in sizes.values())
    assert used < 1.6 * total                       # tight packing, not one long row
    with pytest.raises(ValueError):
        pack_plate({"big": (230, 230)}, (220, 220), PRINT_GAP)


def test_original_frame_profile():
    """The digitised original end frame is about 72 mm wide and reaches
    about 38.5 mm behind the film plane (tracing 2026-11-26)."""
    t = _load_profile("frame_original")
    assert (t[:, 2] - t[:, 1]).max() == pytest.approx(72.5, abs=1.0)
    assert t[:, 0].max() == pytest.approx(38.5, abs=0.5)


def test_pano_rails_mask_the_perforations_only():
    """The rails' lips mask everything outside the perforation rows' inner
    edges (with margin), stand in front of the film and clear rails A by
    more than the plate's play on its posts."""
    ins = Insert(P)
    m, f = P.mech, P.film
    assert ins.pano_half_h <= f.perf_row_y - f.perf_h / 2 - 0.1
    assert 2 * ins.pano_half_h >= 24.0
    assert m.plate_half_y - f.width / 2 >= 0.1                       # film edge to the flange
    bb = ins.pano_rail().val().BoundingBox()
    assert bb.zmin < -m.pano_lip_gap < 0
    x0, x1 = L.window_x
    assert min(bb.xmin - x0, x1 - bb.xmax) > L.plate_play_x
