# tests/test_f026_models.py
"""
F-026 T2 · el contrato de `POST /api/sigrid/planificacion` (R1, R2, R27): un
cuerpo no valido es `ValidationError` (la ruta lo vuelve 400 sin eco); un caso
por regla de R2. `PlanificacionError` solo admite sus codigos.

Sin red ni base: solo el modelo Pydantic.
"""
from __future__ import annotations

import copy
from typing import Any

import pytest
from pydantic import ValidationError

from domain.models.planificacion_models import (
    CODIGOS_AVISO,
    CODIGOS_FALLO,
    CODIGOS_PLANIFICACION,
    PlanificacionError,
    PlanificacionRequest,
)


def peticion(**cambios: Any) -> dict[str, Any]:
    datos: dict[str, Any] = {
        "database": "ruesma", "usu": "prueba", "empresa": 1, "cod_obra": "180501", "ambito": 3,
        "unidad": "porcentaje",
        "partidas": [{"codigo": "11.02", "meses": [{"mes": 202605, "valor": 40}, {"mes": 202607, "valor": 60}]}],
    }
    datos.update(cambios)
    return datos


def valida(datos: dict[str, Any]) -> PlanificacionRequest:
    return PlanificacionRequest.model_validate(datos)


def invalida(datos: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        PlanificacionRequest.model_validate(datos)


def test_f026_r1_la_peticion_de_ejemplo_del_diseno_es_valida() -> None:
    datos = {
        "database": "ruesma", "usu": "prueba", "commit": False, "empresa": 1, "cod_obra": "180501", "ambito": 3,
        "cabecera": {"inicio": {"modo": "mover", "mes": 202605}, "fin": 202703},
        "paquetes": [{"codigo_capitulo": "12", "nuevo_inicio": 202610},
                     {"partidas": [{"partida": 1234567}], "nuevo_inicio": 202606}],
        "unidad": "porcentaje",
        "partidas": [{"codigo": "11.02", "meses": [{"mes": 202605, "valor": 40}, {"mes": 202607, "valor": 60}]}],
    }
    request = valida(datos)
    assert request.ambito == 3 and request.commit is False
    assert request.cabecera is not None and request.cabecera.inicio is not None
    assert request.cabecera.inicio.modo == "mover" and request.cabecera.fin == 202703
    assert request.paquetes[0].codigo_capitulo == "12" and request.paquetes[1].partidas is not None
    assert request.partidas[0].meses[1].valor == 60


def test_f026_r3_commit_por_defecto_es_falso() -> None:
    assert valida(peticion()).commit is False


@pytest.mark.parametrize("ambito", [None, 5, 0, "3", [3, 7], [3], 3.0, True])
def test_f026_r2_ambito_tiene_que_ser_el_entero_3_o_7(ambito: Any) -> None:
    datos = peticion(ambito=ambito)
    if ambito is None:
        datos.pop("ambito")
    invalida(datos)


@pytest.mark.parametrize("ambito", [3, 7])
def test_f026_r2_ambito_3_y_7_valen(ambito: int) -> None:
    assert valida(peticion(ambito=ambito)).ambito == ambito


@pytest.mark.parametrize("raiz", [{"planificaciones": []}, {"nuevo_inicio": 202605}, {"otra": 1}])
def test_f026_r1_r2_campos_desconocidos_en_la_raiz(raiz: dict[str, Any]) -> None:
    invalida(peticion(**raiz))


@pytest.mark.parametrize("cambio", [
    {"partidas": [], "paquetes": []},
    {"partidas": [], "cabecera": {}},
    {"partidas": [], "cabecera": {"inicio": None, "fin": None}},
])
def test_f026_r2_sin_ninguna_operacion(cambio: dict[str, Any]) -> None:
    invalida(peticion(**cambio))


@pytest.mark.parametrize("cabecera", [
    {"inicio": {"modo": "mover", "mes": 202605}},
    {"inicio": {"modo": "ampliar", "mes": 202605}},
    {"fin": 202703},
])
def test_f026_r2_cada_operacion_de_cabecera_basta(cabecera: dict[str, Any]) -> None:
    request = valida(peticion(partidas=[], unidad=None, cabecera=cabecera))
    assert request.partidas == []


def test_f026_r2_un_paquete_solo_basta() -> None:
    request = valida(peticion(partidas=[], unidad=None, paquetes=[{"capitulo": 7, "nuevo_inicio": 202606}]))
    assert request.paquetes[0].capitulo == 7


@pytest.mark.parametrize("inicio", [
    {"modo": "desplazar", "mes": 202605}, {"mes": 202605}, {"modo": "mover"}, 202605,
    {"modo": "mover", "mes": 202605, "otro": 1}, {"modo": "MOVER", "mes": 202605},
])
def test_f026_r2_inicio_es_modo_y_mes(inicio: Any) -> None:
    invalida(peticion(cabecera={"inicio": inicio}))


@pytest.mark.parametrize("mes", [202613, 202600, 199912, 210101, 20260501, 2026, "202605", 202605.0, -202605])
def test_f026_r2_meses_aaaamm(mes: Any) -> None:
    invalida(peticion(cabecera={"fin": mes}))
    invalida(peticion(cabecera={"inicio": {"modo": "mover", "mes": mes}}))
    invalida(peticion(paquetes=[{"capitulo": 1, "nuevo_inicio": mes}]))
    invalida(peticion(partidas=[{"codigo": "1", "meses": [{"mes": mes, "valor": 1}]}]))


@pytest.mark.parametrize("mes", [200001, 210012, 202612])
def test_f026_r2_bordes_de_mes_validos(mes: int) -> None:
    assert valida(peticion(cabecera={"fin": mes})).cabecera.fin == mes  # type: ignore[union-attr]


@pytest.mark.parametrize("unidad", [None, "PORCENTAJE", "euros", 1])
def test_f026_r2_con_partidas_la_unidad_es_obligatoria(unidad: Any) -> None:
    datos = peticion(unidad=unidad)
    if unidad is None:
        datos.pop("unidad")
    invalida(datos)


def test_f026_r2_sin_partidas_la_unidad_no_hace_falta() -> None:
    datos = peticion(partidas=[], cabecera={"fin": 202703})
    datos.pop("unidad")
    assert valida(datos).unidad is None


@pytest.mark.parametrize("partida", [
    {"meses": []},
    {"partida": 1, "codigo": "1", "meses": []},
    {"partida": 0, "meses": []},
    {"partida": -3, "meses": []},
    {"partida": "12", "meses": []},
    {"codigo": "", "meses": []},
    {"codigo": "x" * 25, "meses": []},
    {"codigo": "1"},
])
def test_f026_r2_partida_xor_codigo(partida: dict[str, Any]) -> None:
    invalida(peticion(partidas=[partida]))


def test_f026_r2_codigo_de_24_vale() -> None:
    assert valida(peticion(partidas=[{"codigo": "x" * 24, "meses": []}])).partidas[0].codigo == "x" * 24


@pytest.mark.parametrize("paquete", [
    {"nuevo_inicio": 202606},
    {"capitulo": 1, "codigo_capitulo": "12", "nuevo_inicio": 202606},
    {"capitulo": 1, "partidas": [{"partida": 2}], "nuevo_inicio": 202606},
    {"codigo_capitulo": "12", "partidas": [{"partida": 2}], "nuevo_inicio": 202606},
    {"capitulo": 1},
    {"partidas": [], "nuevo_inicio": 202606},
    {"partidas": [{"partida": 2, "codigo": "1"}], "nuevo_inicio": 202606},
    {"partidas": [{}], "nuevo_inicio": 202606},
    {"capitulo": 0, "nuevo_inicio": 202606},
    {"codigo_capitulo": "", "nuevo_inicio": 202606},
    {"partidas": [{"partida": 2, "meses": []}], "nuevo_inicio": 202606},
])
def test_f026_r2_paquete_con_exactamente_un_selector(paquete: dict[str, Any]) -> None:
    invalida(peticion(paquetes=[paquete]))


def test_f026_r2_mes_repetido_en_una_partida() -> None:
    invalida(peticion(partidas=[{"codigo": "1", "meses": [{"mes": 202605, "valor": 1}, {"mes": 202605, "valor": 2}]}]))


def test_f026_r2_como_mucho_120_meses() -> None:
    meses = [{"mes": 200001 + 100 * (i // 12) + i % 12, "valor": 0} for i in range(121)]
    invalida(peticion(partidas=[{"codigo": "1", "meses": meses}]))
    assert len(valida(peticion(partidas=[{"codigo": "1", "meses": meses[:120]}])).partidas[0].meses) == 120


@pytest.mark.parametrize("valor", [0.1234567, 1_000_000.5, -1_000_001, float("nan"), float("inf"), "1", True, None])
def test_f026_r2_porcentaje_fuera_de_formato(valor: Any) -> None:
    invalida(peticion(partidas=[{"codigo": "1", "meses": [{"mes": 202605, "valor": valor}]}]))


@pytest.mark.parametrize("valor", [0.123456, 1_000_000, -1_000_000, 0, -12.5, 40])
def test_f026_r2_porcentaje_en_formato(valor: Any) -> None:
    request = valida(peticion(partidas=[{"codigo": "1", "meses": [{"mes": 202605, "valor": valor}]}]))
    assert request.partidas[0].meses[0].valor == valor


@pytest.mark.parametrize("valor", [0.123, 10**12 + 1, -(10**12) - 1])
def test_f026_r2_importe_fuera_de_formato(valor: Any) -> None:
    invalida(peticion(unidad="importe", partidas=[{"codigo": "1", "meses": [{"mes": 202605, "valor": valor}]}]))


@pytest.mark.parametrize("valor", [0.12, 10**12, -(10**12), 1_500_000.75])
def test_f026_r2_importe_en_formato(valor: Any) -> None:
    request = valida(peticion(unidad="importe", partidas=[{"codigo": "1", "meses": [{"mes": 202605, "valor": valor}]}]))
    assert request.partidas[0].meses[0].valor == valor


@pytest.mark.parametrize("campo, valor", [
    ("commit", "true"), ("commit", 1), ("empresa", "1"), ("empresa", 0), ("usu", ""), ("usu", "u" * 25),
    ("cod_obra", ""), ("cod_obra", "x" * 25), ("database", ""),
])
def test_f026_r1_numeros_y_textos_estrictos(campo: str, valor: Any) -> None:
    invalida(peticion(**{campo: valor}))


def test_f026_r1_el_modelo_no_modifica_la_entrada() -> None:
    datos = peticion()
    original = copy.deepcopy(datos)
    valida(datos)
    assert datos == original


def test_f026_r27_el_error_de_dominio_solo_admite_sus_codigos() -> None:
    error = PlanificacionError("x", codigo="obra_no_encontrada", details={"a": 1})
    assert error.codigo == "obra_no_encontrada" and error.details == {"a": 1}
    with pytest.raises(ValueError):
        PlanificacionError("x", codigo="inventado")
    assert isinstance(error, ValueError)


def test_f026_r27_conjuntos_de_codigos_cerrados() -> None:
    assert {"partidas_no_validas", "planificacion_no_creada", "planificacion_modificada",
            "escritura_planificacion_deshabilitada", "periodos_fuera_de_rango",
            "mes_antes_del_inicio"} <= CODIGOS_PLANIFICACION
    assert CODIGOS_FALLO == {
        "partida_no_encontrada", "capitulo_no_encontrado", "partida_ambigua", "capitulo_ambiguo",
        "no_es_partida", "no_es_capitulo", "partida_repetida", "partida_sin_fila_en_ambito",
        "total_partida_cero",
    }
    assert CODIGOS_AVISO == {
        "planificacion_movida", "planificacion_adelantada", "planificacion_alargada", "paquete_movido",
        "paquete_sin_reparto", "reparto_no_suma_total", "lectura_datamart_distinta", "redondeo_de_planif",
    }
