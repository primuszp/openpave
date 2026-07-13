"""Optional Matplotlib visualization layer for two-dimensional fields."""

from __future__ import annotations

import numpy as np

from .api import OpenPave
from .fields import Field2D


def _matplotlib():
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        raise ImportError("matplotlib is required; install openpave[plot]") from None
    return plt


def plot_field(
    field: Field2D,
    *,
    model: OpenPave | None = None,
    ax=None,
    levels: int = 31,
    cmap: str = "RdBu_r",
    show_loads: bool = True,
    show_interfaces: bool = True,
    colorbar: bool = True,
):
    """Plot an XY or X-depth result field, with optional model annotations."""
    plt = _matplotlib()
    if ax is None:
        _, ax = plt.subplots(figsize=(9, 5.5), constrained_layout=True)
    grid = field.grid
    horizontal = grid.x
    vertical = grid.y if grid.plane == "xy" else grid.depth
    contour = ax.contourf(horizontal, vertical, field.values, levels=levels, cmap=cmap)
    if colorbar:
        ax.figure.colorbar(contour, ax=ax, label=field.label, pad=0.02)

    if model is not None and grid.plane == "xz":
        xmax = float(np.nanmax(grid.x))
        xmin = float(np.nanmin(grid.x))
        span = max(xmax - xmin, 1.0)
        if show_interfaces:
            bottom = 0.0
            for index, layer in enumerate(model.layers[:-1], 1):
                bottom += float(layer.thickness)
                ax.axhline(bottom, color="0.15", linewidth=0.8, alpha=0.8)
                label = layer.name or f"layer {index}"
                ax.text(
                    xmin + 0.015 * span,
                    bottom,
                    f"{label} / bond={layer.interface_bond:g}",
                    va="bottom",
                    ha="left",
                    fontsize=8,
                    color="0.1",
                    bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.72, "pad": 1.5},
                    clip_on=True,
                )
        if show_loads:
            for load in model.loads:
                x = float(load.x)
                radius = float(load.radius)
                ax.plot([x-radius, x+radius], [0, 0], color="black", linewidth=3, solid_capstyle="butt")
                ax.annotate(
                    "",
                    xy=(x, 0),
                    xytext=(x, -0.10 * max(float(np.nanmax(grid.depth)), 1.0)),
                    arrowprops={"arrowstyle": "-|>", "color": "black", "lw": 1.2},
                    annotation_clip=False,
                )
        ax.invert_yaxis()
        ax.set_ylabel(f"depth [{field.coordinate_unit}]")
    else:
        ax.set_ylabel(f"y [{field.coordinate_unit}]")
        ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel(f"x [{field.coordinate_unit}]")
    ax.set_title(field.label)
    return ax


__all__ = ["plot_field"]
