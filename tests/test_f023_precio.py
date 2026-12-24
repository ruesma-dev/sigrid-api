# tests/test_f023_precio.py
"""
F-023 T11 · precio y avisos por ambito (R28-R30; D7b, Fh2, Fh11): en 5 y 7 el
`precio` de la app y aviso `descomposicion_no_cuadra` si la suma calculable
difiere; sin `precio`, la suma en una fila nueva y `pre` intacto en una
existente (obra con coeficiente, Fh2); en 3 el calculado de `dncpro` si hay
lineas (aviso `precio_recalculado`) y el de la app si no;
`proporcionales_por_recalcular` e `importe_planificado_cambia`.
"""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from application.use_cases.presupuesto_compras import LineaCompra, precio_compras
from application.use_cases.presupuesto_statements import (
    Fila,
    Nodo,
    Obra,
    aviso_proporcionales,
    cambios_de_fila,
    resolver,
)
from domain.models.presupuesto_models import NodoIn

OBRA = Obra(ide=1, cod="180501", res="r", decc=3, decp=2, decmd=2, dncide=77)


def reg(campos: dict[int, str]) -> str:
    return "~D|" + "|".join(campos.get(n, "") for n in range(1, 37)) + "|"


#: Suma de las lineas: 10 x 0.5 = 5.
DES = reg({1: "MT", 3: "10", 4: "5", 14: "0.5", 16: "10", 36: "0"}) + "\n"
ARBOL = [Nodo(ide=13, padide=0, tip=1, cod="P", pos=128, res="r", unimed="", tex=None, formul="", tipcos=0,
              ctride=0, caaide=0),
         Nodo(ide=10, padide=0, tip=0, cod="C", pos=256, res="r", unimed="", tex=None, formul="", tipcos=0,
              ctride=0, caaide=0)]


def fila(**campos: Any) -> Fila:
    datos: dict[str, Any] = {"ide": 900, "paride": 13, "can": 10.0, "pre": 5.0, "haymed": 0, "med_bytes": None,
                             "haydes": 1, "des": DES, "planif": None}
    datos.update(campos)
    return Fila(**datos)


def compra(ide: int, canren: float, pre: float, factip: int = 0, faccan: float = 0, adj: int = 0) -> LineaCompra:
    return LineaCompra(ide=ide, paride=13, canren=canren, factip=factip, faccan=faccan, pre=pre, can=0.0,
                       adjctride=adj)


def plan(entrada: dict[str, Any], actual: Fila | None, ambito: int = 7, compras: list[LineaCompra] | None = None):  # type: ignore[no-untyped-def]
    resuelto = resolver(ARBOL, [NodoIn.model_validate(entrada)]).resueltos[0]
    assert resuelto is not None
    resultado = cambios_de_fila(resuelto, actual, OBRA, ambito, naturalezas={}, compras=compras or [])
    assert resultado.fallos == []
    return resultado.plan


def avisos(p: Any) -> list[str]:
    return [a["codigo"] for a in p.avisos]


# --- VENTA y CERTIFICACION ---------------------------------------------------

def test_f023_r28_con_precio_manda_la_app_y_avisa_si_no_cuadra() -> None:
    p = plan({"ide": 13, "precio": 6}, fila(pre=5.0))
    assert (p.pre, p.precio_calculado) == (Decimal(6), Decimal(5))
    assert p.avisos == [{"codigo": "descomposicion_no_cuadra", "indice": 0, "pedido": 6.0, "calculado": 5.0}]
    assert avisos(plan({"ide": 13, "precio": 5}, fila(pre=4.0), ambito=5)) == []


def test_f023_r28_sin_precio_fila_existente_no_cambia_pre_obra_con_coeficiente() -> None:
    """Fh2: VENTA con coeficiente 1,19 (pre = suma x 1,19): la suma no la pisa."""
    nueva = [{"codigo": "MT", "precio": 12, "rendimiento": 0.5, "tipo": 10}]
    p = plan({"ide": 13, "descomposicion": nueva}, fila(pre=5.95))
    assert p.pre == Decimal("5.95") and not p.cambia_pre
    assert p.avisos == [{"codigo": "descomposicion_no_cuadra", "indice": 0, "pedido": 5.95, "calculado": 6.0}]


