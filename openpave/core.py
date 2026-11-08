# -*- coding: utf-8 -*-
"""
OpenPave core data structures.

Layer and Load dataclasses for defining pavement structures.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Tuple, Union
import math

__all__ = ['Layer', 'Load', 'ThermalLayer']


@dataclass
class Layer:
    """
    Pályaszerkezeti réteg definíció.

    Attributes:
        thickness: Rétegvastagság mm-ben (0 = végtelen/altalaj)
        modulus: Rugalmassági modulus MPa-ban
        poisson: Poisson-tényező (0.0 - 0.5)
        slip: Csúszási tényező (0.0 = teljes csúszás, 1.0 = tökéletes tapadás)
        name: Opcionális név (pl. "Aszfalt", "Alap")

    Example:
        >>> asphalt = Layer(thickness=150, modulus=5000, poisson=0.35)
        >>> subgrade = Layer(modulus=50, poisson=0.45)  # végtelen réteg
    """
    thickness: float = 0.0
    modulus: float = 100.0
    poisson: float = 0.35
    slip: float = 1.0
    name: Optional[str] = None

    def __post_init__(self):
        if self.thickness < 0:
            raise ValueError(f"thickness must be >= 0, got {self.thickness}")
        if self.modulus <= 0:
            raise ValueError(f"modulus must be > 0, got {self.modulus}")
        if not 0.0 <= self.poisson < 0.5:
            raise ValueError(f"poisson must be in [0, 0.5), got {self.poisson}")
        if not 0.0 <= self.slip <= 1.0:
            raise ValueError(f"slip must be in [0, 1], got {self.slip}")

    @classmethod
    def from_tuple(cls, data: Tuple, name: Optional[str] = None) -> 'Layer':
        """
        Layer létrehozása tuple-ből.

        Args:
            data: (thickness, modulus, poisson) vagy (thickness, modulus, poisson, slip)
            name: Opcionális név

        Example:
            >>> layer = Layer.from_tuple((150, 5000, 0.35))
        """
        if len(data) == 3:
            return cls(thickness=data[0], modulus=data[1], poisson=data[2], name=name)
        elif len(data) == 4:
            return cls(thickness=data[0], modulus=data[1], poisson=data[2], slip=data[3], name=name)
        else:
            raise ValueError(f"Expected tuple of 3 or 4 elements, got {len(data)}")

    @classmethod
    def from_tuples(cls, data: List[Tuple], names: Optional[List[str]] = None) -> List['Layer']:
        """
        Több Layer létrehozása tuple listából.

        Args:
            data: Lista [(thickness, modulus, poisson), ...]
            names: Opcionális nevek listája

        Example:
            >>> layers = Layer.from_tuples([
            ...     (150, 5000, 0.35),
            ...     (250, 1000, 0.45),
            ...     (0, 50, 0.45),
            ... ])
        """
        if names is None:
            names = [None] * len(data)
        return [cls.from_tuple(d, n) for d, n in zip(data, names)]

    def to_tuple(self) -> Tuple[float, float, float, float]:
        """Konvertálás tuple-be (h, E, v, f)."""
        return (self.thickness, self.modulus, self.poisson, self.slip)


@dataclass
class Load:
    """
    Körterhelés definíció.

    A terhelést háromféleképpen lehet megadni:
    1. pressure + radius: nyomás és sugár megadása
    2. force + radius: erő és sugár megadása (nyomás számítva)
    3. force + pressure: erő és nyomás megadása (sugár számítva)

    Attributes:
        pressure: Kontaktnyomás MPa-ban (0 = auto)
        radius: Terhelési sugár mm-ben (0 = auto)
        force: Terhelési erő N-ban (0 = auto)
        x: Terhelés középpont X koordináta mm-ben
        y: Terhelés középpont Y koordináta mm-ben

    Example:
        >>> load = Load(pressure=0.71, radius=150)
        >>> load = Load(force=50000, radius=150)  # ~0.71 MPa
    """
    pressure: float = 0.0
    radius: float = 150.0
    force: float = 0.0
    x: float = 0.0
    y: float = 0.0

    def __post_init__(self):
        # Automatikus számítás ha szükséges
        if self.force > 0 and self.radius > 0 and self.pressure == 0:
            # force + radius -> pressure
            area = math.pi * self.radius ** 2
            self.pressure = self.force / area
        elif self.force > 0 and self.pressure > 0 and self.radius == 0:
            # force + pressure -> radius
            area = self.force / self.pressure
            self.radius = math.sqrt(area / math.pi)
        elif self.pressure > 0 and self.radius > 0 and self.force == 0:
            # pressure + radius -> force
            area = math.pi * self.radius ** 2
            self.force = self.pressure * area

    @classmethod
    def from_tuple(cls, data: Tuple) -> 'Load':
        """
        Load létrehozása tuple-ből.

        Args:
            data: (pressure, radius) vagy (pressure, radius, x, y)
        """
        if len(data) == 2:
            return cls(pressure=data[0], radius=data[1])
        elif len(data) == 4:
            return cls(pressure=data[0], radius=data[1], x=data[2], y=data[3])
        else:
            raise ValueError(f"Expected tuple of 2 or 4 elements, got {len(data)}")

    def to_tuple(self) -> Tuple[float, float, float, float, float]:
        """Konvertálás tuple-be (ax, ay, al, ap, ar) - kompatibilis a low-level API-val."""
        return (self.x, self.y, self.force, self.pressure, self.radius)


@dataclass
class ThermalLayer:
    """
    Hőtani réteg definíció.

    Attributes:
        thickness: Rétegvastagság mm-ben
        diffusivity: Hődiffuzivitás mm²/s-ban
        name: Opcionális név

    Tipikus hődiffuzivitás értékek:
        - Aszfalt: 0.5 - 1.0 mm²/s
        - Beton: 0.8 - 1.2 mm²/s
        - Kavics: 0.4 - 0.8 mm²/s
        - Talaj: 0.2 - 0.5 mm²/s

    Example:
        >>> asphalt = ThermalLayer(thickness=150, diffusivity=0.8, name="Aszfalt")
    """
    thickness: float
    diffusivity: float
    name: Optional[str] = None

    def __post_init__(self):
        if not math.isfinite(self.thickness) or self.thickness <= 0:
            raise ValueError(f"thickness must be > 0, got {self.thickness}")
        if not math.isfinite(self.diffusivity) or self.diffusivity <= 0:
            raise ValueError(f"diffusivity must be > 0, got {self.diffusivity}")

    @classmethod
    def from_tuple(cls, data: Tuple, name: Optional[str] = None) -> 'ThermalLayer':
        """ThermalLayer létrehozása tuple-ből: (thickness, diffusivity)."""
        return cls(thickness=data[0], diffusivity=data[1], name=name)

    @classmethod
    def from_tuples(cls, data: List[Tuple], names: Optional[List[str]] = None) -> List['ThermalLayer']:
        """Több ThermalLayer létrehozása tuple listából."""
        if names is None:
            names = [None] * len(data)
        return [cls.from_tuple(d, n) for d, n in zip(data, names)]
