# tests/test_f026_route.py
"""
F-026 T15 · la ruta `POST /api/sigrid/planificacion`: cuerpo invalido sin eco
(R1, R2, R27), llave propia tras validar el cuerpo y antes del caso de uso (R4),
R5 en el caso de uso, errores de dominio con `details.codigo` y solo cifras
(R27) y trazas sin valores ni textos de `planif` (R28).

Sin red y sin base de datos: se dobla `build_dependencies` y el caso de uso se
construye con el repositorio doble de `tests/f026_dobles.py` y un reloj fijo.
"""
from __future__ import annotations

import json
import logging
from typing import Any

import azure.functions as func
import pytest

import function_app
from application.use_cases.update_planificacion_use_case import (
    UpdatePlanificacionUseCase,
)
from tests.f026_dobles import (
    AHORA,
    COD_OBRA,
    Ajustes,
    Mundo,
    Q,
    Repositorio,
    ajustes_de_escritura,
    con_transaccion,
    peticion,
)

EDITAR = {"unidad": "porcentaje", "partidas": [{"partida": Q, "meses": [{"mes": 202605, "valor": 37.25}]}]}


class Intocable:
    def __getattr__(self, nombre: str) -> Any:
        raise AssertionError(f"no se debia tocar el repositorio ({nombre})")


def _dependencias(monkeypatch: pytest.MonkeyPatch, settings: Any, repositorio: Any) -> list[Any]:
    creados: list[Any] = []

    def fabrica(repo: Any, ajustes: Any) -> UpdatePlanificacionUseCase:
        caso = UpdatePlanificacionUseCase(repo, ajustes, ahora_utc=lambda: AHORA)
        creados.append(caso)
        return caso

    monkeypatch.setattr(function_app, "build_dependencies", lambda: (settings, repositorio))
    monkeypatch.setattr(function_app, "UpdatePlanificacionUseCase", fabrica)
    return creados


def _llamar(cuerpo: Any) -> tuple[int, dict[str, Any]]:
    funcion = function_app.sigrid_planificacion._function.get_user_function()
    respuesta = funcion(func.HttpRequest(
        method="POST", url="/api/sigrid/planificacion", body=json.dumps(cuerpo).encode(),
        headers={"Content-Type": "application/json"},
    ))
    return respuesta.status_code, json.loads(respuesta.get_body().decode("utf-8"))


def test_f026_r3_previa_por_la_ruta(monkeypatch: pytest.MonkeyPatch) -> None:
    _dependencias(monkeypatch, Ajustes(), Repositorio())
    estado, cuerpo = _llamar(peticion(**EDITAR))
    assert estado == 200 and (cuerpo["ok"], cuerpo["estado"], cuerpo["dry_run"]) == (True, "previsto", True)
    assert cuerpo["partidas"][0]["planif"] == "0|0.3725|0|0|0|0|0|0|0"


@pytest.mark.parametrize("cambio", [
    {"extra": 1}, {"commit": "true"}, {"empresa": "1"}, {"ambito": [3, 7]}, {"ambito": 5}, {"ambito": None},
    {"planificaciones": []}, {"nuevo_inicio": 202605}, {"cabecera": {"inicio": {"modo": "otro", "mes": 202605}}},
    {"cabecera": {"fin": 202613}}, {"unidad": None},
    {"partidas": [{"partida": Q, "codigo": "11.02", "meses": []}]},
    {"partidas": [{"partida": Q, "meses": [{"mes": 202605, "valor": 37.1234567}]}]},
    {"paquetes": [{"capitulo": 50, "codigo_capitulo": "12", "nuevo_inicio": 202610}]},
])
def test_f026_r1_r2_r27_cuerpo_invalido_sin_eco(monkeypatch: pytest.MonkeyPatch, cambio: dict[str, Any]) -> None:
    creados = _dependencias(monkeypatch, Ajustes(), Intocable())
    estado, cuerpo = _llamar({**peticion(**EDITAR), **cambio})
    assert estado == 400 and cuerpo["error"] == "Solicitud invalida."
    assert "codigo" not in cuerpo["details"] and creados == []
    for error in cuerpo["details"]["validation"]:
        assert set(error) == {"loc", "type", "msg"}
    assert "37.12" not in json.dumps(cuerpo) and COD_OBRA not in json.dumps(cuerpo)


def test_f026_r2_sin_operacion(monkeypatch: pytest.MonkeyPatch) -> None:
    _dependencias(monkeypatch, Ajustes(), Intocable())
    estado, cuerpo = _llamar(peticion())
    assert estado == 400 and cuerpo["error"] == "Solicitud invalida."


def test_f026_r1_cuerpo_que_no_es_json(monkeypatch: pytest.MonkeyPatch) -> None:
    _dependencias(monkeypatch, Ajustes(), Intocable())
    funcion = function_app.sigrid_planificacion._function.get_user_function()
    respuesta = funcion(func.HttpRequest(method="POST", url="/api/sigrid/planificacion", body=b"{no es json",
                                         headers={"Content-Type": "application/json"}))
    assert respuesta.status_code == 400


