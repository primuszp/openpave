# -*- coding: utf-8 -*-
"""
openpave – Python csomag az openpave (libop) C API-hoz.

This package provides Python bindings for the openpave pavement analysis library.

Architecture:
    - openpave._lowlevel: Low-level ctypes wrapper (1:1 mapping to libop.h)
    - openpave.le: LayeredElastic class for pavement structural analysis
    - openpave.ht: HeatTransfer class for thermal analysis
    - openpave.flags: Calculation method flags and options
    - openpave.exceptions: Custom exception classes

High-level API (NEW):
    - openpave.core: Layer and Load dataclasses
    - openpave.result: PavementResult with named property access
    - openpave.pavement: Pavement class with fluent API
    - openpave.shortcuts: One-liner convenience functions

Features:
    - Production-ready error handling
    - Context manager support for resource management
    - Optional NumPy integration for performance
    - Type-safe ctypes conversions
    - Comprehensive documentation
    - Named result access (no more magic indices!)

Quick Start (High-level API):
    >>> from openpave import Pavement, Layer, Load
    >>> import numpy as np
    >>>
    >>> pave = Pavement(
    ...     layers=[
    ...         Layer(thickness=150, modulus=5000, poisson=0.35),
    ...         Layer(thickness=250, modulus=1000, poisson=0.45),
    ...         Layer(modulus=50, poisson=0.45),
    ...     ],
    ...     loads=[Load(pressure=0.71, radius=150)]
    ... )
    >>> result = pave.calculate(x=np.linspace(0, 1800, 100))
    >>> print(result.dz)  # Named access!

Quick Start (Fluent API):
    >>> result = (Pavement()
    ...     .add_layer(thickness=150, modulus=5000, poisson=0.35)
    ...     .add_layer(thickness=250, modulus=1000, poisson=0.45)
    ...     .add_layer(modulus=50, poisson=0.45)
    ...     .add_load(pressure=0.71, radius=150)
    ...     .calculate(x=np.linspace(0, 1800, 100)))

One-liner:
    >>> from openpave import deflection_basin
    >>> dz = deflection_basin(
    ...     layers=[(150, 5000, 0.35), (250, 1000, 0.45), (0, 50, 0.45)],
    ...     pressure=0.71, radius=150,
    ...     x=np.linspace(0, 1800, 100)
    ... )

Legacy API (still available):
    >>> from openpave import LayeredElastic, LEMethod
    >>> with LayeredElastic() as model:
    ...     model.add_layer(h=100, E=5000, v=0.35, f=1.0)
    ...     model.add_load(ax=0, ay=0, al=40000, ap=0, ar=0)
    ...     model.add_point(px=0, py=0, pz=100, pl=0)
    ...     model.calculate(flags=LEMethod.DEFAULT)
    ...     result = model.result(0)

Version: 2.0.0
License: Academic Development and Distribution License Version 1.0
"""

# High-level API (recommended)
from .core import Layer, Load, ThermalLayer
from .result import PavementResult, ResultIndex
from .pavement import Pavement, BackcalcResultEx
from .thermal import ThermalSimulation, ThermalResult
from .shortcuts import deflection_basin, surface_deflection, bottom_strain, quick_calc

# Low-level API (legacy, still fully supported)
from .layered_elastic import LayeredElastic, BackcalcResult
from .heat_transfer import HeatTransfer
from .exceptions import OpenpaveError
from .flags import LEMethod, LEOpt
from .fem3d import Fem3DModel
from .api import OpenPave, Units, Results, ResultUnits
from .fields import Grid2D, Field2D, FieldResults

__version__ = "2.0.0"
__author__ = "openpave.org"
__all__ = [
    # High-level API - Structural
    "Layer",
    "Load",
    "Pavement",
    "PavementResult",
    "ResultIndex",
    "BackcalcResultEx",
    # High-level API - Thermal
    "ThermalLayer",
    "ThermalSimulation",
    "ThermalResult",
    # Shortcuts
    "deflection_basin",
    "surface_deflection",
    "bottom_strain",
    "quick_calc",
    # Low-level API
    "LayeredElastic",
    "BackcalcResult",
    "HeatTransfer",
    "OpenpaveError",
    "LEMethod",
    "LEOpt",
    "Fem3DModel",
    # Compact BISAR-style API
    "OpenPave",
    "Units",
    "Results",
    "ResultUnits",
    "Grid2D",
    "Field2D",
    "FieldResults",
]
