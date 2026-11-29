# tests/test_f020_route.py
"""
F-020 T13 · la ruta `POST /api/sigrid/comparativo`: cuerpo invalido sin eco
(R1, R35), llave propia tras validar el cuerpo y antes del caso de uso (R4),
errores de dominio con `details.codigo` (R35) y traza sin datos sensibles (R36).

Sin red y sin base de datos: se dobla `build_dependencies` y el caso de uso se
construye con el repositorio doble de `tests/f020_dobles.py` y un reloj fijo.
"""
from __future__ import annotations

import json
import logging
from typing import Any

import azure.functions as func
import pytest

import function_app
from application.use_cases.create_comparativo_use_case import CreateComparativoUseCase
from tests.f020_dobles import (
    AHORA,
    AjustesComparativo,
    Repositorio,
    ajustes_de_escritura,
    con_transaccion,
    oferta,
    peticion,
)

#: Lo que nunca puede salir en una traza (R36): textos, nombres, CIF e importes.
SENSIBLES = ("Hormigones", "Oferta uno", "OBJETIVO", "PROVEEDOR UNO", "B00000000", "36.3", "CMP-0001")


class Intocable:
    def __getattr__(self, nombre: str) -> Any:
        raise AssertionError(f"no se debia tocar el repositorio ({nombre})")


def _dependencias(monkeypatch: pytest.MonkeyPatch, settings: Any, repositorio: Any) -> list[Any]:
    creados: list[Any] = []

    def fabrica(repo: Any, ajustes: Any) -> CreateComparativoUseCase:
        caso = CreateComparativoUseCase(repo, ajustes, ahora_utc=lambda: AHORA)
        creados.append(caso)
        return caso

    monkeypatch.setattr(function_app, "build_dependencies", lambda: (settings, repositorio))
    monkeypatch.setattr(function_app, "CreateComparativoUseCase", fabrica)
    return creados


def _llamar(cuerpo: Any) -> tuple[int, dict[str, Any]]:
    funcion = function_app.sigrid_comparativo._function.get_user_function()
    respuesta = funcion(func.HttpRequest(
        method="POST", url="/api/sigrid/comparativo", body=json.dumps(cuerpo).encode(),
        headers={"Content-Type": "application/json"},
    ))
    return respuesta.status_code, json.loads(respuesta.get_body().decode("utf-8"))


def test_f020_r3_previa_por_la_ruta(monkeypatch: pytest.MonkeyPatch) -> None:
    _dependencias(monkeypatch, AjustesComparativo(), Repositorio())
    estado, cuerpo = _llamar(peticion())
    assert estado == 200 and cuerpo["estado"] == "previsto" and cuerpo["cod"] == "0730.0_0005"


@pytest.mark.parametrize("cambio", [
    {"extra": 1}, {"commit": "true"}, {"empresa": "1"}, {"lineas": []},
    {"ofertas": [oferta(precios=[{"necesidad": 11, "precio": 1.0, "importe": 2.0, "cuota_iva": 0.0}])]},
])
def test_f020_r1_r2_r35_cuerpo_invalido_sin_eco(monkeypatch: pytest.MonkeyPatch, cambio: dict[str, Any]) -> None:
    creados = _dependencias(monkeypatch, AjustesComparativo(), Intocable())
    estado, cuerpo = _llamar(peticion(**cambio))
    assert estado == 400 and cuerpo["error"] == "Solicitud invalida."
    assert "codigo" not in cuerpo["details"] and creados == []
    for error in cuerpo["details"]["validation"]:
        assert set(error) == {"loc", "type", "msg"}
    assert "Hormigones" not in json.dumps(cuerpo)


def test_f020_r1_cuerpo_que_no_es_json(monkeypatch: pytest.MonkeyPatch) -> None:
    _dependencias(monkeypatch, AjustesComparativo(), Intocable())
    funcion = function_app.sigrid_comparativo._function.get_user_function()
    respuesta = funcion(func.HttpRequest(method="POST", url="/api/sigrid/comparativo", body=b"{no"))
    assert respuesta.status_code == 400


