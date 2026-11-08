"""Reproduce the extended BISAR benchmark, or regenerate its reference data.

Run ``python -m examples.bisar_extended`` with OpenPave installed. To regenerate
the checked-in references, install pyBISAR 2.0.2 and add ``--generate``.
Forces are in N, geometry and displacements in mm, stresses in MPa.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from openpave import Layer, Load, Pavement


REFERENCE = Path(__file__).resolve().parent / "bisar_extended_reference.json"

# Layers: thickness, modulus, Poisson ratio; zero thickness is a half-space.
# Positions: x, y, depth, zero-based layer. The first interface is sampled
# on both sides so that discontinuous horizontal displacement is exercised.
MODELS = {
    "two_layer": {
        "layers": [[180, 3000, .35], [0, 100, .40]],
        "points": [[0, 0, 1, 0], [75, 0, 180, 0], [75, 0, 180, 1], [250, 0, 350, 1]],
        "loads": [[25000, 100, 0, 0]],
        "compliances": [[0], [50], [1000]],
    },
    "three_layer": {
        "layers": [[90, 6500, .30], [220, 450, .38], [0, 75, .45]],
        "points": [[0, 0, 1, 0], [80, 0, 90, 0], [80, 0, 90, 1], [0, 0, 309, 1], [220, 0, 450, 2]],
        "loads": [[50000, 175, 0, 0]],
        "compliances": [[0, 0], [10, 250], [1000, 1000]],
    },
    "four_layer_twin": {
        "layers": [[120, 4200, .35], [160, 1400, .32], [280, 250, .40], [0, 60, .45]],
        "points": [[0, 0, 1, 0], [80, 0, 120, 0], [80, 0, 120, 1], [0, 0, 279, 1], [160, 0, 559, 2], [0, 0, 700, 3]],
        "loads": [[30000, 125, -180, 0], [30000, 125, 180, 0]],
        "compliances": [[0, 0, 0], [100, 0, 500], [1000, 1000, 1000]],
    },
}


def openpave_result(model, compliance):
    layers = [Layer(h, e, v, 1 / (1 + 25.4 * k * (1 + v) / e))
              for (h, e, v), k in zip(model["layers"][:-1], compliance)]
    layers.append(Layer(*model["layers"][-1]))
    loads = [Load(force=force, radius=radius, x=x, y=y)
             for force, radius, x, y in model["loads"]]
    result = Pavement(layers=layers, loads=loads).calculate(
        points=[p[:3] for p in model["points"]],
        layer_indices=[p[3] for p in model["points"]])
    return {field: getattr(result, field) for field in ("dz", "dx", "szz", "stress_xz")}


def generate():
    import pybisar
    if pybisar.__version__ != "2.0.2":
        raise RuntimeError("Reference generation requires pyBISAR 2.0.2")
    references = {}
    for name, model in MODELS.items():
        references[name] = []
        for compliance in model["compliances"]:
            solver = pybisar.BISAR(units="SI")
            for (h, e, v), k in zip(model["layers"][:-1], compliance):
                solver.add_layer(e, v, h, interface_k=k)
            _, e, v = model["layers"][-1]
            solver.add_layer(e, v)
            for force, radius, x, y in model["loads"]:
                solver.add_load(force / 1000, radius, x=x, y=y)
            for x, y, z, layer in model["points"]:
                solver.add_position(layer + 1, x, y, z)
            result = solver.analyze()
            references[name].append({"dz": result.displacements.z.tolist(),
                                     "dx": result.displacements.x.tolist(),
                                     "szz": result.stresses.zz.tolist(),
                                     "stress_xz": result.stresses.xz.tolist()})
    REFERENCE.write_text(json.dumps(references, indent=2) + "\n", encoding="utf-8")


def compare():
    references = json.loads(REFERENCE.read_text(encoding="utf-8"))
    for name, model in MODELS.items():
        for compliance, reference in zip(model["compliances"], references[name], strict=True):
            actual = openpave_result(model, compliance)
            errors = {field: float(np.max(np.abs(actual[field] - values)))
                      for field, values in reference.items()}
            print(f"{name:16} k={str(compliance):18} max abs errors {errors}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generate", action="store_true", help="regenerate the pyBISAR reference file")
    if parser.parse_args().generate:
        generate()
    compare()
