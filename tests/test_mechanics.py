# SPDX-License-Identifier: GPL-3.0-or-later
"""The spring formulas in ``mechanics.py`` against known solutions."""
import math

import pytest

from mechanics import (
    BowLoad,
    bow_spring_load,
    cantilever,
    cosine_length,
    plate_bow,
    section,
)


def test_section_of_a_plain_and_a_ribbed_plate():
    """One rectangle gives b h^3 / 12 about its middle; splitting it in two
    changes nothing; a rib raises the neutral axis and stiffens it."""
    plain = section([(10.0, 0.0, 2.0)])
    assert (plain.neutral, plain.inertia) == pytest.approx((1.0, 10 * 2 ** 3 / 12))
    split = section([(10.0, 0.0, 0.5), (10.0, 0.5, 2.0)])
    assert (split.neutral, split.inertia) == pytest.approx((plain.neutral, plain.inertia))
    ribbed = section([(10.0, 0.0, 2.0), (1.0, 2.0, 5.0)])
    assert ribbed.neutral > plain.neutral and ribbed.inertia > 3 * plain.inertia


def test_cantilever():
    """F = 3 E I d / L^3 and strain = 3 t d / (2 L^2)."""
    force, strain = cantilever(10.0, 2.0, 1.0, 0.5, modulus=2000.0)
    assert force == pytest.approx(3 * 2000 * (2 / 12) * 0.5 / 1000)
    assert strain == pytest.approx(0.0075)


def test_flat_strip_length_grows_with_its_rise():
    """A strip with no rise is as long as its span; a shallow one is longer
    by rise^2 pi^2 / (16 half_span)."""
    assert cosine_length(24.0, 0.0) == pytest.approx(24.0)
    assert cosine_length(24.0, 1.0) - 24.0 == pytest.approx(math.pi ** 2 / (16 * 24.0), rel=0.01)


def test_unloaded_strip_stands_at_its_buckling_load():
    """Hardly pushed, a shallow strip presses its ends out with Euler's load
    for a clamped strip, pi^2 E I / half_span^2, and its crown with
    next to nothing."""
    ei = 2000.0 * 3.0 * 0.5 ** 3 / 12
    load = bow_spring_load(25.0, 1.0, 3.0, 0.5, 0.0, modulus=2000.0)
    assert load.thrust == pytest.approx(math.pi ** 2 * ei / 25.0 ** 2, rel=0.02)
    assert load.force < 0.05


@pytest.mark.parametrize(("thickness", "rise", "push", "force", "strain"), [
    (0.5, 6.37, 0.20, 0.82, 0.0121), (0.5, 6.37, 0.35, 1.38, 0.0128),
    (0.8, 6.07, 0.20, 3.46, 0.0187), (0.8, 6.07, 0.35, 5.70, 0.0199)])
def test_bow_spring_matches_a_full_elastica(thickness, rise, push, force, strain):
    """Against a separate solution: the whole strip (free to lean sideways)
    as 48 links, its bending energy minimised under a flat bar (half span
    24.1, width 3.2, E 2100; 2026-12-23)."""
    load = bow_spring_load(24.1, rise, 3.2, thickness, push, modulus=2100.0)
    assert load.force == pytest.approx(force, rel=0.06)
    assert load.strain == pytest.approx(strain, rel=0.06)


def test_plate_bows_away_under_the_feet_and_back_under_the_rail():
    """The feet's moment bows the plate's middle away from the film, the
    crown force (taken by the rail outside the feet) back towards it."""
    plate = section([(35.0, 0.0, 1.2)])
    moment_only = plate_bow(2, BowLoad(0.0, 0.0, 5.0, 0.0), plate, 0.6, 3.0, 24.0)
    force_only = plate_bow(2, BowLoad(5.0, 0.0, 0.0, 0.0), plate, 0.6, 3.0, 24.0)
    assert moment_only == pytest.approx(10.0 * 48.0 ** 2 / (8 * 2100.0 * plate.inertia))
    assert force_only < 0 < moment_only
