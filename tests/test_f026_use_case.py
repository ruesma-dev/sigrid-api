# tests/test_f026_use_case.py
"""
F-026 T13 · `UpdatePlanificacionUseCase` en previa (R3, R5-R21, R26, R28): orden
de validacion de design §6, las seis operaciones solas y combinadas con los
ejemplos de design §7, la respuesta completa, idempotencia (`sin_cambios`) y la
traza sin valores. Sin red ni BBDD: `tests/f026_dobles.py`.
"""
from __future__ import annotations

import json
import logging
from typing import Any

import pytest

from application.use_cases.update_planificacion_use_case import (
    UpdatePlanificacionUseCase,
)
from domain.models.planificacion_models import PlanificacionError, PlanificacionRequest
from tests.f026_dobles import (
    AHORA,
    CAP_12,
    COD_OBRA,
    OBRIDE,
    Ajustes,
    Mundo,
    P,
    Q,
    Repositorio,
    W,
    X,
    Y,
    ajustes_de_escritura,
    peticion,
)


def ejecutar(cuerpo: dict[str, Any], repo: Repositorio | None = None, ajustes: Any = None) -> dict[str, Any]:
    repo = repo or Repositorio()
    caso = UpdatePlanificacionUseCase(repo, ajustes or Ajustes(), ahora_utc=lambda: AHORA, reloj=lambda: 1.0)
    return caso.run(PlanificacionRequest.model_validate(cuerpo))


def fallo(cuerpo: dict[str, Any], repo: Repositorio | None = None, ajustes: Any = None) -> PlanificacionError:
    with pytest.raises(PlanificacionError) as error:
        ejecutar(cuerpo, repo, ajustes)
    return error.value


def mover(mes: int) -> dict[str, Any]:
    return {"inicio": {"modo": "mover", "mes": mes}}


# --------------------------------------------------------------------------- #
# Orden de validacion y guardas (R5-R11b)
# --------------------------------------------------------------------------- #


def test_f026_r3_previa_lee_en_orden_y_no_abre_transaccion() -> None:
    repo = Repositorio()
    r = ejecutar(peticion(cabecera=mover(202606)), repo)
    assert repo.nombres() == ["usuario", "obra", "fase", "arbol", "filas"]
    assert repo.lecturas[2][1] == [OBRIDE, 3, 0] and repo.lecturas[4][1] == [OBRIDE, 3, 0]
    assert (r["ok"], r["estado"], r["committed"], r["dry_run"]) == (True, "previsto", False, True)


def test_f026_r7_demasiadas_partidas_cuenta_las_nombradas_aun_en_previa() -> None:
    cuerpo = peticion(unidad="porcentaje", partidas=[{"partida": P, "meses": []}, {"partida": Q, "meses": []}],
                      paquetes=[{"partidas": [{"partida": X}], "nuevo_inicio": 202610},
                                {"codigo_capitulo": "12", "nuevo_inicio": 202610}])
    repo = Repositorio()
    assert fallo(cuerpo, repo, Ajustes(sigrid_planificacion_max_partidas=2)).codigo == "demasiadas_partidas"
    assert repo.lecturas == []
    assert fallo(cuerpo, ajustes=Ajustes(sigrid_planificacion_max_partidas=3)).codigo == "partidas_no_validas"


@pytest.mark.parametrize("cambios, codigo", [
    ({"sigrid_planificacion_write_enabled": False}, "escritura_planificacion_deshabilitada"),
    ({"sigrid_domain_write_enabled": False}, "escritura_planificacion_deshabilitada"),
    ({"sql_server_write_username": None}, "escritura_planificacion_deshabilitada"),
    ({"sql_server_write_password": ""}, "escritura_planificacion_deshabilitada"),
    ({"allowed_write_databases": []}, "base_de_datos_no_permitida"),
    ({"allowed_write_databases": ["otra"]}, "base_de_datos_no_permitida"),
])
def test_f026_r5_commit_exige_las_llaves_antes_de_leer(cambios: dict[str, Any], codigo: str) -> None:
    repo = Repositorio()
    assert fallo(peticion(commit=True, cabecera=mover(202606)), repo, ajustes_de_escritura(**cambios)).codigo == codigo
    assert repo.lecturas == []


