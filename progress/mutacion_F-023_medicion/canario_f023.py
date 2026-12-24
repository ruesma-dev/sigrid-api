# progress/mutacion_F-023_medicion/canario_f023.py
# ruff: noqa  -- script de medición de F-023 T20 (progress/), no código del producto
# Canario temporal de F-023 T20 (se copia a la raíz del worktree solo mientras corre la suite).
import atexit, json, os
VISTOS: dict[str, int] = {}; DIFIEREN: dict[str, int] = {}
SALIDA = os.environ.get("CANARIO_F023_SALIDA", "canario_f023.json")
def _anotar(n, difiere):
    VISTOS[str(n)] = VISTOS.get(str(n), 0) + 1
    if difiere: DIFIEREN[str(n)] = DIFIEREN.get(str(n), 0) + 1
def v(n, x):
    """Veracidad: original `x is None` frente a mutante `not x`; difieren solo si x no es None y es falso."""
    difiere = x is not None and not x
    _anotar(n, difiere)
    if difiere: raise RuntimeError(f"CANARIO {n}: llega un valor falso que no es None: {x!r}")
    return x
def cuenta(n, x):
    """Como v, pero sin lanzar: solo cuenta (para el 20, que el diferencial juzga)."""
    _anotar(n, x is not None and not x); return x
def l(n, a, b):
    """zip strict: difieren solo si los largos no coinciden."""
    difiere = len(a) != len(b); _anotar(n, difiere)
    if difiere: raise RuntimeError(f"CANARIO {n}: largos distintos {len(a)} != {len(b)}")
    return b
@atexit.register
def _volcar():
    try:
        previo = json.load(open(SALIDA, encoding="utf-8"))
    except Exception:
        previo = {"vistos": {}, "difieren": {}}
    for k, d in (("vistos", VISTOS), ("difieren", DIFIEREN)):
        for n, c in d.items(): previo[k][n] = previo[k].get(n, 0) + c
    json.dump(previo, open(SALIDA, "w", encoding="utf-8"), indent=1, sort_keys=True)
def defecto(n, lanzar):
    """Valor por defecto de un campo de dataclass: cuenta cada vez que se usa (y lanza si `lanzar`)."""
    def fabrica():
        _anotar(n, True)
        if lanzar: raise RuntimeError(f"CANARIO {n}: se uso el valor por defecto")
        from decimal import Decimal
        return Decimal(0)
    return fabrica
