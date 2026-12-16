# tests/test_f026_transaccion.py
"""
F-026 T14 · la escritura de `sigrid/planificacion` (R21-R25, R28): applocks en
orden, relectura con `UPDLOCK, HOLDLOCK` y `planificacion_modificada` por cada
campo de R22, plan recalculado con lo releido, `sin_cambios` sin escribir ni
`log`, `UPDATE` de la cabecera solo si cambia, `UPDATE` por bloques solo de
`planif`, `log` con `MAX` + 1, relectura letra a letra que revierte, reintento y
`colision_de_clave`, y duracion y sentencias en la traza. Sin red ni BBDD: el
`Mundo` de `tests/f026_dobles.py` hace de ERP y vuelve a su copia en un ROLLBACK.
"""
from __future__ import annotations

import copy
import json
import logging
import random
from collections.abc import Callable
from typing import Any

import pytest
from pydantic import ValidationError

from application.use_cases.update_planificacion_use_case import (
    UpdatePlanificacionUseCase,
)
from domain.models.planificacion_models import PlanificacionError, PlanificacionRequest
from tests.f026_dobles import (
    AHORA,
    CADENAS,
    FILA,
    OBRIDE,
    Mundo,
    P,
    Q,
    Repositorio,
    W,
    X,
    Y,
    ajustes_de_escritura,
    con_transaccion,
    peticion,
)

ESCRITURA = ["tx_cabecera", "tx_filas", "tx_update_cabecera", "tx_update_planif", "tx_max_log", "tx_insert_log",
             "tx_releer_cabecera", "tx_releer_filas", "tx_releer_log"]
CAPITULO_12 = {"paquetes": [{"codigo_capitulo": "12", "nuevo_inicio": 202610}]}
EDITAR_Q = {"unidad": "porcentaje", "partidas": [{"partida": Q, "meses": [{"mes": 202605, "valor": 100}]}]}
EDITAR_P_IMPORTE = {"unidad": "importe", "partidas": [{"partida": P, "meses": [{"mes": 202605, "valor": 1000}]}]}


def escribir(cuerpo: dict[str, Any], mundo: Mundo | None = None, **ajustes: Any) -> tuple[dict[str, Any], Repositorio]:
    repo = con_transaccion(Repositorio(mundo=mundo or Mundo()))
    caso = UpdatePlanificacionUseCase(repo, ajustes_de_escritura(**ajustes), ahora_utc=lambda: AHORA,
                                      reloj=lambda: 1.0)
    return caso.run(PlanificacionRequest.model_validate(peticion(commit=True, **cuerpo))), repo


def fallo(cuerpo: dict[str, Any], mundo: Mundo, codigo: str) -> Repositorio:
    """El error esperado y el ERP intacto (el ROLLBACK devuelve el mundo a su copia)."""
    antes = copy.deepcopy({k: v for k, v in vars(mundo).items() if k not in ("antes_de", "despues_de")})
    repo = con_transaccion(Repositorio(mundo=mundo))
    caso = UpdatePlanificacionUseCase(repo, ajustes_de_escritura(), ahora_utc=lambda: AHORA, reloj=lambda: 1.0)
    with pytest.raises(PlanificacionError) as error:
        caso.run(PlanificacionRequest.model_validate(peticion(commit=True, **cuerpo)))
    assert error.value.codigo == codigo
    despues = {k: v for k, v in vars(mundo).items() if k not in ("antes_de", "despues_de")}
    assert {k: v for k, v in despues.items() if k != "colisiones"} == {
        k: v for k, v in antes.items() if k != "colisiones"}
    return repo


def nombres(repo: Repositorio) -> list[str]:
    return [n for n, _p in repo.sentencias]


# --------------------------------------------------------------------------- #
# Camino feliz (R22-R25)
# --------------------------------------------------------------------------- #


def test_f026_r22_applocks_en_orden_y_ajustes_de_la_transaccion() -> None:
    _r, repo = escribir(CAPITULO_12)
    assert repo.transacciones == [{
        "database": "ruesma", "timeout_seconds": 30, "applock_resources": [f"SIGRID_PLANIF_{OBRIDE}", "SIGRID_IDE_log"],
        "applock_timeout_ms": 10000, "max_retries": 3}]


