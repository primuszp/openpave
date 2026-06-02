# -*- coding: utf-8 -*-
"""
Példa a számítási módszer és opciók megadására.

Ez a példa a `LEMethod.QUICK` módszert használja, ami egy gyors,
de durvább közelítést ad. Emellett a `LEOpt.VERTICAL_DEFLECTION_ONLY`
opcióval jelezzük, hogy csak a függőleges behajlásokra van szükségünk,
ami tovább gyorsíthatja a számítást.
"""

import numpy as np
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from openpave import Pavement, Layer, Load, LEMethod, LEOpt

# Pályaszerkezet és terhelés definiálása
pave = Pavement(
    layers=[
        Layer(thickness=200, modulus=4000, poisson=0.35, name="Aszfalt"),
        Layer(modulus=80, poisson=0.45, name="Altalaj"),
    ],
    loads=[Load(pressure=0.8, radius=150)]
)

print("Pályaszerkezet felépítése:")
print(pave.summary())
print("-" * 50)


# Számítási pontok (behajlási teknő)
x_coords = np.linspace(0, 2000, 21)

# Számítás végrehajtása a QUICK módszerrel, csak behajlást kérve
print(f"Számítás futtatása a '{LEMethod.QUICK.name}' módszerrel...")
result = pave.calculate(
    x=x_coords,
    method=LEMethod.QUICK,
    options=LEOpt.VERTICAL_DEFLECTION_ONLY
)

# Az `options=LEOpt.VERTICAL_DEFLECTION_ONLY` miatt a legtöbb eredmény
# (feszültségek, alakváltozások) nulla vagy NaN lesz.
# Csak a `dz` (függőleges behajlás) értékek lesznek relevánsak.

print("\nSzámított behajlások (dz) [mm]:")
for x, dz in zip(x_coords, result.dz):
    print(f"  x = {x:6.0f} mm, dz = {dz:.4f} mm")

# Ellenőrzésképpen futtassuk a DEFAULT módszerrel is
print("-" * 50)
print(f"Számítás futtatása a '{LEMethod.DEFAULT.name}' (alapértelmezett) módszerrel...")
result_default = pave.calculate(x=x_coords) # Nincs opció, teljes számítás

print("\nÖsszehasonlítás: DEFAULT vs QUICK")
print("x (mm) | dz (default) | dz (quick)")
print("--------|--------------|-----------")
for x, dz_def, dz_qck in zip(x_coords, result_default.dz, result.dz):
    print(f"{x:6.0f} |   {dz_def:8.4f}   |  {dz_qck:8.4f}")
