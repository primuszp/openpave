"""Reproduce the OpenPave/BISAR interface endpoint benchmark.

Requires the separately distributed ``pybisar`` package only if extending
the benchmark. The checked values below were generated with pybisar 2.0.1.
"""

import numpy as np

from openpave import OpenPave


BISAR_DZ_MM = {
    "bonded": np.array([0.34427923, 0.30986068, 0.25391734]),
    "all_frictionless": np.array([0.53679720, 0.50797280, 0.44336477]),
}


def calculate(bond):
    model = (
        OpenPave()
        .add_layer(5000, 0.35, 100, interface_bond=bond)
        .add_layer(1000, 0.35, 150, interface_bond=bond)
        .add_layer(300, 0.40, 250, interface_bond=bond)
        .add_layer(80, 0.45)
        .add_load(40, 150)
        .add_position(1, 0, 0, 99)
        .add_position(2, 0, 0, 249)
        .add_position(3, 0, 0, 499)
    )
    return model.analyze().displacements.z


for label, bond in (("bonded", 1.0), ("all_frictionless", 0.0)):
    openpave = calculate(bond)
    relative = (openpave / BISAR_DZ_MM[label] - 1.0) * 100
    print(f"{label:20s} OpenPave={openpave}  difference [%]={relative}")