def test_f020_r4_commit_con_la_llave_cerrada_antes_del_caso_de_uso(monkeypatch: pytest.MonkeyPatch) -> None:
    ajustes = ajustes_de_escritura(sigrid_comparativo_write_enabled=False)
    creados = _dependencias(monkeypatch, ajustes, Intocable())
    estado, cuerpo = _llamar(peticion(commit=True))
    assert estado == 400 and cuerpo["details"]["codigo"] == "escritura_comparativos_deshabilitada"
    assert creados == []


def test_f020_r4_otras_llaves_no_abren(monkeypatch: pytest.MonkeyPatch) -> None:
    ajustes = ajustes_de_escritura(sigrid_comparativo_write_enabled=False, sigrid_factura_write_enabled=True,
                                   sigrid_albaran_write_enabled=True)
    _dependencias(monkeypatch, ajustes, Intocable())
    _estado, cuerpo = _llamar(peticion(commit=True))
    assert cuerpo["details"]["codigo"] == "escritura_comparativos_deshabilitada"


def test_f020_r30_commit_por_la_ruta(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = con_transaccion(Repositorio())
    _dependencias(monkeypatch, ajustes_de_escritura(), repo)
    estado, cuerpo = _llamar(peticion(commit=True))
    assert estado == 200 and cuerpo["estado"] == "creado" and cuerpo["committed"] is True


def test_f020_r35_error_de_dominio_con_codigo_y_detalles(monkeypatch: pytest.MonkeyPatch) -> None:
    _dependencias(monkeypatch, AjustesComparativo(), Repositorio())
    estado, cuerpo = _llamar(peticion(ofertas=[oferta(forma_pago="XX")]))
    assert estado == 400
    detalles = cuerpo["details"]
    assert (detalles["type"], detalles["codigo"]) == ("ComparativoError", "ofertas_no_validas")
    assert [f["codigo"] for f in detalles["ofertas"]] == ["forma_pago_no_valida"]


def test_f020_r35_totales_no_cuadran_lleva_esperado_y_diferencia(monkeypatch: pytest.MonkeyPatch) -> None:
    _dependencias(monkeypatch, AjustesComparativo(), Repositorio())
    descuadrada = oferta(totales={"importe_bruto": 30.0, "base": 30.0, "cuota_iva": 6.3, "total": 36.4})
    _estado, cuerpo = _llamar(peticion(ofertas=[descuadrada]))
    [fallo] = cuerpo["details"]["ofertas"]
    assert (fallo["campo"], fallo["esperado"]) == ("totales.total", 36.3)


def test_f020_r36_trazas_sin_datos_sensibles(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    _dependencias(monkeypatch, AjustesComparativo(), Repositorio())
    _llamar(peticion())
    _llamar(peticion(ofertas=[oferta(forma_pago="XX")]))
    _llamar(peticion(extra=1))
    texto = "\n".join(r.getMessage() for r in caplog.records)
    assert "ComparativoError en sigrid/comparativo" in texto
    for sensible in SENSIBLES:
        assert sensible not in texto


def test_f020_valueerror_e_inesperado(monkeypatch: pytest.MonkeyPatch) -> None:
    class Truncado(Repositorio):
        def execute_read_query(self, request: Any) -> Any:
            columnas, filas, _t = super().execute_read_query(request)
            return columnas, filas, True

    class Roto(Repositorio):
        def execute_read_query(self, request: Any) -> Any:
            raise RuntimeError("caido")

    _dependencias(monkeypatch, AjustesComparativo(), Truncado())
    estado, cuerpo = _llamar(peticion())
    assert estado == 400 and cuerpo["details"] == {"type": "ValueError"}
    _dependencias(monkeypatch, AjustesComparativo(), Roto())
    estado, cuerpo = _llamar(peticion())
    assert estado == 500 and cuerpo["details"]["type"] == "RuntimeError"
