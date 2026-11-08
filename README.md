# OpenPave Python 2.0

Python API and cross-platform builds for the OpenPave pavement engineering
engines. The package contains the original C++ layered-elastic,
backcalculation, heat-transfer, and experimental FEM3D code, plus a compact
Python interface for point calculations and two-dimensional result fields.

> **OpenPave 2.0 fixes layer-interface bonding.** Every interface between two
> pavement layers can now have its own bond factor from `0.0` to `1.0`.
> Multiple imperfect interfaces can be used in the same structure without the
> NaN/singular results produced by the previous recursive implementation.

![Twin-wheel longitudinal strain section with three independently bonded interfaces](docs/interface_bonding_strain.png)

## Capabilities

| Area | Available functionality |
| --- | --- |
| Layered elastic analysis | Multiple homogeneous isotropic layers, circular normal loads, multiple wheels, arbitrary evaluation points |
| Interface bonding | Independent `0.0 ... 1.0` bond factor below every finite layer, including several imperfect interfaces at once |
| Results | 3D displacement, six stress and strain components, principal stresses/strains, principal shear values, native 27-column result matrix |
| Two-dimensional fields | XY maps at a fixed depth and X-depth sections for deflection, displacement, stress, strain, and principal values |
| Units | SI (`MPa`, `mm`, `kN`) and imperial (`psi`, `in`, `lb`) facade |
| Solvers | Default, fast, quick, Boussinesq/Odemark MET, numerical MET, and exact/reference methods |
| Backcalculation | Layer modulus backcalculation from a measured deflection basin |
| Thermal analysis | Native C++ `FEMthermal` wrapper and a separate Python convenience simulation |
| FEM3D | Experimental native FEM3D model, mesh access, and element evaluation |
| Visualization | Optional Matplotlib layer kept separate from the numerical API |
| Platforms | Windows x64, macOS universal2 (Intel and Apple Silicon), and Linux x86_64 release packages |

The recommended API is `openpave.OpenPave`. The earlier `Pavement` API and
the low-level `LayeredElastic` wrapper remain available for advanced use.

## Installation

