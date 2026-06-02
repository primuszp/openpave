# -*- coding: utf-8 -*-
"""
OpenPave convenience functions.

One-liner functions for common pavement analysis tasks.
"""

from typing import List, Tuple, Union, Optional
import numpy as np

from .core import Layer, Load
from .pavement import Pavement
from .result import PavementResult
from .flags import LEMethod

__all__ = [
    'deflection_basin',
    'surface_deflection',
    'bottom_strain',
    'quick_calc',
]

ArrayLike = Union[List[float], np.ndarray]
LayerTuple = Tuple[float, float, float]  # (thickness, modulus, poisson)


def deflection_basin(
    layers: List[LayerTuple],
    pressure: float,
    radius: float,
    x: ArrayLike,
    load_x: float = 0.0,
    load_y: float = 0.0,
    method: LEMethod = LEMethod.DEFAULT
) -> np.ndarray:
    """
    Behajlási medence számítása egy sorban.

    Args:
        layers: Rétegek tuple-ökben [(h, E, v), ...]
        pressure: Kontaktnyomás [MPa]
        radius: Terhelési sugár [mm]
        x: X koordináták [mm]
        load_x: Terhelés X pozíciója [mm]
        load_y: Terhelés Y pozíciója [mm]
        method: Számítási módszer

    Returns:
        Behajlások numpy array-ben [mm]

    Example:
        >>> dz = deflection_basin(
        ...     layers=[(150, 5000, 0.35), (250, 1000, 0.45), (0, 50, 0.45)],
        ...     pressure=0.71, radius=150,
        ...     x=np.linspace(0, 1800, 100)
        ... )
    """
    pave = Pavement.from_tuples(
        layer_tuples=layers,
        load_tuples=[(pressure, radius, load_x, load_y)]
    )
    result = pave.calculate(x=x, method=method)
    return result.dz


def surface_deflection(
    layers: List[LayerTuple],
    pressure: float,
    radius: float,
    x: float = 0.0,
    y: float = 0.0,
    method: LEMethod = LEMethod.DEFAULT
) -> float:
    """
    Felszíni behajlás egyetlen pontban.

    Args:
        layers: Rétegek tuple-ökben [(h, E, v), ...]
        pressure: Kontaktnyomás [MPa]
        radius: Terhelési sugár [mm]
        x: X koordináta [mm]
        y: Y koordináta [mm]
        method: Számítási módszer

    Returns:
        Behajlás [mm]

    Example:
        >>> d0 = surface_deflection(
        ...     layers=[(150, 5000, 0.35), (250, 1000, 0.45), (0, 50, 0.45)],
        ...     pressure=0.71, radius=150
        ... )
        >>> print(f"D0 = {d0:.4f} mm")
    """
    pave = Pavement.from_tuples(
        layer_tuples=layers,
        load_tuples=[(pressure, radius)]
    )
    result = pave.calculate(x=[x], y=[y], z=[0.0], method=method)
    return float(result.dz[0])


def bottom_strain(
    layers: List[LayerTuple],
    pressure: float,
    radius: float,
    layer_index: int = 0,
    x: float = 0.0,
    y: float = 0.0,
    method: LEMethod = LEMethod.DEFAULT
) -> Tuple[float, float, float]:
    """
    Réteg aljának vízszintes nyúlása (fáradási számításokhoz).

    Kiszámítja az εxx, εyy és εzz értékeket a megadott réteg
    alján (a réteg teljes vastagságánál).

    Args:
        layers: Rétegek tuple-ökben [(h, E, v), ...]
        pressure: Kontaktnyomás [MPa]
        radius: Terhelési sugár [mm]
        layer_index: Melyik réteg alja (0 = első/felső)
        x: X koordináta [mm]
        y: Y koordináta [mm]
        method: Számítási módszer

    Returns:
        Tuple (εxx, εyy, εzz)

    Example:
        >>> exx, eyy, ezz = bottom_strain(
        ...     layers=[(150, 5000, 0.35), (250, 1000, 0.45), (0, 50, 0.45)],
        ...     pressure=0.71, radius=150,
        ...     layer_index=0  # aszfalt alja
        ... )
        >>> print(f"Asphalt bottom strain: {exx*1e6:.1f} microstrain")
    """
    # Mélység számítása
    z = sum(layers[i][0] for i in range(layer_index + 1))

    pave = Pavement.from_tuples(
        layer_tuples=layers,
        load_tuples=[(pressure, radius)]
    )
    result = pave.calculate(x=[x], y=[y], z=[z], method=method)

    return (
        float(result.strain_xx[0]),
        float(result.strain_yy[0]),
        float(result.strain_zz[0])
    )


def quick_calc(
    layers: List[LayerTuple],
    pressure: float,
    radius: float,
    x: ArrayLike = None,
    y: ArrayLike = None,
    z: ArrayLike = None,
    method: LEMethod = LEMethod.DEFAULT
) -> PavementResult:
    """
    Gyors számítás tuple-ökből.

    Egyszerűsített interfész a teljes eredményhez.

    Args:
        layers: Rétegek tuple-ökben [(h, E, v), ...]
        pressure: Kontaktnyomás [MPa]
        radius: Terhelési sugár [mm]
        x: X koordináták [mm]
        y: Y koordináták [mm]
        z: Z koordináták / mélységek [mm]
        method: Számítási módszer

    Returns:
        PavementResult a teljes eredménnyel

    Example:
        >>> result = quick_calc(
        ...     layers=[(150, 5000, 0.35), (250, 1000, 0.45), (0, 50, 0.45)],
        ...     pressure=0.71, radius=150,
        ...     x=np.linspace(0, 500, 50),
        ...     z=[0, 75, 150]  # felszín, közép, alj
        ... )
        >>> print(result.to_dataframe())
    """
    pave = Pavement.from_tuples(
        layer_tuples=layers,
        load_tuples=[(pressure, radius)]
    )
    return pave.calculate(x=x, y=y, z=z, method=method)
