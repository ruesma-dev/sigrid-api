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