def test_f026_r23_capitulo_adelante_escribe_cabecera_cadenas_y_log() -> None:
    r, repo = escribir(CAPITULO_12)
    assert nombres(repo) == ESCRITURA
    assert (r["estado"], r["committed"], r["dry_run"]) == ("actualizado", True, False)
    mundo = repo.mundo
    assert mundo.fases[(OBRIDE, 3)] == [[77, 1, 0, 20260401, 10]]
    assert (mundo.cadena(X), mundo.cadena(Y)) == ("0|0|0|0|0|0|0.3|0.6|1", "0|0|0|0|0|0|0|0|0.5|1")
    assert all(mundo.cadena(par) == CADENAS[par] for par in (P, Q, W))
    cabecera = next(p for n, p in repo.sentencias if n == "tx_update_cabecera")
    assert cabecera == [20260401, 10, 77, 20260401, 9]
    update = next(p for n, p in repo.sentencias if n == "tx_update_planif")
    assert update == [FILA[X], "0|0|0|0|0|0|0.3|0.6|1", FILA[Y], "0|0|0|0|0|0|0|0|0.5|1", OBRIDE, 3, 0]
    assert mundo.log == [{
        "ide": 60001, "emp": 1, "ori": 0, "ope": 6, "fec": 20261209, "hor": 100000, "usu": "prueba", "tab": "con",
        "tip": 42, "cod": "180501", "res": "OBRA PRUEBA 5",
        "tex": "Acción : Planificación temporal (API), ámbito 3, partidas 0, paquetes 1, alargada",
        "est": 1, "err": None}]
    assert r["paquetes"][0]["partidas"][0]["planif"] == "0|0|0|0|0|0|0.3|0.6|1"


def test_f026_r23_solo_mover_cambia_plafec_y_ninguna_cadena() -> None:
    r, repo = escribir({"cabecera": {"inicio": {"modo": "mover", "mes": 202606}}})
    assert nombres(repo) == [n for n in ESCRITURA if n != "tx_update_planif"]
    assert repo.mundo.fases[(OBRIDE, 3)] == [[77, 1, 0, 20260601, 9]]
    assert all(repo.mundo.cadena(par) == CADENAS[par] for par in (P, Q, X, Y, W))
    assert repo.mundo.log[0]["tex"] == "Acción : Planificación temporal (API), ámbito 3, partidas 0, movida +2"
    assert r["cabecera"]["acciones"] == ["movida"]


def test_f026_r23_solo_editar_no_toca_la_cabecera() -> None:
    _r, repo = escribir(EDITAR_Q)
    assert nombres(repo) == [n for n in ESCRITURA if n != "tx_update_cabecera"]
    assert repo.mundo.cadena(Q) == "0|1|0|0|0|0|0|0|0"
    assert repo.mundo.fases[(OBRIDE, 3)] == [[77, 1, 0, 20260401, 9]]
    assert repo.mundo.log[0]["tex"] == "Acción : Planificación temporal (API), ámbito 3, partidas 1"


def test_f026_r23_ampliar_escribe_todas_las_cadenas_no_vacias() -> None:
    _r, repo = escribir({"cabecera": {"inicio": {"modo": "ampliar", "mes": 202603}}})
    assert repo.mundo.fases[(OBRIDE, 3)] == [[77, 1, 0, 20260301, 10]]
    assert repo.mundo.cadena(Q) == "0|1" and repo.mundo.cadena(W) is None
    assert repo.mundo.cadena(40) == "0|0|0|0.5|1"
    assert repo.mundo.log[0]["tex"].endswith("partidas 0, adelantada 1")


@pytest.mark.parametrize("cuantas, bloques", [(1000, 1), (1001, 2)])
def test_f026_r23_update_por_bloques_de_mil(cuantas: int, bloques: int) -> None:
    mundo = Mundo()
    for i in range(cuantas):
        mundo.arbol.append((10_000 + i, 40, 1, f"90.{i}"))
        mundo.filas[(OBRIDE, 3)][20_000 + i] = [20_000 + i, 10_000 + i, 1.0, 1.0, None]
    cuerpo = {"unidad": "porcentaje", "partidas": [
        {"partida": 10_000 + i, "meses": [{"mes": 202605, "valor": 100}]} for i in range(cuantas)]}
    r, repo = escribir(cuerpo, mundo)
    updates = [p for n, p in repo.sentencias if n == "tx_update_planif"]
    assert len(updates) == bloques and all(len(p) <= 2003 for p in updates)
    assert r["partidas_cambiadas"] == cuantas
    assert all(repo.mundo.filas[(OBRIDE, 3)][20_000 + i][4] == "0|1|0|0|0|0|0|0|0" for i in range(cuantas))


