# tests/test_f020_cota.py
"""F-020 CR2 (enmienda del 2026-11-28) · cota de magnitud de R13, R19 y R24: importes,
precios, totales y cantidades, como mucho 10^12 en valor absoluto. Sin ella, un
cociente `importe / cantidad` de mas de 50 cifras enteras no cabe en la precision
60 de `fallos_de_cuadre` y la ruta respondia 500 (anexo §E bis de la revision de
evidencias). Sin red ni BBDD."""
from __future__ import annotations

from decimal import Decimal
from typing import Any

import pytest
from pydantic import ValidationError

from application.use_cases.comparativo_statements import fallos_de_cuadre
from domain.models.comparativo_models import (
    MAXIMO_MAGNITUD,
    ComparativoRequest,
    OfertaIn,
)
from tests.f020_dobles import AjustesComparativo, Repositorio, oferta, peticion
from tests.test_f020_route import _dependencias, _llamar

COTA = float(MAXIMO_MAGNITUD)
#: El primer valor por encima de la cota con dos decimales (los de un importe).
ENCIMA = 1_000_000_000_000.01


def _borde(importe: float) -> dict[str, Any]:
    """El reproductor del anexo §E bis: `dto` 10, neto 0,9 y una linea de 0,000001."""
    return peticion(
        lineas=[{"necesidad": 11, "cantidad": 0.000001, "precio_referencia": 9.5},
                {"necesidad": 12, "cantidad": 1.0, "precio_referencia": 9.0}],
        ofertas=[oferta(
            precios=[{"necesidad": 11, "precio": 1.0, "dto": 10.0, "precio_neto": 0.9, "importe": importe,
                      "cuota_iva": 0.0},
                     {"necesidad": 12, "precio": 10.0, "importe": 10.0, "cuota_iva": 0.0}],
            totales={"importe_bruto": 10.0, "base": 10.0, "cuota_iva": 0.0, "total": 10.0})],
    )


def test_f020_cr2_el_reproductor_es_400_y_no_500(monkeypatch: pytest.MonkeyPatch) -> None:
    """R1, R35: el `importe` 5e44 del anexo, fuera de la cota, es un cuerpo invalido."""
    creados = _dependencias(monkeypatch, AjustesComparativo(), Repositorio())
    estado, cuerpo = _llamar(_borde(5e44))
    assert (estado, cuerpo["error"]) == (400, "Solicitud invalida.") and creados == []
    assert [e["loc"][-1] for e in cuerpo["details"]["validation"]] == ["importe"]


def test_f020_cr2_en_la_cota_el_cuadre_contesta_sin_500(monkeypatch: pytest.MonkeyPatch) -> None:
    """R24: en el limite el modelo lo admite y el cuadre lo rechaza como fallo de oferta."""
    _dependencias(monkeypatch, AjustesComparativo(), Repositorio())
    estado, cuerpo = _llamar(_borde(COTA))
    assert (estado, cuerpo["details"]["codigo"]) == (400, "ofertas_no_validas")
    assert {f["codigo"] for f in cuerpo["details"]["ofertas"]} == {"totales_no_cuadran"}


def _con_precio(**cambios: Any) -> dict[str, Any]:
    precio = {"necesidad": 12, "precio": 10.0, "importe": 10.0, "iva": "I21", "cuota_iva": 2.1, **cambios}
    return peticion(ofertas=[oferta(precios=[
        precio, {"necesidad": 11, "precio": 10.0, "importe": 20.0, "iva": "I21", "cuota_iva": 4.2}])])


def _con_linea(**cambios: Any) -> dict[str, Any]:
    return peticion(lineas=[{"necesidad": 11, "cantidad": 2.0, "precio_referencia": 9.5, **cambios},
                            {"necesidad": 12, "cantidad": 1.0, "precio_referencia": 9.0}])


def _con_total(campo: str, valor: float) -> dict[str, Any]:
    totales = {"importe_bruto": 30.0, "base": 30.0, "cuota_iva": 6.3, "total": 36.3, campo: valor}
    return peticion(ofertas=[oferta(totales=totales)])


@pytest.mark.parametrize("cuerpo", [
    lambda v: _con_linea(cantidad=v),
    lambda v: _con_linea(precio_referencia=v),
    lambda v: _con_precio(precio=v),
    lambda v: _con_precio(dto=10.0, precio_neto=v),
    lambda v: _con_precio(importe=v),
    lambda v: _con_precio(cuota_iva=v),
    *(lambda v, c=campo: _con_total(c, v) for campo in ("importe_bruto", "base", "cuota_iva", "total")),
], ids=["cantidad", "precio_referencia", "precio", "precio_neto", "importe", "cuota_iva",
        "importe_bruto", "base", "cuota_iva_total", "total"])
def test_f020_cr2_cota_en_cada_magnitud(cuerpo: Any) -> None:
    """R13, R19, R24: cada importe, precio, total y cantidad pasa justo en la cota y no un
    centimo por encima."""
    ComparativoRequest.model_validate(cuerpo(COTA))
    with pytest.raises(ValidationError):
        ComparativoRequest.model_validate(cuerpo(ENCIMA))


def test_f020_cr2_ninguna_entrada_admitida_hace_lanzar_al_cuadre() -> None:
    """La garantia: con todo en su extremo admitido (magnitud 10^12, la cantidad mas pequeña
    que no es 0, 0,000001, el `dto` mas cercano a 100 y netos de 10 decimales), el cuadre
    contesta con fallos y no lanza: el cociente mas grande, 10^12 / 10^-6 = 10^18, tiene 19
    cifras enteras, y su `quantize(1E-10)` pide 29 de las 60 de precision."""
    extremos = OfertaIn.model_validate({
        "ente": 1, "forma_pago": "P", "estado": 1, "fecha": 20261128, "resumen": "x",
        "totales": {"importe_bruto": COTA, "base": COTA, "cuota_iva": COTA, "total": COTA},
        "precios": [
            {"necesidad": 1, "precio": COTA, "dto": 99.99, "precio_neto": 0.0000000001, "importe": COTA,
             "iva": "I21", "cuota_iva": COTA},
            {"necesidad": 2, "precio": COTA, "dto": 0.01, "precio_neto": COTA, "importe": COTA,
             "iva": "I21", "cuota_iva": 0.0},
            {"necesidad": 3, "precio": 5e-324, "importe": 0.01, "cuota_iva": 0.0},
        ]})
    for can in (Decimal("0.000001"), Decimal(0), Decimal(str(COTA))):
        fallos = fallos_de_cuadre(extremos, {1: can, 2: can, 3: can}, {"I21": Decimal("0.21")}, {"I21": 1})
        assert fallos and {f["regla"] for f in fallos} <= {"L1", "L2", "L3", "T1", "T2", "T3", "T4"}
