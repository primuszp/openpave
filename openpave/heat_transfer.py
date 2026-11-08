# -*- coding: utf-8 -*-
from typing import Sequence, List
import ctypes as ct
import math
from .exceptions import OpenpaveError
from ._ctypes_utils import (
    c_uint, c_double,
    as_c_double_array, check_ok
)
from . import _lowlevel as ll

ArrayLike = Sequence[float]

__all__ = ['HeatTransfer', 'ArrayLike']


def _is_non_decreasing(values: Sequence[float]) -> bool:
    return all(values[i] <= values[i + 1] for i in range(len(values) - 1))


def _validate_layer_mesh_alignment(layer_thicknesses: ArrayLike,
                                   node_depths: ArrayLike,
                                   bandwidth: int):
    """Validate the native FEMthermal mesh assumptions before calling C++."""
    if any(not math.isfinite(h) or h <= 0 for h in layer_thicknesses):
        raise ValueError("layer_thicknesses must all be positive")
    if any(not math.isfinite(x) for x in node_depths) or any(
            node_depths[i] >= node_depths[i + 1] for i in range(len(node_depths) - 1)):
        raise ValueError("node_depths must be finite and strictly increasing")

    layer_bottoms = []
    bottom = float(node_depths[0])
    for thickness in layer_thicknesses:
        bottom += float(thickness)
        layer_bottoms.append(bottom)

    layer_index = 0
    for start in range(0, len(node_depths) - bandwidth, bandwidth):
        element_top = float(node_depths[start])
        element_bottom = float(node_depths[start + bandwidth])
        for offset in range(1, bandwidth):
            expected = element_top + (element_bottom - element_top) * offset / bandwidth
            if not math.isclose(node_depths[start + offset], expected, rel_tol=1e-10, abs_tol=1e-10):
                raise ValueError("internal nodes must be equally spaced within each FEM element")
        while layer_index < len(layer_bottoms) and layer_bottoms[layer_index] <= element_top:
            layer_index += 1
        if layer_index >= len(layer_bottoms):
            raise ValueError("node_depths extend beyond the layer stack")
        layer_top = layer_bottoms[layer_index] - float(layer_thicknesses[layer_index])
        layer_bottom = layer_bottoms[layer_index]
        if layer_top > element_top or layer_bottom < element_bottom:
            raise ValueError(
                "node_depths and layer_thicknesses must align with FEM elements; "
                "an element cannot cross a layer boundary"
            )


