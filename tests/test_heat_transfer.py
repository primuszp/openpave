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


@pytest.mark.parametrize("bandwidth,depths", [(1, [0, 0, 100]),
                                               (2, [0, 10, 100]),
                                               (4, [0, 25, 55, 75, 100])])
def test_invalid_native_element_nodes_are_rejected(bandwidth, depths):
    with pytest.raises(ValueError):
        HeatTransfer(1, [100], [.8], len(depths), depths, [10] * len(depths), bandwidth, 1)


@pytest.mark.parametrize("bandwidth,depths", [(2, [0, 50, 100]),
                                               (4, [0, 25, 50, 75, 100])])
def test_higher_order_nodes_interpolate_at_their_depths(bandwidth, depths):
    temperatures = list(range(len(depths)))
    with HeatTransfer(1, [100], [.8], len(depths), depths, temperatures, bandwidth, 1) as model:
        assert model.interpolate(depths) == pytest.approx(temperatures)


@pytest.mark.parametrize("time_step", [0, -1, float('nan')])
def test_invalid_native_time_step_is_rejected(time_step):
    with pytest.raises(ValueError, match="time_step"):
        HeatTransfer(1, [100], [.8], 2, [0, 100], [10, 10], 1, time_step)