def test_f026_r23_nunca_insert_ni_delete_salvo_el_log() -> None:
    _r, repo = escribir({**CAPITULO_12, **EDITAR_Q, "cabecera": {"inicio": {"modo": "mover", "mes": 202605}}})
    assert [n for n in nombres(repo) if "insert" in n] == ["tx_insert_log"]
    assert len(repo.mundo.log) == 1


def test_f026_r24_ide_del_log_es_max_mas_uno() -> None:
    mundo = Mundo(max_log=123456)
    _r, repo = escribir(EDITAR_Q, mundo)
    assert repo.mundo.log[0]["ide"] == 123457


# --------------------------------------------------------------------------- #
# Sin cambios e idempotencia (R21)
# --------------------------------------------------------------------------- #


def test_f026_r21_sin_cambios_no_abre_transaccion() -> None:
    r, repo = escribir({"cabecera": {"fin": 202611}})
    assert r["estado"] == "sin_cambios" and r["committed"] is False
    assert repo.transacciones == [] and repo.mundo.log == []


def test_f026_r21_repetir_la_peticion_da_sin_cambios() -> None:
    mundo = Mundo()
    escribir({**CAPITULO_12, **EDITAR_Q}, mundo)
    r, repo = escribir({**CAPITULO_12, **EDITAR_Q}, mundo)
    assert r["estado"] == "sin_cambios" and repo.transacciones == [] and len(mundo.log) == 1


#: design §6-§7 (v6.1): cada ejemplo, como la secuencia de peticiones que lo
#: forma (E es el rechazo y su par: mover y luego editar).
EJEMPLOS: dict[str, list[dict[str, Any]]] = {
    "A": [{"cabecera": {"inicio": {"modo": "mover", "mes": 202606}}}],
    "A_deshacer": [{"cabecera": {"inicio": {"modo": "mover", "mes": 202606}}},
                   {"cabecera": {"inicio": {"modo": "mover", "mes": 202604}}}],
    "B": [{"cabecera": {"inicio": {"modo": "ampliar", "mes": 202602}}}],
    "C": [{"cabecera": {"fin": 202703}}],
    "D": [CAPITULO_12],
    "E_par": [{"cabecera": {"inicio": {"modo": "mover", "mes": 202605}}},
              {"unidad": "porcentaje", "partidas": [{"codigo": "11.02", "meses": [{"mes": 202604, "valor": 100}]}]}],
    "F": [{"paquetes": [{"partidas": [{"partida": Q}], "nuevo_inicio": 202603}]}],
    "G": [{"paquetes": [{"codigo_capitulo": "12", "nuevo_inicio": 202612}], "unidad": "porcentaje",
           "partidas": [{"partida": X, "meses": [{"mes": 202605, "valor": 100}]}]}],
    "G_d0": [{"paquetes": [{"codigo_capitulo": "12", "nuevo_inicio": 202610}], "unidad": "porcentaje",
              "partidas": [{"partida": X, "meses": [{"mes": 202605, "valor": 100}]}]}],
    "par_editado_dentro": [{"paquetes": [{"partidas": [{"partida": P}, {"partida": W}], "nuevo_inicio": 202607}],
                            "unidad": "porcentaje",
                            "partidas": [{"partida": W, "meses": [{"mes": 202605, "valor": 100}]}]}],
    "§6": [{"cabecera": {"inicio": {"modo": "mover", "mes": 202605}, "fin": 202703},
            "paquetes": [{"codigo_capitulo": "12", "nuevo_inicio": 202610},
                         {"partidas": [{"partida": P}], "nuevo_inicio": 202606}],
            "unidad": "porcentaje",
            "partidas": [{"codigo": "11.02", "meses": [{"mes": 202605, "valor": 40}, {"mes": 202607, "valor": 60}]}]}],
}


