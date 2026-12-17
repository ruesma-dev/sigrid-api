# tests/test_f023_resolver.py
"""
F-023 T5 · resolver los nodos de la peticion (R9, R10): por `ide`, o por padre y
codigo (padre por `ide`, por codigo o por `ref`; sin padre, la raiz), codigos
comparados como la base (sin distinguir mayusculas ni blancos finales) y TODOS
los fallos de nodo acumulados con `indice`, `ref` y `candidatos`; y el orden de
creacion por niveles (padres antes que hijos).
"""
from __future__ import annotations

from typing import Any

from application.use_cases.presupuesto_statements import (
    MAX_CANDIDATOS,
    Nodo,
    orden_de_creacion,
    resolver,
)
from domain.models.presupuesto_models import NodoIn


def nodo(ide: int, padide: int, tip: int, cod: str, pos: int = 128) -> Nodo:
    return Nodo(ide=ide, padide=padide, tip=tip, cod=cod, pos=pos, res="r", unimed="", tex=None, formul="",
                tipcos=0, ctride=0, caaide=0)


ARBOL = [
    nodo(10, 0, 0, "CD"),
    nodo(11, 10, 0, "05.01"), nodo(12, 10, 0, "05.01  "),
    nodo(13, 10, 1, "01.01"),
    nodo(14, 10, 0, "cd.02"),
    nodo(15, 10, 1, "DUP"), nodo(16, 10, 1, "dup"),
    nodo(17, 14, 1, "02.01"),
    nodo(18, 0, 0, "CI"),
]


def n(**campos: Any) -> NodoIn:
    if "codigo" in campos:
        campos.setdefault("tipo", "partida")
        campos.setdefault("resumen", "r")
    return NodoIn.model_validate(campos)


def fallos(nodos: list[NodoIn]) -> list[tuple[int, str]]:
    return [(f["indice"], f["codigo_fallo"]) for f in resolver(ARBOL, nodos).fallos]


def test_f023_r9_por_ide() -> None:
    resolucion = resolver(ARBOL, [n(ide=13)])
    assert resolucion.fallos == []
    assert resolucion.resueltos[0].ide == 13 and resolucion.resueltos[0].existente is not None


def test_f023_r10_ide_que_no_es_de_la_obra() -> None:
    assert fallos([n(ide=999)]) == [(0, "nodo_no_encontrado")]


def test_f023_r9_por_codigo_bajo_padre_ide_existente_y_nuevo() -> None:
    resolucion = resolver(ARBOL, [n(codigo="01.01", padre_ide=10), n(codigo="01.02", padre_ide=10)])
    assert resolucion.fallos == []
    existente, nueva = resolucion.resueltos
    assert (existente.ide, existente.padre_ide) == (13, 10)
    assert (nueva.ide, nueva.padre_ide, nueva.padre_indice, nueva.tip) == (None, 10, None, 1)


def test_f023_r9_codigos_como_la_base_sin_mayusculas_ni_blancos_finales() -> None:
    resolucion = resolver(ARBOL, [n(codigo="CD.02", tipo="capitulo", padre_codigo="cd"),
                                  n(codigo="02.01", padre_codigo="CD.02")])
    assert resolucion.fallos == []
    assert [r.ide for r in resolucion.resueltos] == [14, 17]


def test_f023_r9_cd01_frente_a_CD01_es_el_mismo_nodo() -> None:
    resolucion = resolver(ARBOL, [n(codigo="cd.01", tipo="capitulo", padre_ide=10),
                                  n(codigo="CD.01", tipo="capitulo", padre_ide=10)])
    assert [(f["indice"], f["codigo_fallo"]) for f in resolucion.fallos] == [(1, "nodo_repetido")]


def test_f023_r9_sin_padre_es_la_raiz() -> None:
    resolucion = resolver(ARBOL, [n(codigo="CI", tipo="capitulo"), n(codigo="CP", tipo="capitulo")])
    assert resolucion.fallos == []
    assert [(r.ide, r.padre_ide) for r in resolucion.resueltos] == [(18, 0), (None, 0)]


def test_f023_r9_padre_por_ref_de_un_nodo_nuevo() -> None:
    resolucion = resolver(ARBOL, [n(codigo="02.01", padre_ref="c"),
                                  n(ref="c", codigo="15", tipo="capitulo", padre_codigo="CD")])
    assert resolucion.fallos == []
    hija, capitulo = resolucion.resueltos
    assert (hija.ide, hija.padre_ide, hija.padre_indice) == (None, None, 1)
    assert (capitulo.ide, capitulo.padre_ide) == (None, 10)


