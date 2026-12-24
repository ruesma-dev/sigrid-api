# tests/test_f023_use_case.py
"""
F-023 T15 · `UpdatePresupuestoUseCase` en previa (R3, R5-R31, R38): orden de
validacion de design §6, ejemplos A-F de §7 sobre el ERP de mentira de
`tests/f023_dobles.py`, respuesta completa (`heredado`, `filas_vacias`,
`filas_a_escribir`), `ide` null en lo nuevo y ninguna escritura.
"""
from __future__ import annotations

import copy
import json
import logging
from typing import Any

import pytest

from application.use_cases.update_presupuesto_use_case import UpdatePresupuestoUseCase
from domain.models.presupuesto_models import PresupuestoError, PresupuestoRequest
from tests.f023_dobles import (
    AHORA,
    CAP_A,
    CAP_B,
    CD,
    CP01,
    NODOS_A,
    P0101,
    P1101,
    Ajustes,
    Mundo,
    Repositorio,
    ajustes_de_escritura,
    peticion,
)


def previa(cuerpo: dict[str, Any], mundo: Mundo | None = None, ajustes: Any = None) -> tuple[dict[str, Any], Repositorio]:
    repo = Repositorio(mundo=mundo or Mundo())
    caso = UpdatePresupuestoUseCase(repo, ajustes or Ajustes(), ahora_utc=lambda: AHORA, reloj=lambda: 1.0)
    return caso.run(PresupuestoRequest.model_validate(peticion(**cuerpo))), repo


def error(cuerpo: dict[str, Any], mundo: Mundo | None = None, ajustes: Any = None) -> tuple[PresupuestoError, Repositorio]:
    repo = Repositorio(mundo=mundo or Mundo())
    caso = UpdatePresupuestoUseCase(repo, ajustes or Ajustes(), ahora_utc=lambda: AHORA, reloj=lambda: 1.0)
    with pytest.raises(PresupuestoError) as fallo:
        caso.run(PresupuestoRequest.model_validate(peticion(**cuerpo)))
    return fallo.value, repo


def avisos(resultado: dict[str, Any]) -> list[str]:
    return [a["codigo"] for a in resultado["avisos"]]


# --------------------------------------------------------------------------- #
# Ejemplo A (VENTA): estructura nueva con descomposicion
# --------------------------------------------------------------------------- #

def test_f023_r38_ejemplo_a_en_previa() -> None:
    mundo = Mundo()
    antes = copy.deepcopy(mundo)
    resultado, repo = previa({"nodos": NODOS_A}, mundo)
    assert (resultado["estado"], resultado["committed"], resultado["dry_run"]) == ("previsto", False, True)
    assert resultado["obra"] == {"cod": "180501", "ide": 1263034}
    assert (resultado["ambito"], resultado["fase"], resultado["referencia_externa"]) == (7, 0, "PRE-180501-0001")
    capitulo, a, b = resultado["nodos"]
    assert capitulo == {"indice": 0, "ref": "c15", "tipo": "capitulo", "codigo": "15", "ide": None, "padre_ide": CD,
                        "nodo": "creado", "campos_nodo": [],
                        "heredado": {"tipcos": 1, "ctride": 7001, "caaide": 8001}, "fila": None, "filas_vacias": [],
                        "campos": [], "precio_calculado": None, "lineas": None}
    assert (a["nodo"], a["ide"], a["padre_ide"], a["fila"], a["filas_vacias"]) == ("creado", None, None, "creada",
                                                                                     [3, 5])
    assert b["precio_calculado"] == 13.26
    assert [linea["huella"] for linea in b["lineas"]][1] == "171f4cd1bf2ea713"
    assert resultado["resumen"] == {"nodos_creados": 3, "nodos_editados": 0, "filas_creadas": 2,
                                    "filas_actualizadas": 0, "filas_vacias": 4, "lineas_compras": 0,
                                    "filas_a_escribir": 9, "duracion_transaccion_ms": None}
    # La obra tiene una partida con formula (CP.01) y cambia el total de VENTA (R29).
    assert avisos(resultado) == ["proporcionales_por_recalcular"]
    assert repo.transaccion is None and repo.sentencias == []
    assert mundo == antes


def test_f023_r3_la_previa_lee_lo_mismo_y_no_escribe() -> None:
    _resultado, repo = previa({"nodos": NODOS_A})
    assert repo.nombres() == ["usuario", "obra", "cabeceras", "arbol", "naturalezas"]


def test_f023_r28_ejemplo_a_con_precio_avisa_que_no_cuadra() -> None:
    nodos = copy.deepcopy(NODOS_A)
    nodos[2]["precio"] = 14
    resultado, _repo = previa({"nodos": nodos})
    assert resultado["avisos"] == [{"codigo": "descomposicion_no_cuadra", "indice": 2, "pedido": 14.0,
                                    "calculado": 13.26}, {"codigo": "proporcionales_por_recalcular"}]


