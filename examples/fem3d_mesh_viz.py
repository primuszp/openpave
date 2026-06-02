#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OpenPave FEM3D példa - Háló vizualizáció

3D FEM modell hálójának megjelenítése háromszögekkel,
színezve az eredmények szerint.
"""

import numpy as np
import matplotlib
matplotlib.use('Agg')  # Non-GUI backend
import matplotlib.pyplot as plt
from matplotlib.tri import Triangulation
from mpl_toolkits.mplot3d import Axes3D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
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
        (0.0, 50.0, 0.45),  # végtelen altalaj
    ])

    # Terhelések: (x [mm], y [mm], pressure [MPa], radius [mm])
    model.set_loads([
        (0.0, 0.0, 0.71, 150.0),
    ])

    # Mesh paraméterek (eredeti működő beállítások)
    model.set_mesh_params(delta=8.0, edge=1024.0, step=4)
    model.set_solver_params(tol=1e-25)

    print("Solving FEM model...")
    model.solve()
    print("✓ Solved!")

    # Node koordináták és elmozdulások
    xyz, disp = model.get_nodes()
    ux, uy, uz = disp[:, 0], disp[:, 1], disp[:, 2]
    u_mag = np.sqrt(ux**2 + uy**2 + uz**2)

    print(f"Number of nodes: {len(xyz)}")
    print(f"Max displacement: {u_mag.max():.6f} mm")

    # Felszíni pontok (z ~ 0)
    surface_mask = np.abs(xyz[:, 2]) < 1.0  # z közel 0
    surface_xyz = xyz[surface_mask]
    surface_uz = uz[surface_mask]

    if len(surface_xyz) == 0:
        print("No surface nodes found!")
        return

    print(f"Surface nodes: {len(surface_xyz)}")

    # Delaunay háromszögelés a felszíni pontokon
    from scipy.spatial import Delaunay

    points_2d = surface_xyz[:, :2]  # csak x, y
    tri = Delaunay(points_2d)

    # 2D háló megjelenítése színezve uz szerint
    fig1, ax1 = plt.subplots(figsize=(12, 10))

    # Háromszögek színezése
    tripcolor = ax1.tripcolor(
        points_2d[:, 0], points_2d[:, 1],
        tri.simplices,
        surface_uz,
        cmap='coolwarm',
        shading='gouraud',
        edgecolors='k',
        linewidths=0.3,
        alpha=0.9
    )

    fig1.colorbar(tripcolor, ax=ax1, label='uz [mm]')
    ax1.set_title('FEM3D Felszíni Háló - Függőleges Elmozdulás', fontsize=14, fontweight='bold')
    ax1.set_xlabel('x [mm]')
    ax1.set_ylabel('y [mm]')
    ax1.set_aspect('equal', adjustable='box')
    ax1.grid(True, alpha=0.3)

    # Terhelés helye
    ax1.plot(0, 0, 'r*', markersize=15, label='Terhelés', markeredgecolor='black')
    ax1.legend()

    # 3D háló megjelenítése
    fig2 = plt.figure(figsize=(14, 10))
    ax2 = fig2.add_subplot(111, projection='3d')

    # 3D felszín színezve
    surf = ax2.plot_trisurf(
        points_2d[:, 0], points_2d[:, 1],
        surface_uz,
        triangles=tri.simplices,
        cmap='coolwarm',
        edgecolor='black',
        linewidth=0.2,
        alpha=0.8
    )

    fig2.colorbar(surf, ax=ax2, label='uz [mm]', shrink=0.5)
    ax2.set_title('FEM3D 3D Háló - Függőleges Elmozdulás', fontsize=14, fontweight='bold')
    ax2.set_xlabel('x [mm]')
    ax2.set_ylabel('y [mm]')
    ax2.set_zlabel('uz [mm]')

    # Nézőpont beállítása
    ax2.view_init(elev=25, azim=45)

    # Elemek kiértékelése (ha van elég elem)
    n_elem = model.get_element_count()
    print(f"Number of elements: {n_elem}")

    fig3 = None  # Initialize to avoid NameError

    if n_elem > 0:
        # Kiértékelés az elemek középpontjában (lokális koordináták: 0,0,0)
        local_points = np.array([[0.0, 0.0, 0.0]])

        try:
            out_xyz, out_data, out_layer = model.eval_elements(local_points)

            print(f"Evaluated {len(out_xyz)} element centers")
            print(f"Element z-coordinate range: [{out_xyz[:, 2].min():.2f}, {out_xyz[:, 2].max():.2f}]")

            # out_data shape: (n_elem, 27)
            # Stresszek: out_data[:, 0:3] = [σ_xx, σ_yy, σ_zz]
            # Nyírófeszültségek: out_data[:, 3:6] = [τ_xy, τ_xz, τ_yz]

            # Felszínhez közeli elemek (z > -20 mm)
            # Megjegyzés: Az elem középpontok a rétegek belsejében vannak,
            # ezért nem pontosan z=0, hanem a felszínhez közeli elemeket választjuk
            elem_surface_mask = out_xyz[:, 2] > -20.0
            elem_surface_xyz = out_xyz[elem_surface_mask]
            elem_surface_data = out_data[elem_surface_mask]

            print(f"Near-surface elements (z > -20mm): {len(elem_surface_xyz)} out of {len(out_xyz)}")

            if len(elem_surface_xyz) > 0:
                # Feszültségek
                sigma_zz = elem_surface_data[:, 2]  # Függőleges feszültség

                fig3, ax3 = plt.subplots(figsize=(12, 10))

                # Elem középpontok Delaunay háromszögelése
                elem_points_2d = elem_surface_xyz[:, :2]
                elem_tri = Delaunay(elem_points_2d)

                tripcolor3 = ax3.tripcolor(
                    elem_points_2d[:, 0], elem_points_2d[:, 1],
                    elem_tri.simplices,
                    sigma_zz,
                    cmap='viridis',
                    shading='gouraud',
                    edgecolors='k',
                    linewidths=0.3,
                    alpha=0.9
                )

                fig3.colorbar(tripcolor3, ax=ax3, label='σ_zz [MPa]')
                ax3.set_title('FEM3D Háló - Függőleges Feszültség (felszín közeli elemek)', fontsize=14, fontweight='bold')
                ax3.set_xlabel('x [mm]')
                ax3.set_ylabel('y [mm]')
                ax3.set_aspect('equal', adjustable='box')
                ax3.grid(True, alpha=0.3)
                ax3.plot(0, 0, 'r*', markersize=15, label='Terhelés', markeredgecolor='black')
                ax3.legend()
            else:
                print("WARNING: No near-surface elements found (all elements have z <= -20mm)")

        except Exception as e:
            print(f"ERROR: Could not evaluate elements: {e}")
            import traceback
            traceback.print_exc()

    plt.tight_layout()

    # Mentés fájlba
    print("\nSaving figures...")
    fig1.savefig('fem3d_surface_mesh_2d.png', dpi=150, bbox_inches='tight')
    print("✓ Saved: fem3d_surface_mesh_2d.png")

    fig2.savefig('fem3d_surface_mesh_3d.png', dpi=150, bbox_inches='tight')
    print("✓ Saved: fem3d_surface_mesh_3d.png")

    if fig3 is not None:
        fig3.savefig('fem3d_stress_mesh.png', dpi=150, bbox_inches='tight')
        print("✓ Saved: fem3d_stress_mesh.png")
    else:
        print("⚠ Stress mesh figure was not created (check debug output above)")

    print("\nDone! Open the PNG files to view the results.")


if __name__ == "__main__":
    main()
