# -*- coding: utf-8 -*-
"""
Minimal ctypes wrapper for the FEM3D C-API.

This module exposes a small Pythonic interface that uses numpy arrays
for inputs/outputs and avoids file I/O.
"""

from __future__ import annotations

import ctypes as ct
import platform
from pathlib import Path
from typing import Iterable, Tuple

import numpy as np

__all__ = ["Fem3DModel"]


def _load_fem3d():
    here = Path(__file__).parent
    system = platform.system()
    if system == "Windows":
        candidates = ["fem3d.dll", "libfem3d.dll"]
        fallback = "fem3d.dll"
    elif system == "Darwin":
        candidates = ["libfem3d.dylib", "fem3d.dylib"]
        fallback = "libfem3d.dylib"
    else:
        candidates = ["libfem3d.so", "fem3d.so"]
        fallback = "libfem3d.so"

    for name in candidates:
        p = here / name
        if p.is_file():
            return ct.CDLL(str(p))

    try:
        return ct.CDLL(fallback)
    except OSError as exc:
        tried = ", ".join(str(here / name) for name in candidates)
        raise OSError(f"Could not load FEM3D native library. Tried: {tried}; system fallback: {fallback}") from exc


class _Fem3dLayer(ct.Structure):
    _fields_ = [
        ("thickness", ct.c_double),
        ("modulus", ct.c_double),
        ("poisson", ct.c_double),
    ]


class _Fem3dLoad(ct.Structure):
    _fields_ = [
        ("x", ct.c_double),
        ("y", ct.c_double),
        ("pressure", ct.c_double),
        ("radius", ct.c_double),
    ]


class _Fem3dPoint(ct.Structure):
    _fields_ = [
        ("x", ct.c_double),
        ("y", ct.c_double),
        ("z", ct.c_double),
    ]


