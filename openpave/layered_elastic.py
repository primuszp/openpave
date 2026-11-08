# -*- coding: utf-8 -*-
from dataclasses import dataclass
from typing import Sequence, List, Union, Tuple
import ctypes as ct
from .flags import LEMethod, LEOpt, LE_METHOD_MASK, normalize_flags, parse_flags

from .exceptions import OpenpaveError
from ._ctypes_utils import (
    _HAS_NUMPY, np,
    c_uint, c_double, D27,
    as_c_double_array, as_c_uint_array,
    check_ok, make_res_matrix, to_numpy_2d, to_numpy_1d
)
from . import _lowlevel as ll

ArrayLike = Sequence[float]

__all__ = ['LayeredElastic', 'BackcalcResult', 'ArrayLike']

# ------------------------------------------------------------
# Segéd a flag normalizáláshoz (elfogad int / Enum / tuple)
# ------------------------------------------------------------

def _to_int_flags(flags: Union[int, LEMethod, LEOpt, Tuple, List]) -> int:
    """
    Átalakít bármilyen flageket egyetlen integer értékké.
    Elfogadott:
      - int
      - LEMethod vagy LEOpt
      - tuple vagy list: (LEMethod, LEOpt1, LEOpt2, ...), ahol a method kötelező.
    """
    if isinstance(flags, (tuple, list)):
        if not flags:
            raise ValueError("Flags tuple/list cannot be empty.")
        method = flags[0]
        opts = flags[1:]
        return normalize_flags(method, *opts)
    if isinstance(flags, int): # Ez lefedi az IntEnum és IntFlag típusokat is.
        return int(flags)
    raise TypeError(f"Unsupported type for flags: {type(flags).__name__}")

@dataclass
class BackcalcResult:
    """Result of a backcalculation operation.

    Attributes:
        E: Calculated elastic moduli for each layer
        status: Status code (0 = success, non-zero = error/warning)
    """
    E: List[float]
    status: int

    def is_success(self) -> bool:
        """Check if the backcalculation was successful.

        Returns:
            True if status is 0, False otherwise
        """
        return self.status == 0

    def raise_for_status(self):
        """Raise an exception if the backcalculation failed.

        Raises:
            OpenpaveError: If status is non-zero
        """
        if self.status != 0:
            raise OpenpaveError("OP_LE_BackCalc", self.status)

