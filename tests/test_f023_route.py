# tests/test_f023_route.py
"""
F-023 T17 · la ruta `POST /api/sigrid/presupuesto`: cuerpo invalido sin eco
(R2, R39), llave propia tras validar (R4), errores de dominio con
`details.codigo` y `nodos` (R39), trazas sin textos ni importes (R39), las
rutas existentes intactas (R40) y cada ejemplo A-D confirmado dos veces da
`sin_cambios` la segunda sin otro `log` (R31).

Sin red y sin base de datos: se dobla `build_dependencies` y el caso de uso se
construye con el repositorio doble de `tests/f023_dobles.py` y un reloj fijo.
"""
from __future__ import annotations

import copy
import json
import logging
from typing import Any

import azure.functions as func
import pytest

import function_app
from application.use_cases.update_presupuesto_use_case import UpdatePresupuestoUseCase
from tests.f023_dobles import (
    AHORA,
    NODOS_A,
    P0101,
    P1101,
    Ajustes,
    Mundo,
    Repositorio,
    ajustes_de_escritura,
    con_transaccion,
    peticion,
    reg,
)


class Intocable:
    def __getattr__(self, nombre: str) -> Any:
        raise AssertionError(f"no se debia tocar el repositorio ({nombre})")


def _dependencias(monkeypatch: pytest.MonkeyPatch, settings: Any, repositorio: Any) -> None:
    def fabrica(repo: Any, ajustes: Any) -> UpdatePresupuestoUseCase:
        return UpdatePresupuestoUseCase(repo, ajustes, ahora_utc=lambda: AHORA, reloj=lambda: 1.0)

    monkeypatch.setattr(function_app, "build_dependencies", lambda: (settings, repositorio))
    monkeypatch.setattr(function_app, "UpdatePresupuestoUseCase", fabrica)


def _llamar(cuerpo: Any, *, crudo: bytes | None = None) -> tuple[int, dict[str, Any]]:
    funcion = function_app.sigrid_presupuesto._function.get_user_function()
    respuesta = funcion(func.HttpRequest(
        method="POST", url="/api/sigrid/presupuesto", body=crudo if crudo is not None else json.dumps(cuerpo).encode(),
        headers={"Content-Type": "application/json"},
    ))
    return respuesta.status_code, json.loads(respuesta.get_body().decode("utf-8"))


def test_f023_r1_previa_por_la_ruta(monkeypatch: pytest.MonkeyPatch) -> None:
    _dependencias(monkeypatch, Ajustes(), Repositorio())
    estado, cuerpo = _llamar(peticion(nodos=NODOS_A))
    assert estado == 200 and (cuerpo["ok"], cuerpo["estado"], cuerpo["dry_run"]) == (True, "previsto", True)
    assert cuerpo["resumen"]["filas_a_escribir"] == 9


@pytest.mark.parametrize("cambio", [
    {"extra": 1}, {"commit": "true"}, {"ambito": 8}, {"fase": 1}, {"nodos": []},
    {"referencia_externa": "a|b"}, {"nodos": [{"ide": P0101, "codigo": "X"}]},
    {"nodos": [{"codigo": "X", "tipo": "partida", "resumen": "Secreto de obra", "medicion": "1"}]},
])
def test_f023_r39_cuerpo_invalido_sin_eco(monkeypatch: pytest.MonkeyPatch, cambio: dict[str, Any]) -> None:
    _dependencias(monkeypatch, Ajustes(), Intocable())
    cuerpo = {**peticion(nodos=[{"ide": P0101, "medicion": 1}]), **cambio}
    estado, respuesta = _llamar(cuerpo)
    assert estado == 400 and respuesta["error"] == "Solicitud invalida."
    texto = json.dumps(respuesta, ensure_ascii=False)
    assert "Secreto de obra" not in texto and '"input"' not in texto and '"ctx"' not in texto


def test_f023_r39_cuerpo_que_no_es_json(monkeypatch: pytest.MonkeyPatch) -> None:
    _dependencias(monkeypatch, Ajustes(), Intocable())
    estado, respuesta = _llamar(None, crudo=b"{no es json")
    assert estado == 400 and respuesta["details"] == {"type": "JSONDecodeError"}


