import pytest

from openpave import LayeredElastic, Pavement


def test_results_can_request_subset_without_overwriting_buffer():
    with LayeredElastic() as model:
        model.add_layer(100, 5000, 0.35, 0.5)
        model.add_layer(0, 100, 0.45, 1)
        model.add_load(0, 0, 0, 0.71, 150)
        model.add_point(0, 0, 0)
        model.add_point(100, 0, 0)
        model.calculate()
        assert model.results(1).shape == (1, 27)
        assert model.results(1)[0] == pytest.approx(model.result(0))


def test_fractional_layer_index_rejected():
    pavement = Pavement.from_tuples([(100, 5000, 0.35), (0, 100, 0.45)], [(0.71, 150)])
    with pytest.raises(ValueError, match="integers"):
        pavement.calculate(points=[(0, 0, 0)], layer_indices=[0.5])


@pytest.mark.parametrize("al, ap", [([0], [0.7]), ([1000], [0])])
def test_backcalc_rejects_missing_drop_loads(al, ap):
    with pytest.raises(ValueError, match="expected length 2"):
        LayeredElastic.backcalc(1e-4, 5e-4, 1e-12, 1, 2,
            [100, 0], [5000, 100], [0.35, 0.45], [1, 1],
            1, [0], [0], al, ap, [150], 1, 2, [0], [0], [0.1, 0.2])