def test_f023_r13_filas_vacias_omitidas_si_la_cabecera_esta_cerrada() -> None:
    mundo = Mundo()
    mundo.cabeceras[5] = (1, 2)
    resultado, _repo = previa({"nodos": NODOS_A}, mundo)
    assert resultado["nodos"][1]["filas_vacias"] == [3]
    assert {"codigo": "filas_vacias_omitidas", "ambitos": [5]} in resultado["avisos"]
    assert resultado["resumen"]["filas_a_escribir"] == 3 + 2 + 2


def test_f023_r12_aviso_nodo_en_raiz() -> None:
    resultado, _repo = previa({"nodos": [{"codigo": "OTRO", "tipo": "capitulo", "resumen": "r"}]})
    assert resultado["avisos"] == [{"codigo": "nodo_en_raiz", "indice": 0, "codigo_nodo": "OTRO"}]
    assert resultado["nodos"][0]["padre_ide"] == 0


# --------------------------------------------------------------------------- #
# Ejemplo B (COSTE): medicion y resumen de una partida existente
# --------------------------------------------------------------------------- #

def test_f023_r38_ejemplo_b_en_previa() -> None:
    resultado, repo = previa({"ambito": 3, "nodos": [{"ide": P0101, "medicion": 1200, "resumen": "Otro resumen"}]})
    nodo = resultado["nodos"][0]
    assert (nodo["nodo"], nodo["campos_nodo"], nodo["fila"], nodo["campos"]) == (
        "editado", ["resumen"], "actualizada", ["medicion"])
    assert nodo["lineas"] is None and nodo["heredado"] is None
    assert avisos(resultado) == ["nodo_comun_modificado", "planificacion_compras_recalculada",
                                 "importe_planificado_cambia"]
    assert resultado["avisos"][0]["ambitos"] == [3, 5, 7, 8]
    assert resultado["resumen"]["filas_a_escribir"] == 3
    assert "compras" in repo.nombres() and "ambitos" in repo.nombres()


def test_f023_r31_sin_cambios_en_previa() -> None:
    resultado, _repo = previa({"ambito": 3, "nodos": [{"ide": P0101, "medicion": 200, "resumen": "res 01.01"}]})
    assert resultado["estado"] == "sin_cambios"
    assert resultado["nodos"][0]["nodo"] == "existente" and resultado["nodos"][0]["fila"] == "sin_cambios"
    assert resultado["resumen"]["filas_a_escribir"] == 0


# --------------------------------------------------------------------------- #
# D y E: desglose existente y padre ambiguo
# --------------------------------------------------------------------------- #

def test_f023_r19_ejemplo_d_medicion_desglosada() -> None:
    fallo, _repo = error({"ambito": 3, "nodos": [{"ide": P1101, "medicion": 100}]})
    assert fallo.codigo == "nodos_no_validos"
    assert fallo.details["nodos"] == [{"indice": 0, "ref": None, "codigo_fallo": "medicion_desglosada"}]
    resultado, _repo = previa({"ambito": 3, "nodos": [{"ide": P1101, "medicion": 100, "desglose_existente": "borrar"}]})
    assert resultado["nodos"][0]["campos"] == ["desglose", "medicion"]


def test_f023_r10_ejemplo_e_padre_ambiguo_y_todos_los_fallos() -> None:
    fallo, repo = error({"nodos": [{"codigo": "X", "tipo": "partida", "resumen": "r", "padre_codigo": "05.01",
                                    "medicion": 1},
                                   {"ide": 999},
                                   {"ide": P0101, "precio": 1, "cambios_descomposicion": [
                                       {"linea": 9, "huella": "0000000000000000", "precio": 1}]}]})
    assert [(f["indice"], f["codigo_fallo"]) for f in fallo.details["nodos"]] == [
        (0, "padre_ambiguo"), (1, "nodo_no_encontrado"), (2, "linea_no_encontrada")]
    assert fallo.details["nodos"][0]["candidatos"] == [CAP_A, CAP_B]
    assert repo.sentencias == []


# --------------------------------------------------------------------------- #
# Orden de validacion y guardas (R4-R8)
# --------------------------------------------------------------------------- #

def test_f023_r5_descomposicion_en_coste_aun_en_previa_y_sin_leer() -> None:
    fallo, repo = error({"ambito": 3, "nodos": [{"ide": P0101, "descomposicion": []}]})
    assert fallo.codigo == "descomposicion_de_coste_no_disponible" and repo.lecturas == []
    fallo, _repo = error({"ambito": 3, "nodos": [{"ide": P0101, "cambios_descomposicion": [{"rendimiento": 1}]}]})
    assert fallo.codigo == "descomposicion_de_coste_no_disponible"


