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
        if not layers:
            raise ValueError("layers must not be empty")
        if not np.isfinite(node_spacing) or node_spacing <= 0:
            raise ValueError("node_spacing must be finite and positive")
        if not np.isfinite(initial_temp) or not np.isfinite(bottom_temp):
            raise ValueError("initial_temp and bottom_temp must be finite")
        self.layers = layers
        self.initial_temp = initial_temp
        self.bottom_temp = bottom_temp

        # Teljes mélység
        self.total_depth = sum(layer.thickness for layer in layers)

        # Számítási háló (sűrűbb a pontosságért)
        n_nodes = max(50, int(self.total_depth / node_spacing) + 1)
        self._z = np.linspace(0, self.total_depth, n_nodes)
        self._dz = self._z[1] - self._z[0]
        self._T = np.full(n_nodes, initial_temp, dtype=float)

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

        r = self._alpha * dt / (dz ** 2)
        # Backward Euler is monotone for positive diffusivities and avoids the
        # oscillations Crank-Nicolson exhibits with large time steps.
        a = -r[1:-1]
        b = 1 + 2 * r[1:-1]
        c = -r[1:-1]
        d = self._T[1:-1].copy()
        d[0] += r[1] * T_surface
        d[-1] += r[-2] * T_bottom
        self._T[1:-1] = self._thomas(a, b, c, d)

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
                - array: egy érték minden kimeneti időpontra, a kezdetit is beleértve
            time_step: Időlépés [óra]

        Returns:
            ThermalResult az eredményekkel
        """
        if not np.isfinite(hours) or hours < 0:
            raise ValueError("hours must be finite and non-negative")
        if not np.isfinite(time_step) or time_step <= 0:
            raise ValueError("time_step must be finite and positive")
        time_points = np.arange(0, hours, time_step)
        if len(time_points) and np.isclose(time_points[-1], hours, rtol=1e-14, atol=0):
            time_points = time_points[:-1]
        time_points = np.append(time_points, float(hours))

        # Felszíni hőmérséklet előkészítése
        if callable(surface_temp):
            surface_temps = np.array([surface_temp(t) for t in time_points])
        elif isinstance(surface_temp, (int, float)):
            surface_temps = np.full(len(time_points), float(surface_temp))
        else:
            surface_temps = np.asarray(surface_temp, dtype=float)
            if surface_temps.ndim != 1 or len(surface_temps) != len(time_points):
                raise ValueError("surface_temp must have one value per output time")
        if not np.all(np.isfinite(surface_temps)):
            raise ValueError("surface temperatures must be finite")

        # Eredmény mátrix
        temperatures = np.zeros((len(time_points), len(self.output_depths)))

        # Kezdeti állapot
        self._T[:] = self.initial_temp
        self._T[0] = surface_temps[0]
        self._T[-1] = self.bottom_temp
        temperatures[0, :] = self._interpolate(self.output_depths)

        # Időlépések
        for i in range(1, len(time_points)):
            self._step(surface_temps[i], self.bottom_temp, time_points[i] - time_points[i - 1])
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
