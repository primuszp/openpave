#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OpenPave FEM3D példa

Egyszerű 3D FEM modell futtatása és vizualizáció (node elmozdulások).
"""

import numpy as np
import matplotlib.pyplot as plt
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from openpave import Fem3DModel


def main():
    model = Fem3DModel()

    # Rétegek: (thickness [mm], E [MPa], v)
    model.set_layers([
        (150.0, 5000.0, 0.35),
        (250.0, 1000.0, 0.45),
        (0.0,     50.0, 0.45),  # végtelen altalaj
    ])

    # Terhelések: (x [mm], y [mm], pressure [MPa], radius [mm])
    model.set_loads([
        (0.0, 0.0, 0.71, 150.0),
    ])

    # Mesh és solver paraméterek
    model.set_mesh_params(delta=8.0, edge=1024.0, step=4)
    model.set_solver_params(tol=1e-25)

    model.solve()

    # Node koordináták és elmozdulások (N x 3)
    xyz, disp = model.get_nodes()
    ux, uy, uz = disp[:, 0], disp[:, 1], disp[:, 2]
    u_mag = np.sqrt(ux**2 + uy**2 + uz**2)

    # 3D node vizualizáció
    fig = plt.figure(figsize=(10, 7))
    ax = fig.add_subplot(111, projection="3d")
    sc = ax.scatter(
        xyz[:, 0], xyz[:, 1], xyz[:, 2],
        c=u_mag, s=2, cmap="viridis"
    )
    fig.colorbar(sc, ax=ax, label="|u|")
    ax.set_title("FEM3D node elmozdulások (|u|)")
    ax.set_xlabel("x [mm]")
    ax.set_ylabel("y [mm]")
    ax.set_zlabel("z [mm]")

    # Felszíni pontok (z ~ 0)
    surface = np.isclose(xyz[:, 2], 0.0)
    if np.any(surface):
        fig2, ax2 = plt.subplots(figsize=(8, 6))
        sc2 = ax2.scatter(
            xyz[surface, 0], xyz[surface, 1],
            c=uz[surface], s=8, cmap="coolwarm"
        )
        fig2.colorbar(sc2, ax=ax2, label="uz [mm]")
        ax2.set_title("Felszíni függőleges elmozdulás (uz)")
        ax2.set_xlabel("x [mm]")
        ax2.set_ylabel("y [mm]")
        ax2.set_aspect("equal", adjustable="box")

    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    main()
