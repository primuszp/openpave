# -*- coding: utf-8 -*-
"""
OpenPave high-level Pavement class.

Fluent API for layered elastic pavement analysis.
"""

from typing import List, Optional, Tuple, Union, Sequence
import numpy as np

from .core import Layer, Load
from .result import PavementResult
from .layered_elastic import LayeredElastic, BackcalcResult
from .flags import LEMethod, LEOpt

__all__ = ['Pavement', 'BackcalcResultEx']

ArrayLike = Union[List[float], np.ndarray, Sequence[float]]


class BackcalcResultEx:
    """
    Kiterjesztett backcalculation eredmény.

    Attributes:
        moduli: Visszaszámított E-modulusok [MPa]
        layers: Rétegek a visszaszámított modulusokkal
        status: Natív optimalizálási státusz (0 = konvergált)
        calculated_deflections: A visszaszámított behajlások [mm]
        rmse: Az illeszkedés négyzetes középhibája [mm]
        max_rmse: Az elfogadható legnagyobb RMSE [mm]
        converged: A natív optimalizáló konvergált-e
        fit_acceptable: Az RMSE nem haladja-e meg a határértéket
        success: Konvergált és az illeszkedés elfogadható
    """

    def __init__(self, moduli: List[float], layers: List[Layer], status: int,
                 calculated_deflections: np.ndarray, rmse: float, max_rmse: float):
        self.moduli = moduli
        self.layers = layers
        self.status = status
        self.calculated_deflections = calculated_deflections
        self.rmse = rmse
        self.max_rmse = max_rmse

    @property
    def converged(self) -> bool:
        """Whether the native optimizer reported convergence."""
        return self.status == 0

    @property
    def fit_acceptable(self) -> bool:
        """Whether the deflection RMSE is within the specified limit."""
        return bool(np.isfinite(self.rmse) and self.rmse <= self.max_rmse)

    @property
    def success(self) -> bool:
        """True only if the optimizer converged and the deflection fit passes."""
        return self.converged and self.fit_acceptable

    def __repr__(self) -> str:
        status_str = "OK" if self.success else f"NOT OK (optimizer status={self.status}, rmse={self.rmse:.6g})"
        return f"BackcalcResultEx(moduli={self.moduli}, status={status_str})"


