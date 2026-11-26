# tests/test_f020_statements.py
"""
F-020 · funciones puras de `comparativo_statements` (T4, T5, T8, T10). Sin red
ni base. Los casos de cuadre son anonimos (M94, M95).
"""
from __future__ import annotations

from datetime import date

import pytest

from application.use_cases.comparativo_statements import (
    cod_comparativo,
    cods_de_ofertas,
    prefijo_comparativo,
    prefijo_oferta,
)

# --------------------------------------------------------------------------- #
# T4 · numeracion (R10, R26, R28)
# --------------------------------------------------------------------------- #


def test_f020_r28_obr_es_el_cod_de_la_dnc_con_guion_bajo() -> None:
    assert prefijo_comparativo("<OBR>", "0730.0", 20261126) == "0730.0_"
    assert cod_comparativo("<OBR>", "0730.0", 20261126, 4) == "0730.0_0005"
    assert cod_comparativo("<OBR>", "0730.0", 20261126, None) == "0730.0_0001"


def test_f020_r28_series_con_anio_de_la_fecha() -> None:
    assert prefijo_comparativo("COM<AÑO2>/", "0730.0", 20261126) == "COM26/"
    assert prefijo_comparativo("COMINST<AÑO2>/", "0730.0", 20251231) == "COMINST25/"
    assert cod_comparativo("COM<AÑO2>/", "x", 20270102, 15) == "COM27/0016"
    assert prefijo_comparativo("com<año2>/", "x", 20261126) == "com26/"


def test_f020_r28_mas_alla_de_9999_mas_cifras() -> None:
    assert cod_comparativo("<OBR>", "0730.0", 20261126, 9999) == "0730.0_10000"
    assert cod_comparativo("COM<AÑO2>/", "x", 20261126, 10000) == "COM26/10001"


@pytest.mark.parametrize("serie", ["", "OTRA/", "<OBR>X", "COM<AÑO4>/", "<AÑO2><AÑO2>"])
def test_f020_r10_serie_con_patron_desconocido(serie: str) -> None:
    with pytest.raises(ValueError):
        prefijo_comparativo(serie, "0730.0", 20261126)


def test_f020_r28_obr_sin_dnc_no_numera() -> None:
    with pytest.raises(ValueError):
        prefijo_comparativo("<OBR>", "  ", 20261126)


def test_f020_r26_oc_con_el_anio_de_cada_oferta() -> None:
    assert prefijo_oferta(20261126) == "OC26/"
    assert prefijo_oferta(20251231) == "OC25/"


def test_f020_r26_cods_de_ofertas_en_orden_y_por_anio() -> None:
    fechas = [20261126, 20251230, 20261127, 20251231]
    maximos = {"OC26/": 8653, "OC25/": None}
    assert cods_de_ofertas(fechas, maximos) == ["OC26/8654", "OC25/0001", "OC26/8655", "OC25/0002"]


def test_f020_r26_oc_mas_alla_de_9999() -> None:
    assert cods_de_ofertas([20261126, 20261126], {"OC26/": 9998}) == ["OC26/9999", "OC26/10000"]


def test_f020_r26_sin_maximo_leido_para_un_anio_falla() -> None:
    with pytest.raises(KeyError):
        cods_de_ofertas([20261126], {})


_ = date  # usado en las secciones siguientes