def test_f026_r5_las_llaves_no_se_miran_en_previa() -> None:
    assert ejecutar(peticion(cabecera=mover(202606)), ajustes=Ajustes())["estado"] == "previsto"


def test_f026_r6_usuario_no_valido() -> None:
    repo = Repositorio()
    assert fallo(peticion(usu="nadie", cabecera=mover(202606)), repo).codigo == "usuario_no_valido"
    assert repo.nombres() == ["usuario"]


@pytest.mark.parametrize("obras", [[], [(1, COD_OBRA, "A", 0, 2, 2), (2, COD_OBRA, "B", 0, 2, 2)]])
def test_f026_r8_obra_no_encontrada_con_ninguna_o_varias(obras: list[tuple[Any, ...]]) -> None:
    repo = Repositorio(mundo=Mundo(obras={(1, COD_OBRA): obras}))
    assert fallo(peticion(cabecera=mover(202606)), repo).codigo == "obra_no_encontrada"
    assert repo.nombres() == ["usuario", "obra"]


def test_f026_r9_bloqueada_antes_que_la_fase() -> None:
    repo = Repositorio(mundo=Mundo(obras={(1, COD_OBRA): [(OBRIDE, COD_OBRA, "R", 1, 2, 2)]}))
    assert fallo(peticion(cabecera=mover(202606)), repo).codigo == "planificacion_bloqueada"


@pytest.mark.parametrize("fases, codigo", [
    ([], "fase_sin_cabecera"), ([[1, 1, 0, 20260401, 9], [2, 1, 0, 20260401, 9]], "fase_ambigua"),
    ([[1, 0, 0, 20260401, 9]], "fase_no_activa"), ([[1, 1, 1, 20260401, 9]], "fase_cerrada"),
    ([[1, 1, 0, 0, 9]], "planificacion_no_creada"), ([[1, 1, 0, 20260401, 0]], "planificacion_no_creada"),
])
def test_f026_r10_r11b_fila_del_ambito(fases: list[list[Any]], codigo: str) -> None:
    repo = Repositorio(mundo=Mundo(fases={(OBRIDE, 3): fases}))
    assert fallo(peticion(cabecera=mover(202606)), repo).codigo == codigo
    assert repo.nombres() == ["usuario", "obra", "fase"]


@pytest.mark.parametrize("operacion", [
    {"cabecera": mover(202606)}, {"cabecera": {"inicio": {"modo": "ampliar", "mes": 202601}}},
    {"cabecera": {"fin": 202712}}, {"paquetes": [{"codigo_capitulo": "12", "nuevo_inicio": 202610}]},
    {"unidad": "porcentaje", "partidas": [{"codigo": "12.01", "meses": [{"mes": 202605, "valor": 100}]}]},
])
def test_f026_r11b_planificacion_no_creada_sin_abrir_transaccion_aunque_llegue_commit(
    operacion: dict[str, Any],
) -> None:
    repo = Repositorio()
    error = fallo(peticion(commit=True, ambito=7, **operacion), repo, ajustes_de_escritura())
    assert error.codigo == "planificacion_no_creada"
    assert repo.transacciones == [] and repo.sentencias == []


def test_f026_r12_fallos_acumulados_en_partidas_no_validas() -> None:
    mundo = Mundo()
    mundo.arbol.append((CAP_12 + 1, 0, 0, "12"))
    cuerpo = peticion(unidad="porcentaje", partidas=[
        {"codigo": "99.99", "meses": []}, {"partida": CAP_12, "meses": []},
        {"partida": P, "meses": []}, {"codigo": "11.01", "meses": []},
    ], paquetes=[{"codigo_capitulo": "12", "nuevo_inicio": 202610}])
    error = fallo(cuerpo, Repositorio(mundo=mundo))
    assert error.codigo == "partidas_no_validas"
    assert [(f["lista"], f["indice"], f["codigo_fallo"]) for f in error.details["partidas"]] == [
        ("partidas", 0, "partida_no_encontrada"), ("partidas", 1, "no_es_partida"),
        ("partidas", 3, "partida_repetida"), ("paquetes", 0, "capitulo_ambiguo")]
    assert error.details["partidas"][3]["candidatos"] == [CAP_12, CAP_12 + 1]