class LayeredElastic:
    """
    Magas szintű, Pythonos rétegzett rugalmas modell.

    This class provides both stateful (token-based) and stateless (all-in-one)
    interfaces to the openpave layered elastic analysis library.

    Features:
    - Context manager support for automatic resource cleanup
    - NumPy integration when available
    - Type-safe ctypes conversions
    - Comprehensive error handling

    Example (stateful API):
        with LayeredElastic() as model:
            model.add_layer(h=100, E=5000, v=0.35, f=1.0)
            model.add_layer(h=200, E=2000, v=0.40, f=0.5)
            model.add_layer(h=0, E=100, v=0.45, f=1.0)  # Semi-infinite

            model.add_load(ax=0, ay=0, al=40000, ap=0, ar=0)
            model.add_point(px=0, py=0, pz=100, pl=0)

            model.calculate(flags=LEMethod.DEFAULT)
            result = model.result(0)  # Shape: (27,)

    Example (stateless API):
        results = LayeredElastic.calc(
            flags=LEMethod.DEFAULT,
            nl=3, h=[100, 200, 0], E=[5000, 2000, 100], v=[0.35, 0.40, 0.45], f=[1.0, 0.5, 1.0],
            na=1, ax=[0], ay=[0], al=[40000], ap=[0], ar=[0],
            np_=1, px=[0], py=[0], pz=[100], pl=[0]
        )  # Shape: (1, 27)

    Results array (27 values):
        1-6:   sxx, syy, szz, sxy, sxz, syz (stresses)
        7-12:  sp1, sp2, sp3, ss1, ss2, ss3 (principal stresses)
        13-15: dxx, dyy, dzz (deflections)
        16-21: exx, eyy, ezz, exy, exz, eyz (strains)
        22-27: ep1, ep2, ep3, es1, es2, es3 (principal strains)
    """

    # ----- all-in-one számítások -----

    @staticmethod
    def calc(flags: Union[int, LEMethod, LEOpt], nl: int, h: ArrayLike, E: ArrayLike, v: ArrayLike, f: ArrayLike,
             na: int, ax: ArrayLike, ay: ArrayLike, al: ArrayLike, ap: ArrayLike, ar: ArrayLike,
             np_: int, px: ArrayLike, py: ArrayLike, pz: ArrayLike, pl: Sequence[int]) -> Union[np.ndarray, List[List[float]]]:
        """OP_LE_Calc hívás (all-in-one)"""
        flags = _to_int_flags(flags)
        
        h_arr  = as_c_double_array(h, nl, "h")
        E_arr  = as_c_double_array(E, nl, "E")
        v_arr  = as_c_double_array(v, nl, "v")
        f_arr  = as_c_double_array(f, nl, "f")
        ax_arr = as_c_double_array(ax, na, "ax")
        ay_arr = as_c_double_array(ay, na, "ay")
        al_arr = as_c_double_array(al, na, "al")
        ap_arr = as_c_double_array(ap, na, "ap")
        ar_arr = as_c_double_array(ar, na, "ar")
        px_arr = as_c_double_array(px, np_, "px")
        py_arr = as_c_double_array(py, np_, "py")
        pz_arr = as_c_double_array(pz, np_, "pz")
        pl_arr = as_c_uint_array(pl, np_, "pl")

        res_mat = make_res_matrix(np_)
        ret = ll._OP_LE_Calc(
            c_uint(flags), c_uint(nl), h_arr, E_arr, v_arr, f_arr,
            c_uint(na), ax_arr, ay_arr, al_arr, ap_arr, ar_arr,
            c_uint(np_), px_arr, py_arr, pz_arr, pl_arr, res_mat
        )
        check_ok(ret, "OP_LE_Calc")
        return to_numpy_2d(res_mat, np_)

    @staticmethod
    def calc_calme(flags: int, nl: int, h: ArrayLike, E: ArrayLike, v: ArrayLike, f: ArrayLike,
                   na: int, ax: ArrayLike, ay: ArrayLike, ap: ArrayLike, ar: ArrayLike,
                   np_: int, px: ArrayLike, py: ArrayLike, pz: ArrayLike, pl: Sequence[int]) -> Union[np.ndarray, List[List[float]]]:
        """OP_LE_Calc_CalME hívás (lineáris buffer, CalME-kompatibilis)"""
        flags = _to_int_flags(flags)
        
        h_arr  = as_c_double_array(h, nl, "h")
        E_arr  = as_c_double_array(E, nl, "E")
        v_arr  = as_c_double_array(v, nl, "v")
        f_arr  = as_c_double_array(f, nl, "f")
        ax_arr = as_c_double_array(ax, na, "ax")
        ay_arr = as_c_double_array(ay, na, "ay")
        ap_arr = as_c_double_array(ap, na, "ap")
        ar_arr = as_c_double_array(ar, na, "ar")
        px_arr = as_c_double_array(px, np_, "px")
        py_arr = as_c_double_array(py, np_, "py")
        pz_arr = as_c_double_array(pz, np_, "pz")
        pl_arr = as_c_uint_array(pl, np_, "pl")

        # lineáris buffer (27*np)
        if np_ > 150:
            raise ValueError("calc_calme supports at most 150 points with the bundled C ABI")
        stride = 150
        ResLin = c_double * (27 * stride)
        res_lin = ResLin()
        ret = ll._OP_LE_Calc_CalME(
            c_uint(flags), c_uint(nl), h_arr, E_arr, v_arr, f_arr,
            c_uint(na), ax_arr, ay_arr, ap_arr, ar_arr,
            c_uint(np_), px_arr, py_arr, pz_arr, pl_arr, res_lin
        )
        check_ok(ret, "OP_LE_Calc_CalME")

        # A to_numpy_2d 2D ctypes tömböt vár, de itt lineárisat kapunk.
        # Hatékonyabb a direkt átalakítás.
        if _HAS_NUMPY:
            raw = np.ctypeslib.as_array(res_lin).reshape(27, stride)
            return raw[:, :np_].T.copy()
        else:
            # NumPy nélkül marad a kézi feldolgozás
            return [[res_lin[j * stride + i] for j in range(27)] for i in range(np_)]

    # ----- token-alapú, állapotos modell -----

    def __init__(self):
        """Create a new LayeredElastic model instance."""
        self._t = ll.OP_LE_Create()
        if self._t == 0:
            raise OpenpaveError("OP_LE_Create", -1)
        self._is_valid = True

    # Rétegek
    def add_layer(self, h: float, E: float, v: float, f: float):
        """Add a layer to the model.

        Args:
            h: Layer thickness (0 for semi-infinite)
            E: Elastic modulus
            v: Poisson's ratio
            f: Friction coefficient (0.0 to 1.0)
        """
        if not self._is_valid:
            raise OpenpaveError("LayeredElastic", -1)
        ret = ll.OP_LE_AddLayer(self._t, c_double(h), c_double(E), c_double(v), c_double(f))
        check_ok(ret, "OP_LE_AddLayer")

    def insert_layer(self, pos: int, h: float, E: float, v: float, f: float):
        """Insert a layer at the specified position.

        Args:
            pos: Position to insert the layer
            h: Layer thickness (0 for semi-infinite)
            E: Elastic modulus
            v: Poisson's ratio
            f: Friction coefficient (0.0 to 1.0)
        """
        if not self._is_valid:
            raise OpenpaveError("LayeredElastic", -1)
        ret = ll.OP_LE_InsertLayer(self._t, c_uint(pos), c_double(h), c_double(E), c_double(v), c_double(f))
        check_ok(ret, "OP_LE_InsertLayer")

    def remove_layer(self, pos: int):
        """Remove a layer at the specified position.

        Args:
            pos: Position of the layer to remove
        """
        if not self._is_valid:
            raise OpenpaveError("LayeredElastic", -1)
        ret = ll.OP_LE_RemoveLayer(self._t, c_uint(pos))
        check_ok(ret, "OP_LE_RemoveLayer")

    def clear_layers(self):
        """Remove all layers from the model."""
        if not self._is_valid:
            raise OpenpaveError("LayeredElastic", -1)
        ret = ll.OP_LE_RemoveLayers(self._t)
        check_ok(ret, "OP_LE_RemoveLayers")

    # Terhelések
    def add_load(self, ax: float, ay: float, al: float, ap: float, ar: float):
        """Add a load to the model.

        Args:
            ax: Center X location
            ay: Center Y location
            al: Load (0 for auto)
            ap: Pressure (0 for auto)
            ar: Radius (0 for auto)
        """
        if not self._is_valid:
            raise OpenpaveError("LayeredElastic", -1)
        ret = ll.OP_LE_AddLoad(self._t, c_double(ax), c_double(ay), c_double(al), c_double(ap), c_double(ar))
        check_ok(ret, "OP_LE_AddLoad")

    def remove_load(self, idx: int):
        """Remove a load at the specified index.

        Args:
            idx: Index of the load to remove
        """
        if not self._is_valid:
            raise OpenpaveError("LayeredElastic", -1)
        ret = ll.OP_LE_RemoveLoad(self._t, c_uint(idx))
        check_ok(ret, "OP_LE_RemoveLoad")

    def clear_loads(self):
        """Remove all loads from the model."""
        if not self._is_valid:
            raise OpenpaveError("LayeredElastic", -1)
        ret = ll.OP_LE_RemoveLoads(self._t)
        check_ok(ret, "OP_LE_RemoveLoads")

    # Csoportos terhelések
    def add_group_load(self, g: int, ax: float, ay: float, al: float, ap: float, ar: float):
        """Add a load to a specific load group.

        Args:
            g: Group ID
            ax: Center X location
            ay: Center Y location
            al: Load (0 for auto)
            ap: Pressure (0 for auto)
            ar: Radius (0 for auto)
        """
        if not self._is_valid:
            raise OpenpaveError("LayeredElastic", -1)
        ret = ll.OP_LE_AddGroupLoad(self._t, c_uint(g), c_double(ax), c_double(ay), c_double(al), c_double(ap), c_double(ar))
        check_ok(ret, "OP_LE_AddGroupLoad")

    def remove_group_load(self, g: int, idx: int):
        """Remove a specific load from a load group.

        Args:
            g: Group ID
            idx: Load index within the group
        """
        if not self._is_valid:
            raise OpenpaveError("LayeredElastic", -1)
        ret = ll.OP_LE_RemoveGroupLoad(self._t, c_uint(g), c_uint(idx))
        check_ok(ret, "OP_LE_RemoveGroupLoad")

    def remove_group(self, g: int):
        """Remove a load group.

        Args:
            g: Group ID to remove
        """
        if not self._is_valid:
            raise OpenpaveError("LayeredElastic", -1)
        ret = ll.OP_LE_RemoveGroup(self._t, c_uint(g))
        check_ok(ret, "OP_LE_RemoveGroup")

    def clear_all_groups(self):
        """Remove all load groups from the model."""
        if not self._is_valid:
            raise OpenpaveError("LayeredElastic", -1)
        ret = ll.OP_LE_RemoveAllLoadGroups(self._t)
        check_ok(ret, "OP_LE_RemoveAllLoadGroups")

    # Pontok
    def add_point(self, px: float, py: float, pz: float, pl: int = 0):
        """Add an evaluation point to the model.

        Args:
            px: Point X coordinate
            py: Point Y coordinate
            pz: Point Z coordinate (depth)
            pl: Point layer (0 for auto)
        """
        if not self._is_valid:
            raise OpenpaveError("LayeredElastic", -1)
        ret = ll.OP_LE_AddPoint(self._t, c_double(px), c_double(py), c_double(pz), c_uint(pl))
        check_ok(ret, "OP_LE_AddPoint")

    def remove_point(self, px: float, py: float, pz: float, pl: int = 0):
        """Remove an evaluation point from the model.

        Args:
            px: Point X coordinate
            py: Point Y coordinate
            pz: Point Z coordinate (depth)
            pl: Point layer (0 for auto)
        """
        if not self._is_valid:
            raise OpenpaveError("LayeredElastic", -1)
        ret = ll.OP_LE_RemovePoint(self._t, c_double(px), c_double(py), c_double(pz), c_uint(pl))
        check_ok(ret, "OP_LE_RemovePoint")

    def clear_points(self):
        """Remove all evaluation points from the model."""
        if not self._is_valid:
            raise OpenpaveError("LayeredElastic", -1)
        ret = ll.OP_LE_RemovePoints(self._t)
        check_ok(ret, "OP_LE_RemovePoints")

    # Számítás + eredmények
    def calculate(self, flags: int = 0):
        """Perform the layered elastic calculation.

        Args:
            flags: Calculation flags (see LEMethod and LEOpt enums)
        """
        if not self._is_valid:
            raise OpenpaveError("LayeredElastic", -1)
        ret = ll.OP_LE_Calculate(self._t, c_uint(flags))
        check_ok(ret, "OP_LE_Calculate")

    def result(self, i: int):
        """Get the result for a specific evaluation point.

        Args:
            i: Index of the evaluation point

        Returns:
            Array of 27 values (stresses, strains, deflections)
        """
        if not self._is_valid:
            raise OpenpaveError("LayeredElastic", -1)
        buf = D27()
        ret = ll.OP_LE_Result(self._t, c_uint(i), buf)
        check_ok(ret, "OP_LE_Result")
        return to_numpy_1d(buf)

    def results(self, n_points: int):
        """Get results for all evaluation points.

        Args:
            n_points: Number of evaluation points

        Returns:
            2D array of shape (n_points, 27)
        """
        if not self._is_valid:
            raise OpenpaveError("LayeredElastic", -1)
        mat = (D27 * n_points)()
        # The bulk C API has no buffer length parameter and always writes all
        # results, so a caller-provided smaller count would corrupt memory.
        for i in range(n_points):
            ret = ll.OP_LE_Result(self._t, c_uint(i), mat[i])
            check_ok(ret, "OP_LE_Result")
        return to_numpy_2d(mat, n_points)

    def group_result(self, g: int, i: int):
        """Get the result for a specific point in a load group.

        Args:
            g: Group ID
            i: Point index within the group

        Returns:
            Array of 27 values
        """
        if not self._is_valid:
            raise OpenpaveError("LayeredElastic", -1)
        buf = D27()
        ret = ll.OP_LE_GroupResult(self._t, c_uint(g), c_uint(i), buf)
        check_ok(ret, "OP_LE_GroupResult")
        return to_numpy_1d(buf)

    def group_results(self, g: int, n_points: int):
        """Get results for all points in a load group.

        Args:
            g: Group ID
            n_points: Number of points in the group

        Returns:
            2D array of shape (n_points, 27)
        """
        if not self._is_valid:
            raise OpenpaveError("LayeredElastic", -1)
        mat = (D27 * n_points)()
        for i in range(n_points):
            ret = ll.OP_LE_GroupResult(self._t, c_uint(g), c_uint(i), mat[i])
            check_ok(ret, "OP_LE_GroupResult")
        return to_numpy_2d(mat, n_points)

    def reset(self):
        """Reset the model to its initial state."""
        if not self._is_valid:
            raise OpenpaveError("LayeredElastic", -1)
        ret = ll.OP_LE_Reset(self._t)
        check_ok(ret, "OP_LE_Reset")
        self._is_valid = False
        self._t = 0

    def close(self):
        """Explicitly close and invalidate this model instance.

        After calling this method, the instance cannot be used anymore.
        This is automatically called when using the context manager.
        """
        if self._is_valid:
            ret = ll.OP_LE_Reset(self._t)
            check_ok(ret, "OP_LE_Reset")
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

    # ----- Back-calculation -----

    @staticmethod
    def backcalc(p: float, n: float, t: float, m: int,
                 nl: int, h: ArrayLike, E_init: ArrayLike, v: ArrayLike, f: ArrayLike,
                 na: int, ax: ArrayLike, ay: ArrayLike, al: ArrayLike, ap: ArrayLike, ar: ArrayLike,
                 np_: int, nd: int, px: ArrayLike, py: ArrayLike, dz: ArrayLike) -> BackcalcResult:
        """Perform backcalculation to determine layer moduli from deflection data.

        Args:
            p: Precision (typically 1e-4 mm)
            n: Noise level (typically 5e-4 mm)
            t: Tolerance (typically < 1e-12)
            m: Maximum iterations (typically 12)
            nl: Number of layers
            h: Layer thicknesses (0 for semi-infinite)
            E_init: Initial elastic moduli estimates (modified in place)
            v: Poisson's ratios
            f: Friction coefficients (0.0 to 1.0)
            na: Number of loads
            ax: Load center X coordinates
            ay: Load center Y coordinates
            al: Load values (0 for auto); one per drop when nd > 1 and al[0] != 0
            ap: Pressures (0 for auto); one per drop when nd > 1 and al[0] == 0
            ar: Radii (0 for auto)
            np_: Number of evaluation points
            nd: Number of deflection drops
            px: Point X coordinates
            py: Point Y coordinates
            dz: Measured deflections (np * nd values)

        Returns:
            BackcalcResult with calculated moduli and status code.
            Use result.is_success() or result.raise_for_status() to check.
        """
        h_arr  = as_c_double_array(h, nl, "h")
        E_arr  = as_c_double_array(E_init, nl, "E_init")  # in/out
        v_arr  = as_c_double_array(v, nl, "v")
        f_arr  = as_c_double_array(f, nl, "f")

        if nd > 1 and na != 1:
            raise ValueError("multiple drops require exactly one load location")
        if na < 1 or nd < 1:
            raise ValueError("na and nd must be positive")
        ax_arr = as_c_double_array(ax, na, "ax")
        ay_arr = as_c_double_array(ay, na, "ay")
        if not len(al):
            raise ValueError("al must not be empty")
        al_count = nd if nd > 1 and al[0] != 0 else na
        ap_count = nd if nd > 1 and al[0] == 0 else na
        al_arr = as_c_double_array(al, al_count, "al")
        ap_arr = as_c_double_array(ap, ap_count, "ap")
        ar_arr = as_c_double_array(ar, na, "ar")

        px_arr = as_c_double_array(px, np_, "px")
        py_arr = as_c_double_array(py, np_, "py")
        dz_arr = as_c_double_array(dz, np_ * nd, "dz (np*nd)")

        ret = ll.OP_LE_BackCalc(
            c_double(p), c_double(n), c_double(t), c_uint(m),
            c_uint(nl), h_arr, E_arr, v_arr, f_arr,
            c_uint(na), ax_arr, ay_arr, al_arr, ap_arr, ar_arr,
            c_uint(np_), c_uint(nd), px_arr, py_arr, dz_arr
        )
        # E_arr felülíródott a megoldással. A ctypes tömbből biztonságosan
        # Python listát vagy NumPy tömböt készítünk.
        if _HAS_NUMPY:
            # A .tolist() biztosítja, hogy mindig Python lista legyen a visszatérési érték.
            E_out = np.ctypeslib.as_array(E_arr).tolist()
        else:
            E_out = E_arr[:]

        # A C API szándéka szerint itt nem dobunk kivételt, hanem visszaadjuk
        # a status kódot. A hívó felelőssége a hibakód ellenőrzése.
        return BackcalcResult(E=E_out, status=int(ret))
