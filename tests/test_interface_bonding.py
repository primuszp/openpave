"""Regression and BISAR-reference tests for layer-interface bonding."""

import numpy as np
import pytest

from openpave import Layer, Load, Pavement


LAYERS = [
    (100.0, 5_000.0, 0.35),
    (150.0, 1_000.0, 0.35),
    (250.0, 300.0, 0.40),
    (0.0, 80.0, 0.45),
]
POINTS = [(0.0, 0.0, 99.0), (0.0, 0.0, 249.0), (0.0, 0.0, 499.0)]
POINT_LAYERS = [0, 1, 2]


def calculate(slips):
    pavement = Pavement(
        layers=[
            Layer(thickness=h, modulus=e, poisson=v, slip=slip)
            for (h, e, v), slip in zip(LAYERS, slips)
        ],
        loads=[Load(force=40_000.0, radius=150.0)],
    )
    return pavement.calculate(points=POINTS, layer_indices=POINT_LAYERS)


def test_each_interface_changes_the_solution():
    bonded = calculate([1.0, 1.0, 1.0, 1.0]).raw

    for interface in range(3):
        slips = [1.0, 1.0, 1.0, 1.0]
        slips[interface] = 0.5
        result = calculate(slips).raw

        assert np.all(np.isfinite(result))
        assert not np.allclose(result, bonded)


def test_multiple_imperfect_interfaces_are_finite_and_monotonic():
    # Surface deflection must increase as all interface bonds weaken.
    deflection = []
    for bond in [1.0, 0.75, 0.5, 0.25, 0.1, 0.01, 0.0]:
        result = calculate([bond, bond, bond, 1.0])
        assert np.all(np.isfinite(result.raw))
        deflection.append(result.dz[0])

    assert deflection == pytest.approx(sorted(deflection))


@pytest.mark.parametrize(
    ("slips", "bisar_dz"),
    [
        ([1.0, 1.0, 1.0, 1.0], [0.34427923, 0.30986068, 0.25391734]),
        ([0.0, 1.0, 1.0, 1.0], [0.42865264, 0.40535447, 0.32733732]),
        ([1.0, 0.0, 1.0, 1.0], [0.41580528, 0.37559545, 0.34109318]),
        ([1.0, 1.0, 0.0, 1.0], [0.37215096, 0.33718613, 0.27568000]),
        ([0.0, 0.0, 0.0, 1.0], [0.53679720, 0.50797280, 0.44336477]),
    ],
)
def test_vertical_displacement_against_bisar_reference(slips, bisar_dz):
    # BISAR interface_k=0 is bonded; interface_k=1000 is its practical
    # frictionless endpoint. The two solvers use different interface
    # parameterizations, so endpoint agreement is checked at engineering
    # tolerance rather than bitwise equality.
    result = calculate(slips)
    tolerance = 2e-3 if all(value == 1.0 for value in slips) else 8e-2
    np.testing.assert_allclose(result.dz, bisar_dz, rtol=tolerance, atol=2e-5)
