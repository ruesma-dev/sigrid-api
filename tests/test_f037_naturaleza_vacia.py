# tests/test_f037_naturaleza_vacia.py
"""
F-037 · `sigrid/presupuesto` rechaza en la validacion de la peticion una linea
de descompuesto con `naturaleza: ""` (hallazgo H1 de
`progress/mutacion_F-023_supervivientes.md`), igual que un `codigo` vacio, y
sin leer Sigrid. Omitir el campo o mandarlo a `null` sigue valiendo.

Sin red ni BBDD: la ruta se prueba con los dobles de `tests/f023_dobles.py`.
"""
from __future__ import annotations

import json
from typing import Any

import azure.functions as func
import pytest
from pydantic import ValidationError

import function_app
from application.use_cases.update_presupuesto_use_case import UpdatePresupuestoUseCase
from domain.models.presupuesto_models import LineaDesIn, PresupuestoRequest
from tests.f023_dobles import AHORA, P0101, Ajustes, Repositorio, peticion

HUELLA = "0123456789abcdef"


def _con_descomposicion(**linea: Any) -> dict[str, Any]:
    return peticion(nodos=[{"ide": P0101, "descomposicion": [{"codigo": "X", "rendimiento": 1, **linea}]}])


def _con_cambios(**linea: Any) -> dict[str, Any]:
    return peticion(nodos=[{"ide": P0101, "cambios_descomposicion": [{"linea": 1, "huella": HUELLA, **linea}]}])


def _errores(datos: dict[str, Any]) -> list[tuple[tuple[Any, ...], str]]:
    with pytest.raises(ValidationError) as info:
        PresupuestoRequest.model_validate(datos)
    return [(error["loc"], error["type"]) for error in info.value.errors()]


# --------------------------------------------------------------------------- #
# El modelo de la peticion
# --------------------------------------------------------------------------- #


def test_f037_linea_des_con_naturaleza_vacia_se_rechaza() -> None:
    with pytest.raises(ValidationError) as info:
        LineaDesIn.model_validate({"codigo": "X", "rendimiento": 1, "naturaleza": ""})
    assert [(e["loc"], e["type"]) for e in info.value.errors()] == [(("naturaleza",), "string_too_short")]


def test_f037_naturaleza_vacia_en_descomposicion_se_rechaza() -> None:
    assert _errores(_con_descomposicion(naturaleza="")) == [
        (("nodos", 0, "descomposicion", 0, "naturaleza"), "string_too_short")]


def test_f037_naturaleza_vacia_en_cambios_descomposicion_se_rechaza() -> None:
    assert _errores(_con_cambios(naturaleza="")) == [
        (("nodos", 0, "cambios_descomposicion", 0, "naturaleza"), "string_too_short")]


@pytest.mark.parametrize("construir", [_con_descomposicion, _con_cambios], ids=["descomposicion", "cambios"])
def test_f037_naturaleza_omitida_o_nula_sigue_valiendo(construir: Any) -> None:
    for datos in (construir(), construir(naturaleza=None)):
        nodo = PresupuestoRequest.model_validate(datos).nodos[0]
        lineas = nodo.descomposicion or nodo.cambios_descomposicion or []
        assert [linea.naturaleza for linea in lineas] == [None]


@pytest.mark.parametrize("construir", [_con_descomposicion, _con_cambios], ids=["descomposicion", "cambios"])
def test_f037_naturaleza_de_un_caracter_sigue_valiendo(construir: Any) -> None:
    """El minimo es 1, como en `codigo`: una naturaleza de un caracter es valida."""
    nodo = PresupuestoRequest.model_validate(construir(naturaleza="M")).nodos[0]
    lineas = nodo.descomposicion or nodo.cambios_descomposicion or []
    assert [linea.naturaleza for linea in lineas] == ["M"]


# --------------------------------------------------------------------------- #
# La ruta: el 400 sale antes de tocar el repositorio
# --------------------------------------------------------------------------- #


class Intocable:
    """Cualquier uso del repositorio hace fallar el test."""

    def __getattr__(self, nombre: str) -> Any:
        raise AssertionError(f"no se debia tocar el repositorio ({nombre})")


def _dependencias(monkeypatch: pytest.MonkeyPatch, repositorio: Any) -> None:
    def fabrica(repo: Any, ajustes: Any) -> UpdatePresupuestoUseCase:
        return UpdatePresupuestoUseCase(repo, ajustes, ahora_utc=lambda: AHORA, reloj=lambda: 1.0)

    monkeypatch.setattr(function_app, "build_dependencies", lambda: (Ajustes(), repositorio))
    monkeypatch.setattr(function_app, "UpdatePresupuestoUseCase", fabrica)


def _llamar(cuerpo: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    funcion = function_app.sigrid_presupuesto._function.get_user_function()
    respuesta = funcion(func.HttpRequest(
        method="POST", url="/api/sigrid/presupuesto", body=json.dumps(cuerpo).encode(),
        headers={"Content-Type": "application/json"},
    ))
    return respuesta.status_code, json.loads(respuesta.get_body().decode("utf-8"))


@pytest.mark.parametrize(("construir", "lista"), [(_con_descomposicion, "descomposicion"),
                                                  (_con_cambios, "cambios_descomposicion")])
def test_f037_ruta_rechaza_naturaleza_vacia_sin_leer_sigrid(
    monkeypatch: pytest.MonkeyPatch, construir: Any, lista: str,
) -> None:
    _dependencias(monkeypatch, Intocable())
    estado, respuesta = _llamar(construir(naturaleza=""))
    assert estado == 400 and respuesta["error"] == "Solicitud invalida."
    assert [(e["loc"], e["type"]) for e in respuesta["details"]["validation"]] == [
        (["nodos", 0, lista, 0, "naturaleza"], "string_too_short")]


def test_f037_ruta_con_naturaleza_nula_si_lee_sigrid(monkeypatch: pytest.MonkeyPatch) -> None:
    """Contraprueba: sin naturaleza la peticion pasa la validacion y llega al caso de uso."""
    repositorio = Repositorio()
    _dependencias(monkeypatch, repositorio)
    estado, respuesta = _llamar(_con_descomposicion(naturaleza=None))
    assert estado == 200 and respuesta["ok"] is True
    assert repositorio.lecturas and "naturalezas" not in repositorio.nombres()
