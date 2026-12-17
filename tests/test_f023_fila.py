# tests/test_f023_fila.py
"""
F-023 T10 · la fila de la partida en el ambito pedido (R14-R21): nueva o
actualizada solo en lo que difiere; `medicion` (R15), `borrar` (R17), `dejar`
(R18), `medicion_desglosada` (R19), campo 4 de `des` (R20), `partida_con_formula`
(R21) y `partida_sin_fila`. Por D5b (a) no hay desglose nuevo (R16): T8 queda
reducida a `borrar`/`dejar`, que se prueban aqui.
"""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from application.use_cases.presupuesto_statements import (
    Fila,
    Nodo,
    Obra,
    cambios_de_fila,
    resolver,
)
from domain.models.presupuesto_models import NodoIn

OBRA = Obra(ide=1263034, cod="180501", res="OBRA PRUEBA 5", decc=3, decp=2, decmd=2, dncide=0)


def reg(campos: dict[int, str]) -> str:
    return "~D|" + "|".join(campos.get(n, "") for n in range(1, 37)) + "|"


DES_VENTA = reg({1: "MT", 2: "Material", 3: "10", 4: "5", 5: "ud", 14: "0.5", 16: "10", 36: "0"}) + "\n"


def nodo(ide: int, tip: int = 1, formul: str = "") -> Nodo:
    return Nodo(ide=ide, padide=10, tip=tip, cod=f"P{ide}", pos=128, res="r", unimed="", tex=None, formul=formul,
                tipcos=0, ctride=0, caaide=0)


ARBOL = [nodo(10, tip=0), nodo(13), nodo(14, formul="m=med(0);p=prods"), nodo(15)]


def fila(paride: int = 13, **campos: Any) -> Fila:
    datos: dict[str, Any] = {"ide": 900 + paride, "paride": paride, "can": 10.0, "pre": 5.0, "haymed": 0,
                             "med_bytes": None, "haydes": 0, "des": None, "planif": None}
    datos.update(campos)
    return Fila(**datos)


def plan(entrada: dict[str, Any], actual: Fila | None, ambito: int = 7, **extra: Any):  # type: ignore[no-untyped-def]
    resuelto = resolver(ARBOL, [NodoIn.model_validate(entrada)]).resueltos[0]
    assert resuelto is not None
    return cambios_de_fila(resuelto, actual, OBRA, ambito, naturalezas=extra.get("naturalezas", {}),
                           compras=extra.get("compras", []))


def codigos(resultado) -> list[str]:  # type: ignore[no-untyped-def]
    return [f["codigo_fallo"] for f in resultado.fallos]


def test_f023_r14_sin_nada_de_fila_no_hay_plan() -> None:
    resultado = plan({"ide": 13, "resumen": "x"}, fila())
    assert resultado.plan is None and resultado.fallos == []


def test_f023_r15_medicion_en_fila_sin_desglose() -> None:
    resultado = plan({"ide": 13, "medicion": 12}, fila())
    assert resultado.fallos == []
    p = resultado.plan
    assert (p.nueva, p.can, p.cambia_can, p.cambia_pre, p.borrar_med, p.campos) == (
        False, Decimal(12), True, False, False, ["medicion"])


def test_f023_r31_misma_medicion_no_cambia() -> None:
    p = plan({"ide": 13, "medicion": 10}, fila()).plan
    assert p is not None and not p.cambia


def test_f023_r19_medicion_desglosada() -> None:
    resultado = plan({"ide": 13, "medicion": 12}, fila(haymed=1, med_bytes=253))
    assert codigos(resultado) == ["medicion_desglosada"]
    assert plan({"ide": 13, "medicion": 10}, fila(haymed=1, med_bytes=253)).fallos == []


def test_f023_r17_borrar_el_desglose() -> None:
    p = plan({"ide": 13, "medicion": 100, "desglose_existente": "borrar"}, fila(haymed=1, med_bytes=253)).plan
    assert (p.borrar_med, p.can, p.cambia_can) == (True, Decimal(100), True)
    assert "desglose" in p.campos
    sin_medicion = plan({"ide": 13, "desglose_existente": "borrar"}, fila(haymed=1, med_bytes=253)).plan
    assert (sin_medicion.borrar_med, sin_medicion.cambia_can) == (True, False)
    sin_desglose = plan({"ide": 13, "desglose_existente": "borrar"}, fila()).plan
    assert not sin_desglose.cambia


def test_f023_r18_dejar_no_toca_la_medicion() -> None:
    p = plan({"ide": 13, "desglose_existente": "dejar", "precio": 7}, fila(haymed=1, med_bytes=253)).plan
    assert (p.borrar_med, p.cambia_can, p.cambia_pre, p.pre) == (False, False, True, Decimal(7))


