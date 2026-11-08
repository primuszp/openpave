import math

import numpy as np
import pytest

from openpave import ThermalLayer, ThermalSimulation


def test_integer_and_float_initial_temperature_are_equivalent():
    def run(initial):
        sim = ThermalSimulation([ThermalLayer(100, .8)], initial_temp=initial,
                                bottom_temp=10, output_depths=[0, 10, 50, 100])
        return sim.run(1, 20).temperatures
    np.testing.assert_allclose(run(10), run(10.0), atol=1e-12)


def test_large_steps_do_not_overshoot_boundary_temperatures():
    sim = ThermalSimulation([ThermalLayer(100, .8)], initial_temp=100.0,
                            bottom_temp=0, output_depths=np.linspace(0, 100, 51))
    result = sim.run(3, 0, time_step=1)
    assert np.min(result.temperatures) >= -1e-10
    assert np.max(result.temperatures) <= 100 + 1e-10


def test_homogeneous_transient_against_half_space_solution():
    sim = ThermalSimulation([ThermalLayer(1000, .8)], initial_temp=10,
                            bottom_temp=10, output_depths=[50], node_spacing=2)
    result = sim.run(1, 20, time_step=.01)
    expected = 10 + 10 * math.erfc(50 / (2 * math.sqrt(.8 * 3600)))
    assert result.temperatures[-1, 0] == pytest.approx(expected, abs=.025)


def test_time_grid_and_boundary_values_are_explicit():
    sim = ThermalSimulation([ThermalLayer(100, .8)], initial_temp=15,
                            bottom_temp=12, output_depths=[0, 50, 100])
    result = sim.run(2.5, [20, 30, 40, 50], time_step=1)
    np.testing.assert_allclose(result.time, [0, 1, 2, 2.5])
    np.testing.assert_allclose(result.temperatures[:, 0], [20, 30, 40, 50])
    np.testing.assert_allclose(result.temperatures[:, -1], 12)
    with pytest.raises(ValueError, match="one value per output time"):
        sim.run(2.5, [20, 30], time_step=1)


@pytest.mark.parametrize("hours,step", [(-1, 1), (1, 0), (1, -1), (1, float("nan"))])
def test_invalid_time_inputs_are_rejected(hours, step):
    sim = ThermalSimulation([ThermalLayer(100, .8)])
    with pytest.raises(ValueError):
        sim.run(hours, 20, step)
