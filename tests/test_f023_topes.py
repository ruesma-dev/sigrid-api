# tests/test_f023_topes.py
"""
F-023 T13 · topes (R7, D11, D24): `demasiados_nodos` aun en previa,
`demasiadas_filas` solo con `commit`, y `filas_a_escribir` = nodos creados y
editados + filas de `obrparpre` (la pedida que cambia y las vacias) + lineas de
`dncpro` que cambian.
"""
from __future__ import annotations

from decimal import Decimal

import pytest

from application.use_cases.presupuesto_statements import (
    EdicionNodo,
    NodoNuevo,
    Plan,
    PlanFila,
    exigir_tope_de_filas,
    exigir_tope_de_nodos,
)
from domain.models.presupuesto_models import PresupuestoError


def nuevo(indice: int, tip: int) -> NodoNuevo:
    return NodoNuevo(indice=indice, tip=tip, cod="X", res="r", tex=None, unimed="", pos=128, padre_ide=0,
                     padre_indice=None, heredado={"tipcos": 0, "ctride": 0, "caaide": 0})


def fila(indice: int, *, nueva: bool, can: str = "1", compras: dict[int, Decimal] | None = None) -> PlanFila:
    return PlanFila(indice=indice, paride=None if nueva else 13, ide=None if nueva else 900, nueva=nueva,
                    can=Decimal(can), pre=Decimal(0), des=None, haydes=0, can_antes=Decimal(1), pre_antes=Decimal(0),
                    cambia_can=can != "1", compras=compras or {})


def test_f023_r7_filas_a_escribir() -> None:
    plan = Plan(
        nuevos={0: nuevo(0, 0), 1: nuevo(1, 1), 2: nuevo(2, 1)},
        ediciones={3: EdicionNodo(ide=13, campos=["resumen"], res="x", unimed="", tex=None)},
        filas={1: fila(1, nueva=True), 2: fila(2, nueva=True), 3: fila(3, nueva=False, can="2",
                                                                    compras={7: Decimal(1), 8: Decimal(2)}),
               4: fila(4, nueva=False)},
        vacias=[3, 5], omitidas=[],
    )
    # 3 nodos nuevos + 1 editado + 2 filas nuevas + 2 x 2 vacias + 1 fila que cambia + 2 lineas de compras.
    assert plan.filas_a_escribir == 3 + 1 + 2 + 4 + 1 + 2
    assert plan.cambia


def test_f023_r31_plan_vacio_no_cambia() -> None:
    plan = Plan(nuevos={}, ediciones={}, filas={4: fila(4, nueva=False)}, vacias=[3], omitidas=[])
    assert plan.filas_a_escribir == 0 and not plan.cambia


def test_f023_r7_demasiados_nodos_aun_en_previa() -> None:
    exigir_tope_de_nodos(10000, 10000)
    with pytest.raises(PresupuestoError) as error:
        exigir_tope_de_nodos(10001, 10000)
    assert error.value.codigo == "demasiados_nodos"


def test_f023_r7_demasiadas_filas_solo_con_commit() -> None:
    exigir_tope_de_filas(2001, 2000, commit=False)
    exigir_tope_de_filas(2000, 2000, commit=True)
    with pytest.raises(PresupuestoError) as error:
        exigir_tope_de_filas(2001, 2000, commit=True)
    assert error.value.codigo == "demasiadas_filas"
