#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OpenPave példa - 24 órás hőmérséklet-szimuláció

Pályaszerkezet hőmérséklet-eloszlásának szimulációja napi ciklus alatt.
"""

import numpy as np
import matplotlib.pyplot as plt
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from openpave import ThermalSimulation, ThermalLayer

# =============================================================================
# Pályaszerkezet definiálása
# =============================================================================

print("=" * 60)
print("Pályaszerkezet hőmérséklet-szimuláció (24 óra)")
print("=" * 60)

sim = ThermalSimulation(
    layers=[
        ThermalLayer(thickness=40, diffusivity=0.9, name="Kopóréteg"),
        ThermalLayer(thickness=80, diffusivity=0.85, name="Kötőréteg"),
        ThermalLayer(thickness=200, diffusivity=0.6, name="Aszfaltalap"),
        ThermalLayer(thickness=300, diffusivity=0.4, name="Zúzottkő alap"),
    ],
    initial_temp=18.0,   # Kezdeti hőmérséklet [°C]
    bottom_temp=15.0,    # Talaj hőmérséklet [°C]
    output_depths=[0, 20, 40, 80, 120, 200, 300, 400, 500, 620]  # mm
)

print(sim.summary())

# =============================================================================
# Felszíni hőmérséklet - napi ciklus
# =============================================================================

def surface_temperature(hour: float) -> float:
    """
    Felszíni hőmérséklet napi ciklus alapján.

    - Minimum: 6:00-kor (15°C)
    - Maximum: 14:00-kor (45°C)
    """
    # Szinuszos napi hullám, csúcs 14:00-kor
    phase = (hour - 14) * np.pi / 12  # Csúcs 14 órakor
    return 30 + 15 * np.cos(phase)

# =============================================================================
# Szimuláció futtatása
# =============================================================================

print("\nSzimuláció futtatása...")

result = sim.run(
    hours=24,
    surface_temp=surface_temperature,
    time_step=0.5  # 30 perces lépések
)

print(f"Kész! {len(result.time)} időlépés, {len(result.depths)} mélység")

# =============================================================================
# Eredmények kiírása
# =============================================================================

print("\n" + "=" * 60)
print("Hőmérsékletek különböző mélységekben")
print("=" * 60)

print(f"\n{'Óra':>6} {'Felszín':>10} {'40mm':>10} {'120mm':>10} {'300mm':>10} {'620mm':>10}")
print("-" * 60)

for i, t in enumerate(result.time):
    if t % 3 == 0:  # 3 óránként
        T_surf = result.surface_temps[i]
        T_40 = result.at_depth(40)[i]
        T_120 = result.at_depth(120)[i]
        T_300 = result.at_depth(300)[i]
        T_620 = result.at_depth(620)[i]
        print(f"{t:6.0f} {T_surf:10.1f} {T_40:10.1f} {T_120:10.1f} {T_300:10.1f} {T_620:10.1f}")

# =============================================================================
# Ábra 1: Hőmérséklet idősorok különböző mélységekben
# =============================================================================

fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# 1. Idősorok
ax1 = axes[0, 0]
depths_to_plot = [0, 40, 120, 300, 620]
colors = plt.cm.coolwarm(np.linspace(0.9, 0.1, len(depths_to_plot)))

ax1.plot(result.time, result.surface_temps, 'k--', linewidth=2, label='Felszín (levegő)')
for depth, color in zip(depths_to_plot, colors):
    ax1.plot(result.time, result.at_depth(depth), color=color, linewidth=1.5,
             label=f'{depth} mm')

ax1.set_xlabel('Idő [óra]', fontsize=11)
ax1.set_ylabel('Hőmérséklet [°C]', fontsize=11)
ax1.set_title('Hőmérséklet idősorok', fontsize=12, fontweight='bold')
ax1.legend(loc='upper right')
ax1.grid(True, alpha=0.3)
ax1.set_xlim(0, 24)
ax1.set_xticks(range(0, 25, 3))

# 2. Hőmérséklet-profilok különböző időpontokban
ax2 = axes[0, 1]
times_to_plot = [0, 6, 12, 14, 18, 24]
colors = plt.cm.plasma(np.linspace(0, 1, len(times_to_plot)))

for t, color in zip(times_to_plot, colors):
    profile = result.at_time(t)
    ax2.plot(profile, result.depths, color=color, linewidth=1.5,
             label=f'{int(t):02d}:00')

ax2.set_xlabel('Hőmérséklet [°C]', fontsize=11)
ax2.set_ylabel('Mélység [mm]', fontsize=11)
ax2.set_title('Hőmérséklet-profilok', fontsize=12, fontweight='bold')
ax2.legend(loc='lower right')
ax2.grid(True, alpha=0.3)
ax2.invert_yaxis()

# 3. Hőtérkép (contour)
ax3 = axes[1, 0]
T, D = np.meshgrid(result.time, result.depths)
cf = ax3.contourf(T, D, result.temperatures.T, levels=20, cmap='RdYlBu_r')
plt.colorbar(cf, ax=ax3, label='Hőmérséklet [°C]')
ax3.set_xlabel('Idő [óra]', fontsize=11)
ax3.set_ylabel('Mélység [mm]', fontsize=11)
ax3.set_title('Hőmérséklet-eloszlás', fontsize=12, fontweight='bold')
ax3.invert_yaxis()
ax3.set_xticks(range(0, 25, 3))

# Réteghatárok jelölése
layer_boundaries = [0]
cumulative = 0
for layer in sim.layers:
    cumulative += layer.thickness
    layer_boundaries.append(cumulative)
    ax3.axhline(y=cumulative, color='white', linestyle='--', linewidth=0.5, alpha=0.7)

# 4. Hőmérséklet-ingadozás mélység szerint
ax4 = axes[1, 1]
temp_range = []
temp_mean = []
for depth in result.depths:
    temps = result.at_depth(depth)
    temp_range.append(temps.max() - temps.min())
    temp_mean.append(temps.mean())

ax4.barh(result.depths, temp_range, height=15, color='coral', alpha=0.7, label='Ingadozás')
ax4.plot(temp_mean, result.depths, 'b-o', linewidth=2, markersize=5, label='Átlag')
ax4.set_xlabel('Hőmérséklet [°C]', fontsize=11)
ax4.set_ylabel('Mélység [mm]', fontsize=11)
ax4.set_title('Hőmérséklet-ingadozás és átlag', fontsize=12, fontweight='bold')
ax4.legend(loc='lower right')
ax4.grid(True, alpha=0.3, axis='x')
ax4.invert_yaxis()

plt.suptitle('Pályaszerkezet hőmérséklet-szimuláció (24 óra)',
             fontsize=14, fontweight='bold', y=1.02)
plt.tight_layout()
plt.savefig('thermal_simulation.png', dpi=300, bbox_inches='tight')
plt.show()

print("\nÁbra mentve: thermal_simulation.png")

# =============================================================================
# Statisztikák
# =============================================================================

print("\n" + "=" * 60)
print("Összefoglaló statisztikák")
print("=" * 60)

print(f"\n{'Mélység':>10} {'Min':>10} {'Max':>10} {'Átlag':>10} {'Ingadozás':>10}")
print("-" * 55)

for depth in [0, 40, 120, 300, 620]:
    temps = result.at_depth(depth)
    print(f"{depth:>10} {temps.min():>10.1f} {temps.max():>10.1f} "
          f"{temps.mean():>10.1f} {temps.max()-temps.min():>10.1f}")

print(f"\nFelszíni hőmérséklet: {result.surface_temps.min():.1f} - {result.surface_temps.max():.1f} °C")
print(f"Aszfalt alj (120mm) késés: ~{2-3} óra a felszínhez képest")