def test_f026_r4_la_llave_propia_tras_validar_y_antes_del_caso_de_uso(monkeypatch: pytest.MonkeyPatch) -> None:
    creados = _dependencias(monkeypatch, ajustes_de_escritura(sigrid_planificacion_write_enabled=False), Intocable())
    estado, cuerpo = _llamar(peticion(commit=True, **EDITAR))
    assert estado == 400 and cuerpo["details"]["codigo"] == "escritura_planificacion_deshabilitada"
    assert creados == []


def test_f026_r4_ninguna_otra_llave_la_abre(monkeypatch: pytest.MonkeyPatch) -> None:
    ajustes = ajustes_de_escritura(sigrid_planificacion_write_enabled=False)
    for llave in ("sigrid_comparativo_write_enabled", "sigrid_factura_write_enabled", "sigrid_proforma_write_enabled"):
        setattr(ajustes, llave, True)
    _dependencias(monkeypatch, ajustes, Intocable())
    estado, cuerpo = _llamar(peticion(commit=True, **EDITAR))
    assert estado == 400 and cuerpo["details"]["codigo"] == "escritura_planificacion_deshabilitada"


def test_f026_r5_la_base_fuera_de_la_lista_de_escritura(monkeypatch: pytest.MonkeyPatch) -> None:
    _dependencias(monkeypatch, ajustes_de_escritura(allowed_write_databases=[]), Intocable())
    estado, cuerpo = _llamar(peticion(commit=True, **EDITAR))
    assert estado == 400 and cuerpo["details"]["codigo"] == "base_de_datos_no_permitida"


def test_f026_r22_commit_por_la_ruta(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = con_transaccion(Repositorio())
    _dependencias(monkeypatch, ajustes_de_escritura(), repo)
    estado, cuerpo = _llamar(peticion(commit=True, **EDITAR))
    assert estado == 200 and (cuerpo["estado"], cuerpo["committed"]) == ("actualizado", True)
    assert repo.mundo.cadena(Q) == "0|0.3725|0|0|0|0|0|0|0" and len(repo.mundo.log) == 1


def test_f026_r27_error_de_dominio_solo_con_codigo_y_cifras(monkeypatch: pytest.MonkeyPatch) -> None:
    _dependencias(monkeypatch, Ajustes(), Repositorio())
    estado, cuerpo = _llamar(peticion(unidad="importe", partidas=[
        {"partida": 104, "meses": [{"mes": 202605, "valor": 12.5}]}, {"codigo": "NO-EXISTE", "meses": []}]))
    assert estado == 400 and cuerpo["details"]["codigo"] == "partidas_no_validas"
    assert cuerpo["details"]["type"] == "PlanificacionError"
    assert [f["codigo_fallo"] for f in cuerpo["details"]["partidas"]] == [
        "partida_no_encontrada", "total_partida_cero"]


@pytest.mark.parametrize("cuerpo, codigo", [
    (peticion(usu="usuario-secreto", **EDITAR), "usuario_no_valido"),
    (peticion(cod_obra="OBRA-SECRETA", **EDITAR), "obra_no_encontrada"),
    (peticion(ambito=7, **EDITAR), "planificacion_no_creada"),
])
def test_f026_r27_los_mensajes_no_repiten_la_peticion(
    monkeypatch: pytest.MonkeyPatch, cuerpo: dict[str, Any], codigo: str
) -> None:
    _dependencias(monkeypatch, Ajustes(), Repositorio())
    estado, respuesta = _llamar(cuerpo)
    assert estado == 400 and respuesta["details"]["codigo"] == codigo
    assert "SECRET" not in json.dumps(respuesta).upper()


def test_f026_r27_colision_de_clave_por_la_ruta(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = con_transaccion(Repositorio(mundo=Mundo(colisiones=9)))
    _dependencias(monkeypatch, ajustes_de_escritura(), repo)
    estado, cuerpo = _llamar(peticion(commit=True, **EDITAR))
    assert estado == 400 and cuerpo["details"]["codigo"] == "colision_de_clave"


def test_f026_r28_un_error_inesperado_no_repite_su_mensaje(monkeypatch: pytest.MonkeyPatch) -> None:
    class Roto:
        def execute_read_query(self, request: Any) -> Any:
            raise RuntimeError("valor-sensible 0.3725")

    _dependencias(monkeypatch, Ajustes(), Roto())
    estado, cuerpo = _llamar(peticion(**EDITAR))
    assert estado == 500 and cuerpo["details"] == {"type": "RuntimeError"}
    assert "sensible" not in json.dumps(cuerpo)


def test_f026_r28_trazas_de_la_ruta_sin_valores(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    _dependencias(monkeypatch, Ajustes(), Repositorio())
    _llamar(peticion(**EDITAR))
    _llamar({**peticion(**EDITAR), "partidas": [{"partida": Q, "meses": [{"mes": 202605, "valor": 37.1234567}]}]})
    _llamar(peticion(unidad="porcentaje", partidas=[{"codigo": "NO-EXISTE", "meses": [
        {"mes": 202605, "valor": 37.25}]}]))
    texto = "\n".join(registro.getMessage() for registro in caplog.records)
    assert "planificacion" in texto
    for sensible in ("37.25", "0.3725", "37.12", "NO-EXISTE", "|"):
        assert sensible not in texto, sensible
