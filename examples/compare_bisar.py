"""Compare equivalent interface compliances with recorded pyBISAR 2.0.2 results.

Run from the repository root: python -m examples.compare_bisar
BISAR uses reduced compliance in its internal inch units. OpenPave uses a
bond factor and MPa/mm units, so equivalent inputs depend on each layer's E, v.
"""

import numpy as np

from openpave import Layer, Load, Pavement

LAYERS = [(100, 5000, 0.35), (150, 1000, 0.35), (250, 300, 0.40)]
CASES = {
    "bonded": ([0, 0, 0], [0.34427923, 0.30986068, 0.25391734]),
    "top k=1000": ([1000, 0, 0], [0.42865264, 0.40535447, 0.32733732]),
    "middle k=1000": ([0, 1000, 0], [0.41580528, 0.37559545, 0.34109318]),
    "bottom k=1000": ([0, 0, 1000], [0.37215096, 0.33718613, 0.27568000]),
    "all k=1": ([1, 1, 1], [0.34610125, 0.31174340, 0.25566235]),
    "all k=10": ([10, 10, 10], [0.36078860, 0.32687560, 0.26979285]),
    "all k=100": ([100, 100, 100], [0.43697298, 0.40502060, 0.34421650]),
    "all k=1000": ([1000, 1000, 1000], [0.53679720, 0.50797280, 0.44336477]),
}


def calculate(compliances):
    layers = [Layer(h, e, v, 1 / (1 + 25.4 * k * (1 + v) / e))
              for (h, e, v), k in zip(LAYERS, compliances)]
    layers.append(Layer(0, 80, 0.45))
    pavement = Pavement(layers=layers, loads=[Load(force=40000, radius=150)])
    return pavement.calculate(points=[(0, 0, z) for z in (99, 249, 499)],
                              layer_indices=[0, 1, 2]).dz


if __name__ == "__main__":
    for label, (compliances, reference) in CASES.items():
        result = calculate(compliances)
        difference = 100 * (result / np.array(reference) - 1)
        print(f"{label:16s} OpenPave [mm] {result}  difference [%] {difference}")
