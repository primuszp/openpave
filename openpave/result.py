# -*- coding: utf-8 -*-
"""
OpenPave result structures.

PavementResult class for accessing calculation results with named properties.
"""

from typing import List, Dict, Optional, Union, TYPE_CHECKING
import numpy as np

if TYPE_CHECKING:
    import pandas as pd

__all__ = ['PavementResult', 'ResultIndex']


class ResultIndex:
    """
    Index mapping for the 27-element result array.

    Layout (0-indexed):
        0-5:   stress (sxx, syy, szz, sxy, sxz, syz)
        6-11:  principal stress (sp1, sp2, sp3, ss1, ss2, ss3)
        12-14: deflection (dxx, dyy, dzz)
        15-20: strain (exx, eyy, ezz, exy, exz, eyz)
        21-26: principal strain (ep1, ep2, ep3, es1, es2, es3)
    """
    # Stresses
    STRESS_XX = 0
    STRESS_YY = 1
    STRESS_ZZ = 2
    STRESS_XY = 3
    STRESS_XZ = 4
    STRESS_YZ = 5

    # Principal stresses
    PRINCIPAL_STRESS_1 = 6
    PRINCIPAL_STRESS_2 = 7
    PRINCIPAL_STRESS_3 = 8
    PRINCIPAL_SHEAR_1 = 9
    PRINCIPAL_SHEAR_2 = 10
    PRINCIPAL_SHEAR_3 = 11

    # Deflections
    DEFLECTION_X = 12
    DEFLECTION_Y = 13
    DEFLECTION_Z = 14

    # Strains
    STRAIN_XX = 15
    STRAIN_YY = 16
    STRAIN_ZZ = 17
    STRAIN_XY = 18
    STRAIN_XZ = 19
    STRAIN_YZ = 20

    # Principal strains
    PRINCIPAL_STRAIN_1 = 21
    PRINCIPAL_STRAIN_2 = 22
    PRINCIPAL_STRAIN_3 = 23
    PRINCIPAL_SHEAR_STRAIN_1 = 24
    PRINCIPAL_SHEAR_STRAIN_2 = 25
    PRINCIPAL_SHEAR_STRAIN_3 = 26

    # Column names for DataFrame export
    COLUMN_NAMES = [
        'stress_xx', 'stress_yy', 'stress_zz', 'stress_xy', 'stress_xz', 'stress_yz',
        'principal_stress_1', 'principal_stress_2', 'principal_stress_3',
        'principal_shear_1', 'principal_shear_2', 'principal_shear_3',
        'deflection_x', 'deflection_y', 'deflection_z',
        'strain_xx', 'strain_yy', 'strain_zz', 'strain_xy', 'strain_xz', 'strain_yz',
        'principal_strain_1', 'principal_strain_2', 'principal_strain_3',
        'principal_shear_strain_1', 'principal_shear_strain_2', 'principal_shear_strain_3',
    ]


