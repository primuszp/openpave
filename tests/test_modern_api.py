import numpy as np

from openpave import Grid2D, OpenPave


def model(units="SI"):
    return (
        OpenPave(units)
        .add_layer(5000, 0.35, 100, interface_bond=0.8, name="surface")
        .add_layer(1000, 0.35, 150, interface_bond=0.5, name="base")
        .add_layer(300, 0.40, 250, interface_bond=0.2, name="subbase")
        .add_layer(80, 0.45, name="subgrade")
        .add_load(40, 150)
    )


def test_compact_api_named_results_and_openpave_extras():
    result = model().add_position(1, 0, 0, 99).analyze()

    assert result.raw.shape == (1, 27)
    assert result.units.stresses == "MPa"
    assert np.isfinite(result.deflections[0])
    assert np.isfinite(result.stresses.zz[0])
    assert np.isfinite(result.principal_stresses.one[0])


def test_grid_shapes_and_all_interfaces():
    grid = Grid2D.xz([-300, 0, 300], [0, 99, 101, 249, 251, 499, 501])
    result = model().analyze_grid(grid)

    assert result.strain.xx.values.shape == grid.shape
    assert result.stress.zz.values.shape == grid.shape
    assert np.all(np.isfinite(result.displacement.z.values))


def test_imperial_and_si_are_consistent():
    si = model().add_position(1, 0, 0, 99).analyze()
    imperial = (
        OpenPave("imperial")
        .add_layer(5000 * 145.03773773020923, 0.35, 100 / 25.4, interface_bond=0.8)
        .add_layer(1000 * 145.03773773020923, 0.35, 150 / 25.4, interface_bond=0.5)
        .add_layer(300 * 145.03773773020923, 0.40, 250 / 25.4, interface_bond=0.2)
        .add_layer(80 * 145.03773773020923, 0.45)
        .add_load(40_000 / 4.4482216152605, 150 / 25.4)
        .add_position(1, 0, 0, 99 / 25.4)
        .analyze()
    )

    np.testing.assert_allclose(imperial.stresses.zz / 145.03773773020923, si.stresses.zz, rtol=1e-10)
    np.testing.assert_allclose(imperial.deflections * 0.0254, si.deflections, rtol=1e-10)


def test_layer_boundary_selection_is_explicit():
    pavement = model()
    assert pavement.layer_at_depth(100, boundary="upper") == 1
    assert pavement.layer_at_depth(100, boundary="lower") == 2