def test_f026_r14_total_partida_cero_va_con_los_de_r12() -> None:
    cuerpo = peticion(unidad="importe", partidas=[
        {"partida": Y, "meses": [{"mes": 202605, "valor": 10}]}, {"codigo": "nada", "meses": []}])
    error = fallo(cuerpo)
    assert error.codigo == "partidas_no_validas"
    assert error.details["partidas"] == [
        {"lista": "partidas", "indice": 1, "codigo": "nada", "codigo_fallo": "partida_no_encontrada"},
        {"lista": "partidas", "indice": 0, "partida": Y, "codigo_fallo": "total_partida_cero",
         "esperado": 0.0, "diferencia": 10.0}]


def test_f026_r11e_periodos_fuera_de_rango() -> None:
    assert fallo(peticion(cabecera={"fin": 203701})).codigo == "periodos_fuera_de_rango"


def test_f026_lectura_truncada_no_sigue() -> None:
    with pytest.raises(ValueError, match="truncada"):
        ejecutar(peticion(cabecera=mover(202606)), Repositorio(truncar=True))


# --------------------------------------------------------------------------- #
# Las seis operaciones (design §7, ejemplos A-G)
# --------------------------------------------------------------------------- #


def test_f026_r11f_a_mover_el_bloque() -> None:
    r = ejecutar(peticion(cabecera=mover(202606)))
    assert r["cabecera"] == {"acciones": ["movida"], "plafec_anterior": 20260401, "periodos_anteriores": 9,
                             "plafec": 20260601, "periodos": 9,
                             "movimiento": {"inicio_anterior": 202604, "inicio_pedido": 202606, "meses": 2}}
    assert (r["mes_inicial"], r["mes_final"]) == (202606, 202702)
    assert (r["filas_desplazadas"], r["partidas"], r["paquetes"]) == (0, [], [])
    assert (r["partidas_no_enviadas"], r["no_enviadas_con_reparto"]) == (5, 4)  # solo `tip` 1 (O3)
    assert r["avisos"] == [{"codigo": "planificacion_movida", "inicio_anterior": 202604, "inicio": 202606,
                            "meses": 2}]


def test_f026_r21_a_repetir_el_inicio_actual_es_sin_cambios() -> None:
    r = ejecutar(peticion(cabecera=mover(202604)))
    assert r["estado"] == "sin_cambios" and r["avisos"] == []
    assert r["cabecera"]["movimiento"] == {"inicio_anterior": 202604, "inicio_pedido": 202604, "meses": 0}
    assert r["cabecera"]["acciones"] == []


def test_f026_r11d_b_ampliar_por_delante() -> None:
    r = ejecutar(peticion(cabecera={"inicio": {"modo": "ampliar", "mes": 202602}}))
    assert (r["cabecera"]["plafec"], r["cabecera"]["periodos"], r["cabecera"]["acciones"]) == (
        20260201, 11, ["adelantada"])
    assert r["cabecera"]["movimiento"] is None
    assert r["filas_desplazadas"] == 5  # las cadenas no vacias, capitulo incluido; W (NULL) no
    assert {"codigo": "planificacion_adelantada", "meses": 2, "filas_desplazadas": 5} in r["avisos"]
    assert ejecutar(peticion(cabecera={"inicio": {"modo": "ampliar", "mes": 202604}}))["estado"] == "sin_cambios"


def test_f026_r11c_c_alargar() -> None:
    r = ejecutar(peticion(cabecera={"fin": 202703}))
    assert (r["cabecera"]["periodos"], r["cabecera"]["acciones"], r["filas_desplazadas"]) == (12, ["alargada"], 0)
    assert r["mes_final"] == 202703
    assert ejecutar(peticion(cabecera={"fin": 202611}))["estado"] == "sin_cambios"


