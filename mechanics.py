# SPDX-License-Identifier: GPL-3.0-or-later
#
# Saburo: mechanics of the printed springs.
# Copyright (C) 2026 Mark Span
"""
Forces and strains of the insert's printed springs: the pressure plate's bow
springs, the plate and the bar that they bend, the detent's pawl, and the side
walls, which give way as that bar clicks in. Plain numbers in, plain
numbers out (mm, N, N mm; strain as a fraction); no CAD and no Saburo
parameters, so ``saburo.py`` can check a design with it and the tests can
check it against known solutions.

Accuracy: the modulus of a printed part varies by 20 % or so with the
filament and the print, so read the forces as "about". The bow spring is
modelled bending symmetrically; a real one may lean sideways a little when
pushed far, which lowers its force by up to 15 % (compared with a full,
unsymmetric elastica).
"""
from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
from scipy.optimize import brentq, root

PETG_MODULUS = 2100.0   # N/mm2: PETG in bending, along the layers


@dataclass(frozen=True)
class BowLoad:
    """One bow spring pushed down at its crown (see ``bow_spring_load``)."""

    force: float         # N, on the bar that pushes the crown down
    thrust: float        # N, each foot pushes outwards along the plate
    foot_moment: float   # N mm, each foot bends the plate's middle up
    strain: float        # largest bending strain anywhere in the strip


def cosine_length(half_span: float, rise: float) -> float:
    """Length of one half of a clamped, buckled strip: the arc of
    z = rise / 2 (1 + cos(pi x / half_span)) from foot to crown."""
    x = np.linspace(0.0, half_span, 2001)
    slope = rise / 2 * math.pi / half_span * np.sin(math.pi * x / half_span)
    return float(np.trapezoid(np.hypot(1.0, slope), x))


def _shoot(kappa0: float, a: float, b: float, length: float, steps: int = 80) -> tuple[float, float, float, float]:
    """Integrate the elastica theta'' = -a sin(theta) + b cos(theta) from a
    flat foot (theta = 0, curvature ``kappa0``) over ``length`` (RK4).
    Returns x, z and theta at the end, and the largest |curvature|."""
    h = length / steps
    y = np.array([0.0, 0.0, 0.0, kappa0])              # x, z, theta, curvature
    largest = abs(kappa0)

    def slope(q: np.ndarray) -> np.ndarray:
        """Derivatives of the state along the strip."""
        c, s = math.cos(q[2]), math.sin(q[2])
        return np.array([c, s, q[3], b * c - a * s])

    for _ in range(steps):
        k1 = slope(y)
        k2 = slope(y + h / 2 * k1)
        k3 = slope(y + h / 2 * k2)
        k4 = slope(y + h * k3)
        y = y + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        largest = max(largest, abs(y[3]))
    return float(y[0]), float(y[1]), float(y[2]), float(largest)


def bow_spring_load(half_span: float, rise: float, width: float, thickness: float, push: float,
                    modulus: float = PETG_MODULUS) -> BowLoad:
    """Load of a flat strip whose ends are held flat, ``2 * half_span``
    apart, so that it stands up by ``rise``, when its crown is pushed down
    by ``push``.

    The strip cannot stretch, so pushing the crown down makes its flanks
    bulge. That is the plane elastica, solved for half the strip: from a
    flat foot to a flat crown at (half_span, rise - push), with the thrust,
    the crown force and the foot's curvature unknown.
    """
    ei = modulus * width * thickness ** 3 / 12
    length = cosine_length(half_span, rise)
    # start from the unloaded buckled shape and push in small steps: each
    # solution starts the next, so the solver stays on the same branch
    guess = np.array([rise / 2 * (math.pi / half_span) ** 2, (math.pi / half_span) ** 2, 0.0])
    for part in np.linspace(0.0, push, 1 + max(1, math.ceil(push / 0.1))):
        def miss(q: np.ndarray, target: float = rise - part) -> list[float]:
            """How far the integrated strip ends from a flat crown at the target."""
            x, z, theta, _ = _shoot(*q, length)
            return [x - half_span, z - target, theta]

        solution = root(miss, guess, tol=1e-10)
        if not solution.success:
            raise ValueError(f"no equilibrium found for the bow spring pushed {part:.2f} mm: {solution.message}")
        guess = solution.x
    kappa0, a, b = map(float, guess)
    return BowLoad(force=2 * ei * abs(b), thrust=ei * a, foot_moment=ei * kappa0,
                   strain=_shoot(kappa0, a, b, length)[3] * thickness / 2)