@pytest.mark.parametrize("nombre", list(EJEMPLOS))
def test_f026_r21_cada_ejemplo_confirmado_dos_veces_da_sin_cambios_la_segunda(nombre: str) -> None:
    """R21 (v6.1): toda operacion es absoluta. Cada peticion del ejemplo,
    confirmada dos veces seguidas (un reintento tras un corte), escribe la
    primera y da `sin_cambios` la segunda, sin otra fila de `log`."""
    mundo = Mundo()
    for vez, cuerpo in enumerate(EJEMPLOS[nombre], start=1):
        primera, _repo = escribir(cuerpo, mundo)
        assert primera["estado"] == "actualizado" and len(mundo.log) == vez
        foto = copy.deepcopy((mundo.fases, mundo.filas))
        segunda, repo = escribir(cuerpo, mundo)
        assert segunda["estado"] == "sin_cambios", (vez, segunda["cabecera"], segunda["avisos"])
        assert len(mundo.log) == vez and repo.transacciones == [] and (mundo.fases, mundo.filas) == foto


def test_f026_r21_ejemplo_e_da_el_mismo_rechazo_las_dos_veces() -> None:
    """D13 (b): mover y editar antes del nuevo inicio, en una peticion: rechazo
    sin escribir, igual en el reintento."""
    cuerpo = {**EJEMPLOS["E_par"][0], **EJEMPLOS["E_par"][1]}
    mundo = Mundo()
    for _vez in (1, 2):
        repo = fallo(cuerpo, mundo, "mes_antes_del_inicio")
        assert repo.transacciones == [] and mundo.log == []


def test_f026_r21_ejemplos_e_y_g_dejan_lo_del_diseno() -> None:
    mundo = Mundo()
    for cuerpo in EJEMPLOS["E_par"]:
        escribir(cuerpo, mundo)
    assert mundo.fases[(OBRIDE, 3)] == [[77, 1, 0, 20260401, 10]]
    assert (mundo.cadena(Q), mundo.cadena(P)) == ("1|0|0|0|0|0|0|0|0|0", "0|0|0|0.5|1|0|0|0|0|0")
    mundo = Mundo()
    r, _repo = escribir(EJEMPLOS["G"][0], mundo)
    assert mundo.fases[(OBRIDE, 3)] == [[77, 1, 0, 20260401, 10]]
    assert (mundo.cadena(X), mundo.cadena(Y)) == ("0|1|0|0|0|0|0|0|0|0", "0|0|0|0|0|0|0|0|0.5|1")
    assert [(p["inicio_anterior"], p["inicio"], p["meses"]) for p in r["paquetes"]] == [(202610, 202612, 2)]


def test_f026_r21_sin_cambios_dentro_revierte_sin_escribir_ni_log() -> None:
    mundo = Mundo()
    mundo.antes_de["tx_filas"] = lambda m: m.poner(Q, "0|1|0|0|0|0|0|0|0")
    r, repo = escribir(EDITAR_Q, mundo)
    assert r["estado"] == "sin_cambios" and r["committed"] is False and r["dry_run"] is True
    assert nombres(repo) == ["tx_cabecera", "tx_filas"] and mundo.log == []
    assert r["partidas"][0]["cambia"] is False


def test_f026_r22_lo_releido_manda_en_lo_no_vigilado() -> None:
    """Una fila fuera de los paquetes que cambio entre la previa y la
    transaccion: se recalcula con lo releido (ampliar la desplaza igual)."""
    mundo = Mundo()
    mundo.antes_de["tx_filas"] = lambda m: m.poner(W, "1")
    r, repo = escribir({"cabecera": {"inicio": {"modo": "ampliar", "mes": 202602}}}, mundo)
    assert repo.mundo.cadena(W) == "0|0|1" and r["filas_desplazadas"] == 6


# --------------------------------------------------------------------------- #
# planificacion_modificada (R22)
# --------------------------------------------------------------------------- #


def _cabecera(i: int, valor: Any) -> Callable[[Mundo], None]:
    def cambiar(m: Mundo) -> None:
        m.fases[(OBRIDE, 3)][0][i] = valor
    return cambiar