class Fem3DModel:
    """
    Python wrapper for the FEM3D C-API.

    Notes
    - Evaluation points for `eval_elements()` are in the element's
      local coordinates (typically in [-1, 1]).
    - Returned coordinates are global (model space).
    """

    def __init__(self):
        self._lib = _load_fem3d()
        self._bind()
        self._m = self._lib.fem3d_create()
        if not self._m:
            raise RuntimeError("Failed to create FEM3D model.")

    def _bind(self):
        self._lib.fem3d_create.restype = ct.c_void_p
        self._lib.fem3d_destroy.argtypes = [ct.c_void_p]
        self._lib.fem3d_destroy.restype = None

        self._lib.fem3d_set_layers.argtypes = [ct.c_void_p, ct.POINTER(_Fem3dLayer), ct.c_uint]
        self._lib.fem3d_set_layers.restype = ct.c_int

        self._lib.fem3d_set_loads.argtypes = [ct.c_void_p, ct.POINTER(_Fem3dLoad), ct.c_uint]
        self._lib.fem3d_set_loads.restype = ct.c_int

        self._lib.fem3d_set_mesh_params.argtypes = [ct.c_void_p, ct.c_double, ct.c_double, ct.c_uint]
        self._lib.fem3d_set_mesh_params.restype = ct.c_int

        self._lib.fem3d_set_solver_params.argtypes = [ct.c_void_p, ct.c_double]
        self._lib.fem3d_set_solver_params.restype = ct.c_int

        self._lib.fem3d_solve.argtypes = [ct.c_void_p]
        self._lib.fem3d_solve.restype = ct.c_int

        self._lib.fem3d_get_node_count.argtypes = [ct.c_void_p]
        self._lib.fem3d_get_node_count.restype = ct.c_uint

        self._lib.fem3d_get_nodes.argtypes = [ct.c_void_p, ct.c_void_p, ct.c_void_p]
        self._lib.fem3d_get_nodes.restype = ct.c_int

        self._lib.fem3d_get_element_count.argtypes = [ct.c_void_p]
        self._lib.fem3d_get_element_count.restype = ct.c_uint

        self._lib.fem3d_eval_elements.argtypes = [
            ct.c_void_p,
            ct.POINTER(_Fem3dPoint),
            ct.c_uint,
            ct.c_void_p,
            ct.c_void_p,
            ct.c_void_p,
        ]
        self._lib.fem3d_eval_elements.restype = ct.c_int

        self._lib.fem3d_get_last_error.argtypes = [ct.c_void_p, ct.c_char_p, ct.c_uint]
        self._lib.fem3d_get_last_error.restype = ct.c_int

    def close(self):
        if self._m:
            self._lib.fem3d_destroy(self._m)
            self._m = None

    def __del__(self):
        self.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        return False

    def _require_open(self):
        if not self._m:
            raise RuntimeError("FEM3D model is closed.")

    def _raise_last_error(self):
        buf = ct.create_string_buffer(1024)
        self._lib.fem3d_get_last_error(self._m, buf, len(buf))
        msg = buf.value.decode("utf-8", errors="replace")
        raise RuntimeError(msg or "FEM3D error")

    def set_layers(self, layers: Iterable[Tuple[float, float, float]]):
        self._require_open()
        arr = [_Fem3dLayer(*l) for l in layers]
        buf = (_Fem3dLayer * len(arr))(*arr)
        rc = self._lib.fem3d_set_layers(self._m, buf, len(arr))
        if rc != 0:
            self._raise_last_error()

    def set_loads(self, loads: Iterable[Tuple[float, float, float, float]]):
        self._require_open()
        arr = [_Fem3dLoad(*l) for l in loads]
        buf = (_Fem3dLoad * len(arr))(*arr)
        rc = self._lib.fem3d_set_loads(self._m, buf, len(arr))
        if rc != 0:
            self._raise_last_error()

    def set_mesh_params(self, delta: float = 4.0, edge: float = 4096.0, step: int = 4):
        self._require_open()
        rc = self._lib.fem3d_set_mesh_params(self._m, float(delta), float(edge), int(step))
        if rc != 0:
            self._raise_last_error()

    def set_solver_params(self, tol: float = 1e-25):
        self._require_open()
        rc = self._lib.fem3d_set_solver_params(self._m, float(tol))
        if rc != 0:
            self._raise_last_error()

    def solve(self):
        self._require_open()
        rc = self._lib.fem3d_solve(self._m)
        if rc != 0:
            self._raise_last_error()

    def get_nodes(self):
        self._require_open()
        n = int(self._lib.fem3d_get_node_count(self._m))
        xyz = np.empty((n, 3), dtype=np.float64)
        disp = np.empty((n, 3), dtype=np.float64)
        rc = self._lib.fem3d_get_nodes(
            self._m,
            xyz.ctypes.data_as(ct.c_void_p),
            disp.ctypes.data_as(ct.c_void_p),
        )
        if rc != 0:
            self._raise_last_error()
        return xyz, disp

    def get_element_count(self):
        self._require_open()
        return int(self._lib.fem3d_get_element_count(self._m))

    def eval_elements(self, local_points: np.ndarray):
        self._require_open()
        local_points = np.asarray(local_points, dtype=np.float64)
        if local_points.ndim != 2 or local_points.shape[1] != 3:
            raise ValueError("local_points must be (n,3) array of local coords")

        n_elem = int(self._lib.fem3d_get_element_count(self._m))
        n_local = local_points.shape[0]
        n_out = n_elem * n_local

        pts = (_Fem3dPoint * n_local)(*[_Fem3dPoint(*p) for p in local_points])

        out_xyz = np.empty((n_out, 3), dtype=np.float64)
        out_data = np.empty((n_out, 27), dtype=np.float64)
        out_layer = np.empty((n_out,), dtype=np.uint32)

        rc = self._lib.fem3d_eval_elements(
            self._m,
            pts,
            n_local,
            out_xyz.ctypes.data_as(ct.c_void_p),
            out_data.ctypes.data_as(ct.c_void_p),
            out_layer.ctypes.data_as(ct.c_void_p),
        )
        if rc != 0:
            self._raise_last_error()

        return out_xyz, out_data, out_layer