@dataclass(frozen=True)
class Section:
    """Cross-section of a beam made of stacked rectangles."""

    neutral: float       # mm, height of the neutral axis above the section's bottom
    inertia: float       # mm4, second moment of area about it


def section(rectangles: list[tuple[float, float, float]]) -> Section:
    """Section of rectangles given as (width, bottom, top)."""
    areas = [w * (z1 - z0) for w, z0, z1 in rectangles]
    neutral = sum(a * (z0 + z1) / 2 for a, (_, z0, z1) in zip(areas, rectangles, strict=True)) / sum(areas)
    inertia = sum(w * (z1 - z0) ** 3 / 12 + a * ((z0 + z1) / 2 - neutral) ** 2
                  for a, (w, z0, z1) in zip(areas, rectangles, strict=True))
    return Section(neutral, inertia)


def plate_bow(springs: int, load: BowLoad, plate: Section, foot_height: float, foot_to_rail: float,
              half_span: float, modulus: float = PETG_MODULUS) -> float:
    """How far the pressure plate's middle bows away from the film (mm,
    negative: towards it), lying on a rail beyond each row of spring feet.

    Between the feet the plate carries one bending moment: the feet's own
    moment and their thrust, which acts ``foot_height`` above the plate's
    face, bow it away from the film; the springs' force, taken up
    ``foot_to_rail`` further out by the rail, bows it towards the film.
    """
    moment = springs * (load.foot_moment + load.thrust * (foot_height - plate.neutral)
                        - load.force / 2 * foot_to_rail)
    return moment * (2 * half_span) ** 2 / (8 * modulus * plate.inertia)


def bar_give(supports: tuple[float, float], loads: tuple[float, ...], inertia: float,
             modulus: float = PETG_MODULUS) -> float:
    """How far a bar that lies loose on two ``supports`` gives way under equal
    loads, mm per N on each: the mean of its deflections at the ``loads``.
    Both are places along the bar."""
    start, span = supports[0], supports[1] - supports[0]

    def at(x: float, load: float) -> float:
        """The deflection at ``x`` under 1 N at ``load``, which is the same the other way round."""
        near, rest = min(x, load) - start, start + span - max(x, load)
        return rest * near * (span ** 2 - rest ** 2 - near ** 2) / (6 * span * modulus * inertia)

    return sum(at(x, load) for x in loads for load in loads) / len(loads)


def settled(load: Callable[[float], BowLoad], push: float, give: float) -> BowLoad:
    """The load of a bow spring (``load`` of how far it is pushed down) under
    a bar that would push it down by ``push``, but gives way itself by
    ``give`` mm per N."""
    return load(brentq(lambda pushed: pushed + give * load(pushed).force - push, 0.0, push, xtol=1e-4))


def clamped_strip(length: float, width: float, thickness: float, deflection: float,
                  modulus: float = PETG_MODULUS) -> tuple[float, float]:
    """(force N, largest strain) of a flat strip held at both ends and bent by
    ``deflection`` in its middle, across its ``thickness``."""
    inertia = width * thickness ** 3 / 12
    return 192 * modulus * inertia * deflection / length ** 3, 12 * thickness * deflection / length ** 2


def cantilever(length: float, width: float, thickness: float, deflection: float,
               modulus: float = PETG_MODULUS) -> tuple[float, float]:
    """(tip force N, root strain) of a flat beam held at one end and bent by
    ``deflection`` at the other, across its ``thickness``."""
    inertia = width * thickness ** 3 / 12
    return 3 * modulus * inertia * deflection / length ** 3, 1.5 * thickness * deflection / length ** 2