def test_f023_r7_diez_mil_nodos_en_previa_y_uno_mas_no() -> None:
    nodos = [{"codigo": f"N{i}", "tipo": "capitulo", "resumen": "r", "padre_ide": CD} for i in range(10000)]
    resultado, _repo = previa({"nodos": nodos})
    assert resultado["resumen"]["filas_a_escribir"] == 10000
    fallo, repo = error({"nodos": [*nodos, {"ide": CD}]})
    assert fallo.codigo == "demasiados_nodos" and repo.lecturas == []


def test_f023_r7_demasiadas_filas_solo_con_commit() -> None:
    nodos = [{"codigo": f"N{i}", "tipo": "capitulo", "resumen": "r", "padre_ide": CD} for i in range(2001)]
    resultado, _repo = previa({"nodos": nodos})
    assert resultado["resumen"]["filas_a_escribir"] == 2001
    fallo, repo = error({"commit": True, "nodos": nodos}, ajustes=ajustes_de_escritura())
    assert fallo.codigo == "demasiadas_filas" and repo.sentencias == []


def test_f023_r6_usuario_no_valido() -> None:
    fallo, repo = error({"usu": "nadie", "nodos": NODOS_A})
    assert fallo.codigo == "usuario_no_valido" and repo.nombres() == ["usuario"]


def test_f023_r8_obra_y_cabecera() -> None:
    assert error({"cod_obra": "999999", "nodos": NODOS_A})[0].codigo == "obra_no_encontrada"
    for cabecera, codigo in (((0, 0), "fase_no_activa"), ((1, 2), "fase_cerrada")):
        mundo = Mundo()
        mundo.cabeceras[7] = cabecera
        assert error({"nodos": NODOS_A}, mundo)[0].codigo == codigo
    mundo = Mundo()
    del mundo.cabeceras[7]
    assert error({"nodos": NODOS_A}, mundo)[0].codigo == "fase_sin_cabecera"


@pytest.mark.parametrize(("ajustes", "codigo"), [
    ({"sigrid_domain_write_enabled": False}, "escritura_presupuesto_deshabilitada"),
    ({"sigrid_presupuesto_write_enabled": False}, "escritura_presupuesto_deshabilitada"),
    ({"sql_server_write_password": None}, "escritura_presupuesto_deshabilitada"),
    ({"allowed_write_databases": []}, "base_de_datos_no_permitida"),
])
def test_f023_r4_llaves_del_commit_antes_de_leer(ajustes: dict[str, Any], codigo: str) -> None:
    fallo, repo = error({"commit": True, "nodos": NODOS_A}, ajustes=ajustes_de_escritura(**ajustes))
    assert fallo.codigo == codigo and repo.lecturas == []


def test_f023_r4_la_previa_no_mira_las_llaves() -> None:
    resultado, _repo = previa({"nodos": NODOS_A}, ajustes=Ajustes())
    assert resultado["estado"] == "previsto"


def test_f023_r25_naturaleza_no_encontrada() -> None:
    mundo = Mundo()
    mundo.naturalezas = {}
    fallo, _repo = error({"nodos": NODOS_A}, mundo)
    assert fallo.details["nodos"] == [{"indice": 2, "ref": None, "codigo_fallo": "naturaleza_no_encontrada",
                                       "linea": 1}]


def test_f023_lectura_truncada_no_sigue() -> None:
    repo = Repositorio(truncar=True)
    caso = UpdatePresupuestoUseCase(repo, Ajustes(), ahora_utc=lambda: AHORA, reloj=lambda: 1.0)
    with pytest.raises(ValueError):
        caso.run(PresupuestoRequest.model_validate(peticion(nodos=NODOS_A)))


def test_f023_r4_arbol_paginado() -> None:
    _resultado, repo = previa({"nodos": NODOS_A}, ajustes=Ajustes(max_allowed_rows=3))
    paginas = [p for n, p in repo.lecturas if n == "arbol"]
    assert [p[0] for p in paginas] == [3, 3, 3]
    assert [p[2] for p in paginas] == [0, CAP_B, CP01]


def test_f023_r39_traza_sin_textos_ni_importes(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    nodos = copy.deepcopy(NODOS_A)
    nodos[2]["precio"] = 14.75
    previa({"nodos": nodos})
    trazas = [json.loads(r.getMessage()) for r in caplog.records if r.getMessage().startswith("{")]
    assert len(trazas) == 1
    texto = json.dumps(trazas[0], ensure_ascii=False)
    for prohibido in ("Capítulo de prueba", "Partida", "Material", "14.75", "13.26", "HORM", "Texto largo"):
        assert prohibido not in texto
    assert trazas[0]["estado"] == "previsto" and trazas[0]["nodos"] == 3
