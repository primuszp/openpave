#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OpenPave példa - Visszaszámítás (Backcalculation)

FWD mérési adatokból E-modulusok visszaszámítása.
"""

import numpy as np
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from openpave import Pavement, Layer, Load

# Mért behajlások (FWD adatok)
measured = [
    (0, 0.2939),      # D0
    (203, 0.1831),    # D200
    (305, 0.1631),    # D300
    (457, 0.1463),    # D450
    (610, 0.1265),    # D600
    (915, 0.0914),    # D900
    (1219, 0.0676),   # D1200
    (1524, 0.0516),   # D1500
]

print("MÉRT BEHAJLÁSOK:")
for i, (x, d) in enumerate(measured, 1):
    print(f"  {i}. x={x:7.0f} mm -> {d:.4f} mm")

# Visszaszámítás
result = Pavement.backcalc(
    layers=[
        Layer(thickness=40, modulus=3000, poisson=0.45, name="Kopóréteg"),
        Layer(thickness=143, modulus=500, poisson=0.35, name="Kötőréteg"),
        Layer(thickness=272, modulus=200, poisson=0.35, name="Alap"),
        Layer(modulus=50, poisson=0.35, name="Altalaj"),
    ],
    load=Load(pressure=0.9999, radius=150),
    measured=measured
)

print(f"\nSTÁTUSZ: {'OK' if result.success else 'HIBA'}")

print("\nVISSZASZÁMÍTOTT E-MODULUSOK:")
for layer, E in zip(result.layers, result.moduli):
    h_str = f"{layer.thickness:.0f}mm" if layer.thickness > 0 else "inf"
    name_str = f" ({layer.name})" if layer.name else ""
    print(f"  h={h_str:6s} -> E={E:8.1f} MPa{name_str}")

# Ellenőrzés a visszaszámított modulusokkal
print("\nELLENŐRZÉS:")
pave = Pavement(layers=result.layers, loads=[Load(pressure=0.9999, radius=150)])
check = pave.calculate(x=[m[0] for m in measured])

print(f"{'X [mm]':>10} {'Mért':>10} {'Számított':>10} {'Diff':>10}")
print("-" * 45)
for (x, d_meas), d_calc in zip(measured, check.dz):
    print(f"{x:10.0f} {d_meas:10.4f} {d_calc:10.4f} {d_meas - d_calc:+10.4f}")

rmse = np.sqrt(np.mean([(m[1] - c)**2 for m, c in zip(measured, check.dz)]))
print(f"\nRMSE: {rmse:.6f} mm")
