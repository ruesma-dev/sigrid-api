# tests/test_f023_compras.py
"""
F-023 T12 · `dncpro.can` al cambiar la medicion de COSTE (R27, D16; Fh7):
ROUND(`canren` x factor x medicion, `decc`) mitad hacia arriba, solo en el
ambito 3 y solo si cambia `can`; `obr.dncide` 0 o sin lineas, nada; `factip`
desconocido no se toca y cuenta en `sin_tocar`; aviso con `lineas` y
`adjudicadas` (una linea adjudicada tambien se recalcula, como el escritorio).
"""
from __future__ import annotations

from dataclasses import replace
from decimal import Decimal
from typing import Any

from application.use_cases.presupuesto_compras import LineaCompra, cantidades_de_compras
from application.use_cases.presupuesto_statements import (
    Fila,
    Nodo,
    Obra,
    cambios_de_fila,
    resolver,
)
from domain.models.presupuesto_models import NodoIn

OBRA = Obra(ide=1, cod="180501", res="r", decc=3, decp=2, decmd=2, dncide=77)
ARBOL = [Nodo(ide=13, padide=0, tip=1, cod="P", pos=128, res="r", unimed="", tex=None, formul="", tipcos=0,
              ctride=0, caaide=0)]
FILA = Fila(ide=900, paride=13, can=200.0, pre=5.0, haymed=0, med_bytes=None, haydes=0, des=None, planif=None)


def compra(ide: int, canren: float, can: float, factip: int = 0, faccan: float = 0, adj: int = 0) -> LineaCompra:
    return LineaCompra(ide=ide, paride=13, canren=canren, factip=factip, faccan=faccan, pre=1.0, can=can,
                       adjctride=adj)


def test_f023_r27_redondeo_en_el_filo_y_factor() -> None:
    lineas = [compra(1, 0.0025, 0.5), compra(2, 0.5, 100, factip=1, faccan=1.1), compra(3, 0.0001, 0.02)]
    recalculo = cantidades_de_compras(lineas, Decimal(210), 3)
    assert recalculo.cambios == {1: Decimal("0.525"), 2: Decimal("115.500"), 3: Decimal("0.021")}
    assert (recalculo.lineas, recalculo.adjudicadas, recalculo.sin_tocar) == (3, 0, 0)
    assert cantidades_de_compras([compra(1, 0.0005, 0)], Decimal(1), 3).cambios == {1: Decimal("0.001")}
    assert cantidades_de_compras([compra(1, 0.00049, 0)], Decimal(1), 3).cambios == {}


def test_f023_r27_solo_las_que_cambian_y_adjudicadas() -> None:
    lineas = [compra(1, 0.5, 105.0, adj=4711), compra(2, 0.5, 100, adj=4711)]
    recalculo = cantidades_de_compras(lineas, Decimal(210), 3)
    assert recalculo.cambios == {2: Decimal("105.000")}
    assert (recalculo.lineas, recalculo.adjudicadas) == (2, 2)


def test_f023_r27_factip_desconocido_no_se_toca() -> None:
    recalculo = cantidades_de_compras([compra(1, 0.5, 1, factip=2)], Decimal(10), 3)
    assert (recalculo.cambios, recalculo.lineas, recalculo.sin_tocar) == ({}, 0, 1)


def plan(entrada: dict[str, Any], ambito: int = 3, obra: Obra = OBRA, compras: list[LineaCompra] | None = None):  # type: ignore[no-untyped-def]
    resuelto = resolver(ARBOL, [NodoIn.model_validate(entrada)]).resueltos[0]
    assert resuelto is not None
    lineas = [compra(1, 0.5, 100, adj=9)] if compras is None else compras
    return cambios_de_fila(resuelto, FILA, obra, ambito, naturalezas={}, compras=lineas).plan


def test_f023_r27_en_la_fila_de_coste_con_aviso() -> None:
    p = plan({"ide": 13, "medicion": 210})
    assert p.compras == {1: Decimal("105.000")}
    assert {"codigo": "planificacion_compras_recalculada", "indice": 0, "lineas": 1, "adjudicadas": 1,
            "sin_tocar": 0} in p.avisos


def test_f023_r27_nada_sin_cambio_de_medicion_fuera_de_coste_o_sin_necesidad() -> None:
    assert plan({"ide": 13, "medicion": 200}).compras == {}
    assert plan({"ide": 13, "medicion": 210}, ambito=7).compras == {}
    sin_necesidad = plan({"ide": 13, "medicion": 210}, obra=replace(OBRA, dncide=0))
    assert sin_necesidad.compras == {} and sin_necesidad.avisos == []
    sin_lineas = plan({"ide": 13, "medicion": 210}, compras=[])
    assert sin_lineas.compras == {} and sin_lineas.avisos == []