@pytest.mark.parametrize("retoque", [
    lambda m: setattr(m, "blofaspla", 1), _cabecera(1, 0), _cabecera(2, 1), _cabecera(3, 20260501),
    _cabecera(4, 12), lambda m: m.fases[(OBRIDE, 3)].clear(),
    lambda m: m.fases[(OBRIDE, 3)].append([79, 1, 0, 20260401, 9]),
], ids=["blofaspla", "act", "est", "plafec", "planif", "sin_fila", "dos_filas"])
def test_f026_r22_cambio_en_la_cabecera(retoque: Callable[[Mundo], None]) -> None:
    mundo = Mundo()
    mundo.antes_de["tx_cabecera"] = retoque
    repo = fallo(EDITAR_Q, mundo, "planificacion_modificada")
    assert nombres(repo) == ["tx_cabecera"]


def test_f026_r22_cambio_en_el_planif_de_una_partida_de_un_paquete() -> None:
    mundo = Mundo()
    mundo.antes_de["tx_filas"] = lambda m: m.poner(Y, "0|0|0|0|0|0|0|0.5|1")
    repo = fallo(CAPITULO_12, mundo, "planificacion_modificada")
    assert nombres(repo) == ["tx_cabecera", "tx_filas"]


def test_f026_r22_una_fila_de_un_paquete_desaparece() -> None:
    mundo = Mundo()
    mundo.antes_de["tx_filas"] = lambda m: m.filas[(OBRIDE, 3)].pop(FILA[X])
    fallo(CAPITULO_12, mundo, "planificacion_modificada")


def test_f026_r22_un_capitulo_gana_una_partida_con_fila() -> None:
    mundo = Mundo()
    mundo.antes_de["tx_filas"] = lambda m: m.filas[(OBRIDE, 3)].__setitem__(205, [205, 105, 1.0, 1.0, "1"])
    fallo(CAPITULO_12, mundo, "planificacion_modificada")


def test_f026_r22_una_editada_pierde_su_fila() -> None:
    mundo = Mundo()
    mundo.antes_de["tx_filas"] = lambda m: m.filas[(OBRIDE, 3)].pop(FILA[Q])
    fallo(EDITAR_Q, mundo, "planificacion_modificada")


def test_f026_r22_con_importe_cambia_el_total_de_una_editada() -> None:
    mundo = Mundo()
    mundo.antes_de["tx_filas"] = lambda m: m.filas[(OBRIDE, 3)][FILA[P]].__setitem__(2, 3.0)
    fallo(EDITAR_P_IMPORTE, mundo, "planificacion_modificada")


def test_f026_r22_con_porcentaje_el_total_no_importa() -> None:
    mundo = Mundo()
    mundo.antes_de["tx_filas"] = lambda m: m.filas[(OBRIDE, 3)][FILA[Q]].__setitem__(2, 3.0)
    r, _repo = escribir(EDITAR_Q, mundo)
    assert r["estado"] == "actualizado"


def test_f026_r22_con_importe_el_mismo_total_con_otros_numeros_no_es_cambio() -> None:
    mundo = Mundo()
    mundo.antes_de["tx_filas"] = lambda m: m.filas[(OBRIDE, 3)][FILA[P]].__setitem__(slice(2, 4), [4.0, 250.0])
    r, _repo = escribir(EDITAR_P_IMPORTE, mundo)
    assert r["estado"] == "actualizado" and mundo.cadena(P) == "0|1|0|0|0|0|0|0|0"


# --------------------------------------------------------------------------- #
# Relectura letra a letra (R25)
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("sentencia, retoque", [
    ("tx_update_planif", lambda m: m.poner(Y, "0|0|0|0|0|0|0|0|0.5|1|0")),
    ("tx_update_planif", lambda m: m.filas[(OBRIDE, 3)].pop(FILA[X])),
    ("tx_update_cabecera", lambda m: m.fases[(OBRIDE, 3)][0].__setitem__(4, 9)),
    ("tx_insert_log", lambda m: m.log[0].__setitem__("tex", "otro")),
    ("tx_insert_log", lambda m: m.log.clear()),
], ids=["texto", "fila_perdida", "cabecera", "log", "sin_log"])
def test_f026_r25_relectura_distinta_revierte(sentencia: str, retoque: Callable[[Mundo], None]) -> None:
    mundo = Mundo()
    mundo.despues_de[sentencia] = retoque
    repo = fallo(CAPITULO_12, mundo, "filas_afectadas_inesperadas")
    assert nombres(repo)[-1].startswith("tx_releer_") and "tx_insert_log" in nombres(repo)


