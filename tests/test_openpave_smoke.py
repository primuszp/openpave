import math

import numpy as np

import openpave


LAYERS = [
    (150.0, 5000.0, 0.35),
    (250.0, 1000.0, 0.45),
    (0.0, 50.0, 0.45),
]


def test_surface_deflection_smoke():
    value = openpave.surface_deflection(LAYERS, pressure=0.71, radius=150.0)

    assert math.isfinite(value)
    assert value > 0


def test_pavement_result_shape_and_coordinates():
    pavement = openpave.Pavement.from_tuples(LAYERS, [(0.71, 150.0)])

    result = pavement.calculate(x=np.array([0.0, 300.0]), z=np.array([0.0]))

    assert result.raw.shape == (2, 27)
    assert result.x.tolist() == [0.0, 300.0]
    assert result.y.tolist() == [0.0, 0.0]
    assert result.z.tolist() == [0.0, 0.0]
    assert np.all(np.isfinite(result.dz))