class HeatTransfer:
    """
    Magas szintű, Pythonos wrapper a hőátadási (Heat Transfer) számításokhoz.

    This class can be used as a context manager:
        with HeatTransfer(...) as ht:
            ht.step(...)
            temps = ht.interpolate(...)

    Args:
        num_layers: Number of pavement layers
        layer_thicknesses: Thickness of each layer [mm]
        layer_diffusivities: Thermal diffusivity of each layer
        num_nodes: Number of temperature nodes
        node_depths: Depth of each node [mm]
        node_temperatures: Initial temperature at each node [°C]
        bandwidth: FEM bandwidth (1, 2, or 4). Must satisfy: (num_nodes-1) % bandwidth == 0
        time_step: Native time increment. Use units consistent with layer_diffusivities.

    Note:
        The number of nodes must satisfy: num_nodes >= bandwidth + 1
        and (num_nodes - 1) must be divisible by bandwidth.

        For bandwidth=1: any num_nodes >= 2
        For bandwidth=2: num_nodes must be 3, 5, 7, 9, ...
        For bandwidth=4: num_nodes must be 5, 9, 13, 17, ...
    """
    def __init__(self,
                 num_layers: int,
                 layer_thicknesses: ArrayLike,
                 layer_diffusivities: ArrayLike,
                 num_nodes: int,
                 node_depths: ArrayLike,
                 node_temperatures: ArrayLike,
                 bandwidth: int = 1,
                 time_step: float = 1.0):
        if num_layers < 1:
            raise ValueError("num_layers must be positive")
        if not math.isfinite(time_step) or time_step <= 0:
            raise ValueError("time_step must be finite and positive")
        if any(not math.isfinite(d) or d <= 0 for d in layer_diffusivities):
            raise ValueError("layer_diffusivities must be finite and positive")
        # Validate bandwidth
        if bandwidth not in (1, 2, 4):
            raise ValueError(f"bandwidth must be 1, 2, or 4, got {bandwidth}")
        if num_nodes < bandwidth + 1:
            raise ValueError(f"num_nodes must be >= {bandwidth + 1} for bandwidth={bandwidth}")
        if (num_nodes - 1) % bandwidth != 0:
            raise ValueError(f"(num_nodes - 1) must be divisible by bandwidth. "
                           f"Got num_nodes={num_nodes}, bandwidth={bandwidth}")
        if num_layers != len(layer_thicknesses):
            raise ValueError(
                f"num_layers must match layer_thicknesses length. "
                f"Got num_layers={num_layers}, length={len(layer_thicknesses)}"
            )
        if num_layers != len(layer_diffusivities):
            raise ValueError(
                f"num_layers must match layer_diffusivities length. "
                f"Got num_layers={num_layers}, length={len(layer_diffusivities)}"
            )
        if num_nodes != len(node_depths):
            raise ValueError(
                f"num_nodes must match node_depths length. "
                f"Got num_nodes={num_nodes}, length={len(node_depths)}"
            )
        if num_nodes != len(node_temperatures):
            raise ValueError(
                f"num_nodes must match node_temperatures length. "
                f"Got num_nodes={num_nodes}, length={len(node_temperatures)}"
            )

        _validate_layer_mesh_alignment(layer_thicknesses, node_depths, bandwidth)

        h_arr  = as_c_double_array(layer_thicknesses, num_layers, "layer_thicknesses")
        D_arr  = as_c_double_array(layer_diffusivities, num_layers, "layer_diffusivities")
        nd_arr = as_c_double_array(node_depths, num_nodes, "node_depths")
        nt_arr = as_c_double_array(node_temperatures, num_nodes, "node_temperatures")

        token = ll.OP_HT_Init(
            c_uint(num_layers), h_arr, D_arr,
            c_uint(num_nodes), nd_arr, nt_arr,
            c_uint(bandwidth), c_double(time_step)
        )
        if token == 0:
            raise OpenpaveError("OP_HT_Init", -1)
        self._t = token
        self._is_valid = True

    def step(self, top_temperatures: ArrayLike, bottom_temperature: float):
        """Egy időlépést hajt végre a hőmérsékleti adatokkal.

        Args:
            top_temperatures: Surface temperature values
            bottom_temperature: Bottom boundary temperature
        """
        if not self._is_valid:
            raise OpenpaveError("HeatTransfer", -1)
        num_top_temps = len(top_temperatures)
        tt_arr = as_c_double_array(top_temperatures, num_top_temps, "top_temperatures")
        ret = ll.OP_HT_Step(self._t, c_uint(num_top_temps), tt_arr, c_double(bottom_temperature))
        check_ok(ret, "OP_HT_Step")

    def interpolate(self, depths_to_interpolate: ArrayLike) -> List[float]:
        """Hőmérséklet interpolálása a megadott mélységekben.

        Args:
            depths_to_interpolate: Depths at which to calculate temperature

        Returns:
            List of interpolated temperatures
        """
        if not self._is_valid:
            raise OpenpaveError("HeatTransfer", -1)
        num_points = len(depths_to_interpolate)
        if not _is_non_decreasing(depths_to_interpolate):
            raise ValueError("depths_to_interpolate must be sorted in non-decreasing order")
        pd_arr = as_c_double_array(depths_to_interpolate, num_points, "depths_to_interpolate")
        pt_arr = (c_double * num_points)() # Kimeneti buffer
        ret = ll.OP_HT_Interpolate(self._t, c_uint(num_points), pd_arr, pt_arr)
        check_ok(ret, "OP_HT_Interpolate")
        # A ctypes tömb szeletelése listát ad vissza, ami tisztább.
        return pt_arr[:]

    def reset(self):
        """Visszaállítja a modellt a kezdeti állapotába."""
        if not self._is_valid:
            raise OpenpaveError("HeatTransfer", -1)
        ret = ll.OP_HT_Reset(self._t)
        check_ok(ret, "OP_HT_Reset")
        self._is_valid = False
        self._t = 0

    def close(self):
        """Explicitly close and invalidate this model instance.

        After calling this method, the instance cannot be used anymore.
        This is automatically called when using the context manager.
        """
        if self._is_valid:
            ret = ll.OP_HT_Reset(self._t)
            check_ok(ret, "OP_HT_Reset")
            self._is_valid = False
            self._t = 0

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
        return False

    def __del__(self):
        """Destructor to ensure cleanup."""
        if hasattr(self, '_is_valid'):
            self.close()