def test_f026_r25_el_log_releido_con_relleno_de_char_o_numeros_de_otro_tipo_vale() -> None:
    """Una columna `char` devuelve espacios de cola y `hor` puede llegar como
    `Decimal`: no es una diferencia. `planif` si se compara letra a letra."""
    from decimal import Decimal

    def rellenar(m: Mundo) -> None:
        m.log[0].update(usu="prueba    ", tab="con             ", hor=Decimal(100000))

    mundo = Mundo()
    mundo.despues_de["tx_insert_log"] = rellenar
    r, _repo = escribir(CAPITULO_12, mundo)
    assert r["estado"] == "actualizado"


def test_f026_r25_un_planif_releido_con_un_espacio_de_mas_revierte() -> None:
    mundo = Mundo()
    mundo.despues_de["tx_update_planif"] = lambda m: m.poner(X, "0|0|0|0|0|0|0.3|0.6|1 ")
    fallo(CAPITULO_12, mundo, "filas_afectadas_inesperadas")


def test_f026_r25_un_update_de_cabecera_que_no_casa_revierte() -> None:
    """El `WHERE plafec = ? AND planif = ?` no encuentra la fila: la relectura lo caza."""
    mundo = Mundo()
    mundo.despues_de["tx_cabecera"] = _cabecera(3, 20260402)
    fallo(CAPITULO_12, mundo, "filas_afectadas_inesperadas")


# --------------------------------------------------------------------------- #
# Colision de clave del log (R25)
# --------------------------------------------------------------------------- #


def test_f026_r25_una_colision_se_reintenta() -> None:
    mundo = Mundo(colisiones=1)
    r, repo = escribir(CAPITULO_12, mundo)
    assert r["estado"] == "actualizado" and repo.intentos == 2 and len(mundo.log) == 1
    assert mundo.cadena(X) == "0|0|0|0|0|0|0.3|0.6|1"


def test_f026_r25_colisiones_agotadas_dan_colision_de_clave_con_el_erp_intacto() -> None:
    repo = fallo(CAPITULO_12, Mundo(colisiones=4), "colision_de_clave")
    assert repo.intentos == 4


def test_f026_r25_otra_excepcion_no_se_disfraza() -> None:
    mundo = Mundo()

    def romper(m: Mundo) -> None:
        raise RuntimeError("caida")

    mundo.antes_de["tx_max_log"] = romper
    repo = con_transaccion(Repositorio(mundo=mundo))
    caso = UpdatePlanificacionUseCase(repo, ajustes_de_escritura(), ahora_utc=lambda: AHORA, reloj=lambda: 1.0)
    with pytest.raises(RuntimeError):
        caso.run(PlanificacionRequest.model_validate(peticion(commit=True, **CAPITULO_12)))
    assert mundo.cadena(X) == CADENAS[X] and mundo.log == []


# --------------------------------------------------------------------------- #
# Traza (R28)
# --------------------------------------------------------------------------- #


def test_f026_r28_traza_con_duracion_y_sentencias(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger="application.use_cases.update_planificacion_use_case")
    tiempos = iter([0.0, 1.0, 1.5, 2.0, 2.0, 3.0])
    repo = con_transaccion(Repositorio())
    caso = UpdatePlanificacionUseCase(repo, ajustes_de_escritura(), ahora_utc=lambda: AHORA,
                                      reloj=lambda: next(tiempos))
    caso.run(PlanificacionRequest.model_validate(peticion(commit=True, **CAPITULO_12)))
    traza = json.loads(caplog.records[-1].getMessage())
    assert (traza["estado"], traza["commit"], traza["sentencias"], traza["sentencias_update"]) == (
        "actualizado", True, 9, 2)
    assert (traza["duracion_transaccion_ms"], traza["duracion_trabajo_ms"], traza["duracion_ms"]) == (
        1000.0, 500.0, 3000.0)
    assert (traza["filas_desplazadas"], traza["partidas_movidas"]) == (2, 2)
    assert "|" not in caplog.records[-1].getMessage()


