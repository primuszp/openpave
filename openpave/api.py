"""Compact BISAR-style API backed by the OpenPave C++ solver."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math

import numpy as np

from .core import Layer, Load
from .fields import (
    Field2D,
    FieldResults,
    Grid2D,
    PrincipalFields2D,
    TensorFields2D,
    VectorFields2D,
)
from .flags import LEMethod, LEOpt
from .pavement import Pavement


PSI_PER_MPA = 145.03773773020923
MM_PER_INCH = 25.4
NEWTON_PER_POUND = 4.4482216152605


class Units(str, Enum):
    SI = "SI"
    IMPERIAL = "imperial"


@dataclass(frozen=True)
class ResultUnits:
    deflections: str
    displacements: str
    stresses: str
    strains: str = ""


@dataclass(frozen=True)
class VectorResults:
    x: np.ndarray
    y: np.ndarray
    z: np.ndarray


@dataclass(frozen=True)
class TensorResults:
    xx: np.ndarray
    yy: np.ndarray
    zz: np.ndarray
    xy: np.ndarray
    xz: np.ndarray
    yz: np.ndarray


@dataclass(frozen=True)
class PrincipalResults:
    one: np.ndarray
    two: np.ndarray
    three: np.ndarray
    shear_one: np.ndarray
    shear_two: np.ndarray
    shear_three: np.ndarray


def _readonly(values):
    result = np.asarray(values, dtype=float).copy()
    result.setflags(write=False)
    return result


@dataclass(frozen=True)
class Results:
    deflections: np.ndarray
    displacements: VectorResults
    stresses: TensorResults
    strains: TensorResults
    principal_stresses: PrincipalResults
    principal_strains: PrincipalResults
    units: ResultUnits
    points: np.ndarray
    method: LEMethod
    raw: np.ndarray
    error_code: int = 0

    def to_dataframe(self):
        try:
            import pandas as pd
        except ImportError:
            raise ImportError("pandas is required for to_dataframe()") from None
        data = {"x": self.points[:, 0], "y": self.points[:, 1], "depth": self.points[:, 2]}
        for prefix, value in (("stress", self.stresses), ("strain", self.strains)):
            for component in ("xx", "yy", "zz", "xy", "xz", "yz"):
                data[f"{prefix}_{component}"] = getattr(value, component)
        for component in ("x", "y", "z"):
            data[f"displacement_{component}"] = getattr(self.displacements, component)
        return pd.DataFrame(data)


@dataclass(frozen=True)
class _LayerDefinition:
    e_modulus: float
    poisson: float
    thickness: float | None
    interface_bond: float
    name: str | None


@dataclass(frozen=True)
class _LoadDefinition:
    normal_force: float | None
    pressure: float | None
    radius: float
    x: float
    y: float


@dataclass(frozen=True)
class _Position:
    layer: int
    x: float
    y: float
    depth: float


class OpenPave:
    """BISAR-style model using OpenPave's layered-elastic C++ engine.

    The modern facade coexists with the original ``Pavement``,
    ``LayeredElastic``, backcalculation, thermal and FEM APIs.
    """

    def __init__(self, units: str | Units = "SI"):
        try:
            self.units = Units(units)
        except ValueError:
            raise ValueError("units must be 'SI' or 'imperial'") from None
        self.layers: list[_LayerDefinition] = []
        self.loads: list[_LoadDefinition] = []
        self.positions: list[_Position] = []
        self.results: Results | None = None

    def add_layer(
        self,
        e_modulus: float,
        poisson: float,
        thickness: float | None = None,
        *,
        interface_bond: float = 1.0,
        name: str | None = None,
    ):
        values = [float(e_modulus), float(poisson), float(interface_bond)]
        if not all(math.isfinite(value) for value in values):
            raise ValueError("layer values must be finite")
        if e_modulus <= 0 or not 0 < poisson < 0.5:
            raise ValueError("e_modulus must be > 0 and poisson must be in (0, 0.5)")
        if thickness is not None and (not math.isfinite(thickness) or thickness <= 0):
            raise ValueError("thickness must be finite and > 0, or None for the half-space")
        if not 0 <= interface_bond <= 1:
            raise ValueError("interface_bond must be between 0 and 1")
        self.layers.append(_LayerDefinition(float(e_modulus), float(poisson), thickness, float(interface_bond), name))
        return self

    def add_load(
        self,
        normal_force: float | None = None,
        radius: float = 150.0,
        *,
        pressure: float | None = None,
        x: float = 0.0,
        y: float = 0.0,
    ):
        values = [radius, x, y] + ([] if normal_force is None else [normal_force]) + ([] if pressure is None else [pressure])
        if not all(math.isfinite(float(value)) for value in values):
            raise ValueError("load values must be finite")
        if radius <= 0 or (normal_force is None and pressure is None):
            raise ValueError("radius must be > 0 and normal_force or pressure is required")
        if normal_force is not None and normal_force <= 0:
            raise ValueError("normal_force must be > 0")
        if pressure is not None and pressure <= 0:
            raise ValueError("pressure must be > 0")
        self.loads.append(_LoadDefinition(normal_force, pressure, float(radius), float(x), float(y)))
        return self

    def add_position(self, layer: int, x: float, y: float, depth: float):
        if int(layer) != layer or layer < 1:
            raise ValueError("layer must be a one-based positive integer")
        if not all(math.isfinite(float(value)) for value in (x, y, depth)) or depth < 0:
            raise ValueError("position values must be finite and depth must be >= 0")
        self.positions.append(_Position(int(layer), float(x), float(y), float(depth)))
        return self

    def reset(self):
        self.layers.clear()
        self.loads.clear()
        self.positions.clear()
        self.results = None
        return self

    def layer_at_depth(self, depth: float, *, boundary: str = "lower") -> int:
        if boundary not in {"lower", "upper"}:
            raise ValueError("boundary must be 'lower' or 'upper'")
        tolerance = max(1.0, abs(float(depth))) * 1e-12
        bottom = 0.0
        for index, layer in enumerate(self.layers[:-1], 1):
            bottom += layer.thickness
            if depth < bottom - tolerance or (boundary == "upper" and abs(depth-bottom) <= tolerance):
                return index
        return len(self.layers)

    def _length_to_mm(self, value):
        return float(value) if self.units is Units.SI else float(value) * MM_PER_INCH

    def _modulus_to_mpa(self, value):
        return float(value) if self.units is Units.SI else float(value) / PSI_PER_MPA

    def _pressure_to_mpa(self, value):
        return self._modulus_to_mpa(value)

    def _force_to_n(self, value):
        return float(value) * 1000.0 if self.units is Units.SI else float(value) * NEWTON_PER_POUND

    def _validate(self):
        if not self.layers or not self.loads:
            raise ValueError("at least one layer and one load are required")
        if self.layers[-1].thickness is not None:
            raise ValueError("the last layer must be a half-space with thickness=None")
        if any(layer.thickness is None for layer in self.layers[:-1]):
            raise ValueError("only the last layer may be a half-space")
        if self.layers[-1].interface_bond != 1.0:
            raise ValueError("the half-space has no lower interface; its interface_bond must be 1")
        for point in self.positions:
            if point.layer > len(self.layers) or self.layer_at_depth(point.depth) != point.layer:
                raise ValueError(f"position layer {point.layer} does not agree with depth {point.depth}")

    def _pavement(self):
        layers = [
            Layer(
                thickness=0.0 if layer.thickness is None else self._length_to_mm(layer.thickness),
                modulus=self._modulus_to_mpa(layer.e_modulus),
                poisson=layer.poisson,
                slip=layer.interface_bond,
                name=layer.name,
            )
            for layer in self.layers
        ]
        loads = [
            Load(
                force=0.0 if load.normal_force is None else self._force_to_n(load.normal_force),
                pressure=0.0 if load.pressure is None else self._pressure_to_mpa(load.pressure),
                radius=self._length_to_mm(load.radius),
                x=self._length_to_mm(load.x),
                y=self._length_to_mm(load.y),
            )
            for load in self.loads
        ]
        return Pavement(layers=layers, loads=loads)

    def _pack(self, raw_result, points, method):
        raw = np.asarray(raw_result.raw, dtype=float)
        if self.units is Units.SI:
            stress = raw[:, :12]
            displacement = raw[:, 12:15]
            deflection = displacement[:, 2]
            point_values = np.asarray(points, dtype=float)
            units = ResultUnits("mm", "mm", "MPa")
        else:
            stress = raw[:, :12] * PSI_PER_MPA
            displacement = raw[:, 12:15] / MM_PER_INCH
            deflection = raw[:, 14] / 0.0254
            point_values = np.asarray(points, dtype=float) / MM_PER_INCH
            units = ResultUnits("mils", "in", "psi")
        strain = raw[:, 15:27]
        vector = VectorResults(*(_readonly(displacement[:, index]) for index in range(3)))
        stresses = TensorResults(*(_readonly(stress[:, index]) for index in range(6)))
        strains = TensorResults(*(_readonly(strain[:, index]) for index in range(6)))
        principal_stresses = PrincipalResults(*(_readonly(stress[:, index]) for index in range(6, 12)))
        principal_strains = PrincipalResults(*(_readonly(strain[:, index]) for index in range(6, 12)))
        return Results(
            _readonly(deflection), vector, stresses, strains,
            principal_stresses, principal_strains, units,
            _readonly(point_values), method, _readonly(raw),
        )

    def analyze(self, *, method: LEMethod = LEMethod.DEFAULT, options: LEOpt = LEOpt.NONE):
        self._validate()
        if not self.positions:
            raise ValueError("at least one evaluation position is required")
        points_mm = [(self._length_to_mm(p.x), self._length_to_mm(p.y), self._length_to_mm(p.depth)) for p in self.positions]
        raw = self._pavement().calculate(
            points=points_mm,
            layer_indices=[point.layer-1 for point in self.positions],
            method=method,
            options=options,
        )
        self.results = self._pack(raw, points_mm, method)
        return self.results

    def analyze_grid(
        self,
        grid: Grid2D,
        *,
        boundary: str = "lower",
        method: LEMethod = LEMethod.DEFAULT,
        options: LEOpt = LEOpt.NONE,
    ):
        self._validate()
        points_user = np.column_stack((grid.x.ravel(), grid.y.ravel(), grid.depth.ravel()))
        points_mm = [(self._length_to_mm(x), self._length_to_mm(y), self._length_to_mm(z)) for x, y, z in points_user]
        layers = [self.layer_at_depth(float(z), boundary=boundary) for z in points_user[:, 2]]
        raw = self._pavement().calculate(
            points=points_mm,
            layer_indices=[value-1 for value in layers],
            method=method,
            options=options,
        )
        results = self._pack(raw, points_mm, method)
        coordinate_unit = "mm" if self.units is Units.SI else "in"

        def field(values, quantity, component, unit):
            return Field2D(grid, values, quantity, component, unit, coordinate_unit)

        stress = TensorFields2D(*(field(getattr(results.stresses, c), "stress", c, results.units.stresses) for c in ("xx", "yy", "zz", "xy", "xz", "yz")))
        strain = TensorFields2D(*(field(getattr(results.strains, c), "strain", c, "") for c in ("xx", "yy", "zz", "xy", "xz", "yz")))
        displacement = VectorFields2D(*(field(getattr(results.displacements, c), "displacement", c, results.units.displacements) for c in ("x", "y", "z")))
        principal_stress = PrincipalFields2D(*(field(getattr(results.principal_stresses, c), "principal_stress", c, results.units.stresses) for c in ("one", "two", "three", "shear_one", "shear_two", "shear_three")))
        principal_strain = PrincipalFields2D(*(field(getattr(results.principal_strains, c), "principal_strain", c, "") for c in ("one", "two", "three", "shear_one", "shear_two", "shear_three")))
        return FieldResults(grid, field(results.deflections, "deflection", "z", results.units.deflections), displacement, stress, strain, principal_stress, principal_strain)