def test_f026_r11g_d_capitulo_dos_meses_adelante() -> None:
    r = ejecutar(peticion(paquetes=[{"codigo_capitulo": "12", "nuevo_inicio": 202610}]))
    assert r["paquetes"] == [{
        "indice": 0, "inicio_anterior": 202608, "inicio": 202610, "meses": 2, "sin_fila": 1,
        "partidas": [
            {"partida": X, "codigo": "12.01", "cambia": True, "editada": False, "planif": "0|0|0|0|0|0|0.3|0.6|1"},
            {"partida": Y, "codigo": "12.02", "cambia": True, "editada": False,
             "planif": "0|0|0|0|0|0|0|0|0.5|1"}]}]
    assert (r["cabecera"]["periodos"], r["cabecera"]["acciones"]) == (10, ["alargada"])
    assert (r["filas_desplazadas"], r["partidas_no_enviadas"], r["no_enviadas_con_reparto"]) == (2, 3, 2)
    assert [a["codigo"] for a in r["avisos"]] == ["paquete_movido", "planificacion_alargada"]


def test_f026_r11g_un_paquete_sin_reparto_avisa_y_no_cambia() -> None:
    r = ejecutar(peticion(paquetes=[{"partidas": [{"partida": W}], "nuevo_inicio": 202610}]))
    assert r["estado"] == "sin_cambios"
    assert r["paquetes"][0]["inicio_anterior"] is None and r["paquetes"][0]["meses"] == 0
    assert r["avisos"] == [{"codigo": "paquete_sin_reparto", "indice": 0}]


@pytest.mark.parametrize("commit", [False, True])
def test_f026_r11f_e_mover_y_editar_antes_del_nuevo_inicio_se_rechaza_sin_transaccion(commit: bool) -> None:
    """D13 (b), v6.1: rechazo en previa y con `commit`, sin abrir transaccion."""
    repo = Repositorio()
    error = fallo(peticion(commit=commit, cabecera=mover(202605), unidad="porcentaje",
                           partidas=[{"codigo": "11.02", "meses": [{"mes": 202604, "valor": 100}]}]),
                  repo, ajustes_de_escritura())
    assert (error.codigo, error.details) == ("mes_antes_del_inicio", {})
    assert repo.nombres() == ["usuario", "obra", "fase", "arbol", "filas"]
    assert repo.transacciones == [] and repo.sentencias == []


def test_f026_r11f_e_mover_y_un_paquete_antes_del_nuevo_inicio_se_rechaza() -> None:
    error = fallo(peticion(cabecera=mover(202606), paquetes=[{"partidas": [{"partida": P}], "nuevo_inicio": 202605}]))
    assert error.codigo == "mes_antes_del_inicio"


def test_f026_r11d_e_la_segunda_peticion_del_par_amplia() -> None:
    """El par de E, paso 2: sin `mover`, editar antes del inicio amplia (R11d)."""
    mundo = Mundo(fases={(OBRIDE, 3): [[77, 1, 0, 20260501, 9]], (OBRIDE, 7): [[78, 1, 0, 0, 0]]})
    r = ejecutar(peticion(unidad="porcentaje", partidas=[{"codigo": "11.02", "meses": [{"mes": 202604, "valor": 100}]}]),
                 Repositorio(mundo=mundo))
    assert (r["cabecera"]["plafec"], r["cabecera"]["periodos"], r["cabecera"]["acciones"]) == (
        20260401, 10, ["adelantada"])
    assert r["partidas"] == [{"partida": Q, "codigo": "11.02", "cambia": True, "planif": "1|0|0|0|0|0|0|0|0|0"}]
    assert (r["partidas_enviadas"], r["partidas_cambiadas"], r["partidas_sin_cambios"]) == (1, 1, 0)
    assert r["filas_desplazadas"] == 4  # P, X, Y y el capitulo: `0|` delante
    # O2: el aviso de R11d cuenta todas las que reciben `0`, la editada incluida.
    assert {"codigo": "planificacion_adelantada", "meses": 1, "filas_desplazadas": 5} in r["avisos"]


def test_f026_r11g_f_una_partida_un_mes_atras() -> None:
    r = ejecutar(peticion(paquetes=[{"partidas": [{"partida": Q}], "nuevo_inicio": 202603}]))
    assert (r["cabecera"]["plafec"], r["cabecera"]["periodos"], r["cabecera"]["acciones"]) == (
        20260301, 10, ["adelantada"])
    assert r["paquetes"][0]["partidas"] == [
        {"partida": Q, "codigo": "11.02", "cambia": False, "editada": False, "planif": "1"}]
    assert r["filas_desplazadas"] == 4


