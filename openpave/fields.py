"""Two-dimensional OpenPave sampling grids and result fields."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


def _axis(values, name: str) -> np.ndarray:
    result = np.asarray(values, dtype=float)
    if result.ndim != 1 or result.size == 0:
        raise ValueError(f"{name} must be a non-empty one-dimensional array")
    if not np.all(np.isfinite(result)):
        raise ValueError(f"{name} must contain only finite values")
    return result


@dataclass(frozen=True)
class Grid2D:
    x: np.ndarray
    y: np.ndarray
    depth: np.ndarray
    plane: str
    horizontal_label: str
    vertical_label: str

    def __post_init__(self):
        arrays = [np.asarray(value, dtype=float) for value in (self.x, self.y, self.depth)]
        if any(value.ndim != 2 or value.size == 0 for value in arrays):
            raise ValueError("grid coordinates must be non-empty two-dimensional arrays")
        if not (arrays[0].shape == arrays[1].shape == arrays[2].shape):
            raise ValueError("grid coordinate arrays must have the same shape")
        if not all(np.all(np.isfinite(value)) for value in arrays):
            raise ValueError("grid coordinates must contain only finite values")
        if self.plane not in {"xy", "xz"}:
            raise ValueError("plane must be 'xy' or 'xz'")
        for name, value in zip(("x", "y", "depth"), arrays):
            value = value.copy()
            value.setflags(write=False)
            object.__setattr__(self, name, value)

    @property
    def shape(self):
        return self.x.shape

    @classmethod
    def xy(cls, x, y, *, depth: float):
        x_axis, y_axis = _axis(x, "x"), _axis(y, "y")
        depth = float(depth)
        if not np.isfinite(depth) or depth < 0:
            raise ValueError("depth must be finite and >= 0")
        xx, yy = np.meshgrid(x_axis, y_axis, indexing="xy")
        return cls(xx, yy, np.full_like(xx, depth), "xy", "x", "y")

    @classmethod
    def xz(cls, x, depth, *, y: float = 0.0):
        x_axis, z_axis = _axis(x, "x"), _axis(depth, "depth")
        if np.any(z_axis < 0):
            raise ValueError("depth must contain only values >= 0")
        if not np.isfinite(float(y)):
            raise ValueError("y must be finite")
        xx, zz = np.meshgrid(x_axis, z_axis, indexing="xy")
        return cls(xx, np.full_like(xx, float(y)), zz, "xz", "x", "depth")


@dataclass(frozen=True)
class Field2D:
    grid: Grid2D
    values: np.ndarray
    quantity: str
    component: str
    unit: str
    coordinate_unit: str

    def __post_init__(self):
        values = np.asarray(self.values, dtype=float).reshape(self.grid.shape).copy()
        values.setflags(write=False)
        object.__setattr__(self, "values", values)

    @property
    def label(self):
        name = f"{self.quantity}_{self.component}" if self.component else self.quantity
        return f"{name} [{self.unit}]" if self.unit else name


@dataclass(frozen=True)
class VectorFields2D:
    x: Field2D
    y: Field2D
    z: Field2D


@dataclass(frozen=True)
class TensorFields2D:
    xx: Field2D
    yy: Field2D
    zz: Field2D
    xy: Field2D
    xz: Field2D
    yz: Field2D


@dataclass(frozen=True)
class PrincipalFields2D:
    one: Field2D
    two: Field2D
    three: Field2D
    shear_one: Field2D
    shear_two: Field2D
    shear_three: Field2D


@dataclass(frozen=True)
class FieldResults:
    grid: Grid2D
    deflection: Field2D
    displacement: VectorFields2D
    stress: TensorFields2D
    strain: TensorFields2D
    principal_stress: PrincipalFields2D
    principal_strain: PrincipalFields2D
