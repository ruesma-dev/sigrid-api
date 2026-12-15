# tests/test_f026_paquetes.py
"""
F-026 T4 · `resolver` y `descendientes` (R12, R11g): partidas por `ide` y por
codigo, capitulos por `ide` y por codigo, descendientes por `padide` (solo
`tip` 1, sin la fila del capitulo, varios niveles, ciclos y huerfanos sin
colgarse), hijas sin fila saltadas y contadas, `partida_repetida` (D16 (b):
editada y en un paquete NO lo es) y todos los fallos acumulados.

Arbol sintetico, sin red ni base.
"""
from __future__ import annotations

from typing import Any

from application.use_cases.planificacion_statements import (
    MAX_CANDIDATOS,
    Fila,
    Nodo,
    descendientes,
    resolver,
)
from domain.models.planificacion_models import PlanificacionRequest

ARBOL = [
    Nodo(100, 0, 0, "11"), Nodo(101, 100, 1, "11.01"), Nodo(102, 100, 1, "11.02"), Nodo(103, 100, 1, "11.03"),
    Nodo(200, 0, 0, "12"), Nodo(201, 200, 1, "12.01"), Nodo(210, 200, 0, "12.1"),
    Nodo(211, 210, 1, "12.1.01"), Nodo(212, 210, 1, "12.1.02"),
    Nodo(300, 0, 0, "13"), Nodo(301, 300, 1, "11.02"), Nodo(400, 0, 0, " 13 "),
    Nodo(500, 501, 0, "C1"), Nodo(501, 500, 0, "C2"), Nodo(502, 501, 1, "C2.01"), Nodo(503, 503, 0, "C3"),
    Nodo(600, 999, 1, "H.01"), Nodo(700, 0, 1, "SIN.FILA"),
]
CON_FILA = (100, 101, 102, 103, 200, 201, 211, 301, 502, 600)
FILAS = {paride: Fila(ide=paride * 10, paride=paride, can=1.0, pre=1.0, planif=None) for paride in CON_FILA}


def peticion(*, partidas: list[dict[str, Any]] | None = None, paquetes: list[dict[str, Any]] | None = None
             ) -> PlanificacionRequest:
    return PlanificacionRequest.model_validate({
        "database": "ruesma", "usu": "prueba", "empresa": 1, "cod_obra": "180501", "ambito": 3,
        "unidad": "porcentaje", "partidas": partidas or [], "paquetes": paquetes or [],
        "cabecera": {"fin": 202612},
    })


def editada(**ref: Any) -> dict[str, Any]:
    return {**ref, "meses": []}


def test_f026_r12_partida_por_ide_y_por_codigo() -> None:
    r = resolver(ARBOL, FILAS, peticion(partidas=[editada(partida=101), editada(codigo="11.03")]))
    assert r.fallos == []
    assert [(e.indice, e.paride, e.codigo, e.fila.ide) for e in r.editadas] == [(0, 101, "11.01", 1010),
                                                                              (1, 103, "11.03", 1030)]


def test_f026_r12_codigo_sin_distinguir_mayusculas_ni_espacios() -> None:
    r = resolver([*ARBOL, Nodo(800, 0, 1, "ab.1 ")], {**FILAS, 800: Fila(8000, 800, 1.0, 1.0, None)},
                 peticion(partidas=[editada(codigo="AB.1")]))
    assert r.fallos == [] and r.editadas[0].paride == 800


def test_f026_r12_fallos_de_partida_por_ide() -> None:
    r = resolver(ARBOL, FILAS, peticion(partidas=[
        editada(partida=99999), editada(partida=100), editada(partida=700)]))
    assert r.fallos == [
        {"lista": "partidas", "indice": 0, "partida": 99999, "codigo_fallo": "partida_no_encontrada"},
        {"lista": "partidas", "indice": 1, "partida": 100, "codigo_fallo": "no_es_partida"},
        {"lista": "partidas", "indice": 2, "partida": 700, "codigo_fallo": "partida_sin_fila_en_ambito"},
    ]
    assert r.editadas == []