def test_f023_r28_sin_precio_ni_cambio_de_des_no_avisa() -> None:
    assert avisos(plan({"ide": 13, "medicion": 10}, fila(pre=5.95))) == []


def test_f023_r28_fila_nueva_sin_precio_lleva_la_suma() -> None:
    nueva = [{"codigo": "MT", "precio": 12, "rendimiento": 0.5, "tipo": 10}]
    p = plan({"ide": 13, "medicion": 2, "descomposicion": nueva}, None)
    assert p.pre == Decimal("6.00") and avisos(p) == []
    p = plan({"ide": 13, "medicion": 2}, None)
    assert p.pre == Decimal(0)


def test_f023_r28_suma_no_calculable_no_avisa() -> None:
    sin_rendimiento = reg({1: "SUB", 3: "100", 16: "11", 36: "0"}) + "\n"
    assert avisos(plan({"ide": 13, "precio": 1}, fila(des=sin_rendimiento))) == []


# --- COSTE ------------------------------------------------------------------

def test_f023_r28_coste_con_lineas_manda_el_calculado() -> None:
    lineas = [compra(1, 0.5, 10), compra(2, 0.25, 8, factip=1, faccan=1.2)]
    p = plan({"ide": 13, "precio": 9}, fila(des=None, haydes=0), ambito=3, compras=lineas)
    assert (p.pre, p.precio_calculado) == (Decimal("7.40"), Decimal("7.40"))
    assert p.avisos == [{"codigo": "precio_recalculado", "indice": 0, "pedido": 9.0, "calculado": 7.4}]


def test_f023_r28_coste_sin_lineas_el_de_la_app() -> None:
    p = plan({"ide": 13, "precio": 9}, fila(des=None, haydes=0), ambito=3)
    assert p.pre == Decimal(9) and p.precio_calculado is None and avisos(p) == []


def test_f023_r28_coste_calculado_igual_no_avisa() -> None:
    p = plan({"ide": 13, "precio": 5}, fila(des=None, haydes=0), ambito=3, compras=[compra(1, 0.5, 10)])
    assert avisos(p) == [] and p.pre == Decimal(5)


def test_f023_r28_precio_compras() -> None:
    assert precio_compras([], 2) is None
    assert precio_compras([compra(1, 1, 1, factip=2)], 2) is None
    assert precio_compras([compra(1, 0.333, 0.015)], 2) == Decimal("0.00")
    assert precio_compras([compra(1, 1, 0.005)], 2) == Decimal("0.01")
    assert precio_compras([compra(1, 2, 3, factip=1, faccan=0.5)], 2) == Decimal("3.00")


# --- R29, R30 ---------------------------------------------------------------

def test_f023_r30_importe_planificado_cambia() -> None:
    con_reparto = fila(planif="0|0.5|1")
    assert avisos(plan({"ide": 13, "medicion": 11}, con_reparto)) == ["importe_planificado_cambia"]
    assert avisos(plan({"ide": 13, "medicion": 10}, con_reparto)) == []
    assert avisos(plan({"ide": 13, "medicion": 11}, fila(planif="0|0|0"))) == []


def test_f023_r29_proporcionales_por_recalcular() -> None:
    con_formula = [*ARBOL, Nodo(ide=99, padide=0, tip=1, cod="CP.01", pos=1, res="r", unimed="", tex=None,
                                formul="m=med(0);p=prods", tipcos=0, ctride=0, caaide=0)]
    cambia = plan({"ide": 13, "medicion": 11}, fila())
    igual = plan({"ide": 13, "medicion": 10}, fila())
    assert aviso_proporcionales(7, [cambia], con_formula) == [{"codigo": "proporcionales_por_recalcular"}]
    assert aviso_proporcionales(7, [igual], con_formula) == []
    assert aviso_proporcionales(7, [cambia], ARBOL) == []
    assert aviso_proporcionales(3, [cambia], con_formula) == []
    nueva = plan({"ide": 13, "medicion": 2, "precio": 3}, None)
    assert aviso_proporcionales(7, [nueva], con_formula) == [{"codigo": "proporcionales_por_recalcular"}]
