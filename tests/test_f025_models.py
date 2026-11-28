# tests/test_f025_models.py
"""
F-025 · T2: el campo `lineas[].iva` (R1), los conjuntos cerrados (R19) y la
proforma sin `iva` (R16). Sin red ni base de datos.
"""
from __future__ import annotations

from typing import Any

import pytest
from pydantic import ValidationError

from domain.models.albaran_compra_models import (
    CODIGOS_AVISO,
    CODIGOS_CABECERA,
    CODIGOS_LINEA,
    AvisoAlbaran,
    FalloLinea,
    LineaAlbaranIn,
)
from domain.models.proforma_models import (
    CODIGOS_AVISO_PROFORMA,
    CODIGOS_LINEA_PROFORMA,
    LineaProformaIn,
)


def _vinculada(**extra: Any) -> dict[str, Any]:
    return {"referencia_linea": "L1", "ctrpro_ide": 9001, "cantidad": 2.0, "precio": 10.5, **extra}


def _sin_vincular(**extra: Any) -> dict[str, Any]:
    return {"referencia_linea": "L2", "producto": "MA9999", "descripcion": "Arena",
            "cantidad": 3.0, "precio": 2.0, **extra}


# --- R1: el campo ---------------------------------------------------------------------


@pytest.mark.parametrize("linea", [_vinculada, _sin_vincular], ids=["vinculada", "sin_vincular"])
@pytest.mark.parametrize(
    ("enviado", "guardado"),
    [("I21", "I21"), (" i0 ", "i0"), ("ISP21", "ISP21"), ("X" * 24, "X" * 24), ("i21", "i21")],
    ids=["I21", "recortado", "ISP21", "24", "minusculas"],
)
def test_f025_r1_iva_valido_en_las_dos_lineas(linea: Any, enviado: str, guardado: str) -> None:
    assert LineaAlbaranIn.model_validate(linea(iva=enviado)).iva == guardado


@pytest.mark.parametrize("linea", [_vinculada, _sin_vincular], ids=["vinculada", "sin_vincular"])
def test_f025_r1_ausente_y_null_son_sin_iva(linea: Any) -> None:
    ausente = LineaAlbaranIn.model_validate(linea())
    nulo = LineaAlbaranIn.model_validate(linea(iva=None))
    assert ausente.iva is None and nulo.iva is None
    assert ausente == nulo


@pytest.mark.parametrize(
    "valor", [0.21, 21, 0, True, False, "", "   ", "X" * 25, ["I21"], {"cod": "I21"}],
    ids=["tasa", "entero", "cero", "true", "false", "vacio", "blancos", "25", "lista", "objeto"],
)
def test_f025_r1_iva_no_valido_da_400_sin_codigo(valor: Any) -> None:
    """Un error de Pydantic (400 `Solicitud invalida.` sin `codigo`), no un fallo
    de linea: la tasa no es un codigo (D1)."""
    with pytest.raises(ValidationError) as excinfo:
        LineaAlbaranIn.model_validate(_sin_vincular(iva=valor))
    errores = excinfo.value.errors()
    assert {tuple(e["loc"]) for e in errores} == {("iva",)}
    # El campo existe: lo rechaza su tipo o su longitud, no `extra="forbid"`.
    assert "extra_forbidden" not in {e["type"] for e in errores}


def test_f025_r1_el_iva_no_cambia_el_resto_de_la_linea() -> None:
    con = LineaAlbaranIn.model_validate(_vinculada(iva="I21"))
    sin = LineaAlbaranIn.model_validate(_vinculada())
    assert con.model_dump(exclude={"iva"}) == sin.model_dump(exclude={"iva"})


# --- R19: conjuntos cerrados --------------------------------------------------------


def test_f025_r19_codigos_nuevos_en_sus_conjuntos() -> None:
    assert "iva_no_valido" in CODIGOS_LINEA
    assert "iva_distinto_del_contrato" in CODIGOS_AVISO
    assert "iva_no_valido" not in CODIGOS_AVISO | CODIGOS_CABECERA
    assert "iva_distinto_del_contrato" not in CODIGOS_LINEA | CODIGOS_CABECERA
    assert FalloLinea(indice=0, referencia_linea="L1", codigo="iva_no_valido", mensaje="x").codigo
    assert AvisoAlbaran(codigo="iva_distinto_del_contrato", mensaje="x").codigo


def test_f025_r19_la_proforma_hereda_los_conjuntos() -> None:
    """Los conjuntos de la proforma amplian los del albaran (costura 5)."""
    assert "iva_no_valido" in CODIGOS_LINEA_PROFORMA
    assert "iva_distinto_del_contrato" in CODIGOS_AVISO_PROFORMA


# --- R16: la proforma no admite `iva` ----------------------------------------------------


def test_f025_r16_la_linea_de_proforma_no_admite_iva() -> None:
    base = {"referencia_linea": "F09", "ctrpro_ide": 262990, "descripcion": "VERTIDO",
            "cantidad": 620, "precio": 11}
    assert LineaProformaIn.model_validate(base)
    with pytest.raises(ValidationError) as excinfo:
        LineaProformaIn.model_validate({**base, "iva": "I21"})
    assert [e["type"] for e in excinfo.value.errors()] == ["extra_forbidden"]