def test_f026_r11g_g_capitulo_adelante_y_una_editada() -> None:
    """Ejemplo G (v6.1): S sale solo de Y (octubre), d = +2; X editada, entera."""
    r = ejecutar(peticion(paquetes=[{"codigo_capitulo": "12", "nuevo_inicio": 202612}], unidad="porcentaje",
                          partidas=[{"partida": X, "meses": [{"mes": 202605, "valor": 100}]}]))
    assert r["paquetes"] == [{
        "indice": 0, "inicio_anterior": 202610, "inicio": 202612, "meses": 2, "sin_fila": 1,
        "partidas": [
            {"partida": X, "codigo": "12.01", "cambia": True, "editada": True, "planif": "0|1|0|0|0|0|0|0|0|0"},
            {"partida": Y, "codigo": "12.02", "cambia": True, "editada": False,
             "planif": "0|0|0|0|0|0|0|0|0.5|1"}]}]
    assert r["partidas"] == [{"partida": X, "codigo": "12.01", "cambia": True, "planif": "0|1|0|0|0|0|0|0|0|0"}]
    assert r["cabecera"]["periodos"] == 10
    assert r["filas_desplazadas"] == 1
    assert {"codigo": "paquete_movido", "indice": 0, "inicio_anterior": 202610, "inicio": 202612, "meses": 2,
            "partidas": 1} in r["avisos"]


def test_f026_r11g_g_con_202610_el_paquete_no_mueve() -> None:
    r = ejecutar(peticion(paquetes=[{"codigo_capitulo": "12", "nuevo_inicio": 202610}], unidad="porcentaje",
                          partidas=[{"partida": X, "meses": [{"mes": 202605, "valor": 100}]}]))
    assert [(p["inicio_anterior"], p["meses"]) for p in r["paquetes"]] == [(202610, 0)]
    assert r["paquetes"][0]["partidas"][1]["planif"] == "0|0|0|0|0|0|0.5|1|0" and r["filas_desplazadas"] == 0
    assert r["cabecera"]["periodos"] == 9


def test_f026_r11g_paquete_con_todas_editadas_no_mueve() -> None:
    r = ejecutar(peticion(paquetes=[{"partidas": [{"partida": P}], "nuevo_inicio": 202610}], unidad="porcentaje",
                          partidas=[{"partida": P, "meses": [{"mes": 202605, "valor": 100}]}]))
    assert r["avisos"] == [{"codigo": "paquete_sin_reparto", "indice": 0}]
    assert r["paquetes"][0]["meses"] == 0 and r["cabecera"]["periodos"] == 9


def test_f026_r26_peticion_de_ejemplo_del_diseno_combinada() -> None:
    r = ejecutar(peticion(
        cabecera={"inicio": {"modo": "mover", "mes": 202605}, "fin": 202703},
        paquetes=[{"codigo_capitulo": "12", "nuevo_inicio": 202610}, {"partidas": [{"partida": P}],
                                                                       "nuevo_inicio": 202606}],
        unidad="porcentaje",
        partidas=[{"codigo": "11.02", "meses": [{"mes": 202605, "valor": 40}, {"mes": 202607, "valor": 60}]}]))
    assert r["cabecera"]["acciones"] == ["movida", "alargada"]
    assert (r["cabecera"]["plafec"], r["cabecera"]["periodos"]) == (20260501, 11)
    assert r["partidas"] == [{"partida": Q, "codigo": "11.02", "cambia": True,
                              "planif": "0.4|0.4|1|0|0|0|0|0|0|0|0"}]
    assert [(p["inicio_anterior"], p["inicio"], p["meses"]) for p in r["paquetes"]] == [
        (202609, 202610, 1), (202607, 202606, -1)]
    assert [p["planif"] for p in r["paquetes"][0]["partidas"]] == [
        "0|0|0|0|0|0.3|0.6|1|0", "0|0|0|0|0|0|0|0.5|1"]
    assert r["paquetes"][1]["partidas"][0]["planif"] == "0|0.5|1|0|0|0|0|0"
    assert (r["filas_desplazadas"], r["partidas_no_enviadas"], r["no_enviadas_con_reparto"]) == (3, 1, 0)
    assert [a["codigo"] for a in r["avisos"]] == [
        "planificacion_movida", "paquete_movido", "paquete_movido", "planificacion_alargada"]
    # R26 (revision, H1): el contrato publico entero, no solo lo que cambia.
    assert set(r) == {
        "ok", "estado", "committed", "dry_run", "obra", "ambito", "cabecera", "mes_inicial", "mes_final",
        "partidas_enviadas", "partidas_cambiadas", "partidas_sin_cambios", "filas_desplazadas",
        "partidas_no_enviadas", "no_enviadas_con_reparto", "partidas", "paquetes", "avisos"}
    assert (r["obra"], r["ambito"]) == ({"cod": COD_OBRA, "ide": OBRIDE}, 3)
    assert set(r["cabecera"]) == {"acciones", "plafec_anterior", "periodos_anteriores", "plafec", "periodos",
                                  "movimiento"}
    assert [p["indice"] for p in r["paquetes"]] == [0, 1]
    assert all(set(p) == {"indice", "inicio_anterior", "inicio", "meses", "partidas", "sin_fila"}
               for p in r["paquetes"])
    assert all(set(m) == {"partida", "codigo", "cambia", "editada", "planif"}
               for p in r["paquetes"] for m in p["partidas"])
    assert all(set(e) == {"partida", "codigo", "cambia", "planif"} for e in r["partidas"])
    assert (r["mes_inicial"], r["mes_final"]) == (202605, 202703)
    assert (r["partidas_enviadas"], r["partidas_cambiadas"], r["partidas_sin_cambios"]) == (1, 1, 0)


