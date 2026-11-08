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
    ("compliances", "bisar_dz"),
    [
        ([0, 0, 0], [0.34427923, 0.30986068, 0.25391734]),
        ([1000, 0, 0], [0.42865264, 0.40535447, 0.32733732]),
        ([0, 1000, 0], [0.41580528, 0.37559545, 0.34109318]),
        ([0, 0, 1000], [0.37215096, 0.33718613, 0.27568000]),
        ([1000, 1000, 1000], [0.53679720, 0.50797280, 0.44336477]),
        ([1, 1, 1], [0.34610125, 0.31174340, 0.25566235]),
        ([10, 10, 10], [0.36078860, 0.32687560, 0.26979285]),
        ([100, 100, 100], [0.43697298, 0.40502060, 0.34421650]),
    ],
)
def test_vertical_displacement_against_bisar_reference(compliances, bisar_dz):
    # pyBISAR passes reduced compliance to BISAR in its internal inch units.
    # Equating the shear-spring boundary conditions gives this conversion for
    # E in MPa and geometry in mm (25.4 mm/in).
    slips = [1 / (1 + 25.4 * k * (1 + v) / e)
             for k, (_, e, v) in zip(compliances, LAYERS)] + [1.0]
    result = calculate(slips)
    np.testing.assert_allclose(result.dz, bisar_dz, rtol=1e-3, atol=2e-5)


def test_frictionless_limit_is_continuous_below_old_cutoff():
    results = [calculate([bond, bond, bond, 1.0]).dz
               for bond in (0.001, 0.0001, 0.000001, 0.0)]
    assert np.all(results[0] < results[1])
    assert np.all(results[1] < results[2])
    np.testing.assert_allclose(results[2], results[3], rtol=1e-5)

@pytest.mark.parametrize("method", [0, 1, 2, 255])
def test_frictionless_interfaces_have_zero_shear_on_both_sides(method):
    pavement = Pavement(
        layers=[Layer(h, e, v, 0.0) for h, e, v in LAYERS[:-1]]
        + [Layer(*LAYERS[-1])],
        loads=[Load(force=40_000, radius=150)],
    )
    # Include points just above/below the first interface to ensure that the
    # stress is calculated, not artificially zeroed in an entire region.
    points = [(100, 0, z) for z in (99.9, 100, 100, 100.1, 250, 250, 500, 500)]
    result = pavement.calculate(points=points, layer_indices=[0, 0, 1, 1, 1, 2, 2, 3],
                                method=method)
    assert np.all(np.isfinite(result.raw))
    np.testing.assert_allclose(result.stress_xz[[1, 2, 4, 5, 6, 7]], 0, atol=1e-10)
    assert abs(result.stress_xz[0]) > 1e-5
    assert abs(result.stress_xz[3]) > 1e-5
    np.testing.assert_allclose(result.szz[[1, 4, 6]], result.szz[[2, 5, 7]], atol=1e-10)
    np.testing.assert_allclose(result.dz[[1, 4, 6]], result.dz[[2, 5, 7]], atol=1e-10)


def test_interface_stresses_and_displacements_against_bisar():
    # pyBISAR 2.0.2, k=1000 at each interface, both sides at x=100 mm.
    bond = [1 / (1 + 25.4 * 1000 * (1 + v) / e) for _, e, v in LAYERS[:-1]]
    pavement = Pavement(
        layers=[Layer(h, e, v, f) for (h, e, v), f in zip(LAYERS, bond)]
        + [Layer(*LAYERS[-1])], loads=[Load(force=40_000, radius=150)],
    )
    points = [(100, 0, z) for z in (100, 100, 250, 250, 500, 500)]
    result = pavement.calculate(points=points, layer_indices=[0, 1, 1, 2, 2, 3])
    expected = {
        "stress_xz": [-.00572564, -.00572563, -.00120615, -.00120615, -.00025816, -.00025816],
        "szz": [-.22624646, -.22624606, -.10979464, -.10979465, -.05105487, -.05105484],
        "sxx": [1.2797059, -.36067268, .30218488, -.14027542, .09397041, -.04628862],
        "dx": [.02149422, -.01777231, .02677355, -.01458524, .0273331, -.00326741],
        "dz": [.51229274, .5122936, .4887562, .4887563, .43164584, .43164578],
    }
    for field, reference in expected.items():
        np.testing.assert_allclose(getattr(result, field), reference, rtol=3e-4, atol=3e-6)

@pytest.mark.parametrize("interface", [0, 1, 2])
def test_one_frictionless_interface_with_other_interfaces_bonded(interface):
    factors = [1.0, 1.0, 1.0]
    factors[interface] = 0.0
    layers = [Layer(h, e, v, f) for (h, e, v), f in zip(LAYERS, factors)]
    layers.append(Layer(*LAYERS[-1]))
    pavement = Pavement(layers=layers, loads=[Load(force=40_000, radius=150)])
    z = [100, 250, 500][interface]
    result = pavement.calculate(points=[(100, 0, z), (100, 0, z), (100, 0, 10000)],
                                layer_indices=[interface, interface + 1, 3])
    assert np.all(np.isfinite(result.raw))
    np.testing.assert_allclose(result.stress_xz[:2], 0, atol=1e-10)
    np.testing.assert_allclose(result.szz[0], result.szz[1], atol=1e-10)
    np.testing.assert_allclose(result.dz[0], result.dz[1], atol=1e-10)
