# OpenPave Python

Python bindings and modern build support for the OpenPave pavement engineering calculation engines.

This repository packages the original OpenPave C++ source code with a Python interface for layered elastic pavement analysis, backcalculation, heat transfer, and experimental FEM3D workflows.

## Attribution

The original OpenPave C++ calculation engines were developed by Jeremy Lea / OpenPave.org and are available from the upstream repository:

https://github.com/openpave/src

The original C++ source files retain their copyright, license headers, and attribution notices. This repository does not claim authorship of the original OpenPave engine.

Additional work in this repository by Péter Primusz:

- Modern CMake build support for Windows and macOS.
- Python `ctypes` wrapper around the native OpenPave C API.
- High-level Python API for pavement structures, loads, results, and convenience calculations.
- Native library loading improvements for Windows and macOS.
- Heat-transfer wrapper validation and examples.
- Packaging, examples, smoke tests, and GitHub CI preparation.

## License

OpenPave source code is distributed under the Academic Development and Distribution License (ADDL) Version 1.0.

See [LICENSE](LICENSE) and [NOTICE](NOTICE).

The license requires that notices and attribution for the Initial Developer and Contributors are preserved. If you distribute binaries or modified source, review the license obligations carefully, especially the source availability and academic publication clauses.

## Features

- Layered elastic pavement response calculations.
- Backcalculation from measured deflection data.
- Named Python result access instead of raw 27-column arrays.
- Fluent high-level `Pavement` API.
- Low-level C API wrappers for compatibility.
- Native heat-transfer wrapper using OpenPave `FEMthermal`.
- Experimental FEM3D C API wrapper.
- Windows and macOS native build instructions.
- GitHub Actions smoke test workflow.

## Repository Layout

```text
openpave/
  __init__.py
  pavement.py          High-level pavement model API
  layered_elastic.py   Low-level layered elastic wrapper
  heat_transfer.py     Native OpenPave heat-transfer wrapper
  thermal.py           Pure Python thermal convenience model
  fem3d.py             FEM3D wrapper
  result.py            Named result access
  core.py              Layer, Load, ThermalLayer data classes

csrc/
  include/             Original OpenPave headers
  src/                 Original OpenPave C++ implementation
  libop/               C wrapper API used by Python
  fem3d/               FEM3D implementation and C API
  CMakeLists.txt       Modern CMake build

examples/              Runnable Python examples
tests/                 Python smoke tests
BUILD.md               Native build guide
```

## Installation

For development:

```bash
python -m pip install -e ".[dev]"
```

The Python package expects the native OpenPave library to be available inside the `openpave/` package directory:

- Windows: `openpave/libop64.dll`
- macOS: `openpave/libop.dylib`
- Linux: `openpave/libop.so`

Native binaries are intentionally ignored by git. Build them locally using [BUILD.md](BUILD.md).

## Native Build

### Windows with CMake / MSVC

```powershell
cmake -S csrc -B csrc\build-win64
cmake --build csrc\build-win64 --config Release --parallel

Copy-Item csrc\build-win64\Release\libop64.dll openpave\libop64.dll -Force
Copy-Item csrc\build-win64\Release\fem3d.dll openpave\fem3d.dll -Force
```

### macOS with CMake

```bash
cmake -S csrc -B csrc/build-macos -DCMAKE_BUILD_TYPE=Release
cmake --build csrc/build-macos --config Release

cp csrc/build-macos/libop.dylib openpave/libop.dylib
cp csrc/build-macos/libfem3d.dylib openpave/libfem3d.dylib
```

For universal macOS binaries and MinGW notes, see [BUILD.md](BUILD.md).

## Quick Start

```python
import numpy as np
from openpave import Pavement, Layer, Load

pavement = Pavement(
    layers=[
        Layer(thickness=150, modulus=5000, poisson=0.35, name="Asphalt"),
        Layer(thickness=250, modulus=1000, poisson=0.45, name="Base"),
        Layer(modulus=50, poisson=0.45, name="Subgrade"),
    ],
    loads=[Load(pressure=0.71, radius=150)],
)

result = pavement.calculate(x=np.linspace(0, 1800, 100))

print(result.dz)
print(result.stress_xx)
```

## One-Line Deflection Basin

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

## Backcalculation

```python
from openpave import Pavement, Layer, Load

result = Pavement.backcalc(
    layers=[
        Layer(thickness=40, modulus=3000, poisson=0.45),
        Layer(thickness=143, modulus=500, poisson=0.35),
        Layer(thickness=272, modulus=200, poisson=0.35),
        Layer(modulus=50, poisson=0.35),
    ],
    load=Load(pressure=0.9999, radius=150),
    measured=[
        (0, 0.2939),
        (203, 0.1831),
        (305, 0.1631),
    ],
)

print(result.moduli)
print(result.success)
```

## Native Heat Transfer

`openpave.heat_transfer.HeatTransfer` calls the original C++ `FEMthermal` implementation through the `OP_HT_*` C API.

Required inputs:

- finite layer thicknesses,
- layer thermal diffusivities,
- nodal depths,
- initial nodal temperatures,
- a top surface temperature time series,
- a bottom boundary temperature.

Layer boundaries must be represented by nodes, and interpolation depths must be sorted.

Run the example:

```bash
python examples/heat_transfer_native.py
```

It writes:

```text
examples/heat_transfer_native.png
```

## Result Columns

The native layered elastic API returns 27 values per calculation point. The high-level wrapper exposes named properties:

| Property | Meaning |
| --- | --- |
| `dz`, `deflection_z` | vertical deflection |
| `dx`, `deflection_x` | x deflection |
| `dy`, `deflection_y` | y deflection |
| `stress_xx`, `stress_yy`, `stress_zz` | normal stresses |
| `stress_xy`, `stress_xz`, `stress_yz` | shear stresses |
| `strain_xx`, `strain_yy`, `strain_zz` | normal strains |
| `strain_xy`, `strain_xz`, `strain_yz` | shear strains |
| `principal_stress_1`, `principal_stress_2`, `principal_stress_3` | principal stresses |
| `principal_strain_1`, `principal_strain_2`, `principal_strain_3` | principal strains |

## Testing

```bash
python -m pytest -q
python -m compileall -q openpave examples tests
```

## Releases

GitHub releases are produced by the `Release` workflow.

Create and push a tag:

```bash
git tag v1.1.0
git push origin v1.1.0
```

The workflow builds and publishes:

- `openpave-<version>-windows-x64.zip`
- `openpave-<version>-macos-universal2.zip`

Each ZIP includes the Python package, native libraries for that platform,
examples, tests, C++ source code, `LICENSE`, and `NOTICE`.

## GitHub Upload Checklist

Before pushing a public repository:

- Keep original C++ license headers intact.
- Include [LICENSE](LICENSE) and [NOTICE](NOTICE).
- Do not commit local native build outputs.
- Do not commit `__pycache__`, `.egg-info`, or CMake build directories.
- Build native binaries locally before running examples.
- Run the smoke tests.

## Upstream

Original OpenPave source repository:

https://github.com/openpave/src