class PavementResult:
    """
    Pályaszerkezet számítási eredmények.

    Az eredmények nevesített property-ken keresztül érhetők el,
    nem kell indexeket megjegyezni.

    Attributes:
        raw: Nyers eredmény mátrix (n_points, 27)
        points: Számítási pontok koordinátái (n_points, 3)

    Example:
        >>> result = pave.calculate(x=np.linspace(0, 1800, 100))
        >>> dz = result.deflection_z  # vagy result.dz
        >>> stress = result.stress_xx
    """

    def __init__(self,
                 raw_data: np.ndarray,
                 points: Optional[np.ndarray] = None):
        """
        Args:
            raw_data: Eredmény mátrix shape (n_points, 27)
            points: Pontok koordinátái shape (n_points, 3) - opcionális
        """
        self._data = np.asarray(raw_data)
        if self._data.ndim == 1:
            self._data = self._data.reshape(1, -1)

        self._points = np.asarray(points) if points is not None else None

    def __len__(self) -> int:
        return len(self._data)

    def __repr__(self) -> str:
        return f"PavementResult(n_points={len(self)})"

    # === Raw data access ===

    @property
    def raw(self) -> np.ndarray:
        """Nyers eredmény mátrix (n_points, 27)."""
        return self._data

    @property
    def n_points(self) -> int:
        """Számítási pontok száma."""
        return len(self._data)

    # === Coordinates ===

    @property
    def x(self) -> Optional[np.ndarray]:
        """X koordináták (ha elérhetők)."""
        return self._points[:, 0] if self._points is not None else None

    @property
    def y(self) -> Optional[np.ndarray]:
        """Y koordináták (ha elérhetők)."""
        return self._points[:, 1] if self._points is not None else None

    @property
    def z(self) -> Optional[np.ndarray]:
        """Z koordináták / mélység (ha elérhetők)."""
        return self._points[:, 2] if self._points is not None else None

    # === Deflections (mm) ===

    @property
    def deflection_x(self) -> np.ndarray:
        """X irányú behajlás (dxx) [mm]."""
        return self._data[:, ResultIndex.DEFLECTION_X]

    @property
    def deflection_y(self) -> np.ndarray:
        """Y irányú behajlás (dyy) [mm]."""
        return self._data[:, ResultIndex.DEFLECTION_Y]

    @property
    def deflection_z(self) -> np.ndarray:
        """Z irányú (vertikális) behajlás (dzz) [mm]."""
        return self._data[:, ResultIndex.DEFLECTION_Z]

    # Short aliases
    @property
    def dx(self) -> np.ndarray:
        """Alias: deflection_x."""
        return self.deflection_x

    @property
    def dy(self) -> np.ndarray:
        """Alias: deflection_y."""
        return self.deflection_y

    @property
    def dz(self) -> np.ndarray:
        """Alias: deflection_z (leggyakrabban használt)."""
        return self.deflection_z

    # === Stresses (MPa) ===

    @property
    def stress_xx(self) -> np.ndarray:
        """Normálfeszültség X irányban (σxx) [MPa]."""
        return self._data[:, ResultIndex.STRESS_XX]

    @property
    def stress_yy(self) -> np.ndarray:
        """Normálfeszültség Y irányban (σyy) [MPa]."""
        return self._data[:, ResultIndex.STRESS_YY]

    @property
    def stress_zz(self) -> np.ndarray:
        """Normálfeszültség Z irányban (σzz) [MPa]."""
        return self._data[:, ResultIndex.STRESS_ZZ]

    @property
    def stress_xy(self) -> np.ndarray:
        """Nyírófeszültség XY síkban (τxy) [MPa]."""
        return self._data[:, ResultIndex.STRESS_XY]

    @property
    def stress_xz(self) -> np.ndarray:
        """Nyírófeszültség XZ síkban (τxz) [MPa]."""
        return self._data[:, ResultIndex.STRESS_XZ]

    @property
    def stress_yz(self) -> np.ndarray:
        """Nyírófeszültség YZ síkban (τyz) [MPa]."""
        return self._data[:, ResultIndex.STRESS_YZ]

    # Short aliases for stresses
    @property
    def sxx(self) -> np.ndarray:
        """Alias: stress_xx."""
        return self.stress_xx

    @property
    def syy(self) -> np.ndarray:
        """Alias: stress_yy."""
        return self.stress_yy

    @property
    def szz(self) -> np.ndarray:
        """Alias: stress_zz."""
        return self.stress_zz

    # === Principal Stresses ===

    @property
    def principal_stress_1(self) -> np.ndarray:
        """Első főfeszültség (σ1) [MPa]."""
        return self._data[:, ResultIndex.PRINCIPAL_STRESS_1]

    @property
    def principal_stress_2(self) -> np.ndarray:
        """Második főfeszültség (σ2) [MPa]."""
        return self._data[:, ResultIndex.PRINCIPAL_STRESS_2]

    @property
    def principal_stress_3(self) -> np.ndarray:
        """Harmadik főfeszültség (σ3) [MPa]."""
        return self._data[:, ResultIndex.PRINCIPAL_STRESS_3]

    @property
    def principal_shear_1(self) -> np.ndarray:
        """Első fő nyírófeszültség [MPa]."""
        return self._data[:, ResultIndex.PRINCIPAL_SHEAR_1]

    @property
    def principal_shear_2(self) -> np.ndarray:
        """Második fő nyírófeszültség [MPa]."""
        return self._data[:, ResultIndex.PRINCIPAL_SHEAR_2]

    @property
    def principal_shear_3(self) -> np.ndarray:
        """Harmadik fő nyírófeszültség [MPa]."""
        return self._data[:, ResultIndex.PRINCIPAL_SHEAR_3]

    # Short aliases
    @property
    def s1(self) -> np.ndarray:
        """Alias: principal_stress_1."""
        return self.principal_stress_1

    @property
    def s2(self) -> np.ndarray:
        """Alias: principal_stress_2."""
        return self.principal_stress_2

    @property
    def s3(self) -> np.ndarray:
        """Alias: principal_stress_3."""
        return self.principal_stress_3

    # === Strains (-) ===

    @property
    def strain_xx(self) -> np.ndarray:
        """Normál alakváltozás X irányban (εxx) [-]."""
        return self._data[:, ResultIndex.STRAIN_XX]

    @property
    def strain_yy(self) -> np.ndarray:
        """Normál alakváltozás Y irányban (εyy) [-]."""
        return self._data[:, ResultIndex.STRAIN_YY]

    @property
    def strain_zz(self) -> np.ndarray:
        """Normál alakváltozás Z irányban (εzz) [-]."""
        return self._data[:, ResultIndex.STRAIN_ZZ]

    @property
    def strain_xy(self) -> np.ndarray:
        """Nyírási alakváltozás XY síkban (γxy) [-]."""
        return self._data[:, ResultIndex.STRAIN_XY]

    @property
    def strain_xz(self) -> np.ndarray:
        """Nyírási alakváltozás XZ síkban (γxz) [-]."""
        return self._data[:, ResultIndex.STRAIN_XZ]

    @property
    def strain_yz(self) -> np.ndarray:
        """Nyírási alakváltozás YZ síkban (γyz) [-]."""
        return self._data[:, ResultIndex.STRAIN_YZ]

    # Short aliases
    @property
    def exx(self) -> np.ndarray:
        """Alias: strain_xx."""
        return self.strain_xx

    @property
    def eyy(self) -> np.ndarray:
        """Alias: strain_yy."""
        return self.strain_yy

    @property
    def ezz(self) -> np.ndarray:
        """Alias: strain_zz."""
        return self.strain_zz

    # === Principal Strains ===

    @property
    def principal_strain_1(self) -> np.ndarray:
        """Első fő alakváltozás (ε1) [-]."""
        return self._data[:, ResultIndex.PRINCIPAL_STRAIN_1]

    @property
    def principal_strain_2(self) -> np.ndarray:
        """Második fő alakváltozás (ε2) [-]."""
        return self._data[:, ResultIndex.PRINCIPAL_STRAIN_2]

    @property
    def principal_strain_3(self) -> np.ndarray:
        """Harmadik fő alakváltozás (ε3) [-]."""
        return self._data[:, ResultIndex.PRINCIPAL_STRAIN_3]

    # Short aliases
    @property
    def e1(self) -> np.ndarray:
        """Alias: principal_strain_1."""
        return self.principal_strain_1

    @property
    def e2(self) -> np.ndarray:
        """Alias: principal_strain_2."""
        return self.principal_strain_2

    @property
    def e3(self) -> np.ndarray:
        """Alias: principal_strain_3."""
        return self.principal_strain_3

    # === Export methods ===

    def to_dict(self) -> Dict[str, np.ndarray]:
        """
        Exportálás dictionary-be.

        Returns:
            Dict ahol kulcsok az oszlopnevek, értékek numpy array-ek.
        """
        result = {}
        if self._points is not None:
            result['x'] = self.x
            result['y'] = self.y
            result['z'] = self.z

        for i, name in enumerate(ResultIndex.COLUMN_NAMES):
            result[name] = self._data[:, i]

        return result

    def to_dataframe(self) -> 'pd.DataFrame':
        """
        Exportálás pandas DataFrame-be.

        Returns:
            DataFrame az összes eredménnyel.

        Raises:
            ImportError: Ha pandas nincs telepítve.
        """
        try:
            import pandas as pd
        except ImportError:
            raise ImportError("pandas is required for to_dataframe(). Install with: pip install pandas")

        return pd.DataFrame(self.to_dict())

    def __getitem__(self, key):
        """
        Indexelés támogatása.

        Args:
            key: Index vagy slice

        Returns:
            Új PavementResult a kiválasztott sorokkal.
        """
        new_data = self._data[key]
        new_points = self._points[key] if self._points is not None else None

        if new_data.ndim == 1:
            new_data = new_data.reshape(1, -1)
            if new_points is not None:
                new_points = new_points.reshape(1, -1)

        return PavementResult(new_data, new_points)
