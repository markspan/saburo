# SPDX-License-Identifier: GPL-3.0-or-later
"""Fast checks of the Saburo layout and supports: numbers only, no CAD
booleans, a few seconds. The geometric checks (interference, cassette
path and stops) run with ``python saburo.py``, which exits 1 on failure."""
from dataclasses import replace

import pytest

from saburo import (Insert, Layout, Params, mesh_report, parameter_docs, parameter_effect, recorded,
                    support_report)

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
    assert len(docs) == len({d.name for d in docs}) == 87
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
