import pytest

from openpave.heat_transfer import HeatTransfer


def test_heat_transfer_step_and_interpolate():
    with HeatTransfer(
        num_layers=2,
        layer_thicknesses=[100.0, 100.0],
        layer_diffusivities=[0.8, 0.5],
        num_nodes=3,
        node_depths=[0.0, 100.0, 200.0],
        node_temperatures=[10.0, 10.0, 10.0],
        bandwidth=1,
        time_step=1.0,
    ) as model:
        model.step([20.0, 21.0], bottom_temperature=10.0)
        temperatures = model.interpolate([0.0, 50.0, 100.0, 200.0])

    assert len(temperatures) == 4
    assert temperatures[0] == pytest.approx(21.0)
    assert temperatures[-1] == pytest.approx(10.0)


def test_heat_transfer_requires_sorted_interpolation_depths():
    with HeatTransfer(
        num_layers=1,
        layer_thicknesses=[100.0],
        layer_diffusivities=[0.8],
        num_nodes=2,
        node_depths=[0.0, 100.0],
        node_temperatures=[10.0, 10.0],
        bandwidth=1,
        time_step=1.0,
    ) as model:
        with pytest.raises(ValueError, match="sorted"):
            model.interpolate([50.0, 25.0])

