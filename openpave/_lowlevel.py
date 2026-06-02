# -*- coding: utf-8 -*-
"""
Alacsony szintű ctypes-kötések a libop.h alapján. 1:1 prototípusok.
FIGYELEM: 0 = siker, !=0 = hibakód.
"""
import ctypes as ct
from ._dylib import load_lib, resolve_symbol
from ._ctypes_utils import c_uint, c_int, c_long, c_double, D27

_lib = load_lib()

def _define_func(name, restype, argtypes, stdcall_bytes=None):
    """
    Segédfüggvény egy C függvény prototípusának definiálására.
    Feloldja a szimbólumot, majd beállítja a restype és argtypes mezőket.
    """
    func = resolve_symbol(_lib, name, stdcall_bytes=stdcall_bytes)
    func.restype = restype
    func.argtypes = argtypes
    return func


# ---- OP_LE_Calc (res: double (*)[27]) --------------------------------------
_OP_LE_Calc = _define_func("OP_LE_Calc", c_int, [
    c_uint,                    # flags
    c_uint,                    # nl
    ct.POINTER(c_double),      # h
    ct.POINTER(c_double),      # E
    ct.POINTER(c_double),      # v
    ct.POINTER(c_double),      # f
    c_uint,                    # na
    ct.POINTER(c_double),      # ax
    ct.POINTER(c_double),      # ay
    ct.POINTER(c_double),      # al
    ct.POINTER(c_double),      # ap
    ct.POINTER(c_double),      # ar
    c_uint,                    # np
    ct.POINTER(c_double),      # px
    ct.POINTER(c_double),      # py
    ct.POINTER(c_double),      # pz
    ct.POINTER(c_uint),        # pl
    ct.POINTER(D27),           # res
], stdcall_bytes=68)

# ---- OP_LE_Calc_CalME (res: double *) --------------------------------------
# Megjegyzés: CalME variánsban nincs 'al' (load), van ap/ar kötelezően.
_OP_LE_Calc_CalME = _define_func("OP_LE_Calc_CalME", c_int, [
    c_uint,                    # flags
    c_uint,                    # nl
    ct.POINTER(c_double),      # h
    ct.POINTER(c_double),      # E
    ct.POINTER(c_double),      # v
    ct.POINTER(c_double),      # f
    c_uint,                    # na
    ct.POINTER(c_double),      # ax
    ct.POINTER(c_double),      # ay
    ct.POINTER(c_double),      # ap
    ct.POINTER(c_double),      # ar
    c_uint,                    # np
    ct.POINTER(c_double),      # px
    ct.POINTER(c_double),      # py
    ct.POINTER(c_double),      # pz
    ct.POINTER(c_uint),        # pl
    ct.POINTER(c_double),      # res (lineáris, 27*np)
], stdcall_bytes=64)

# ---- Token alapú LE API -----------------------------------------------------
OP_LE_Create = _define_func("OP_LE_Create", c_long, [])
OP_LE_AddLayer = _define_func("OP_LE_AddLayer", c_int, [c_long, c_double, c_double, c_double, c_double])
OP_LE_InsertLayer = _define_func("OP_LE_InsertLayer", c_int, [c_long, c_uint, c_double, c_double, c_double, c_double])
OP_LE_RemoveLayer = _define_func("OP_LE_RemoveLayer", c_int, [c_long, c_uint])
OP_LE_RemoveLayers = _define_func("OP_LE_RemoveLayers", c_int, [c_long])
OP_LE_AddLoad = _define_func("OP_LE_AddLoad", c_int, [c_long, c_double, c_double, c_double, c_double, c_double])
OP_LE_RemoveLoad = _define_func("OP_LE_RemoveLoad", c_int, [c_long, c_uint])
OP_LE_RemoveLoads = _define_func("OP_LE_RemoveLoads", c_int, [c_long])
OP_LE_AddGroupLoad = _define_func("OP_LE_AddGroupLoad", c_int, [c_long, c_uint, c_double, c_double, c_double, c_double, c_double])
OP_LE_RemoveGroupLoad = _define_func("OP_LE_RemoveGroupLoad", c_int, [c_long, c_uint, c_uint])
OP_LE_RemoveGroup = _define_func("OP_LE_RemoveGroup", c_int, [c_long, c_uint])
OP_LE_RemoveAllLoadGroups = _define_func("OP_LE_RemoveAllLoadGroups", c_int, [c_long])
OP_LE_AddPoint = _define_func("OP_LE_AddPoint", c_int, [c_long, c_double, c_double, c_double, c_uint])
OP_LE_RemovePoint = _define_func("OP_LE_RemovePoint", c_int, [c_long, c_double, c_double, c_double, c_uint])
OP_LE_RemovePoints = _define_func("OP_LE_RemovePoints", c_int, [c_long])
OP_LE_Calculate = _define_func("OP_LE_Calculate", c_int, [c_long, c_uint])
OP_LE_Result = _define_func("OP_LE_Result", c_int, [c_long, c_uint, D27])
OP_LE_Results = _define_func("OP_LE_Results", c_int, [c_long, ct.POINTER(D27)])
OP_LE_GroupResult = _define_func("OP_LE_GroupResult", c_int, [c_long, c_uint, c_uint, D27])
OP_LE_GroupResults = _define_func("OP_LE_GroupResults", c_int, [c_long, c_uint, ct.POINTER(D27)])
OP_LE_Reset = _define_func("OP_LE_Reset", c_int, [c_long])

# ---- BackCalc ----------------------------------------------------------------
OP_LE_BackCalc = _define_func("OP_LE_BackCalc", c_int, [
    c_double,                 # p
    c_double,                 # n
    c_double,                 # t
    c_uint,                   # m
    c_uint,                   # nl
    ct.POINTER(c_double),     # h
    ct.POINTER(c_double),     # E (in/out)
    ct.POINTER(c_double),     # v
    ct.POINTER(c_double),     # f
    c_uint,                   # na
    ct.POINTER(c_double),     # ax
    ct.POINTER(c_double),     # ay
    ct.POINTER(c_double),     # al
    ct.POINTER(c_double),     # ap
    ct.POINTER(c_double),     # ar
    c_uint,                   # np
    c_uint,                   # nd
    ct.POINTER(c_double),     # px
    ct.POINTER(c_double),     # py
    ct.POINTER(c_double),     # dz (np*nd)
])

# ---- Heat Transfer -----------------------------------------------------------
OP_HT_Init = _define_func("OP_HT_Init", c_long, [
    c_uint, ct.POINTER(c_double), ct.POINTER(c_double),
    c_uint, ct.POINTER(c_double), ct.POINTER(c_double),
    c_uint, c_double
])
OP_HT_Step = _define_func("OP_HT_Step", c_int, [c_long, c_uint, ct.POINTER(c_double), c_double])
OP_HT_Interpolate = _define_func("OP_HT_Interpolate", c_int, [c_long, c_uint, ct.POINTER(c_double), ct.POINTER(c_double)])
OP_HT_Reset = _define_func("OP_HT_Reset", c_int, [c_long])