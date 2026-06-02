# -*- coding: utf-8 -*-
"""
LE (Layered Elastic) módszerválasztó flagek és segédek.

A lib az alsó bájt (0x00FF) alapján választ módszert:
    0x00 -> Default (calculate: all/disp)
    0x01 -> Fast (calculate: fast/fastdisp)
    0x02 -> Quick (calculate: dirty/dirtydisp)
    0x03 -> Boussinesq MET (Odemark)  (calc_odemark)
    0x04 -> Numerical MET             (calc_fastnum)
    0xFF -> Exact                     (calc_accurate)

Ha a flags > 0xFF (azaz a felső bájtban van jelző), a calculate() módban
"disp" (vertical deflection only) variánsok futnak.
"""

from enum import IntFlag, IntEnum
from typing import Union, Tuple, Set

__all__ = [
    'LEMethod',
    'LEOpt',
    'LE_METHOD_MASK',
    'LE_FLAG_DESCRIPTIONS',
    'normalize_flags',
    'parse_flags',
]

# --- Alsó bájt: módszer kiválasztás ---
class LEMethod(IntEnum):
    DEFAULT          = 0x00  # calculate(all) / calculate(disp)
    FAST             = 0x01  # calculate(fast) / calculate(fastdisp)
    QUICK            = 0x02  # calculate(dirty) / calculate(dirtydisp)
    BOUSSINESQ_MET   = 0x03  # calc_odemark()
    NUMERICAL_MET    = 0x04  # calc_fastnum()
    EXACT            = 0xFF  # calc_accurate()

# --- Felső bájt: módosítók / opciók ---
class LEOpt(IntFlag):
    NONE                     = 0x0000
    VERTICAL_DEFLECTION_ONLY = 0x0100  # ha be van állítva és a módszer calculate(), akkor *disp variáns

# Maszk az alsó bájt (módszer) leválasztásához
LE_METHOD_MASK = 0x00FF

# Szöveges leírások (UI/log)
LE_FLAG_DESCRIPTIONS = {
    # A LEOpt.NONE-t szándékosan hagyjuk ki, mert nincs külön leírása.
    LEMethod.DEFAULT:        "Default (full calculation)",
    LEMethod.FAST:           "Fast iterative calculation",
    LEMethod.QUICK:          "Quick / coarse approximation",
    LEMethod.BOUSSINESQ_MET: "Boussinesq (Odemark) MET",
    LEMethod.NUMERICAL_MET:  "Numerical MET",
    LEMethod.EXACT:          "Exact / reference solution",
    LEOpt.VERTICAL_DEFLECTION_ONLY: "Vertical Deflection Only (disp mode)",
}

from functools import reduce
import operator

def normalize_flags(method: Union[int, LEMethod], *options: LEOpt) -> int:
    """
    Kényelmi segéd: összerak egy integer flags értéket.
    Példa: normalize_flags(LEMethod.FAST, LEOpt.VERTICAL_DEFLECTION_ONLY)
    """
    method_part = int(method) & LE_METHOD_MASK
    # A reduce és az operator.or egy elegáns, funkcionális módja a flagek kombinálásának.
    # Ha nincsenek opciók, a kezdőérték (0) lesz az eredmény.
    options_part = reduce(operator.or_, options, 0)
    return method_part | options_part

def parse_flags(flags: int) -> Tuple[LEMethod, Set[LEOpt]]:
    """
    Szétszedi a flags integer értéket (alsó bájt: módszer, felső bájt(ok): opciók).
    """
    method_value = flags & LE_METHOD_MASK
    try:
        method = LEMethod(method_value)
    except ValueError:
        # Ha az alsó bájt értéke nem érvényes LEMethod, alapértelmezettet használunk.
        method = LEMethod.DEFAULT

    # Generátor kifejezés a beállított opciók összegyűjtésére.
    options = {opt for opt in LEOpt if opt != LEOpt.NONE and (flags & opt)}
    return method, options