def test_f023_r4_llave_cerrada_tras_validar_y_sin_leer(monkeypatch: pytest.MonkeyPatch) -> None:
    _dependencias(monkeypatch, ajustes_de_escritura(sigrid_presupuesto_write_enabled=False), Intocable())
    estado, respuesta = _llamar(peticion(commit=True, nodos=NODOS_A))
    assert estado == 400 and respuesta["details"]["codigo"] == "escritura_presupuesto_deshabilitada"


def test_f023_r39_error_de_dominio_con_nodos(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    _dependencias(monkeypatch, Ajustes(), Repositorio())
    estado, respuesta = _llamar(peticion(nodos=[{"ide": 999, "resumen": "Texto reservado"}]))
    assert estado == 400
    assert respuesta["details"] == {"type": "PresupuestoError", "codigo": "nodos_no_validos",
                                    "nodos": [{"indice": 0, "ref": None, "codigo_fallo": "nodo_no_encontrado"}]}
    assert all("Texto reservado" not in r.getMessage() for r in caplog.records)


def test_f023_r39_traza_sin_textos_ni_importes(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    _dependencias(monkeypatch, ajustes_de_escritura(), con_transaccion(Repositorio()))
    nodos = copy.deepcopy(NODOS_A)
    nodos[1]["precio"] = 5.75
    estado, _respuesta = _llamar(peticion(commit=True, nodos=nodos))
    assert estado == 200
    texto = " ".join(r.getMessage() for r in caplog.records)
    for prohibido in ("Capítulo de prueba", "Partida A", "Material", "5.75", "13.26", "HORM", "Texto largo"):
        assert prohibido not in texto


def test_f023_r40_las_rutas_existentes_siguen() -> None:
    # Sin `app.get_functions()`: no es idempotente (ver test_f006_route) y, tras
    # otra llamada en la misma sesion, rechaza los nombres ya apuntados.
    rutas = {"sigrid_planificacion": "sigrid/planificacion", "sigrid_comparativo": "sigrid/comparativo",
             "sigrid_factura": "sigrid/factura", "sigrid_proforma": "sigrid/proforma", "sql_read": "sql/read",
             "sigrid_presupuesto": "sigrid/presupuesto"}
    for nombre, ruta in rutas.items():
        funcion = getattr(function_app, nombre)._function
        assert funcion.get_function_name() == nombre
        assert funcion.get_trigger().route == ruta


# --------------------------------------------------------------------------- #
# R31: cada ejemplo A-D confirmado dos veces da `sin_cambios` sin otro `log`
# --------------------------------------------------------------------------- #

def _mundo_c() -> Mundo:
    mundo = Mundo()
    mundo.filas[903].update(des=reg({1: "MO01", 2: "Oficial", 3: "25", 4: "20", 5: "h", 14: "0.1", 16: "8",
                                     36: "0"}), haydes=1)
    return mundo


EJEMPLOS = {
    "A": ({"nodos": NODOS_A}, Mundo),
    "B": ({"ambito": 3, "nodos": [{"ide": P0101, "medicion": 1200, "resumen": "Otro resumen"}]}, Mundo),
    "C": ({"nodos": [{"ide": P0101, "cambios_descomposicion": [
        {"codigo": "MT02", "resumen": "Otro", "unidad": "ud", "precio": 3, "rendimiento": 1, "tipo": 10}]}]},
          _mundo_c),
    "D": ({"ambito": 3, "nodos": [{"ide": P1101, "medicion": 100, "desglose_existente": "borrar"}]}, Mundo),
}


@pytest.mark.parametrize("ejemplo", sorted(EJEMPLOS))
def test_f023_r31_cada_ejemplo_dos_veces(monkeypatch: pytest.MonkeyPatch, ejemplo: str) -> None:
    cuerpo, fabrica_de_mundo = EJEMPLOS[ejemplo]
    repo = con_transaccion(Repositorio(mundo=fabrica_de_mundo()))
    _dependencias(monkeypatch, ajustes_de_escritura(), repo)
    primero = _llamar(peticion(commit=True, **cuerpo))
    segundo = _llamar(peticion(commit=True, **cuerpo))
    assert (primero[0], primero[1]["estado"]) == (200, "actualizado")
    assert (segundo[0], segundo[1]["estado"]) == (200, "sin_cambios")
    assert len(repo.mundo.log) == 1
