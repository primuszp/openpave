# OpenPave native build

Ez a projekt a C++ `libop` natív könyvtárat használja. A Python csomag a
`openpave/` mappában található platformfüggő binárist tölti be.

## Linux CMake build

```bash
cmake -S csrc -B csrc/build-linux -DCMAKE_BUILD_TYPE=Release
cmake --build csrc/build-linux --config Release --parallel

cp csrc/build-linux/libop.so openpave/libop.so
cp csrc/build-linux/libfem3d.so openpave/libfem3d.so
python -m pip install -e ".[dev]"
python -m pytest -q
```

## macOS CMake build

### Előfeltételek

- Xcode Command Line Tools
- CMake 3.16+

Ellenőrzés:

```bash
xcode-select --install
cmake --version
```

### Univerzális bináris (Intel + Apple Silicon)

```bash
cd openpave_py
cmake -S csrc -B csrc/build-macos -DCMAKE_BUILD_TYPE=Release -DCMAKE_OSX_ARCHITECTURES="arm64;x86_64"
cmake --build csrc/build-macos --config Release

# A kész dylib bemásolása a Python csomagba
cp csrc/build-macos/libop.dylib openpave/libop.dylib
```

Ellenőrzés:

```bash
file openpave/libop.dylib
otool -L openpave/libop.dylib
```

### FEM3D (C-API) build

A FEM3D wrapper külön `libfem3d.dylib`-et ad.

```bash
cd openpave_py
cmake -S csrc -B csrc/build-macos -DCMAKE_BUILD_TYPE=Release -DCMAKE_OSX_ARCHITECTURES="arm64;x86_64"
cmake --build csrc/build-macos --target fem3d --config Release
cp csrc/build-macos/libfem3d.dylib openpave/libfem3d.dylib
```

### Külön buildek (arm64 és x86_64)

Ha nem szeretnél univerzális buildet, készíthetsz külön architektúra-specifikus binárisokat is:

```bash
cd openpave_py

cmake -S csrc -B csrc/build-arm64 -DCMAKE_BUILD_TYPE=Release -DCMAKE_OSX_ARCHITECTURES=arm64
cmake --build csrc/build-arm64 --config Release
cp csrc/build-arm64/libop.dylib openpave/libop.arm64.dylib

cmake -S csrc -B csrc/build-x86_64 -DCMAKE_BUILD_TYPE=Release -DCMAKE_OSX_ARCHITECTURES=x86_64
cmake --build csrc/build-x86_64 --config Release
cp csrc/build-x86_64/libop.dylib openpave/libop.x86_64.dylib
```

Univerzális `libop.dylib` összeállítása a két binárisból:

```bash
lipo -create \
  openpave/libop.arm64.dylib \
  openpave/libop.x86_64.dylib \
  -output openpave/libop.dylib
```

## Windows CMake build (MSVC)

### Előfeltételek

- Visual Studio 2022 vagy újabb C++ toolchain
- CMake 3.16+

Ellenőrzés:

```powershell
cmake --version
```

### libop64.dll és fem3d.dll fordítása

```powershell
cmake -S csrc -B csrc\build-win64
cmake --build csrc\build-win64 --config Release --parallel

Copy-Item csrc\build-win64\Release\libop64.dll openpave\libop64.dll -Force
Copy-Item csrc\build-win64\Release\fem3d.dll openpave\fem3d.dll -Force
```

A CMake build Windows alatt a `config-win32.h` konfigurációt használja, hogy
az OpenPave C API szimbólumai exportálódjanak. A `fem3d` DLL közvetlenül
befordítja a szükséges core OpenPave C++ forrásokat, mert MSVC alatt az
`op.dll`/`libop64.dll` nem exportálja a belső C++ osztályokat.

## Windows MinGW build

### Előfeltételek

- MSYS2 MinGW64 toolchain
- `g++`, `objdump`

Ellenőrzés PowerShellből:

```powershell
where.exe g++
where.exe mingw32-make
```

### libop64.dll fordítása

A jelenlegi Windows build CMake nélkül is fordítható a CMake forráslistájával.
A `-static` opciók miatt a MinGW runtime nem kerül külön DLL-függőségként a
Python csomag mellé.

```powershell
New-Item -ItemType Directory -Force csrc\build-win64-manual | Out-Null

g++ -std=c++17 -O2 -shared -DBUILD_DLL -DWIN32 `
  -include csrc/include/config-win32.h `
  -Icsrc/include -Icsrc/src -Icsrc/libop `
  csrc/src/linalg.cpp `
  csrc/src/numerics.cpp `
  csrc/src/statistics.cpp `
  csrc/src/thermal.cpp `
  csrc/src/pavement.cpp `
  csrc/libop/libop.cpp `
  -o csrc/build-win64-manual/libop64.dll `
  -static -static-libgcc -static-libstdc++ -luser32

Copy-Item csrc\build-win64-manual\libop64.dll openpave\libop64.dll -Force
```

Függőségek ellenőrzése:

```powershell
objdump -p openpave\libop64.dll | Select-String "DLL Name"
```

Elvárt külső függőségek:

- `KERNEL32.dll`
- `msvcrt.dll`
- `USER32.dll`

### Windows build megjegyzések

- MinGW alatt a Bessel függvényekhez a Windows CRT `_j0` és `_j1` függvényeit
  használjuk. A `std::cyl_bessel_j` C++17 implementáció fordulhat, de ehhez a
  számítási algoritmushoz túl lassú volt.
- A DLL stdcall exportokat használ. A Python wrapper Windows alatt `ct.WinDLL`
  betöltést és szükség esetén stdcall-dekorált szimbólumneveket használ.
- Ha a DLL-t egy Python folyamat már betöltötte, Windows nem engedi felülírni.
  Ilyenkor zárd be a Python folyamatot, vagy PowerShellből:

```powershell
Get-Process python -ErrorAction SilentlyContinue | Stop-Process -Force
```

## Tesztelés fordítás után

```powershell
python -m compileall openpave examples
python examples\backcalculation.py
python examples\quick_deflection.py
```

Gyors API smoke teszt:

```powershell
@'
from openpave import surface_deflection, deflection_basin
layers = [(150, 5000, 0.35), (250, 1000, 0.45), (0, 50, 0.45)]
print(surface_deflection(layers, 0.71, 150))
print(deflection_basin(layers, 0.71, 150, [0, 203, 305]))
'@ | python -
```

## Megjegyzések

- A `openpave/_dylib.py` a következő sorrendben keres macOS-en:
  `libop.dylib` → architektúra-specifikus dylib (arm64/x86_64) → `libop.so`.
- Ha csak univerzális `libop.dylib` van, az elég a futtatáshoz.

## Takarítás

```bash
rm -rf csrc/build-*
```