def test_f023_r14_fila_nueva_de_partida_nueva() -> None:
    p = plan({"codigo": "N", "tipo": "partida", "resumen": "r", "padre_ide": 10, "medicion": 3, "precio": 2},
             None).plan
    assert (p.nueva, p.ide, p.can, p.pre, p.des, p.haydes) == (True, None, Decimal(3), Decimal(2), None, 0)


def test_f023_r14_fila_nueva_de_partida_existente() -> None:
    p = plan({"ide": 13, "medicion": 3}, None).plan
    assert p.nueva and p.paride == 13 and p.pre == Decimal(0)


def test_f023_r10_partida_sin_fila_y_sin_medicion() -> None:
    assert codigos(plan({"ide": 13, "precio": 3}, None)) == ["partida_sin_fila"]
    assert codigos(plan({"codigo": "N", "tipo": "partida", "resumen": "r", "padre_ide": 10}, None)) == [
        "partida_sin_fila"]


def test_f023_r21_partida_con_formula() -> None:
    assert codigos(plan({"ide": 14, "precio": 3}, fila(14))) == ["partida_con_formula"]
    assert plan({"ide": 14, "medicion": 0.3}, fila(14)).fallos == []


def test_f023_r20_campo_4_al_cambiar_la_medicion() -> None:
    p = plan({"ide": 13, "medicion": 20}, fila(des=DES_VENTA, haydes=1)).plan
    assert p.cambia_des and p.des == DES_VENTA.replace("|10|5|", "|10|10|")
    assert "descomposicion" not in p.campos


def test_f023_r20_descomposicion_no_legible() -> None:
    resultado = plan({"ide": 13, "medicion": 20}, fila(des="~D|corto|\n", haydes=1))
    assert codigos(resultado) == ["descomposicion_no_legible"]
    assert plan({"ide": 13, "precio": 1}, fila(des="~D|corto|\n", haydes=1)).fallos == []


def test_f023_r20_vale_en_coste() -> None:
    p = plan({"ide": 13, "medicion": 20}, fila(des=DES_VENTA, haydes=1), ambito=3).plan
    assert p.cambia_des


def test_f023_r22_descomposicion_entera_y_vacia() -> None:
    entrada = {"ide": 13, "descomposicion": [{"codigo": "A", "precio": 2, "rendimiento": 1}]}
    p = plan(entrada, fila(des=DES_VENTA, haydes=1)).plan
    assert p.des == reg({1: "A", 3: "2", 4: "10", 14: "1", 36: "0"}) + "\n" and p.haydes == 1
    assert "descomposicion" in p.campos
    p = plan({"ide": 13, "descomposicion": []}, fila(des=DES_VENTA, haydes=1)).plan
    assert (p.des, p.haydes, p.cambia_des) == (None, 0, True)
    p = plan({"ide": 13, "descomposicion": []}, fila()).plan
    assert not p.cambia


def test_f023_r23_descomposicion_de_compras() -> None:
    con_enlace = DES_VENTA.replace("|0|\n", "|4711|\n")
    resultado = plan({"ide": 13, "descomposicion": []}, fila(des=con_enlace, haydes=1))
    assert codigos(resultado) == ["descomposicion_de_compras"]


def test_f023_r25_naturaleza_no_encontrada_con_linea() -> None:
    entrada = {"ide": 13, "descomposicion": [{"codigo": "A", "rendimiento": 1},
                                             {"codigo": "B", "rendimiento": 1, "naturaleza": "NADA"}]}
    resultado = plan(entrada, fila())
    assert resultado.fallos == [{"indice": 0, "ref": None, "codigo_fallo": "naturaleza_no_encontrada", "linea": 2}]


def test_f023_r24_fallos_de_linea_con_su_posicion() -> None:
    entrada = {"ide": 13, "cambios_descomposicion": [{"linea": 3, "huella": "0000000000000000", "precio": 1}]}
    resultado = plan(entrada, fila(des=DES_VENTA, haydes=1))
    assert resultado.fallos == [{"indice": 0, "ref": None, "codigo_fallo": "linea_no_encontrada", "linea": 1}]


def test_f023_r24_aviso_lineas_ya_presentes() -> None:
    alta = {"codigo": "MT", "resumen": "Material", "unidad": "ud", "precio": 10, "rendimiento": 0.5, "tipo": 10}
    resultado = plan({"ide": 13, "cambios_descomposicion": [alta]}, fila(des=DES_VENTA, haydes=1))
    assert resultado.fallos == [] and not resultado.plan.cambia
    assert resultado.plan.avisos == [{"codigo": "lineas_ya_presentes", "indice": 0, "k": 1}]


def test_f023_r38_lineas_de_la_fila_en_5_y_7() -> None:
    p = plan({"ide": 13, "precio": 5}, fila(des=DES_VENTA, haydes=1)).plan
    assert p.lineas == [{"linea": 1, "huella": p.lineas[0]["huella"]}]
    assert plan({"ide": 13, "medicion": 1}, fila(des=DES_VENTA, haydes=1), ambito=3).plan.lineas is None