def test_f026_r26_indice_de_cada_paquete_con_uno_que_no_mueve() -> None:
    r = ejecutar(peticion(paquetes=[{"partidas": [{"partida": W}], "nuevo_inicio": 202610},
                                    {"codigo_capitulo": "12", "nuevo_inicio": 202610},
                                    {"partidas": [{"partida": P}], "nuevo_inicio": 202606}]))
    assert [(p["indice"], p["meses"]) for p in r["paquetes"]] == [(0, 0), (1, 2), (2, 0)]
    assert [a.get("indice") for a in r["avisos"] if a["codigo"].startswith("paquete_")] == [0, 1]


def test_f026_r11c_o1_periodos_anteriores_de_cabecera_y_del_aviso() -> None:
    """O1: la cabecera da la N original; el aviso de alargar, la N justo antes
    de alargar (ya ampliada)."""
    r = ejecutar(peticion(cabecera={"inicio": {"modo": "ampliar", "mes": 202602}, "fin": 202703}))
    assert (r["cabecera"]["periodos_anteriores"], r["cabecera"]["periodos"]) == (9, 14)
    assert {"codigo": "planificacion_alargada", "periodos_anteriores": 11, "periodos": 14} in r["avisos"]


# --------------------------------------------------------------------------- #
# Editar: conversion, avisos, vaciar e idempotencia (R13-R21)
# --------------------------------------------------------------------------- #


def test_f026_r14_importe_con_el_total_de_la_partida() -> None:
    r = ejecutar(peticion(unidad="importe", partidas=[
        {"partida": P, "meses": [{"mes": 202604, "valor": 400}, {"mes": 202605, "valor": 600}]}]))
    assert r["partidas"][0]["planif"] == "0.4|1|0|0|0|0|0|0|0"
    assert r["avisos"] == []


def test_f026_r15_suma_distinta_avisa_y_escribe_el_real() -> None:
    r = ejecutar(peticion(unidad="porcentaje", partidas=[
        {"partida": P, "meses": [{"mes": 202604, "valor": 40}, {"mes": 202605, "valor": 50}]}]))
    assert r["partidas"][0]["planif"] == "0.4|0.9|0|0|0|0|0|0|0"
    assert r["avisos"] == [{"codigo": "reparto_no_suma_total", "partida": P, "esperado": 100.0, "suma": 90.0,
                            "diferencia": -10.0}]


def test_f026_r16_lectura_datamart_distinta_sin_rechazar() -> None:
    r = ejecutar(peticion(unidad="porcentaje", partidas=[
        {"partida": P, "meses": [{"mes": 202604, "valor": 50}, {"mes": 202605, "valor": -80},
                                 {"mes": 202606, "valor": 130}]}]))
    assert r["estado"] == "previsto" and r["partidas"][0]["planif"] == "0.5|-0.3|1|0|0|0|0|0|0"
    assert [a["codigo"] for a in r["avisos"]] == ["lectura_datamart_distinta"]


