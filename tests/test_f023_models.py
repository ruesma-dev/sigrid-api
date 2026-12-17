# tests/test_f023_models.py
"""
F-023 T2 · el contrato de `POST /api/sigrid/presupuesto` (R1, R2, R39): un caso
por regla de R2, con un caracter fuera de cp1252 en cada texto, y el error de
dominio `PresupuestoError` con su conjunto cerrado de codigos.

Por D5b (a) (T0 sin confirmar el formato de `med`), el contrato NO admite
`medicion_desglose`: solo `medicion` y `desglose_existente` (`borrar`/`dejar`).
"""
from __future__ import annotations

import copy
from typing import Any

import pytest
from pydantic import ValidationError

from domain.models.presupuesto_models import (
    CODIGOS_AVISO,
    CODIGOS_FALLO,
    CODIGOS_PRESUPUESTO,
    LineaDesIn,
    NodoIn,
    PresupuestoError,
    PresupuestoRequest,
)

FUERA_DE_CP1252 = "中"  # un ideograma: no cabe en la pagina 1252


def cuerpo(**cambios: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "database": "ruesma", "usu": "prueba", "empresa": 1, "cod_obra": "180501", "ambito": 7, "fase": 0,
        "referencia_externa": "PRE-180501-0001",
        "nodos": [
            {"ref": "c15", "codigo": "15", "tipo": "capitulo", "resumen": "Capítulo de prueba", "padre_codigo": "CD"},
            {"codigo": "15.02", "tipo": "partida", "resumen": "Partida B", "unidad": "ud", "padre_ref": "c15",
             "medicion": 2,
             "descomposicion": [
                 {"codigo": "MT01", "resumen": "Material", "unidad": "ud", "precio": 10, "rendimiento": 1, "tipo": 10,
                  "codigo_alternativo": "HORM", "texto": "Texto largo\nde dos líneas"},
                 {"codigo": "%MA", "resumen": "Medios auxiliares", "rendimiento": 0.02, "tipo": 13}]},
            {"ide": 252220, "medicion": 1200, "resumen": "Otro resumen"},
        ],
    }
    base.update(cambios)
    return base


def valida(datos: dict[str, Any]) -> PresupuestoRequest:
    return PresupuestoRequest.model_validate(datos)


