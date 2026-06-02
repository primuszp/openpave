#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OpenPave példa - Behajlási medence

Pályaszerkezet behajlási medence számítása különböző API stílusokkal.
"""

import numpy as np
import matplotlib.pyplot as plt
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from openpave import Pavement, Layer, Load, deflection_basin

# =============================================================================
# 1. MÓDSZER: Konstruktor-alapú (ajánlott komplex esetekre)
# =============================================================================

print("=" * 60)
print("1. Konstruktor-alapú API")
print("=" * 60)

pave = Pavement(
    layers=[
        Layer(thickness=150, modulus=5000, poisson=0.35, name="Aszfalt"),
        # Nagyon kicsi slip (pl. 0.01) numerikusan instabil lehet.
        Layer(thickness=250, modulus=1000, poisson=0.45, name="Alap"),
        Layer(modulus=50, poisson=0.45, name="Altalaj"),  # végtelen
    ],
    loads=[Load(pressure=0.71, radius=150)]
)

# Pályaszerkezet összefoglaló
print(pave.summary())

# Számítás
x_points = np.linspace(0, 1800, 100)
result = pave.calculate(x=x_points)

# Eredmények névvel elérhetők!
print(f"\nMax behajlás: {result.dz.max():.4f} mm")
print(f"Min behajlás: {result.dz.min():.4f} mm")

# =============================================================================
# 2. MÓDSZER: Fluent/builder stílus (tömör, láncolható)
# =============================================================================

print("\n" + "=" * 60)
print("2. Fluent API")
print("=" * 60)

result2 = (Pavement()
    .add_layer(thickness=150, modulus=5000, poisson=0.35)
    .add_layer(thickness=250, modulus=1000, poisson=0.45)
    .add_layer(modulus=50, poisson=0.45)
    .add_load(pressure=0.71, radius=150)
    .calculate(x=np.linspace(0, 1800, 100)))

print(f"Max behajlás: {result2.dz.max():.4f} mm")

# =============================================================================
# 3. MÓDSZER: One-liner (legegyszerűbb esetre)
# =============================================================================

print("\n" + "=" * 60)
print("3. One-liner (deflection_basin)")
print("=" * 60)

dz = deflection_basin(
    layers=[(150, 5000, 0.35), (250, 1000, 0.45), (0, 50, 0.45)],
    pressure=0.71,
    radius=150,
    x=np.linspace(0, 1800, 100)
)

print(f"Max behajlás: {dz.max():.4f} mm")

# =============================================================================
# 4. MÓDSZER: Tuple-ökből
# =============================================================================

print("\n" + "=" * 60)
print("4. Tuple-ökből")
print("=" * 60)

pave3 = Pavement.from_tuples(
    layer_tuples=[(150, 5000, 0.35), (250, 1000, 0.45), (0, 50, 0.45)],
    load_tuples=[(0.71, 150)]
)
result3 = pave3.calculate(x=np.linspace(0, 1800, 100))
print(f"Max behajlás: {result3.dz.max():.4f} mm")

# =============================================================================
# Eredmények elérése - többféle mód
# =============================================================================

print("\n" + "=" * 60)
print("Eredmények elérése")
print("=" * 60)

# Névvel (ajánlott)
print(f"Behajlás Z (dz):      {result.dz[0]:.6f} mm")
print(f"Behajlás Z (hosszú):  {result.deflection_z[0]:.6f} mm")

print(f"Feszültség XX (sxx):  {result.sxx[0]:.6f} MPa")
print(f"Feszültség XX (hosszú): {result.stress_xx[0]:.6f} MPa")

print(f"Alakváltozás XX (exx): {result.exx[0]:.6e}")

print(f"Főfeszültség 1 (s1):  {result.s1[0]:.6f} MPa")

# Koordináták
print(f"\nPont koordináták: x={result.x[0]:.1f}, y={result.y[0]:.1f}, z={result.z[0]:.1f}")

# =============================================================================
# DataFrame export
# =============================================================================

print("\n" + "=" * 60)
print("DataFrame export")
print("=" * 60)

try:
    df = result.to_dataframe()
    print(df.head())
    print(f"\nOszlopok: {list(df.columns)}")
except ImportError:
    print("pandas nincs telepítve, DataFrame export nem elérhető")

# =============================================================================
# Ábra
# =============================================================================

plt.figure(figsize=(10, 6))
plt.plot(x_points, result.dz, 'b-', linewidth=2)
plt.axhline(y=0, color='k', linestyle='--', linewidth=0.5, alpha=0.3)
plt.axvline(x=150, color='r', linestyle=':', linewidth=1, alpha=0.5, label='Terhelési sugár')
plt.grid(True, alpha=0.3)
plt.xlabel('Távolság [mm]', fontsize=11)
plt.ylabel('Behajlás [mm]', fontsize=11)
plt.title('Pályaszerkezet behajlási medence', fontsize=13, fontweight='bold')
plt.gca().invert_yaxis()
plt.legend()
plt.tight_layout()
plt.savefig("deflection.png", dpi=300, bbox_inches='tight')
plt.show()
