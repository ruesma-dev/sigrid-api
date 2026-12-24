# tests/test_f023_estructura.py
"""
F-023 T6 · la estructura nueva (R12, R13; formatos.md §4): lista blanca de
`obrparpar`, herencia de `tipcos`, `ctride` y `caaide` del padre (0 en la raiz,
cadena si el padre tambien es nuevo), `pos` = mayor de los hermanos + 128 (o
128) en el orden de la peticion, `tex` con CRLF y `''` -> NULL, y filas vacias
solo en 3, 5 y 7 fase 0 con cabecera `act` 1 y `est` 0 (nunca 8, 9, 11).

T0 (escritorio) sin hacer: los valores salen de lo medido en produccion (PR7,
PR8, PR28); T0 los confirma o PARA.
"""
from __future__ import annotations

from typing import Any

from application.use_cases.presupuesto_statements import (
    PARAMETROS_OBRPARPAR,
    Nodo,
    fila_obrparpar,
    filas_vacias,
    nodos_nuevos,
    resolver,
    texto_de_nodo,
)
from domain.models.presupuesto_models import NodoIn


def nodo(ide: int, padide: int, tip: int, cod: str, pos: int, herencia: tuple[int, int, int] = (0, 0, 0)) -> Nodo:
    tipcos, ctride, caaide = herencia
    return Nodo(ide=ide, padide=padide, tip=tip, cod=cod, pos=pos, res="r", unimed="", tex=None, formul="",
                tipcos=tipcos, ctride=ctride, caaide=caaide)


ARBOL = [
    nodo(10, 0, 0, "CD", 128, (1, 7001, 8001)),
    nodo(11, 10, 1, "01.01", 128), nodo(12, 10, 1, "01.02", 640),
    nodo(20, 0, 0, "VACIO", 256, (2, 0, 0)),
]


def n(**campos: Any) -> NodoIn:
    if "codigo" in campos:
        campos.setdefault("tipo", "partida")
        campos.setdefault("resumen", "r")
    return NodoIn.model_validate(campos)


def plan(nodos: list[NodoIn]) -> dict[int, Any]:
    resolucion = resolver(ARBOL, nodos)
    assert resolucion.fallos == []
    return nodos_nuevos(ARBOL, resolucion.resueltos)


def test_f023_r12_pos_mayor_de_los_hermanos_mas_128_en_orden() -> None:
    nuevos = plan([n(codigo="01.03", padre_ide=10, medicion=1), n(codigo="01.04", padre_ide=10, medicion=1)])
    assert [nuevos[i].pos for i in (0, 1)] == [768, 896]


def test_f023_r12_primer_hijo_de_un_capitulo_128() -> None:
    nuevos = plan([n(codigo="X", tipo="capitulo", padre_ide=20)])
    assert nuevos[0].pos == 128


def test_f023_r12_hijos_de_un_capitulo_nuevo_128_y_256() -> None:
    nuevos = plan([n(ref="c", codigo="15", tipo="capitulo", padre_codigo="CD"),
                   n(codigo="15.01", padre_ref="c", medicion=1), n(codigo="15.02", padre_ref="c", medicion=2)])
    assert [nuevos[i].pos for i in (0, 1, 2)] == [768, 128, 256]


def test_f023_r12_en_la_raiz_tras_el_ultimo() -> None:
    nuevos = plan([n(codigo="CP", tipo="capitulo")])
    assert nuevos[0].pos == 384 and nuevos[0].padre_ide == 0


def test_f023_r12_herencia_del_padre_existente_nuevo_y_raiz() -> None:
    nuevos = plan([n(ref="c", codigo="15", tipo="capitulo", padre_ide=10), n(codigo="15.01", padre_ref="c",
                                                                             medicion=1),
                   n(codigo="RAIZ", tipo="capitulo")])
    assert nuevos[0].heredado == {"tipcos": 1, "ctride": 7001, "caaide": 8001}
    assert nuevos[1].heredado == {"tipcos": 1, "ctride": 7001, "caaide": 8001}
    assert nuevos[2].heredado == {"tipcos": 0, "ctride": 0, "caaide": 0}


def test_f023_r12_los_existentes_no_son_nuevos() -> None:
    assert plan([n(ide=11, medicion=3)]) == {}


def test_f023_r12_fila_de_obrparpar_lista_blanca() -> None:
    nuevos = plan([n(codigo="15.01", padre_ide=10, unidad="m2", texto="uno\ndos", medicion=1)])
    fila = fila_obrparpar(nuevos[0], ide=5000, padide=10, obride=1263034, haydes=1)
    assert tuple(fila) == PARAMETROS_OBRPARPAR
    assert fila == {"ide": 5000, "obride": 1263034, "padide": 10, "pos": 768, "tip": 1, "cod": "15.01", "res": "r",
                    "tex": "uno\r\ndos", "tipcos": 1, "ctride": 7001, "caaide": 8001, "unimed": "m2", "haydes": 1}


def test_f023_r12_sin_unidad_ni_texto() -> None:
    nuevos = plan([n(codigo="C", tipo="capitulo", padre_ide=10)])
    fila = fila_obrparpar(nuevos[0], ide=1, padide=10, obride=2, haydes=0)
    assert (fila["unimed"], fila["tex"], fila["tip"]) == ("", None, 0)


def test_f023_r12_texto_de_nodo_crlf_y_vacio_null() -> None:
    assert texto_de_nodo("a\nb\r\nc") == "a\r\nb\r\nc"
    assert texto_de_nodo("") is None
    assert texto_de_nodo(None) is None
    assert texto_de_nodo("a\r\n") == "a\r\n"


def test_f023_r13_filas_vacias_solo_en_los_ambitos_de_trabajo_abiertos() -> None:
    assert filas_vacias(7, frozenset({3, 5, 7})) == ([3, 5], [])
    assert filas_vacias(3, frozenset({3, 7})) == ([7], [5])
    assert filas_vacias(5, frozenset({5})) == ([], [3, 7])


def test_f023_r13_nunca_en_el_master_ni_en_otros_ambitos() -> None:
    creadas, omitidas = filas_vacias(7, frozenset({3, 5, 7, 8, 9, 11, 2}))
    assert creadas == [3, 5] and omitidas == []


def test_f023_r12_hijo_antes_que_su_padre_en_la_peticion() -> None:
    nuevos = plan([n(codigo="15.01", padre_ref="c", medicion=1),
                   n(ref="c", codigo="15", tipo="capitulo", padre_ide=10)])
    assert (nuevos[0].pos, nuevos[1].pos) == (128, 768)
    assert nuevos[0].heredado == {"tipcos": 1, "ctride": 7001, "caaide": 8001}
