# application/use_cases/presupuesto_compras.py
"""
La planificacion de compras de COSTE (`dncpro`) en `sigrid/presupuesto`
(F-023), en puro: lo unico que F-023 hace con ella (formatos.md §3). Las altas,
ediciones y bajas de lineas son de F-031 (D20 c, D21 b).

- R28: precio calculado de la partida = suma de ROUND(`canren` x factor x
  `pre`, `obr.decp`) de sus lineas.
- R27 (D16): al cambiar la medicion de COSTE fase 0, `can` de cada linea =
  ROUND(`canren` x factor x medicion, `obr.decc`), mitad hacia arriba.

El factor es `faccan` si `factip` 1 y 1 si `factip` 0; otro `factip` no se
sabe calcular: la linea no se toca.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from application.use_cases.planificacion_statements import decimal_de_sigrid
from application.use_cases.presupuesto_textos import redondear


@dataclass(frozen=True)
class LineaCompra:
    """Una linea de `dncpro` de la partida (LE8 / EE_COMPRAS)."""

    ide: int
    paride: int
    canren: float | None
    factip: int | None
    faccan: float | None
    pre: float | None
    can: float | None
    adjctride: int | None


def linea_de(fila: Sequence[Any]) -> LineaCompra:
    """Una fila de LE8, en el orden de su `SELECT`."""
    ide, paride, canren, factip, faccan, pre, can, adjctride = fila
    return LineaCompra(ide=int(ide), paride=int(paride), canren=canren, factip=factip, faccan=faccan, pre=pre,
                       can=can, adjctride=adjctride)


def factor(linea: LineaCompra) -> Decimal | None:
    """`faccan` con `factip` 1, 1 con `factip` 0 (o NULL); otro, desconocido."""
    tipo = int(linea.factip or 0)
    if tipo == 0:
        return Decimal(1)
    return decimal_de_sigrid(linea.faccan) if tipo == 1 else None


def precio_compras(lineas: Sequence[LineaCompra], decp: int) -> Decimal | None:
    """R28: el precio de la partida desde sus lineas; None sin lineas o si
    alguna tiene un `factip` desconocido."""
    factores = [factor(linea) for linea in lineas]
    if not lineas or any(f is None for f in factores):
        return None
    return sum((redondear(decimal_de_sigrid(linea.canren) * f * decimal_de_sigrid(linea.pre), decp)
                for linea, f in zip(lineas, factores, strict=True) if f is not None), Decimal(0))


@dataclass(frozen=True)
class Recalculo:
    """R27: `dncpro.ide` -> `can` nueva (solo las que cambian) y los recuentos
    del aviso: lineas recalculadas, de ellas adjudicadas, y sin tocar."""

    cambios: dict[int, Decimal]
    lineas: int
    adjudicadas: int
    sin_tocar: int


def cantidades_de_compras(lineas: Sequence[LineaCompra], medicion: Decimal, decc: int) -> Recalculo:
    """R27 (D16, Fh7): `can` = ROUND(`canren` x factor x medicion, decc), mitad
    hacia arriba; tambien en las adjudicadas, como el escritorio. Un `factip`
    desconocido no se toca."""
    cambios: dict[int, Decimal] = {}
    recalculadas = adjudicadas = sin_tocar = 0
    for linea in lineas:
        f = factor(linea)
        if f is None:
            sin_tocar += 1
            continue
        recalculadas += 1
        adjudicadas += int(linea.adjctride or 0) != 0
        nueva = redondear(decimal_de_sigrid(linea.canren) * f * medicion, decc)
        if nueva != decimal_de_sigrid(linea.can):
            cambios[linea.ide] = nueva
    return Recalculo(cambios=cambios, lineas=recalculadas, adjudicadas=adjudicadas, sin_tocar=sin_tocar)
