# application/use_cases/comparativo_statements.py
"""
Constructor PURO de `sigrid/comparativo` (F-020): numeracion, estados, fechas,
UTE, cuadre de los importes que manda la app e `INSERT` por bloques.

Principio del humano: la API registra lo que manda la app. Nada de este modulo
calcula un valor que se escriba: `fallos_de_cuadre` solo COMPARA y su
`esperado` es diagnostico (R24, D14). Sin E/S.

Pendiente de T0 (medicion del esquema vivo): el SQL constante `LC1`-`LC16` y
`EC1`-`EC12` (T3) y los constructores de filas (T9).
"""
from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from datetime import date

from application.use_cases.albaran_compra_statements import siguiente_cod

#: `con.tip` del comparativo y de la oferta.
TIP_COMPARATIVO = 46
TIP_OFERTA = 12
#: Cifras del numero de serie (M78, M86): `0730.0_0005`, `OC26/8653`, `COM26/0015`.
CIFRAS_SERIE = 4
#: R28: la serie `<OBR>` numera tras el `cod` de la DNC y un guion bajo.
SERIE_OBRA = "<OBR>"
#: El marcador del anio de dos cifras en `sercon.cod` (M78: `COM<AÑO2>/`).
_ANIO2 = re.compile(re.escape("<AÑO2>"), re.IGNORECASE)
#: R26: la serie de las ofertas (`sercon` 112, `OC<año2>/`).
PREFIJO_OFERTA = "OC"


# --------------------------------------------------------------------------- #
# T4 · Numeracion (R10, R26, R28)
# --------------------------------------------------------------------------- #


def _aa(fecha: int) -> str:
    return f"{(fecha // 10000) % 100:02d}"


def prefijo_comparativo(serie_cod: str, dnc_cod: str, fecha: int) -> str:
    """R28: el prefijo del `cod` en la serie que manda la app. `<OBR>` ->
    `<dnc.cod>_`; una serie con UN `<AÑO2>` -> ese texto con el anio de `fecha`.
    Cualquier otro patron no se sabe numerar: `ValueError` (`serie_no_valida`)."""
    patron = str(serie_cod or "").strip()
    if patron == SERIE_OBRA:
        dnc = str(dnc_cod or "").strip()
        if not dnc:
            raise ValueError("La serie <OBR> necesita el cod de la DNC.")
        return f"{dnc}_"
    if len(_ANIO2.findall(patron)) != 1 or "<" in _ANIO2.sub("", patron):
        raise ValueError(f"La serie '{patron}' no tiene un patron que se sepa numerar.")
    return _ANIO2.sub(_aa(fecha), patron)


def cod_comparativo(serie_cod: str, dnc_cod: str, fecha: int, maximo: int | None) -> str:
    """R28: prefijo + (`MAX` + 1) a 4 cifras; mas alla de 9999, mas cifras."""
    return siguiente_cod(prefijo_comparativo(serie_cod, dnc_cod, fecha), maximo, cifras=CIFRAS_SERIE)


def prefijo_oferta(fecha: int) -> str:
    """R26: `OC<aa>/` con el anio de la `fecha` de la oferta."""
    return f"{PREFIJO_OFERTA}{_aa(fecha)}/"


def cods_de_ofertas(fechas: Sequence[int], maximos: Mapping[str, int | None]) -> list[str]:
    """R26: el `cod` de cada oferta, en el orden de la peticion, seguidos dentro
    de cada `OC<aa>/` a partir de su `MAX` leido (`maximos[prefijo]`, `None` si
    la serie esta vacia). Un prefijo sin leer es un error del llamante."""
    siguientes = {prefijo: maximo or 0 for prefijo, maximo in maximos.items()}
    cods: list[str] = []
    for fecha in fechas:
        prefijo = prefijo_oferta(fecha)
        actual = siguientes[prefijo]
        cods.append(siguiente_cod(prefijo, actual, cifras=CIFRAS_SERIE))
        siguientes[prefijo] = actual + 1
    return cods


# --------------------------------------------------------------------------- #
# T5 · Estados, fechas y UTE (R9b, R9c, R12b, R12c)
# --------------------------------------------------------------------------- #

#: R12c con D20 (b): una oferta nace en 1 PDT, 2 SOL o 3 REB; ADEF (6) no.
ESTADOS_OFERTA_ADMITIDOS: frozenset[int] = frozenset({1, 2, 3})
#: R12d: el estado que deja ademas su `rac` y su `log ope 5` («Oferta recibida»).
ESTADO_OFERTA_RECIBIDA = 3
#: R12c: `sercon.estini` 0 es el primero del circuito, 1 CURS (M87).
ESTADO_INICIAL_POR_DEFECTO = 1
#: R9b, D22: dias de margen de la `fecha` frente a hoy en Madrid. No es un ajuste.
MARGEN_DIAS = 31


def estado_valido(tip: int, est: int, conest: Sequence[Sequence[int]]) -> bool:
    """R12b: `est` es un `conest.est` de ese `tip` (filas `(tip, est)`)."""
    return any(int(fila[0]) == tip and int(fila[1]) == est for fila in conest)


def estado_admitido(tip: int, est: int, serie: Mapping[str, int] | None) -> bool:
    """R12c (D16, D20 (b)): el comparativo, en el inicial de su serie
    (`sercon.estini`; 0 -> 1 CURS); la oferta, en PDT, SOL o REB."""
    if tip == TIP_COMPARATIVO:
        if serie is None:
            return False
        inicial = int(serie.get("estini") or 0) or ESTADO_INICIAL_POR_DEFECTO
        return est == inicial
    if tip == TIP_OFERTA:
        return est in ESTADOS_OFERTA_ADMITIDOS
    return False


def fecha_de(valor: int) -> date:
    return date(valor // 10000, valor // 100 % 100, valor % 100)


def fecha_en_margen(fecha: int, hoy: date) -> bool:
    """R9b (D22): |`fecha` - hoy| <= 31 dias, `hoy` inyectado (Madrid)."""
    return abs((fecha_de(fecha) - hoy).days) <= MARGEN_DIAS


def empresa_en_ute(empresa: int, empstr: Sequence[str | None]) -> bool:
    """R9c (D21): la empresa figura en el `conpro.empstr` (lista de empresas
    separadas por comas) de algun proceso `tip 46`."""
    for texto in empstr:
        for trozo in str(texto or "").split(","):
            trozo = trozo.strip()
            if trozo.isascii() and trozo.isdigit() and int(trozo) == empresa:
                return True
    return False
