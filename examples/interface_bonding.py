"""Multiple imperfect interfaces and an annotated strain section."""

import numpy as np

from openpave import Grid2D, OpenPave
from openpave.plotting import plot_field


model = (
    OpenPave("SI")
    .add_layer(5000, 0.35, 100, interface_bond=0.80, name="Asphalt")
    .add_layer(1000, 0.35, 150, interface_bond=0.50, name="Base")
    .add_layer(300, 0.40, 250, interface_bond=0.20, name="Subbase")
    .add_layer(80, 0.45, name="Subgrade")
    .add_load(40, 150, x=-165)
    .add_load(40, 150, x=165)
)

grid = Grid2D.xz(np.linspace(-900, 900, 181), np.linspace(0, 900, 151))
fields = model.analyze_grid(grid)
ax = plot_field(fields.strain.xx, model=model)
ax.figure.savefig("openpave_interface_strain.png", dpi=180)
