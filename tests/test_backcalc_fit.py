import numpy as np
import pytest

from openpave import Layer, Load, Pavement


@pytest.mark.parametrize("bond", [1.0, .5])
def test_synthetic_deflection_fit_and_moduli(bond):
    load = Load(force=40000, radius=150)
    xs = [0, 200, 300, 450, 600, 900, 1200, 1500]
    true_layers = [Layer(100, 5000, .35, bond), Layer(200, 500, .4, bond), Layer(0, 100, .45)]
    measured = Pavement(true_layers, [load]).calculate(x=xs).dz
    guess = [Layer(100, 3500, .35, bond), Layer(200, 350, .4, bond), Layer(0, 80, .45)]
    result = Pavement.backcalc(guess, load, list(zip(xs, measured)), max_rmse=1e-4)
    assert result.success and result.converged and result.fit_acceptable
    assert result.rmse < 1e-4
    np.testing.assert_allclose(result.moduli, [5000, 500, 100], rtol=.01)
    np.testing.assert_allclose(result.calculated_deflections, measured, atol=1e-4)


def test_convergence_without_acceptable_fit_is_not_success():
    layers = [Layer(100, 3500, .35), Layer(200, 350, .4), Layer(0, 80, .45)]
    load = Load(force=40000, radius=150)
    result = Pavement.backcalc(layers, load, [(x, 1.0) for x in [0, 200, 300, 450, 600, 900, 1200]],
                               noise=10000)
    assert result.converged and not result.fit_acceptable and not result.success
    assert result.rmse > .7
