# -*- coding: utf-8 -*-
"""
OpenPave high-level thermal simulation API.

Simplified interface for pavement temperature distribution simulation.
Uses pure Python 1D heat conduction solver (finite difference method).
"""

from typing import List, Optional, Union, Callable
from dataclasses import dataclass, field
import numpy as np

from .core import ThermalLayer

__all__ = ['ThermalSimulation', 'ThermalResult']

ArrayLike = Union[List[float], np.ndarray]


@dataclass
class ThermalResult:
    """
    Hőszimulációs eredmények.

    Attributes:
        time: Időpontok [óra]
        depths: Mélységek [mm]
        temperatures: Hőmérsékletek mátrix [time x depths]
        surface_temps: Felszíni hőmérsékletek [°C]
        bottom_temp: Alsó peremfeltétel hőmérséklete [°C]
    """
    time: np.ndarray
    depths: np.ndarray
    temperatures: np.ndarray
    surface_temps: np.ndarray
    bottom_temp: float

    def at_depth(self, depth: float) -> np.ndarray:
        """Hőmérséklet idősor adott mélységben."""
        idx = np.argmin(np.abs(self.depths - depth))
        return self.temperatures[:, idx]

    def at_time(self, t: float) -> np.ndarray:
        """Hőmérséklet-profil adott időpontban."""
        idx = np.argmin(np.abs(self.time - t))
        return self.temperatures[idx, :]

    def to_dataframe(self):
        """Exportálás pandas DataFrame-be."""
        try:
            import pandas as pd
        except ImportError:
            raise ImportError("pandas required for to_dataframe()")

        data = {'time': np.repeat(self.time, len(self.depths)),
                'depth': np.tile(self.depths, len(self.time)),
                'temperature': self.temperatures.ravel()}
        return pd.DataFrame(data)

    def __repr__(self) -> str:
        return f"ThermalResult(hours={len(self.time)}, depths={len(self.depths)})"