def test_f026_r12_fallos_de_partida_por_codigo() -> None:
    r = resolver(ARBOL, FILAS, peticion(partidas=[
        editada(codigo="NO.EXISTE"), editada(codigo="12"), editada(codigo="11.02"), editada(codigo="SIN.FILA")]))
    assert r.fallos == [
        {"lista": "partidas", "indice": 0, "codigo": "NO.EXISTE", "codigo_fallo": "partida_no_encontrada"},
        {"lista": "partidas", "indice": 1, "codigo": "12", "codigo_fallo": "no_es_partida"},
        {"lista": "partidas", "indice": 2, "codigo": "11.02", "codigo_fallo": "partida_ambigua",
         "candidatos": [102, 301]},
        {"lista": "partidas", "indice": 3, "codigo": "SIN.FILA", "codigo_fallo": "partida_sin_fila_en_ambito"},
    ]


def test_f026_r12_candidatos_como_mucho_veinte_y_ordenados() -> None:
    arbol = [Nodo(1000 + i, 0, 1, "REP") for i in range(25, 0, -1)]
    r = resolver(arbol, {}, peticion(partidas=[editada(codigo="REP")]))
    assert MAX_CANDIDATOS == 20
    assert r.fallos[0]["candidatos"] == list(range(1001, 1021))


def test_f026_r12_capitulos_por_ide_y_por_codigo() -> None:
    r = resolver(ARBOL, FILAS, peticion(paquetes=[
        {"capitulo": 200, "nuevo_inicio": 202606}, {"codigo_capitulo": "11", "nuevo_inicio": 202607}]))
    assert r.fallos == []
    assert [(p.indice, p.nuevo_inicio, [m.paride for m in p.miembros], p.sin_fila) for p in r.paquetes] == [
        (0, 202606, [201, 211], 1), (1, 202607, [101, 102, 103], 0)]
    assert r.paquetes[0].miembros[0].codigo == "12.01" and r.paquetes[0].miembros[0].fila.ide == 2010


def test_f026_r12_fallos_de_capitulo() -> None:
    r = resolver(ARBOL, FILAS, peticion(paquetes=[
        {"capitulo": 99999, "nuevo_inicio": 202606}, {"capitulo": 101, "nuevo_inicio": 202606},
        {"codigo_capitulo": "NADA", "nuevo_inicio": 202606}, {"codigo_capitulo": "11.01", "nuevo_inicio": 202606},
        {"codigo_capitulo": "13", "nuevo_inicio": 202606}]))
    assert r.fallos == [
        {"lista": "paquetes", "indice": 0, "capitulo": 99999, "codigo_fallo": "capitulo_no_encontrado"},
        {"lista": "paquetes", "indice": 1, "capitulo": 101, "codigo_fallo": "no_es_capitulo"},
        {"lista": "paquetes", "indice": 2, "codigo": "NADA", "codigo_fallo": "capitulo_no_encontrado"},
        {"lista": "paquetes", "indice": 3, "codigo": "11.01", "codigo_fallo": "no_es_capitulo"},
        {"lista": "paquetes", "indice": 4, "codigo": "13", "codigo_fallo": "capitulo_ambiguo",
         "candidatos": [300, 400]},
    ]
    assert r.paquetes == []


def test_f026_r11g_descendientes_solo_partidas_varios_niveles_sin_el_capitulo() -> None:
    assert descendientes(ARBOL, 200) == [201, 211, 212]
    assert descendientes(ARBOL, 210) == [211, 212]
    assert descendientes(ARBOL, 101) == []
    assert descendientes(ARBOL, 99999) == []