def invalida(datos: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        PresupuestoRequest.model_validate(datos)


def con_nodo(indice: int, **cambios: Any) -> dict[str, Any]:
    datos = cuerpo()
    nodo = copy.deepcopy(datos["nodos"][indice])
    for clave, valor in cambios.items():
        if valor is None:
            nodo.pop(clave, None)
        else:
            nodo[clave] = valor
    datos["nodos"][indice] = nodo
    return datos


def con_linea(**cambios: Any) -> dict[str, Any]:
    datos = cuerpo()
    linea = datos["nodos"][1]["descomposicion"][0]
    for clave, valor in cambios.items():
        if valor is None:
            linea.pop(clave, None)
        else:
            linea[clave] = valor
    return datos


# --------------------------------------------------------------------------- #
# R1 y lo valido
# --------------------------------------------------------------------------- #

def test_f023_r2_el_ejemplo_de_design_es_valido_y_la_previa_por_defecto() -> None:
    peticion = valida(cuerpo())
    assert peticion.commit is False
    assert len(peticion.nodos) == 3
    assert peticion.nodos[2].ide == 252220


def test_f023_r1_campo_desconocido_es_invalido() -> None:
    invalida(cuerpo(sobra=1))
    invalida(con_nodo(2, sobra=1))
    invalida(con_linea(sobra=1))


def test_f023_r1_numeros_estrictos() -> None:
    invalida(cuerpo(empresa="1"))
    invalida(cuerpo(ambito="7"))
    invalida(cuerpo(commit="true"))
    invalida(con_nodo(2, medicion="1200"))
    invalida(con_nodo(2, ide="252220"))
    invalida(con_linea(precio="10"))
    invalida(con_nodo(2, medicion=True))
    invalida(con_nodo(2, medicion=float("nan")))


def test_f023_r5_d5b_el_contrato_no_admite_medicion_desglose() -> None:
    """D5b (a): sin T0 confirmado, el desglose no se escribe; el campo no existe."""
    invalida(con_nodo(2, medicion=None, medicion_desglose=[{"comentario": "x", "uds": 1}]))


# --------------------------------------------------------------------------- #
# R2 · cabecera de la peticion
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("ambito", [1, 2, 4, 8, 9, 11, 0])
def test_f023_r2_ambito_solo_3_5_7(ambito: int) -> None:
    invalida(cuerpo(ambito=ambito))


@pytest.mark.parametrize("ambito", [3, 5, 7])
def test_f023_r2_ambitos_validos(ambito: int) -> None:
    datos = cuerpo(ambito=ambito)
    if ambito == 3:
        datos["nodos"][1].pop("descomposicion")
    assert valida(datos).ambito == ambito


@pytest.mark.parametrize("fase", [1, -1, 6])
def test_f023_r2_solo_fase_0(fase: int) -> None:
    invalida(cuerpo(fase=fase))


def test_f023_r2_la_fase_es_obligatoria() -> None:
    datos = cuerpo()
    datos.pop("fase")
    invalida(datos)


@pytest.mark.parametrize("referencia", ["", "x" * 41, "a|b", "a\nb", "a\rb", f"a{FUERA_DE_CP1252}"])
def test_f023_r2_referencia_externa(referencia: str) -> None:
    invalida(cuerpo(referencia_externa=referencia))


def test_f023_r2_referencia_externa_de_40_vale() -> None:
    assert valida(cuerpo(referencia_externa="x" * 40)).referencia_externa == "x" * 40


def test_f023_r2_al_menos_un_nodo() -> None:
    invalida(cuerpo(nodos=[]))


# --------------------------------------------------------------------------- #
# R2 · nodos
# --------------------------------------------------------------------------- #

def test_f023_r2_nodo_con_ide_y_codigo_o_sin_ninguno() -> None:
    invalida(con_nodo(2, codigo="99", tipo="partida"))
    invalida(con_nodo(2, ide=None))


def test_f023_r2_ide_positivo() -> None:
    invalida(con_nodo(2, ide=0))


@pytest.mark.parametrize("codigo", ["", " 15", "15 ", "x" * 25, f"1{FUERA_DE_CP1252}"])
def test_f023_r2_codigo_sin_blancos_extremos_y_de_1_a_24(codigo: str) -> None:
    invalida(con_nodo(0, codigo=codigo))


def test_f023_r2_codigo_exige_tipo_y_resumen() -> None:
    invalida(con_nodo(0, tipo=None))
    invalida(con_nodo(0, resumen=None))
    invalida(con_nodo(0, tipo="otro"))


def test_f023_r2_con_ide_no_hay_tipo_ni_padre() -> None:
    invalida(con_nodo(2, tipo="partida"))
    invalida(con_nodo(2, padre_ide=5))
    invalida(con_nodo(2, padre_codigo="CD"))
    invalida(con_nodo(2, padre_ref="c15"))


def test_f023_r2_como_mucho_un_padre() -> None:
    invalida(con_nodo(0, padre_ide=7))
    invalida(con_nodo(1, padre_codigo="CD"))


def test_f023_r2_sin_padre_vale_la_raiz() -> None:
    assert valida(con_nodo(0, padre_codigo=None)).nodos[0].padre_codigo is None


def test_f023_r2_padre_ide_positivo() -> None:
    invalida(con_nodo(0, padre_codigo=None, padre_ide=0))


def test_f023_r2_ref_unica_y_de_1_a_24() -> None:
    invalida(con_nodo(1, ref="c15"))
    invalida(con_nodo(0, ref=""))
    invalida(con_nodo(0, ref="x" * 25))


@pytest.mark.parametrize(("campo", "largo"), [("resumen", 129), ("unidad", 9), ("texto", 32001)])
def test_f023_r2_largos_de_los_textos_del_nodo(campo: str, largo: int) -> None:
    invalida(con_nodo(2, **{campo: "x" * largo}))
    assert getattr(valida(con_nodo(2, **{campo: "x" * (largo - 1)})).nodos[2], campo) == "x" * (largo - 1)


def test_f023_r2_resumen_no_vacio() -> None:
    invalida(con_nodo(2, resumen=""))


@pytest.mark.parametrize("campo", ["resumen", "unidad", "texto"])
def test_f023_r2_textos_del_nodo_en_cp1252(campo: str) -> None:
    invalida(con_nodo(2, **{campo: f"a{FUERA_DE_CP1252}"}))
    assert getattr(valida(con_nodo(2, **{campo: "añ€"})).nodos[2], campo) == "añ€"


def test_f023_r2_capitulo_sin_nada_de_fila() -> None:
    for campo, valor in (("medicion", 1), ("precio", 1), ("desglose_existente", "dejar"),
                         ("descomposicion", []), ("cambios_descomposicion", [{"rendimiento": 1}])):
        invalida(con_nodo(0, **{campo: valor}))


def test_f023_r2_desglose_existente() -> None:
    invalida(con_nodo(2, desglose_existente="otro"))
    invalida(con_nodo(2, desglose_existente="dejar"))  # dejar con medicion
    assert valida(con_nodo(2, desglose_existente="borrar")).nodos[2].desglose_existente == "borrar"
    assert valida(con_nodo(2, medicion=None, desglose_existente="dejar", precio=3)).nodos[2].desglose_existente == "dejar"


def test_f023_r2_descomposicion_xor_cambios() -> None:
    invalida(con_nodo(1, cambios_descomposicion=[{"rendimiento": 1}]))


def test_f023_r2_como_mucho_500_lineas() -> None:
    linea = {"codigo": "X", "rendimiento": 1}
    invalida(con_nodo(1, descomposicion=[linea] * 501))
    assert len(valida(con_nodo(1, descomposicion=[linea] * 500)).nodos[1].descomposicion or []) == 500
    invalida(con_nodo(1, descomposicion=None, cambios_descomposicion=[linea] * 501))


@pytest.mark.parametrize(("valor", "ok"), [(10**9, True), (-(10**9), True), (10**9 + 1, False), (0.123456, True),
                                           (0.1234567, False)])
def test_f023_r2_cotas_de_la_medicion(valor: float, ok: bool) -> None:
    datos = con_nodo(2, medicion=valor)
    if ok:
        assert valida(datos).nodos[2].medicion == valor
    else:
        invalida(datos)


@pytest.mark.parametrize(("valor", "ok"), [(10**12, True), (10**12 + 1, False), (-1.5, True), (1.0000001, False)])
def test_f023_r2_cotas_del_precio(valor: float, ok: bool) -> None:
    datos = con_nodo(2, precio=valor)
    if ok:
        assert valida(datos).nodos[2].precio == valor
    else:
        invalida(datos)


# --------------------------------------------------------------------------- #
# R2 · lineas de descomposicion
# --------------------------------------------------------------------------- #

def test_f023_r2_rendimiento_obligatorio_en_linea_nueva() -> None:
    invalida(con_linea(rendimiento=None))
    datos = con_nodo(1, descomposicion=None, cambios_descomposicion=[{"codigo": "X"}])
    invalida(datos)
    # Con `linea` (y su huella) no es nueva: no hace falta.
    datos = con_nodo(1, descomposicion=None,
                     cambios_descomposicion=[{"linea": 1, "huella": "171f4cd1bf2ea713", "precio": 26}])
    assert valida(datos).nodos[1].cambios_descomposicion[0].linea == 1  # type: ignore[index]


def test_f023_r2_linea_y_huella_van_juntas_y_solo_en_cambios() -> None:
    invalida(con_nodo(1, descomposicion=None, cambios_descomposicion=[{"linea": 1, "precio": 1}]))
    invalida(con_nodo(1, descomposicion=None, cambios_descomposicion=[{"huella": "171f4cd1bf2ea713", "precio": 1,
                                                                        "rendimiento": 1}]))
    invalida(con_linea(linea=1, huella="171f4cd1bf2ea713"))
    invalida(con_nodo(1, descomposicion=None, cambios_descomposicion=[{"linea": 0, "huella": "171f4cd1bf2ea713"}]))
    invalida(con_nodo(1, descomposicion=None, cambios_descomposicion=[{"linea": 1, "huella": "XYZ"}]))


@pytest.mark.parametrize("tipo", [0, 1, 2, 5, 12, 14])
def test_f023_r2_tipo_de_linea(tipo: int) -> None:
    invalida(con_linea(tipo=tipo))


@pytest.mark.parametrize("tipo", [3, 4, 8, 9, 10, 11, 13])
def test_f023_r2_tipos_de_linea_validos(tipo: int) -> None:
    assert valida(con_linea(tipo=tipo)).nodos[1].descomposicion[0].tipo == tipo  # type: ignore[index]


def test_f023_r2_factor_positivo() -> None:
    invalida(con_linea(factor=0))
    invalida(con_linea(factor=-1))
    assert valida(con_linea(factor=1.2)).nodos[1].descomposicion[0].factor == 1.2  # type: ignore[index]


@pytest.mark.parametrize(("campo", "largo"), [("codigo", 25), ("resumen", 129), ("unidad", 9),
                                              ("codigo_alternativo", 25), ("naturaleza", 25), ("texto", 4001)])
def test_f023_r2_largos_de_la_linea(campo: str, largo: int) -> None:
    invalida(con_linea(**{campo: "x" * largo}))
    valida(con_linea(**{campo: "x" * (largo - 1)}))


@pytest.mark.parametrize("campo", ["codigo", "resumen", "unidad", "codigo_alternativo", "naturaleza", "texto"])
def test_f023_r2_textos_de_la_linea_sin_barra_ni_virgulilla_y_en_cp1252(campo: str) -> None:
    invalida(con_linea(**{campo: "a|b"}))
    invalida(con_linea(**{campo: "a~b"}))
    invalida(con_linea(**{campo: f"a{FUERA_DE_CP1252}"}))


@pytest.mark.parametrize("campo", ["codigo", "resumen", "unidad", "codigo_alternativo", "naturaleza"])
def test_f023_r2_saltos_solo_en_el_texto_de_la_linea(campo: str) -> None:
    invalida(con_linea(**{campo: "a\nb"}))
    invalida(con_linea(**{campo: "a\rb"}))


def test_f023_r2_el_texto_de_la_linea_admite_saltos() -> None:
    assert valida(con_linea(texto="a\r\nb")).nodos[1].descomposicion[0].texto == "a\r\nb"  # type: ignore[index]


@pytest.mark.parametrize("campo", ["precio", "rendimiento", "factor"])
def test_f023_r2_numeros_de_la_linea_con_6_decimales(campo: str) -> None:
    invalida(con_linea(**{campo: 1.0000001}))


def test_f023_r2_cotas_de_la_linea() -> None:
    invalida(con_linea(precio=10**12 + 1))
    invalida(con_linea(rendimiento=10**9 + 1))
    invalida(con_linea(factor=10**9 + 1))


def test_f023_r2_codigo_de_linea_no_vacio() -> None:
    invalida(con_linea(codigo=""))


# --------------------------------------------------------------------------- #
# R39 · el error de dominio
# --------------------------------------------------------------------------- #

def test_f023_r39_presupuesto_error_con_codigo_conocido() -> None:
    error = PresupuestoError("x", codigo="nodos_no_validos", details={"nodos": [{"indice": 0}]})
    assert error.codigo == "nodos_no_validos"
    assert error.details == {"nodos": [{"indice": 0}]}
    with pytest.raises(ValueError):
        PresupuestoError("x", codigo="inventado")


def test_f023_r10_los_conjuntos_de_codigos_cerrados() -> None:
    assert {"nodo_no_encontrado", "no_es_partida", "padre_no_encontrado", "padre_ambiguo", "padre_no_es_capitulo",
            "ref_desconocida", "ref_circular", "codigo_ambiguo", "tipo_distinto", "nodo_repetido", "partida_sin_fila",
            "medicion_desglosada", "descomposicion_no_legible", "partida_con_formula", "descomposicion_de_compras",
            "linea_no_encontrada", "linea_no_coincide", "naturaleza_no_encontrada"} == CODIGOS_FALLO
    assert {"escritura_presupuesto_deshabilitada", "base_de_datos_no_permitida",
            "descomposicion_de_coste_no_disponible", "usuario_no_valido", "demasiados_nodos", "demasiadas_filas",
            "obra_no_encontrada", "fase_sin_cabecera", "fase_no_activa", "fase_cerrada", "nodos_no_validos",
            "bloqueo_no_disponible", "colision_de_clave", "tiempo_agotado",
            "filas_afectadas_inesperadas"} == CODIGOS_PRESUPUESTO
    assert {"nodo_comun_modificado", "nodo_en_raiz", "filas_vacias_omitidas", "lineas_ya_presentes",
            "planificacion_compras_recalculada", "descomposicion_no_cuadra", "precio_recalculado",
            "proporcionales_por_recalcular", "importe_planificado_cambia"} == CODIGOS_AVISO


def test_f023_r2_tipos_exportados() -> None:
    assert NodoIn.model_config["extra"] == "forbid"
    assert LineaDesIn.model_config["extra"] == "forbid"