class ThermalSimulation:
    """
    Magasszintű hőszimulációs osztály.

    Pályaszerkezet hőmérséklet-eloszlásának időbeli szimulációja.
    Pure Python implementáció véges differencia módszerrel.

    Example:
        >>> sim = ThermalSimulation(
        ...     layers=[
        ...         ThermalLayer(thickness=150, diffusivity=0.8, name="Aszfalt"),
        ...         ThermalLayer(thickness=300, diffusivity=0.5, name="Alap"),
        ...     ],
        ...     initial_temp=15.0,
        ...     bottom_temp=12.0
        ... )
        >>> result = sim.run(
        ...     hours=24,
        ...     surface_temp=lambda t: 20 + 15 * np.sin(t * np.pi / 12)
        ... )
    """

    def __init__(self,
                 layers: List[ThermalLayer],
                 initial_temp: float = 15.0,
                 bottom_temp: float = 12.0,
                 output_depths: Optional[ArrayLike] = None,
                 node_spacing: float = 5.0):
        """
        Args:
            layers: Hőtani rétegek listája
            initial_temp: Kezdeti hőmérséklet [°C]
            bottom_temp: Alsó peremfeltétel [°C]
            output_depths: Kimeneti mélységek [mm] (None = automatikus)
            node_spacing: Csomópont távolság [mm] (automatikus háló)
        """
        self.layers = layers
        self.initial_temp = initial_temp
        self.bottom_temp = bottom_temp

        # Teljes mélység
        self.total_depth = sum(layer.thickness for layer in layers)

        # Számítási háló (sűrűbb a pontosságért)
        n_nodes = max(50, int(self.total_depth / node_spacing) + 1)
        self._z = np.linspace(0, self.total_depth, n_nodes)
        self._dz = self._z[1] - self._z[0]
        self._T = np.full(n_nodes, initial_temp)

        # Diffuzivitás minden csomópontra
        self._alpha = np.zeros(n_nodes)
        cumulative = 0.0
        layer_idx = 0
        for i, z in enumerate(self._z):
            while layer_idx < len(layers) - 1 and z > cumulative + layers[layer_idx].thickness:
                cumulative += layers[layer_idx].thickness
                layer_idx += 1
            self._alpha[i] = layers[layer_idx].diffusivity

        # Kimeneti mélységek
        if output_depths is None:
            depths = [0.0]
            cumulative = 0.0
            for layer in layers:
                cumulative += layer.thickness
                depths.append(cumulative)
                if layer.thickness > 50:
                    depths.append(cumulative - layer.thickness / 2)
            self.output_depths = np.array(sorted(set(depths)))
        else:
            self.output_depths = np.array(output_depths)

    def _step(self, T_surface: float, T_bottom: float, dt_hours: float):
        """Egy időlépés véges differencia módszerrel (implicit Euler)."""
        dt = dt_hours * 3600  # óra -> másodperc
        n = len(self._T)
        dz = self._dz

        # Stabilitási faktor
        r = self._alpha * dt / (dz ** 2)

        # Explicit séma (egyszerűbb, de kisebb időlépés kell)
        # Ha r > 0.5 bárhol, akkor implicit sémát használunk
        if np.max(r) > 0.4:
            # Implicit Crank-Nicolson séma (stabil bármilyen dt-re)
            # Tridiagonális mátrix megoldás
            a = -0.5 * r[1:-1]  # alsó diagonál
            b = 1 + r[1:-1]     # fő diagonál
            c = -0.5 * r[1:-1]  # felső diagonál

            # Jobb oldal
            d = np.zeros(n - 2)
            for i in range(n - 2):
                idx = i + 1
                d[i] = (0.5 * r[idx] * self._T[idx-1] +
                        (1 - r[idx]) * self._T[idx] +
                        0.5 * r[idx] * self._T[idx+1])

            # Peremfeltételek
            d[0] += 0.5 * r[1] * T_surface
            d[-1] += 0.5 * r[-2] * T_bottom

            # Thomas algoritmus (tridiagonális megoldó)
            T_new = self._thomas(a, b, c, d)
            self._T[1:-1] = T_new
        else:
            # Explicit séma
            T_new = self._T.copy()
            for i in range(1, n - 1):
                T_new[i] = self._T[i] + r[i] * (self._T[i+1] - 2*self._T[i] + self._T[i-1])
            self._T = T_new

        # Peremfeltételek
        self._T[0] = T_surface
        self._T[-1] = T_bottom

    def _thomas(self, a, b, c, d):
        """Thomas algoritmus tridiagonális rendszer megoldására."""
        n = len(d)
        c_new = np.zeros(n)
        d_new = np.zeros(n)

        c_new[0] = c[0] / b[0]
        d_new[0] = d[0] / b[0]

        for i in range(1, n):
            denom = b[i] - a[i] * c_new[i-1]
            if i < n - 1:
                c_new[i] = c[i] / denom
            d_new[i] = (d[i] - a[i] * d_new[i-1]) / denom

        x = np.zeros(n)
        x[-1] = d_new[-1]
        for i in range(n - 2, -1, -1):
            x[i] = d_new[i] - c_new[i] * x[i+1]

        return x

    def _interpolate(self, depths: np.ndarray) -> np.ndarray:
        """Hőmérséklet interpolálása tetszőleges mélységekre."""
        return np.interp(depths, self._z, self._T)

    def run(self,
            hours: int,
            surface_temp: Union[float, Callable[[float], float], ArrayLike],
            time_step: float = 1.0) -> ThermalResult:
        """
        Szimuláció futtatása.

        Args:
            hours: Szimulációs időtartam [óra]
            surface_temp: Felszíni hőmérséklet:
                - float: konstans érték
                - callable: függvény f(t) -> T, ahol t órában van
                - array: óránkénti értékek
            time_step: Időlépés [óra]

        Returns:
            ThermalResult az eredményekkel
        """
        time_points = np.arange(0, hours + time_step, time_step)

        # Felszíni hőmérséklet előkészítése
        if callable(surface_temp):
            surface_temps = np.array([surface_temp(t) for t in time_points])
        elif isinstance(surface_temp, (int, float)):
            surface_temps = np.full(len(time_points), float(surface_temp))
        else:
            surface_temps = np.array(surface_temp)
            if len(surface_temps) < len(time_points):
                surface_temps = np.resize(surface_temps, len(time_points))

        # Eredmény mátrix
        temperatures = np.zeros((len(time_points), len(self.output_depths)))

        # Kezdeti állapot
        self._T[:] = self.initial_temp
        temperatures[0, :] = self._interpolate(self.output_depths)

        # Időlépések
        for i in range(1, len(time_points)):
            self._step(surface_temps[i], self.bottom_temp, time_step)
            temperatures[i, :] = self._interpolate(self.output_depths)

        return ThermalResult(
            time=time_points,
            depths=self.output_depths,
            temperatures=temperatures,
            surface_temps=surface_temps,
            bottom_temp=self.bottom_temp
        )

    def reset(self):
        """Szimuláció visszaállítása kezdeti állapotra."""
        self._T[:] = self.initial_temp

    @staticmethod
    def from_tuples(layer_tuples: List[tuple],
                    initial_temp: float = 15.0,
                    bottom_temp: float = 12.0) -> 'ThermalSimulation':
        """
        ThermalSimulation létrehozása tuple-ökből.

        Args:
            layer_tuples: [(thickness, diffusivity), ...]

        Example:
            >>> sim = ThermalSimulation.from_tuples(
            ...     [(150, 0.8), (300, 0.5)],
            ...     initial_temp=15.0
            ... )
        """
        layers = ThermalLayer.from_tuples(layer_tuples)
        return ThermalSimulation(layers, initial_temp, bottom_temp)

    @property
    def total_thickness(self) -> float:
        """Teljes pályaszerkezet vastagság [mm]."""
        return self.total_depth

    def summary(self) -> str:
        """Összefoglaló szöveg."""
        lines = ["Thermal Simulation:", "=" * 40]
        lines.append("\nLayers:")
        cumulative = 0.0
        for layer in self.layers:
            cumulative += layer.thickness
            name_str = f" ({layer.name})" if layer.name else ""
            lines.append(f"  {layer.thickness:>6.0f} mm, D={layer.diffusivity:.2f} mm²/s{name_str}")
        lines.append(f"\nTotal depth: {self.total_depth:.0f} mm")
        lines.append(f"Initial temp: {self.initial_temp:.1f} °C")
        lines.append(f"Bottom temp: {self.bottom_temp:.1f} °C")
        lines.append(f"Output depths: {len(self.output_depths)} points")
        return "\n".join(lines)

    def __repr__(self) -> str:
        return f"ThermalSimulation(layers={len(self.layers)}, depth={self.total_depth}mm)"