def test_f026_r11g_ciclos_y_huerfanos_no_cuelgan() -> None:
    assert descendientes(ARBOL, 500) == [502]
    assert descendientes(ARBOL, 501) == [502]
    assert descendientes(ARBOL, 503) == []
    assert 600 not in descendientes(ARBOL, 0) and descendientes(ARBOL, 999) == [600]


def test_f026_r12_paquete_de_partidas_explicitas() -> None:
    r = resolver(ARBOL, FILAS, peticion(paquetes=[
        {"partidas": [{"partida": 101}, {"codigo": "12.01"}], "nuevo_inicio": 202606}]))
    assert r.fallos == [] and [m.paride for m in r.paquetes[0].miembros] == [101, 201]
    assert r.paquetes[0].sin_fila == 0


def test_f026_r12_partida_explicita_de_paquete_sin_fila_falla() -> None:
    r = resolver(ARBOL, FILAS, peticion(paquetes=[{"partidas": [{"partida": 700}], "nuevo_inicio": 202606}]))
    assert r.fallos == [{"lista": "paquetes", "indice": 0, "partida": 700,
                         "codigo_fallo": "partida_sin_fila_en_ambito"}]


def test_f026_r12_partida_repetida_en_partidas_por_ide_y_por_codigo() -> None:
    r = resolver(ARBOL, FILAS, peticion(partidas=[
        editada(partida=101), editada(codigo="11.01"), editada(partida=101)]))
    assert r.fallos == [
        {"lista": "partidas", "indice": 1, "codigo": "11.01", "codigo_fallo": "partida_repetida"},
        {"lista": "partidas", "indice": 2, "partida": 101, "codigo_fallo": "partida_repetida"},
    ]
    assert [e.indice for e in r.editadas] == [0]


def test_f026_r12_partida_repetida_en_dos_paquetes_y_via_capitulos() -> None:
    r = resolver(ARBOL, FILAS, peticion(paquetes=[
        {"partidas": [{"partida": 101}], "nuevo_inicio": 202606},
        {"codigo_capitulo": "11", "nuevo_inicio": 202607},
        {"capitulo": 200, "nuevo_inicio": 202608},
        {"capitulo": 210, "nuevo_inicio": 202609},
        {"partidas": [{"codigo": "12.01"}, {"codigo": "12.01"}], "nuevo_inicio": 202610}]))
    assert r.fallos == [
        {"lista": "paquetes", "indice": 1, "partida": 101, "codigo_fallo": "partida_repetida"},
        {"lista": "paquetes", "indice": 3, "partida": 211, "codigo_fallo": "partida_repetida"},
        {"lista": "paquetes", "indice": 4, "codigo": "12.01", "codigo_fallo": "partida_repetida"},
        {"lista": "paquetes", "indice": 4, "codigo": "12.01", "codigo_fallo": "partida_repetida"},
    ]


def test_f026_r12_d16b_editada_y_en_un_paquete_no_es_repetida() -> None:
    r = resolver(ARBOL, FILAS, peticion(partidas=[editada(partida=101)],
                                        paquetes=[{"capitulo": 100, "nuevo_inicio": 202606}]))
    assert r.fallos == []
    assert r.editadas[0].paride == 101 and 101 in [m.paride for m in r.paquetes[0].miembros]


def test_f026_r12_todos_los_fallos_juntos_en_orden() -> None:
    r = resolver(ARBOL, FILAS, peticion(
        partidas=[editada(partida=99999), editada(codigo="11.02")],
        paquetes=[{"capitulo": 101, "nuevo_inicio": 202606}, {"partidas": [{"partida": 700}], "nuevo_inicio": 202606}]))
    assert [(f["lista"], f["indice"], f["codigo_fallo"]) for f in r.fallos] == [
        ("partidas", 0, "partida_no_encontrada"), ("partidas", 1, "partida_ambigua"),
        ("paquetes", 0, "no_es_capitulo"), ("paquetes", 1, "partida_sin_fila_en_ambito"),
    ]