Python 3.10 or newer and NumPy are required. Download the appropriate ZIP
from the [latest GitHub release](https://github.com/primuszp/openpave/releases/latest),
extract it, and install from the extracted directory:

```bash
python -m pip install .
```

For plotting or development:

```bash
python -m pip install ".[plot]"
python -m pip install -e ".[dev]"
```

Each platform package contains its matching native libraries:

- Windows x64: `libop64.dll` and `fem3d.dll`
- macOS Intel/ARM: universal `libop.dylib` and `libfem3d.dylib`
- Linux x86_64: `libop.so` and `libfem3d.so`

Source builds are documented in [BUILD.md](BUILD.md).

## Layer-interface bonding

`interface_bond` describes the interface **below the layer on which it is
specified**:

```text
Layer 1, interface_bond=0.80
---------------------------  interface 1: 0.80
Layer 2, interface_bond=0.50
---------------------------  interface 2: 0.50
Layer 3, interface_bond=0.20
---------------------------  interface 3: 0.20
Layer 4, half-space
```

- `1.0`: fully bonded interface
- values between `0.0` and `1.0`: partial shear transfer
- `0.0`: numerically stable frictionless limiting state

The last layer is a half-space (`thickness=None`) and has no interface below
it, so its bond factor must remain `1.0`.

Before 2.0, the transfer-matrix path became singular when more than one
interface permitted slip. The corrected C++ solver assembles and solves the
coupled interface equations together. Regression tests vary all interfaces
separately and simultaneously, cover the full bond range, and check that
responses remain finite and physically monotonic.

### BISAR comparison

For equivalent interface compliances, the maximum relative difference from
the recorded BISAR results is approximately `0.12%` across the original and
extended vertical-displacement benchmarks. BISAR and OpenPave use different interface parameterizations;
the conversion and the benchmark's limitations are described in
[docs/interface-bonding-validation.md](docs/interface-bonding-validation.md).
The reproducible comparisons are in [examples/compare_bisar.py](examples/compare_bisar.py)
and [examples/bisar_extended.py](examples/bisar_extended.py).

## SI point calculation

In SI mode, inputs use MPa, mm, and kN. Stress output is MPa, displacement and
deflection are mm, and strain is dimensionless.

```python
from openpave import OpenPave

model = (
    OpenPave("SI")
    .add_layer(5000, 0.35, 100, interface_bond=0.80, name="Asphalt")
    .add_layer(1000, 0.35, 150, interface_bond=0.50, name="Base")
    .add_layer(300, 0.40, 250, interface_bond=0.20, name="Subbase")
    .add_layer(80, 0.45, name="Subgrade")
    .add_load(40, 150, x=0, y=0)  # 40 kN, 150 mm contact radius
    .add_position(1, 0, 0, 99)    # one-based layer index
    .add_position(2, 0, 0, 249)
    .add_position(3, 0, 0, 499)
)

result = model.analyze()

print(result.deflections)              # vertical deflection [mm]
print(result.displacements.z)          # z displacement [mm]
print(result.stresses.zz)              # normal stress [MPa]
print(result.strains.xx)                # dimensionless strain
print(result.principal_stresses.one)   # OpenPave principal result [MPa]
```

Evaluation layers are one-based. At an exact interface, use
`model.layer_at_depth(depth, boundary="upper")` or `boundary="lower"` to
select the intended side. Explicit positions are validated against their
layer and depth.

## Imperial point calculation

Imperial inputs use psi, inches, and pounds. Stress output is psi,
displacement is inches, and vertical deflection is also provided in mils.

```python
from openpave import OpenPave

model = (
    OpenPave("imperial")
    .add_layer(725_189, 0.35, 4.0, interface_bond=0.75, name="Asphalt")
    .add_layer(145_038, 0.40, 8.0, interface_bond=0.40, name="Base")
    .add_layer(11_603, 0.45, name="Subgrade")
    .add_load(9_000, 5.9)  # lb, in
    .add_position(1, 0, 0, 3.9)
)

result = model.analyze()
print(result.deflections, result.units.deflections)  # mils
print(result.stresses.zz, result.units.stresses)     # psi
```

A load may alternatively be defined from pressure and radius:

```python
model.add_load(pressure=100, radius=6.0)  # imperial: psi and in
```

## Twin-wheel X-depth strain section

`Grid2D` only describes sampling coordinates; calculation and plotting remain
separate. This makes field results usable without Matplotlib.

```python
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

grid = Grid2D.xz(
    x=np.linspace(-900, 900, 181),
    depth=np.linspace(0, 900, 151),
    y=0,
)
fields = model.analyze_grid(grid)

print(fields.stress.zz.values.shape)
print(fields.strain.xx.values.shape)
print(fields.displacement.z.values.shape)

ax = plot_field(fields.strain.xx, model=model)
ax.figure.savefig("interface_strain_xx.png", dpi=180)
```

For an XY map at a fixed depth:

```python
grid = Grid2D.xy(
    x=np.linspace(-600, 600, 121),
    y=np.linspace(-600, 600, 121),
    depth=99,
)
fields = model.analyze_grid(grid, boundary="upper")
plot_field(fields.deflection)
```

The X-depth plot can annotate contact areas, load axes, layer boundaries,
layer names, and interface bond values. `openpave.plotting` is optional and
does not affect solver results.

## Result structure

The compact API returns immutable NumPy arrays grouped by physical quantity:

| Access | Components |
| --- | --- |
| `result.deflections` | vertical deflection |
| `result.displacements` | `x`, `y`, `z` |
| `result.stresses` | `xx`, `yy`, `zz`, `xy`, `xz`, `yz` |
| `result.strains` | `xx`, `yy`, `zz`, `xy`, `xz`, `yz` |
| `result.principal_stresses` | `one`, `two`, `three`, `shear_one`, `shear_two`, `shear_three` |
| `result.principal_strains` | `one`, `two`, `three`, `shear_one`, `shear_two`, `shear_three` |
| `result.points` | evaluated `x`, `y`, `depth` coordinates |
| `result.raw` | native 27-column OpenPave matrix; engine units are MPa and mm |

`result.to_dataframe()` is available when pandas is installed. A `FieldResults`
object exposes the same families as `deflection`, `displacement`, `stress`,
`strain`, `principal_stress`, and `principal_strain` two-dimensional fields.

## Solver selection

```python
from openpave import LEMethod, LEOpt

result = model.analyze(method=LEMethod.EXACT)
fields = model.analyze_grid(
    grid,
    method=LEMethod.FAST,
    options=LEOpt.VERTICAL_DEFLECTION_ONLY,
)
```

Available methods are `DEFAULT`, `FAST`, `QUICK`, `BOUSSINESQ_MET`,
`NUMERICAL_MET`, and `EXACT`. Method choice affects speed and approximation;
`DEFAULT` is the normal full-response choice. When
`VERTICAL_DEFLECTION_ONLY` is selected, only the vertical-deflection output
should be consumed; other result components are not calculated as a full
response.

## Classic `Pavement` API

The classic API uses native engine units directly: MPa, mm, and N.

```python
import numpy as np
from openpave import Layer, Load, Pavement

pavement = Pavement(
    layers=[
        Layer(thickness=100, modulus=5000, poisson=0.35, slip=0.8),
        Layer(thickness=150, modulus=1000, poisson=0.35, slip=0.5),
        Layer(thickness=250, modulus=300, poisson=0.40, slip=0.2),
        Layer(modulus=80, poisson=0.45),
    ],
    loads=[Load(force=40_000, radius=150)],
)

result = pavement.calculate(x=np.linspace(0, 1800, 100))
print(result.dz)
print(result.stress_xx)
```

Here `Layer.slip`, like `interface_bond`, belongs to the interface below that
layer. The low-level `LayeredElastic` class additionally exposes grouped
loads/results and the C API lifecycle.

## One-line helpers

```python
import numpy as np
from openpave import deflection_basin

dz = deflection_basin(
    layers=[(150, 5000, 0.35), (250, 1000, 0.45), (0, 50, 0.45)],
    pressure=0.71,
    radius=150,
    x=np.linspace(0, 1800, 100),
)
```

The package also exports `surface_deflection`, `bottom_strain`, and
`quick_calc` convenience functions.

## Backcalculation

```python
from openpave import Layer, Load, Pavement

result = Pavement.backcalc(
    layers=[
        Layer(thickness=40, modulus=3000, poisson=0.45),
        Layer(thickness=143, modulus=500, poisson=0.35),
        Layer(thickness=272, modulus=200, poisson=0.35),
        Layer(modulus=50, poisson=0.35),
    ],
    load=Load(pressure=0.9999, radius=150),
    measured=[(0, 0.2939), (203, 0.1831), (305, 0.1631)],
)

print(result.moduli)
print(result.converged, result.rmse, result.fit_acceptable, result.success)
```

`status` and `converged` report the native optimizer's stopping condition;
they do not by themselves establish a good fit. `rmse` and
`calculated_deflections` describe the forward-calculated deflection basin.
`success` requires both convergence and `rmse <= max_rmse`. By default the
limit is `precision + 0.05 * RMS(measured deflections)` in mm; pass
`max_rmse` explicitly to use an appropriate project-specific limit. This
criterion does not guarantee unique or physically plausible moduli. The
lower-level `LayeredElastic.backcalc` continues to return the native status.

## Thermal and FEM3D APIs

`HeatTransfer` calls the original native C++ `FEMthermal` engine. Inputs are
finite layer thicknesses, thermal diffusivities, nodal depths, initial nodal
temperatures, a top-surface temperature history, and a bottom boundary
temperature. Layer boundaries must coincide with element boundaries, and
nodes within each higher-order element must be equally spaced. Interpolation
depths must be sorted. See
[examples/heat_transfer_native.py](examples/heat_transfer_native.py).

`ThermalSimulation` is a separate higher-level Python convenience model. It
uses backward Euler time integration and is not the same implementation as the
native C++ thermal solver. A time step that does not divide the duration leaves
a shorter final step. An array of surface temperatures must contain one value
for each output time, including the initial and final times; the boundary
temperatures apply at the initial time as well. Backward Euler is monotone but
large time steps reduce transient accuracy.

`Fem3DModel` provides the experimental native FEM3D workflow: layer and load
setup, mesh and solver parameters, solve, node extraction, element count, and
element evaluation. It should be treated as experimental rather than as a
replacement for the layered-elastic production path. See
[examples/fem3d_model.py](examples/fem3d_model.py).

## Scope and current limitations

- Layered-elastic loads are vertical, uniformly distributed circular contact
  loads. Horizontal/tangential wheel forces are not exposed by the current
  OpenPave layered-elastic C API.
- Materials are homogeneous, isotropic, and linear elastic within each layer.
- The final structural layer must be an elastic half-space.
- `interface_bond` is an OpenPave model parameter, not a universal physical
  interface stiffness and not numerically interchangeable with BISAR's
  interface parameter.
- The compact facade accepts normal loads; grouped-load response separation
  remains available through `LayeredElastic`.
- FEM3D is experimental.

## Testing

```bash
python -m pytest -q
python -m compileall -q openpave examples tests
python examples/compare_bisar.py
```

The automated matrix builds and tests Windows, macOS, and Linux with Python
3.10 and 3.12. Release builds additionally test the platform-native binaries
before publishing their ZIP archives.

## Repository layout

```text
openpave/
  api.py               Compact API, named results, unit conversion
  fields.py            Grid2D and two-dimensional result fields
  plotting.py          Optional Matplotlib visualization
  pavement.py          Classic high-level structural API
  layered_elastic.py   Low-level native layered-elastic wrapper
  heat_transfer.py     Native OpenPave FEMthermal wrapper
  thermal.py           Separate Python thermal convenience model
  fem3d.py             Experimental FEM3D wrapper

csrc/                  Original and modified C++ sources plus C wrappers
examples/              Runnable examples
tests/                 Regression and smoke tests
BUILD.md               Native build instructions
```

## Attribution and license

The original OpenPave C++ engines were developed by Jeremy Lea / OpenPave.org
and are available from the [upstream repository](https://github.com/openpave/src).
Original source files retain their copyright and license headers. This fork
does not claim authorship of the original engine.

OpenPave is distributed under the Academic Development and Distribution
License (ADDL) Version 1.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
Preserve the required notices and review the source-availability and academic
publication clauses before redistributing modified source or binaries.

## Release

[OpenPave Python v2.0.0](https://github.com/primuszp/openpave/releases/tag/v2.0.0)
provides:

- `openpave-v2.0.0-windows-x64.zip`
- `openpave-v2.0.0-macos-universal2.zip`
- `openpave-v2.0.0-linux-x86_64.zip`