def test_f026_r28_el_timeout_de_la_conexion() -> None:
    _r, repo = escribir(EDITAR_Q, default_write_timeout_seconds=17)
    assert repo.transacciones[0]["timeout_seconds"] == 17


def test_f026_r25_un_campo_del_log_releido_a_null_revierte() -> None:
    mundo = Mundo()
    mundo.despues_de["tx_insert_log"] = lambda m: m.log[0].__setitem__("usu", None)
    fallo(CAPITULO_12, mundo, "filas_afectadas_inesperadas")


def test_f026_reloj_por_defecto_en_utc() -> None:
    from datetime import timezone

    from application.use_cases import update_planificacion_use_case as modulo

    assert modulo._ahora_utc().tzinfo is timezone.utc


def test_f026_r24_paquetes_del_log_son_los_que_mueven() -> None:
    """R24 (v6.1): `paquetes n` cuenta los paquetes que mueven; uno sin reparto
    o ya en su sitio no."""
    r, repo = escribir({"paquetes": [{"partidas": [{"partida": W}], "nuevo_inicio": 202610},
                                     {"codigo_capitulo": "12", "nuevo_inicio": 202610},
                                     {"partidas": [{"partida": P}], "nuevo_inicio": 202606}]})
    assert [p["meses"] for p in r["paquetes"]] == [0, 2, 0]
    assert repo.mundo.log[0]["tex"] == "Acción : Planificación temporal (API), ámbito 3, partidas 0, paquetes 1, alargada"


@pytest.mark.parametrize("columna, valor", [
    ("res", "OTRA OBRA"), ("err", 1), ("err", "x"), ("hor", 100000.9), ("fec", 20261209.5),
], ids=["res", "err_numero", "err_texto", "hor_no_entero", "fec_no_entero"])
def test_f026_r25_la_relectura_del_log_ve_todas_sus_columnas_sin_truncar(columna: str, valor: Any) -> None:
    """Revision de escritura, H1 y H2: se releen las 14 columnas escritas (`res`
    y `err` incluidas) y un numero no entero no se iguala a su entero."""
    mundo = Mundo()
    mundo.despues_de["tx_insert_log"] = lambda m: m.log[0].__setitem__(columna, valor)
    fallo(CAPITULO_12, mundo, "filas_afectadas_inesperadas")


# --------------------------------------------------------------------------- #
# R21 como propiedad (O3 de la re-revision del ciclo 1): version acotada del
# generador del reviewer. Peticiones y mundos aleatorios con semilla fija, cada
# peticion confirmada dos veces: la segunda da `sin_cambios` (o el mismo error)
# sin tocar el ERP ni anadir `log`. En el ciclo 0 la propiedad se rompio justo
# en combinaciones que no estaban entre los ejemplos fijos de T25.
# --------------------------------------------------------------------------- #

SEMILLA_R21 = 20261210
CASOS_R21 = 200


