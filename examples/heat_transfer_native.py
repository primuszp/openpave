#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Native OpenPave heat-transfer example.

This example uses openpave.heat_transfer.HeatTransfer, which calls the C++
FEMthermal implementation through the OP_HT_* C API.
"""

from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from openpave.heat_transfer import HeatTransfer


OUT_DIR = Path(__file__).resolve().parent
PLOT_PATH = OUT_DIR / "heat_transfer_native.png"


def main():
    # Layer stack in mm. Unlike the mechanical model, thermal layers must all
    # have positive finite thickness.
    layer_names = ["Asphalt", "Base", "Subgrade"]
    layer_thicknesses = [120.0, 250.0, 1000.0]

    # Thermal diffusivity. Units must be consistent with node depths and
    # time_step. Here depths are mm and time_step is seconds, so this is mm2/s.
    layer_diffusivities = [0.80, 0.45, 0.25]

    # bandwidth=1 means linear 1D FEM elements. Layer boundaries must be nodes,
    # so the cumulative depths 120, 370 and 1370 are included.
    node_depths = [
        0.0,
        60.0,
        120.0,
        245.0,
        370.0,
        620.0,
        870.0,
        1120.0,
        1370.0,
    ]
    initial_temperatures = [18.0, 18.0, 17.0, 16.0, 15.0, 14.0, 13.0, 12.5, 12.0]

    hours = np.arange(0, 49, 1, dtype=float)
    # A simple two-day pavement surface temperature cycle:
    # minimum around 06:00, maximum around 14:00.
    surface_temperatures = 27.0 + 17.0 * np.cos((hours - 14.0) * np.pi / 12.0)
    bottom_temperature = 12.0

    output_depths = np.array([0.0, 40.0, 120.0, 250.0, 370.0, 700.0, 1370.0])
    temperature_history = []

    with HeatTransfer(
        num_layers=len(layer_thicknesses),
        layer_thicknesses=layer_thicknesses,
        layer_diffusivities=layer_diffusivities,
        num_nodes=len(node_depths),
        node_depths=node_depths,
        node_temperatures=initial_temperatures,
        bandwidth=1,
        time_step=3600.0,
    ) as model:
        temperature_history.append(model.interpolate(output_depths))

        for surface_temp in surface_temperatures[1:]:
            model.step([surface_temp], bottom_temperature=bottom_temperature)
            temperature_history.append(model.interpolate(output_depths))

    temperature_history = np.asarray(temperature_history)

    print("Native HeatTransfer example")
    print("=" * 60)
    print("Layers:")
    for name, thickness, diffusivity in zip(layer_names, layer_thicknesses, layer_diffusivities):
        print(f"  {name:8s}: h={thickness:7.1f} mm, diffusivity={diffusivity:.3f} mm2/s")

    print("\nTemperatures at selected depths")
    print("hour | surface | " + " | ".join(f"{d:>7.0f}mm" for d in output_depths))
    print("-" * 86)
    for idx, hour in enumerate(hours):
        if hour % 6 == 0:
            values = " | ".join(f"{v:7.2f}" for v in temperature_history[idx])
            print(f"{hour:4.0f} | {surface_temperatures[idx]:7.2f} | {values}")

    fig, axes = plt.subplots(1, 2, figsize=(12, 5), constrained_layout=True)

    ax = axes[0]
    ax.plot(hours, surface_temperatures, color="black", linestyle="--", linewidth=2, label="surface boundary")
    for depth_index, depth in enumerate(output_depths):
        ax.plot(hours, temperature_history[:, depth_index], linewidth=1.6, label=f"{depth:.0f} mm")
    ax.set_title("Temperature history")
    ax.set_xlabel("Time [hour]")
    ax.set_ylabel("Temperature [deg C]")
    ax.set_xlim(hours[0], hours[-1])
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8, ncols=2)

    ax = axes[1]
    for hour in [0, 6, 12, 18, 24, 36, 48]:
        idx = int(np.where(hours == hour)[0][0])
        ax.plot(temperature_history[idx], output_depths, linewidth=1.6, label=f"{hour:02.0f}:00")
    ax.set_title("Temperature profiles")
    ax.set_xlabel("Temperature [deg C]")
    ax.set_ylabel("Depth [mm]")
    ax.invert_yaxis()
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)

    fig.suptitle("OpenPave native HeatTransfer wrapper")
    fig.savefig(PLOT_PATH, dpi=180)
    print(f"\nPlot saved to: {PLOT_PATH}")


if __name__ == "__main__":
    main()