class Pavement:
    """
    Magasszintű pályaszerkezet modell.

    Támogatja a fluent (builder) stílusú és a konstruktor-alapú
    inicializálást is.

    Example (konstruktor):
        >>> pave = Pavement(
        ...     layers=[
        ...         Layer(thickness=150, modulus=5000, poisson=0.35),
        ...         Layer(thickness=250, modulus=1000, poisson=0.45),
        ...         Layer(modulus=50, poisson=0.45),
        ...     ],
        ...     loads=[Load(pressure=0.71, radius=150)]
        ... )
        >>> result = pave.calculate(x=np.linspace(0, 1800, 100))
        >>> print(result.dz)

    Example (fluent):
        >>> result = (Pavement()
        ...     .add_layer(thickness=150, modulus=5000, poisson=0.35)
        ...     .add_layer(thickness=250, modulus=1000, poisson=0.45)
        ...     .add_layer(modulus=50, poisson=0.45)
        ...     .add_load(pressure=0.71, radius=150)
        ...     .calculate(x=np.linspace(0, 1800, 100)))
    """

    def __init__(self,
                 layers: Optional[List[Layer]] = None,
                 loads: Optional[List[Load]] = None):
        """
        Args:
            layers: Rétegek listája (felülről lefelé)
            loads: Terhelések listája
        """
        self._layers: List[Layer] = list(layers) if layers else []
        self._loads: List[Load] = list(loads) if loads else []

    # === Fluent builder methods ===

    def add_layer(self,
                  thickness: float = 0.0,
                  modulus: float = 100.0,
                  poisson: float = 0.35,
                  slip: float = 1.0,
                  name: Optional[str] = None) -> 'Pavement':
        """
        Réteg hozzáadása.

        Args:
            thickness: Vastagság [mm] (0 = végtelen/altalaj)
            modulus: Rugalmassági modulus [MPa]
            poisson: Poisson-tényező
            slip: Csúszási tényező (0-1)
            name: Opcionális név

        Returns:
            self (láncoláshoz)
        """
        self._layers.append(Layer(
            thickness=thickness,
            modulus=modulus,
            poisson=poisson,
            slip=slip,
            name=name
        ))
        return self

    def add_load(self,
                 pressure: float = 0.0,
                 radius: float = 150.0,
                 force: float = 0.0,
                 x: float = 0.0,
                 y: float = 0.0) -> 'Pavement':
        """
        Terhelés hozzáadása.

        Args:
            pressure: Kontaktnyomás [MPa]
            radius: Sugár [mm]
            force: Erő [N] (alternatíva pressure helyett)
            x: X koordináta [mm]
            y: Y koordináta [mm]

        Returns:
            self (láncoláshoz)
        """
        self._loads.append(Load(
            pressure=pressure,
            radius=radius,
            force=force,
            x=x,
            y=y
        ))
        return self

    # === Properties ===

    @property
    def layers(self) -> List[Layer]:
        """Rétegek listája."""
        return self._layers

    @property
    def loads(self) -> List[Load]:
        """Terhelések listája."""
        return self._loads

    @property
    def n_layers(self) -> int:
        """Rétegek száma."""
        return len(self._layers)

    @property
    def n_loads(self) -> int:
        """Terhelések száma."""
        return len(self._loads)

    @property
    def total_thickness(self) -> float:
        """Teljes vastagság (végtelen réteg nélkül) [mm]."""
        return sum(l.thickness for l in self._layers if l.thickness > 0)

    # === Calculation ===

    def calculate(self,
                  x: Optional[ArrayLike] = None,
                  y: Optional[ArrayLike] = None,
                  z: Optional[ArrayLike] = None,
                  points: Optional[List[Tuple[float, float, float]]] = None,
                  layer_indices: Optional[List[int]] = None,
                  method: LEMethod = LEMethod.DEFAULT,
                  options: LEOpt = LEOpt.NONE) -> PavementResult:
        """
        Számítás végrehajtása a megadott pontokon.

        Három mód:
        1. x megadása: vonal mentén (y=0, z=0 alapértelmezett)
        2. x, y, z megadása: grid (meshgrid-szerű)
        3. points megadása: explicit pontok listája

        Args:
            x: X koordináták [mm]
            y: Y koordináták [mm] (alapértelmezett: [0])
            z: Z koordináták / mélységek [mm] (alapértelmezett: [0])
            points: Explicit pontok [(x, y, z), ...]
            layer_indices: 0-alapu reteg indexek a pontokhoz (None = automatikus)
            method: Számítási módszer
            options: Számítási opciók

        Returns:
            PavementResult az eredményekkel
        """
        if not self._layers:
            raise ValueError("No layers defined. Add layers first.")
        if not self._loads:
            raise ValueError("No loads defined. Add at least one load.")

        # Pontok előkészítése
        if points is not None:
            pts = np.asarray(points, dtype=float)
            if pts.ndim != 2 or pts.shape[1] != 3:
                raise ValueError("points must be a sequence of (x, y, z) triples")
            n_points = len(pts)
            px = pts[:, 0]
            py = pts[:, 1]
            pz = pts[:, 2]
        else:
            # Grid vagy vonal mód
            x_arr = np.atleast_1d(x) if x is not None else np.array([0.0])
            y_arr = np.atleast_1d(y) if y is not None else np.array([0.0])
            z_arr = np.atleast_1d(z) if z is not None else np.array([0.0])

            # Meshgrid létrehozása
            xx, yy, zz = np.meshgrid(x_arr, y_arr, z_arr, indexing='ij')
            px = xx.ravel()
            py = yy.ravel()
            pz = zz.ravel()
            n_points = len(px)

        if layer_indices is None:
            pl = [0] * n_points
        else:
            layer_indices_arr = np.asarray(layer_indices)
            if layer_indices_arr.ndim != 1:
                raise ValueError("layer_indices must be a 1D sequence")
            if len(layer_indices_arr) != n_points:
                raise ValueError(
                    f"layer_indices length must match number of points ({n_points}), "
                    f"got {len(layer_indices_arr)}"
                )
            if not np.issubdtype(layer_indices_arr.dtype, np.integer):
                raise ValueError("layer_indices must contain integers")
            if np.any(layer_indices_arr < 0) or np.any(layer_indices_arr >= self.n_layers):
                raise ValueError(f"layer_indices values must be between 0 and {self.n_layers - 1}")
            pl = (layer_indices_arr.astype(int) + 1).tolist()

        # Számítás low-level API-val
        flags = int(method) | int(options)

        with LayeredElastic() as model:
            # Rétegek hozzáadása
            for layer in self._layers:
                model.add_layer(
                    h=layer.thickness,
                    E=layer.modulus,
                    v=layer.poisson,
                    f=layer.slip
                )

            # Terhelések hozzáadása
            for load in self._loads:
                model.add_load(
                    ax=load.x,
                    ay=load.y,
                    al=load.force,
                    ap=load.pressure,
                    ar=load.radius
                )

            # Pontok hozzáadása
            for i in range(n_points):
                model.add_point(
                    px=float(px[i]),
                    py=float(py[i]),
                    pz=float(pz[i]),
                    pl=int(pl[i])
                )

            # Számítás
            model.calculate(flags=flags)

            # Eredmények lekérése
            raw_results = model.results(n_points=n_points)

        # Pontok koordinátái
        point_coords = np.column_stack([px, py, pz])

        return PavementResult(raw_results, point_coords)

    # === Static convenience methods ===

    @staticmethod
    def from_tuples(layer_tuples: List[Tuple],
                    load_tuples: Optional[List[Tuple]] = None) -> 'Pavement':
        """
        Pavement létrehozása tuple-ökből.

        Args:
            layer_tuples: [(thickness, modulus, poisson), ...]
            load_tuples: [(pressure, radius), ...] vagy [(pressure, radius, x, y), ...]

        Example:
            >>> pave = Pavement.from_tuples(
            ...     [(150, 5000, 0.35), (250, 1000, 0.45), (0, 50, 0.45)],
            ...     [(0.71, 150)]
            ... )
        """
        layers = Layer.from_tuples(layer_tuples)
        loads = [Load.from_tuple(t) for t in load_tuples] if load_tuples else []
        return Pavement(layers=layers, loads=loads)

    # === Backcalculation ===

    @staticmethod
    def backcalc(layers: List[Layer],
                 load: Load,
                 measured: List[Tuple[float, float]],
                 precision: float = 1e-4,
                 noise: float = 0.0,
                 tolerance: float = 1e-4,
                 max_iterations: int = 50,
                 max_rmse: Optional[float] = None) -> BackcalcResultEx:
        """
        Visszaszámítás (backcalculation) behajlási adatokból.

        Args:
            layers: Rétegek kezdeti E-modulus becslésekkel
            load: Terhelés
            measured: Mért behajlások [(x, deflection), ...]
            precision: Behajlási pontosság [mm]
            noise: Mérési zaj [mm]
            tolerance: Konvergencia tolerancia
            max_iterations: Maximum iterációszám
            max_rmse: Megengedett behajlási RMSE [mm]. None esetén a mért
                behajlások RMS értékének 5%-a plusz precision.

        Returns:
            BackcalcResultEx a visszaszámított modulusokkal

        Example:
            >>> result = Pavement.backcalc(
            ...     layers=[
            ...         Layer(thickness=40, modulus=3000, poisson=0.45),
            ...         Layer(thickness=143, modulus=500, poisson=0.35),
            ...         Layer(modulus=50, poisson=0.35),
            ...     ],
            ...     load=Load(pressure=0.9999, radius=150),
            ...     measured=[(0, 0.29), (200, 0.18), (300, 0.16), ...]
            ... )
            >>> print(result.moduli)
        """
        if not measured:
            raise ValueError("measured must contain at least one deflection")
        if max_rmse is not None and (not np.isfinite(max_rmse) or max_rmse < 0):
            raise ValueError("max_rmse must be finite and non-negative")
        nl = len(layers)
        h = [l.thickness for l in layers]
        E_init = [l.modulus for l in layers]
        v = [l.poisson for l in layers]
        f = [l.slip for l in layers]

        # Terhelés
        load_tuple = load.to_tuple()  # (ax, ay, al, ap, ar)
        ax, ay, al, ap, ar = [load_tuple[0]], [load_tuple[1]], [load_tuple[2]], [load_tuple[3]], [load_tuple[4]]

        # Mért adatok
        px = [m[0] for m in measured]
        py = [0.0] * len(measured)
        dz = [m[1] for m in measured]
        if not np.all(np.isfinite(px)) or not np.all(np.isfinite(dz)):
            raise ValueError("measurement coordinates and deflections must be finite")
        np_ = len(measured)
        nd = 1

        # Visszaszámítás
        result = LayeredElastic.backcalc(
            p=precision, n=noise, t=tolerance, m=max_iterations,
            nl=nl, h=h, E_init=E_init, v=v, f=f,
            na=1, ax=ax, ay=ay, al=al, ap=ap, ar=ar,
            np_=np_, nd=nd, px=px, py=py, dz=dz
        )

        # Rétegek frissítése az új modulusokkal
        new_layers = [
            Layer(
                thickness=layers[i].thickness,
                modulus=result.E[i],
                poisson=layers[i].poisson,
                slip=layers[i].slip,
                name=layers[i].name
            )
            for i in range(nl)
        ]

        calculated = Pavement(layers=new_layers, loads=[load]).calculate(x=px).dz
        rmse = float(np.sqrt(np.mean((calculated - np.asarray(dz)) ** 2)))
        if max_rmse is None:
            max_rmse = max(0.0, precision) + 0.05 * float(np.sqrt(np.mean(np.square(dz))))
        return BackcalcResultEx(
            moduli=result.E,
            layers=new_layers,
            status=result.status,
            calculated_deflections=calculated,
            rmse=rmse,
            max_rmse=max_rmse,
        )

    # === String representation ===

    def __repr__(self) -> str:
        return f"Pavement(n_layers={self.n_layers}, n_loads={self.n_loads})"

    def summary(self) -> str:
        """Részletes összefoglaló szöveg."""
        lines = ["Pavement Structure:", "=" * 40]

        lines.append("\nLayers (top to bottom):")
        for i, layer in enumerate(self._layers):
            h_str = f"{layer.thickness:.0f}mm" if layer.thickness > 0 else "infinite"
            name_str = f" ({layer.name})" if layer.name else ""
            lines.append(f"  {i+1}. h={h_str:>10}, E={layer.modulus:>8.0f} MPa, "
                        f"v={layer.poisson:.2f}, slip={layer.slip:.1f}{name_str}")

        lines.append(f"\nTotal thickness: {self.total_thickness:.0f} mm")

        lines.append("\nLoads:")
        for i, load in enumerate(self._loads):
            lines.append(f"  {i+1}. p={load.pressure:.3f} MPa, r={load.radius:.0f} mm, "
                        f"at ({load.x:.0f}, {load.y:.0f})")

        return "\n".join(lines)
