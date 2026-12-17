# tests/test_f023_edicion.py
"""
F-023 T7 · editar un nodo existente (R11, D3, D14): solo `res`, `unimed` y `tex`
de `obrparpar`, `tex` con CRLF, `''` = NULL y CRLF = LF al comparar; nunca
`cod`, padre ni `pos`; aviso `nodo_comun_modificado` con los ambitos de sus
filas (master incluido); un nodo creado no avisa.
"""
from __future__ import annotations

from typing import Any

from application.use_cases.presupuesto_statements import (
    Nodo,
    aviso_nodo_comun,
    cambios_de_nodo,
    resolver,
)
from domain.models.presupuesto_models import NodoIn

EXISTENTE = Nodo(ide=13, padide=10, tip=1, cod="01.01", pos=128, res="Resumen", unimed="m2",
                 tex="linea uno\r\nlinea dos", formul="", tipcos=0, ctride=0, caaide=0)
SIN_NADA = Nodo(ide=14, padide=10, tip=1, cod="01.02", pos=256, res=None, unimed=None, tex=None, formul="",
                tipcos=0, ctride=0, caaide=0)
CAPITULO = Nodo(ide=10, padide=0, tip=0, cod="CD", pos=128, res="CD", unimed="", tex="", formul="", tipcos=0,
                ctride=0, caaide=0)


def edicion(**campos: Any):  # type: ignore[no-untyped-def]
    resuelto = resolver([EXISTENTE, SIN_NADA, CAPITULO], [NodoIn.model_validate(campos)]).resueltos[0]
    assert resuelto is not None
    return cambios_de_nodo(resuelto)


def test_f023_r11_sin_cambios_si_todo_es_igual() -> None:
    assert edicion(ide=13, resumen="Resumen", unidad="m2", texto="linea uno\nlinea dos") is None
    assert edicion(ide=13) is None
    assert edicion(ide=13, medicion=4) is None


def test_f023_r11_reenviar_el_mismo_texto_con_lf_no_cambia_nada() -> None:
    assert edicion(ide=13, texto="linea uno\nlinea dos") is None
    assert edicion(ide=13, texto="linea uno\r\nlinea dos") is None


def test_f023_r11_vacio_y_null_son_iguales() -> None:
    assert edicion(ide=14, unidad="", texto="") is None
    assert edicion(ide=10, texto="") is None


def test_f023_r11_cambia_solo_lo_que_difiere_y_escribe_los_tres() -> None:
    cambio = edicion(ide=13, resumen="Otro resumen")
    assert cambio is not None
    assert cambio.campos == ["resumen"]
    assert (cambio.ide, cambio.res, cambio.unimed, cambio.tex) == (13, "Otro resumen", "m2", "linea uno\r\nlinea dos")


def test_f023_r11_texto_con_crlf_y_vacio_a_null() -> None:
    cambio = edicion(ide=13, unidad="ud", texto="a\nb")
    assert cambio is not None and cambio.campos == ["unidad", "texto"]
    assert (cambio.unimed, cambio.tex) == ("ud", "a\r\nb")
    cambio = edicion(ide=13, texto="")
    assert cambio is not None and cambio.campos == ["texto"] and cambio.tex is None


def test_f023_r11_por_codigo_tambien_edita() -> None:
    cambio = edicion(codigo="01.01", tipo="partida", resumen="Nuevo", padre_ide=10)
    assert cambio is not None and cambio.campos == ["resumen"]


def test_f023_r11_un_nodo_nuevo_no_se_edita() -> None:
    assert edicion(codigo="09", tipo="capitulo", resumen="x", padre_ide=10) is None


def test_f023_r11_aviso_nodo_comun_modificado_con_los_ambitos() -> None:
    cambio = edicion(ide=13, resumen="Otro")
    assert cambio is not None
    assert aviso_nodo_comun(2, cambio, [11, 3, 8, 7, 5, 3]) == {
        "codigo": "nodo_comun_modificado", "indice": 2, "ide": 13, "campos": ["resumen"], "ambitos": [3, 5, 7, 8, 11]}