def test_f026_r15_vaciar_deja_n_ceros() -> None:
    r = ejecutar(peticion(unidad="porcentaje", partidas=[{"partida": P, "meses": []}]))
    assert r["partidas"][0]["planif"] == "0|0|0|0|0|0|0|0|0" and r["avisos"] == []


def test_f026_r21_editar_lo_mismo_es_sin_cambios() -> None:
    mundo = Mundo()
    mundo.poner(Q, "1|0|0|0|0|0|0|0|0")
    r = ejecutar(peticion(unidad="porcentaje", partidas=[{"partida": Q, "meses": [{"mes": 202604, "valor": 100}]}]),
                 Repositorio(mundo=mundo))
    assert r["estado"] == "sin_cambios"
    assert r["partidas"] == [{"partida": Q, "codigo": "11.02", "cambia": False, "planif": "1|0|0|0|0|0|0|0|0"}]
    assert (r["partidas_cambiadas"], r["partidas_sin_cambios"]) == (0, 1)


def test_f026_r20_editar_una_null_la_escribe() -> None:
    r = ejecutar(peticion(unidad="porcentaje", partidas=[{"partida": W, "meses": [{"mes": 202612, "valor": 100}]}]))
    assert r["partidas"][0] == {"partida": W, "codigo": "11.03", "cambia": True, "planif": "0|0|0|0|0|0|0|0|1"}
    assert (r["partidas_no_enviadas"], r["no_enviadas_con_reparto"], r["filas_desplazadas"]) == (4, 4, 0)


def test_f026_r12_partida_nombrada_sin_fila_en_el_ambito() -> None:
    error = fallo(peticion(unidad="porcentaje", partidas=[{"codigo": "12.03", "meses": []}]))
    assert error.details["partidas"][0]["codigo_fallo"] == "partida_sin_fila_en_ambito"


# --------------------------------------------------------------------------- #
# Traza (R28)
# --------------------------------------------------------------------------- #


def test_f026_r28_traza_sin_valores_ni_textos(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger="application.use_cases.update_planificacion_use_case")
    ejecutar(peticion(cabecera=mover(202605), paquetes=[{"codigo_capitulo": "12", "nuevo_inicio": 202610}],
                      unidad="importe", partidas=[{"partida": P, "meses": [{"mes": 202606, "valor": 777.77}]}]))
    traza = json.loads(caplog.records[-1].getMessage())
    assert traza["endpoint"] == "sigrid/planificacion" and traza["resultado"] == "ok"
    assert (traza["obra"], traza["usu"], traza["ambito"], traza["unidad"], traza["commit"]) == (
        COD_OBRA, "prueba", 3, "importe", False)
    assert (traza["partidas_editadas"], traza["paquetes"], traza["partidas_movidas"]) == (1, 1, 2)
    assert traza["acciones"] == ["movida"] and traza["movida"] == 1 and traza["estado"] == "previsto"
    assert "reparto_no_suma_total" in traza["codigos"]
    texto = caplog.records[-1].getMessage()
    assert "777" not in texto and "|" not in texto and "0.3" not in texto


def test_f026_r28_traza_de_un_error(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger="application.use_cases.update_planificacion_use_case")
    fallo(peticion(unidad="porcentaje", partidas=[{"codigo": "99.99", "meses": [{"mes": 202605, "valor": 31.5}]}]))
    traza = json.loads(caplog.records[-1].getMessage())
    assert (traza["resultado"], traza["codigo"], traza["codigos"]) == (
        "error", "partidas_no_validas", ["partida_no_encontrada"])
    assert "99.99" not in caplog.records[-1].getMessage() and "31.5" not in caplog.records[-1].getMessage()


def test_f026_r28_traza_de_una_excepcion(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger="application.use_cases.update_planificacion_use_case")
    with pytest.raises(ValueError):
        ejecutar(peticion(cabecera=mover(202606)), Repositorio(truncar=True))
    traza = json.loads(caplog.records[-1].getMessage())
    assert (traza["resultado"], traza["codigo"]) == ("excepcion", "ValueError")
