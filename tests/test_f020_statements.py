# tests/test_f020_statements.py
"""
F-020 · funciones puras de `comparativo_statements` (T4, T5, T8, T10). Sin red
ni base. Los casos de cuadre son anonimos (M94, M95).
"""
from __future__ import annotations

from datetime import date

import pytest

from application.use_cases.comparativo_statements import (
    ESTADOS_OFERTA_ADMITIDOS,
    cod_comparativo,
    cods_de_ofertas,
    empresa_en_ute,
    estado_admitido,
    estado_valido,
    fecha_en_margen,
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


# --------------------------------------------------------------------------- #
# T5 · estados, fechas y UTE (R9b, R9c, R12b, R12c)
# --------------------------------------------------------------------------- #

CONEST = [(46, 1), (46, 2), (46, 5), (46, 100), (46, 101), (12, 1), (12, 2), (12, 3), (12, 5), (12, 6)]


def test_f020_r12b_estado_que_no_es_de_conest_de_su_tip() -> None:
    assert estado_valido(46, 1, CONEST) is True
    assert estado_valido(46, 3, CONEST) is False
    assert estado_valido(12, 100, CONEST) is False
    assert estado_valido(12, 6, CONEST) is True


def test_f020_r12c_comparativo_en_el_inicial_de_su_serie() -> None:
    assert estado_admitido(46, 1, {"estini": 0}) is True
    assert estado_admitido(46, 2, {"estini": 0}) is False
    assert estado_admitido(46, 100, {"estini": 100}) is True
    assert estado_admitido(46, 1, {"estini": 100}) is False
    assert estado_admitido(46, 1, None) is False


def test_f020_r12c_d20b_oferta_solo_pdt_sol_reb() -> None:
    assert ESTADOS_OFERTA_ADMITIDOS == frozenset({1, 2, 3})
    for est in (1, 2, 3):
        assert estado_admitido(12, est, None) is True
    for est in (0, 5, 6, 7):
        assert estado_admitido(12, est, None) is False


def test_f020_r12c_otro_tip_no_se_admite() -> None:
    assert estado_admitido(14, 1, {"estini": 0}) is False


@pytest.mark.parametrize("fecha,dentro", [
    (20261126, True), (20261026, True), (20261025, False), (20261227, True), (20261228, False),
])
def test_f020_r9b_margen_de_31_dias(fecha: int, dentro: bool) -> None:
    assert fecha_en_margen(fecha, date(2026, 11, 26)) is dentro


def test_f020_r9b_margen_que_cruza_el_anio() -> None:
    hoy = date(2027, 1, 3)
    assert fecha_en_margen(20261203, hoy) is True
    assert fecha_en_margen(20261202, hoy) is False
    assert fecha_en_margen(20270203, hoy) is True


@pytest.mark.parametrize("empresa,empstr,ute", [
    (25, ["25,27"], True), (27, ["25,27", ""], True), (31, ["", "31"], True), (1, ["", "25,27", "31"], False),
    (2, [" 25 , 27 "], False), (3, [None, ""], False), (1, [], False), (5, ["15"], False),
])
def test_f020_r9c_empresa_en_ute_por_empstr(empresa: int, empstr: list, ute: bool) -> None:
    assert empresa_en_ute(empresa, empstr) is ute


def test_f020_r9c_empstr_con_espacios_y_texto_raro() -> None:
    assert empresa_en_ute(27, [" 25 , 27 "]) is True
    assert empresa_en_ute(1, ["x,1a"]) is False
