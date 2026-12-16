# tests/f026_oraculo_datamart.py
# ruff: noqa: FURB157  (copia literal: no se retoca el estilo del original)
"""
F-026 · oraculo de lectura del datamart (R18). NO es un fichero de tests: lo
importa `tests/test_f026_oraculo.py`.

Copia LITERAL (de `from __future__` al final) de
`datamart-seg-anual/etl_sigrid/domain/planif.py` (F-157), commit
`e90e42e7743a41e05548cf8b4011474a05a544b2` (2026-11-06): `explotar_planif` y
`conservar`, la regla con la que el datamart lee `obrparpre.planif`, validada
al centimo contra Sigrid. Es independiente de `lectura_datamart` de
`application/use_cases/planificacion_statements.py`, que la reescribe para el
aviso de R16: si las dos divergen, los tests lo dicen. Si el datamart cambia
su regla, se vuelve a copiar y se actualiza el commit de esta cabecera.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

_NUMERO = re.compile(r"-?[0-9]+([.,][0-9]+)?")
_SEIS_DECIMALES = Decimal("0.000001")
_CERO = Decimal("0")
_TOPE_CORDURA = Decimal("2.5")


@dataclass(frozen=True, slots=True)
class PosicionPlanif:
    """Un mes del reparto: su posición (1 = el mes de `plafec`) y sus %."""

    posicion_mes: int
    pct_acumulado: Decimal
    pct_mes: Decimal


def _valor(texto: str) -> Decimal | None:
    if not _NUMERO.fullmatch(texto):
        return None
    return Decimal(texto.replace(",", ".")).quantize(_SEIS_DECIMALES, ROUND_HALF_UP)


def explotar_planif(texto: str | None) -> list[PosicionPlanif]:
    """Las posiciones con valor de un `planif`, con su % acumulado y del mes."""
    if texto is None:
        return []

    posiciones = [
        (numero, _valor(valor))
        for numero, valor in enumerate(texto.split("|"), start=1)
        if valor.strip()
    ]

    resultado: list[PosicionPlanif] = []
    ultimo_positivo: Decimal | None = None
    anterior = _CERO
    for indice, (numero, bruto) in enumerate(posiciones):
        if bruto is not None and bruto > 0:
            ultimo_positivo = bruto
            efectivo = bruto
        elif any(v is not None and v > 0 for _, v in posiciones[indice + 1 :]):
            efectivo = _CERO
        elif ultimo_positivo is not None:
            efectivo = ultimo_positivo
        else:
            efectivo = _CERO
        resultado.append(PosicionPlanif(numero, efectivo, efectivo - anterior))
        anterior = efectivo
    return resultado


def conservar(posicion: PosicionPlanif) -> bool:
    """El descarte del master: ni pre-arranque sin movimiento ni más de 250 %."""
    sin_nada = posicion.pct_acumulado == 0 and posicion.pct_mes == 0
    return not sin_nada and posicion.pct_acumulado <= _TOPE_CORDURA
