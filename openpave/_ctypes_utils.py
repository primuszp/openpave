# -*- coding: utf-8 -*-
"""Internal ctypes utilities for OpenPave."""
import ctypes as ct
from typing import Sequence, Optional, Tuple
from .exceptions import OpenpaveError

__all__ = [
    'c_uint', 'c_int', 'c_long', 'c_double', 'D27',
    'as_c_double_array', 'as_c_uint_array',
    'check_ok', 'make_res_matrix',
    'to_numpy_2d', 'to_numpy_1d',
]

# Alap ctypes típusok
c_uint   = ct.c_uint
c_int    = ct.c_int
c_long   = ct.c_long
c_double = ct.c_double

D27 = c_double * 27

# Opcionális NumPy (transzparens támogatás)
try:
    import numpy as np
    from numpy import ndarray
    _HAS_NUMPY = True
except ImportError:
    np = None  # type: ignore
    ndarray = None  # type: ignore
    _HAS_NUMPY = False

def _ensure_len(seq: Sequence, n: int, name: str):
    if len(seq) != n:
        raise ValueError(f"{name}: expected length {n}, got {len(seq)}")

def as_c_double_array(seq: Sequence, n: int, name: str = "array"):
    _ensure_len(seq, n, name)
    if _HAS_NUMPY and isinstance(seq, (np.ndarray,)):
        a = np.ascontiguousarray(seq, dtype=np.float64)
        return a.ctypes.data_as(ct.POINTER(c_double))
    arr_t = c_double * n
    return arr_t(*seq)

def as_c_uint_array(seq: Sequence, n: int, name: str = "array"):
    _ensure_len(seq, n, name)
    if _HAS_NUMPY and isinstance(seq, (np.ndarray,)):
        a = np.ascontiguousarray(seq, dtype=np.uint32)
        return a.ctypes.data_as(ct.POINTER(c_uint))
    arr_t = c_uint * n
    return arr_t(*seq)

def check_ok(ret: int, where: str):
    # 0 = success
    code = int(ret) # Elég egyszer kasztolni
    if code != 0:
        raise OpenpaveError(where, code)

def make_res_matrix(n_points: int):
    Mat = D27 * n_points
    return Mat()

def to_numpy_2d(mat, n_points: int):
    """Convert ctypes matrix to NumPy array or nested list.

    Args:
        mat: ctypes matrix (D27 * n_points)
        n_points: Number of points

    Returns:
        NumPy array of shape (n_points, 27) if NumPy is available,
        otherwise a list of lists
    """
    if not _HAS_NUMPY:
        # vissza listaként
        return [[mat[i][j] for j in range(27)] for i in range(n_points)]
    # Hatékony konverzió a ctypes memóriaterületről, másolással.
    # np.ctypeslib.as_array egy nézetet hoz létre, a .copy() biztosítja,
    # hogy az új tömb független legyen az eredeti ctypes objektum élettartamától.
    return np.ctypeslib.as_array(mat).copy()

def to_numpy_1d(buf):
    """Convert ctypes buffer to NumPy array or list.

    Args:
        buf: ctypes buffer (D27)

    Returns:
        NumPy array of shape (27,) if NumPy is available,
        otherwise a list
    """
    if not _HAS_NUMPY:
        return [buf[j] for j in range(27)]
    # Hatékony konverzió, mint a 2D esetben.
    return np.ctypeslib.as_array(buf).copy()