def test_f023_r9_padre_por_ref_de_un_capitulo_existente() -> None:
    resolucion = resolver(ARBOL, [n(ref="c", ide=14), n(codigo="02.01", padre_ref="c")])
    assert resolucion.fallos == []
    assert resolucion.resueltos[1].ide == 17


def test_f023_r10_fallos_de_padre() -> None:
    assert fallos([n(codigo="X", padre_ide=999)]) == [(0, "padre_no_encontrado")]
    assert fallos([n(codigo="X", padre_ide=13)]) == [(0, "padre_no_es_capitulo")]
    assert fallos([n(codigo="X", padre_codigo="NADA")]) == [(0, "padre_no_encontrado")]
    assert fallos([n(codigo="X", padre_codigo="DUP")]) == [(0, "padre_no_es_capitulo")]
    assert fallos([n(codigo="X", padre_ref="nadie")]) == [(0, "ref_desconocida")]
    assert fallos([n(ref="p", codigo="Y", padre_ide=10), n(codigo="X", padre_ref="p")]) == [
        (1, "padre_no_es_capitulo")]


def test_f023_r10_padre_ambiguo_con_candidatos() -> None:
    resolucion = resolver(ARBOL, [n(codigo="X", padre_codigo="05.01")])
    assert resolucion.fallos == [{"indice": 0, "ref": None, "codigo_fallo": "padre_ambiguo", "candidatos": [11, 12]}]


def test_f023_r10_candidatos_como_mucho_20() -> None:
    arbol = [nodo(100 + i, 0, 0, "MUCHOS") for i in range(25)]
    resolucion = resolver(arbol, [n(codigo="X", padre_codigo="MUCHOS")])
    assert resolucion.fallos[0]["candidatos"] == list(range(100, 100 + MAX_CANDIDATOS))


def test_f023_r10_ref_circular() -> None:
    assert ("ref_circular" in {c for _i, c in fallos([
        n(ref="a", codigo="A", tipo="capitulo", padre_ref="b"),
        n(ref="b", codigo="B", tipo="capitulo", padre_ref="a")])})
    assert fallos([n(ref="a", codigo="A", tipo="capitulo", padre_ref="a")]) == [(0, "ref_circular")]


def test_f023_r10_codigo_ambiguo_y_tipo_distinto() -> None:
    resolucion = resolver(ARBOL, [n(codigo="DUP", padre_ide=10)])
    assert resolucion.fallos == [{"indice": 0, "ref": None, "codigo_fallo": "codigo_ambiguo", "candidatos": [15, 16]}]
    assert fallos([n(codigo="01.01", tipo="capitulo", padre_ide=10)]) == [(0, "tipo_distinto")]


def test_f023_r10_nodo_repetido_por_ide_y_por_codigo() -> None:
    assert fallos([n(ide=13), n(codigo="01.01", padre_codigo="CD")]) == [(1, "nodo_repetido")]
    assert fallos([n(codigo="N", padre_ide=10), n(codigo="N", padre_codigo="CD")]) == [(1, "nodo_repetido")]


def test_f023_r10_no_es_partida_si_trae_fila() -> None:
    assert fallos([n(ide=14, medicion=1)]) == [(0, "no_es_partida")]
    assert fallos([n(ide=14, resumen="otro")]) == []


def test_f023_r10_todos_los_fallos_juntos_con_ref() -> None:
    resolucion = resolver(ARBOL, [n(ref="uno", ide=999), n(codigo="X", padre_ide=13), n(ide=13),
                                  n(ref="cuatro", codigo="Y", padre_ref="nadie")])
    assert [(f["indice"], f["ref"], f["codigo_fallo"]) for f in resolucion.fallos] == [
        (0, "uno", "nodo_no_encontrado"), (1, None, "padre_no_es_capitulo"), (3, "cuatro", "ref_desconocida")]


def test_f023_t5_orden_de_creacion_por_niveles() -> None:
    resolucion = resolver(ARBOL, [
        n(codigo="15.01.01", padre_ref="sub"),
        n(ref="sub", codigo="15.01", tipo="capitulo", padre_ref="c15"),
        n(ref="c15", codigo="15", tipo="capitulo", padre_codigo="CD"),
        n(codigo="01.02", padre_ide=10),
        n(ide=13),
    ])
    assert resolucion.fallos == []
    assert orden_de_creacion(resolucion.resueltos) == [[2, 3], [1], [0]]