def _mes_mas(mes: int, k: int) -> int:
    anio, m = divmod(mes // 100 * 12 + mes % 100 - 1 + k, 12)
    return anio * 100 + m + 1


def _cadena_al_azar(azar: random.Random, n: int) -> str | None:
    """`NULL`, vacia, todo ceros, o un reparto de N posiciones o de unas pocas mas o menos."""
    tipo = azar.random()
    if tipo < 0.1:
        return None
    if tipo < 0.15:
        return ""
    if tipo < 0.2:
        return "|".join(["0"] * azar.randint(1, n + 2))
    largo = max(1, n + azar.choice([0, 0, 0, -2, -1, 1, 2]))
    ini = azar.randint(1, largo)
    fin = azar.randint(ini, largo)
    tokens = []
    for p in range(1, largo + 1):
        if p < ini:
            tokens.append("0")
        elif p < fin:
            tokens.append(azar.choice(["0.3", "0.5", "0.25", "0"]))
        elif p == fin:
            tokens.append("1")
        else:
            tokens.append(azar.choice(["0", "0", "1"]) if azar.random() < 0.2 else "0")
    return "|".join(tokens)


def _mundo_al_azar(azar: random.Random) -> tuple[Mundo, int, int]:
    mundo = Mundo()
    plafec_mes = azar.choice([202601, 202604, 202609, 202512])
    n = azar.randint(2, 14)
    dia = 1 if azar.random() < 0.85 else 15
    mundo.fases[(OBRIDE, 3)] = [[77, 1, 0, plafec_mes * 100 + dia, n]]
    for fila in mundo.filas[(OBRIDE, 3)].values():
        fila[4] = _cadena_al_azar(azar, n)
    return mundo, plafec_mes, n


def _peticion_al_azar(azar: random.Random, plafec_mes: int, n: int) -> dict[str, Any]:
    """`mover` o `ampliar` de -4 a +6 meses, `fin`, 0-2 paquetes y 0-2 editadas
    con 0-3 meses (ceros, negativos, decimales; `importe` en el 20 %)."""
    cuerpo: dict[str, Any] = {}
    cabecera: dict[str, Any] = {}
    r = azar.random()
    if r < 0.3:
        cabecera["inicio"] = {"modo": "mover", "mes": _mes_mas(plafec_mes, azar.randint(-4, 6))}
    elif r < 0.5:
        cabecera["inicio"] = {"modo": "ampliar", "mes": _mes_mas(plafec_mes, azar.randint(-4, 3))}
    if azar.random() < 0.3:
        cabecera["fin"] = _mes_mas(plafec_mes, azar.randint(0, n + 6))
    if cabecera:
        cuerpo["cabecera"] = cabecera
    paquetes = []
    for _ in range(azar.choice([0, 0, 1, 1, 2])):
        tipo = azar.random()
        nuevo = _mes_mas(plafec_mes, azar.randint(-5, n + 4))
        if tipo < 0.3:
            paquetes.append({"codigo_capitulo": azar.choice(["11", "12"]), "nuevo_inicio": nuevo})
        else:
            elegidas = azar.sample([P, Q, X, Y, W], azar.randint(1, 3))
            paquetes.append({"partidas": [{"partida": s} for s in elegidas], "nuevo_inicio": nuevo})
    if paquetes:
        cuerpo["paquetes"] = paquetes
    partidas = []
    for s in azar.sample([P, Q, X, Y, W], azar.choice([0, 0, 1, 1, 2])):
        meses = sorted(azar.sample(range(-5, n + 6), azar.randint(0, 3)))
        valores = [azar.choice([0, 100, 50, -10, 40, 60, 33.333333, 25]) for _ in meses]
        partidas.append({"partida": s, "meses": [{"mes": _mes_mas(plafec_mes, k), "valor": v}
                                                 for k, v in zip(meses, valores, strict=True)]})
    if partidas:
        cuerpo["partidas"] = partidas
        cuerpo["unidad"] = "porcentaje" if azar.random() < 0.8 else "importe"
    if not cuerpo:
        cuerpo["cabecera"] = {"fin": _mes_mas(plafec_mes, n + 1)}
    return cuerpo


def _foto(mundo: Mundo) -> Any:
    return copy.deepcopy((mundo.fases, mundo.filas, mundo.log))


def _enviar(cuerpo: dict[str, Any], mundo: Mundo) -> tuple[str, str]:
    try:
        return "ok", escribir(cuerpo, mundo)[0]["estado"]
    except PlanificacionError as e:
        return "error", e.codigo


def test_f026_r21_propiedad_peticiones_al_azar_confirmadas_dos_veces() -> None:
    azar = random.Random(SEMILLA_R21)
    actualizados, no_idempotentes = 0, []
    for caso in range(CASOS_R21):
        mundo, plafec_mes, n = _mundo_al_azar(azar)
        cuerpo = _peticion_al_azar(azar, plafec_mes, n)
        try:
            PlanificacionRequest.model_validate(peticion(commit=True, **cuerpo))
        except ValidationError:
            continue  # un 400 de forma no llega a escribir
        primera = _enviar(cuerpo, mundo)
        tras_la_primera = _foto(mundo)
        segunda = _enviar(cuerpo, mundo)
        esperada = primera if primera[0] == "error" else ("ok", "sin_cambios")
        actualizados += primera == ("ok", "actualizado")
        if segunda != esperada or _foto(mundo) != tras_la_primera:
            no_idempotentes.append((caso, primera, segunda, cuerpo))
    assert no_idempotentes == [], f"{len(no_idempotentes)} no idempotentes; primeros: {no_idempotentes[:3]}"
    assert actualizados >= CASOS_R21 // 2, "el generador degenero: casi ninguna peticion graba"
