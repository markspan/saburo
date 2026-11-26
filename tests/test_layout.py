# SPDX-License-Identifier: GPL-3.0-or-later
"""Fast checks of the Saburo layout and supports: numbers only, no CAD
booleans, a few seconds. The geometric checks (interference, cassette
path and stops) run with ``python saburo.py``, which exits 1 on failure."""
from dataclasses import replace

import pytest
from shapely.geometry import Polygon
from shapely.ops import unary_union

from saburo import (Insert, Layout, Params, _load_profile, mesh_report, parameter_docs, parameter_effect,
                    profile_polygon, recorded, support_report)

P = Params()
L = Layout(P)


def test_one_click_is_one_frame():
    """The detent clicks once per 13 perforations: 61.75 mm, one frame."""
    assert L.detent_teeth == 39
    assert L.frame_pitch == pytest.approx(61.75)


def test_sprocket_wrap_engages_teeth():
    """The film wraps the sprocket far enough to keep teeth engaged."""
    assert L.film_path()[1] > 150


@pytest.mark.parametrize("r", mesh_report(P), ids=lambda r: r["pair"])
def test_gear_pair_can_mesh(r):
    """Each gear pair's axes and pitch geometry allow it to drive."""
    assert r["ok"], r["detail"]


def test_mesh_check_catches_a_crossed_pinion(monkeypatch):
    """v1 had the pinion on top of the crown (axis tangent, teeth crossed
    at 90 degrees): the check must reject that layout."""
    monkeypatch.setattr(Layout, "rewind_axis", property(
        lambda self: (-22.14, self.p.mech.cassette_z + self.crown_rp)))
    crown = next(r for r in mesh_report(P) if r["pair"].startswith("rewind"))
    assert not crown["ok"]


@pytest.mark.parametrize("r", support_report(P), ids=lambda r: r["part"])
def test_support_within_limits(r):
    """Bearing play, plate rotation and pin support meet the design rules."""
    assert r["ok"], r


def test_rewind_bearing_needs_reaming():
    """Unreamed (0.15 mm clearance) the rewind pinion has too much play."""
    loose = replace(P, mech=replace(P.mech, shaft_ream_d=P.mech.shaft_d + 0.3))
    rewind = next(r for r in support_report(loose) if r["part"] == "rewind_shaft")
    assert not rewind["ok"]


def test_every_rod_has_a_length_and_one_glue_spot():
    """Rods A to E exist, have a cut length and exactly one glue spot."""
    rods = Insert(P).rods()
    assert [r.key for r in rods] == list("ABCDE")
    for r in rods:
        assert r.length > 0 and r.glue


def test_every_parameter_has_a_unit_and_a_meaning():
    """The parameter sheet shows each comment from saburo.py: none may be blank."""
    docs = parameter_docs(P)
    assert len(docs) == len({d.name for d in docs}) == 92
    for d in docs:
        assert d.meaning, f"{d.name} has no comment in saburo.py"
        assert d.unit in ("mm", "deg", "modules", ""), d


def test_recorder_sees_what_a_part_reads():
    """Building the plate retainer reads the post positions, not the gears."""
    _, used = recorded(P, lambda ins: ins.plate_retainer())
    assert {"mech.post_y", "mech.post_r", "mech.retainer_t"} <= used
    assert not any(name.startswith("mech.miter") for name in used)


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


def _door_sweep(ins: Insert):
    """The door's open-end sheet swept through its opening arc, hinge on
    either side, as one 2D (y, z) region."""
    _, sheet = ins.door_section()
    return unary_union([q for side in (1, -1)
                        for q in ins.door_swing(sheet, side, ins.swing_step_deg(sheet, side))])


def test_plug_stays_clear_of_the_swinging_door():
    """The end-plate plug lies inside the door and outside everything the
    door's sheet sweeps while it opens, by at least the door gap."""
    ins = Insert(P)
    plug = Polygon(ins.swing_clear_inside(P.mech.door_gap))
    inside, _ = ins.door_section()
    assert plug.within(inside)
    assert plug.distance(_door_sweep(ins)) >= P.mech.door_gap - 0.11   # 0.1 simplification


def test_swing_check_catches_a_plain_offset_plug():
    """A plug that only follows the traced inside (the first v1 design)
    hooks under the door's inward steps: the sweep must cut into it."""
    ins = Insert(P)
    naive = Polygon(profile_polygon("cover_inner", 40.0, -P.mech.door_gap))
    assert naive.intersection(_door_sweep(ins)).area > 0.5


def test_original_frame_profile():
    """The digitised original end frame is about 72 mm wide and reaches
    about 38.5 mm behind the film plane (tracing 2026-11-26)."""
    t = _load_profile("frame_original")
    assert (t[:, 2] - t[:, 1]).max() == pytest.approx(72.5, abs=1.0)
    assert t[:, 0].max() == pytest.approx(38.5, abs=0.5)
