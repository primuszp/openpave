# -*- coding: utf-8 -*-
"""Dynamic library loading utilities for OpenPave."""
import ctypes as ct
import platform
from pathlib import Path
from typing import Optional

__all__ = ['load_lib', 'resolve_symbol']

def _default_lib_name() -> str:
    # A Path(__file__).parent használata robusztusabb, mint az os.path.dirname
    try:
        here = Path(__file__).parent.resolve()
    except NameError:
        # Ha __file__ nem definiált (pl. interaktív session), az aktuális mappát használjuk
        here = Path.cwd()

    sys = platform.system()
    arch = platform.architecture()[0]
    if sys == "Windows":
        if arch == "64bit":
            candidates = ["libop64.dll", "libop.dll"]
        else:
            candidates = ["libop.dll"]
        for name in candidates:
            p = here / name
            if p.is_file():
                return str(p) # Visszatérési típus konzisztencia: Path objektumot stringgé alakítjuk
        return candidates[0]
    elif sys == "Darwin":
        # macOS: először univerzális binary, aztán architektúra-specifikus
        machine = platform.machine().lower()  # 'arm64', 'x86_64', stb.

        # Próbálkozási sorrend
        if machine == "arm64":
            candidates = ["libop.dylib", "libop.arm64.dylib", "libop.so"]
        elif machine == "x86_64":
            candidates = ["libop.dylib", "libop.x86_64.dylib", "libop.so"]
        else:
            # Ismeretlen architektúra, alapértelmezett sorrend
            candidates = ["libop.dylib", "libop.so"]

        for name in candidates:
            p = here / name
            if p.is_file():
                return str(p)
        return "libop.dylib"  # Fallback
    else:
        # Linux vagy egyéb Unix-szerű rendszerek
        p = here / "libop.so"
        return str(p) if p.is_file() else "libop.so"

def load_lib(path: Optional[str] = None):
    lib_path = path or _default_lib_name()
    if platform.system() == "Windows":
        return ct.WinDLL(lib_path)  # stdcall (OpenPave így épül)
    return ct.CDLL(lib_path)

def resolve_symbol(lib, name: str, stdcall_bytes: Optional[int] = None):
    """
    Szimbólum feloldása. Windows-on, ha nincs sima név, megpróbáljuk
    a stdcall-dekorált alakot is (pl. _OP_LE_Calc@68).
    """
    try:
        return getattr(lib, name)
    except AttributeError as e1: # Az első AttributeError elkapása e1-be
        if platform.system() == "Windows" and stdcall_bytes is not None:
            dec = f"_{name}@{stdcall_bytes}"
            try:
                return getattr(lib, dec)
            except AttributeError as e2:
                # Informatívabb hibaüzenet, amely mindkét próbálkozást említi
                raise AttributeError(
                    f"Symbol '{name}' not found. Also tried decorated name '{dec}'. Original errors: [{e1!r}, {e2!r}]"
                ) from e2
        raise e1
