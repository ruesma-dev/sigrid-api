# tests/test_f020_statements.py
"""
F-020 · funciones puras de `comparativo_statements` (T4, T5, T8, T10). Sin red
ni base. Los casos de cuadre son anonimos (M94, M95).
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

import pytest

from application.use_cases.comparativo_statements import (
    ESTADOS_OFERTA_ADMITIDOS,
    MAX_FILAS_POR_SENTENCIA,
    MAX_PARAMETROS,
    cod_comparativo,
    cods_de_ofertas,
    empresa_en_ute,
    en_bloques,
    estado_admitido,
    estado_valido,
    fallos_de_cuadre,
    fecha_en_margen,
    prefijo_comparativo,
    prefijo_oferta,
)
from domain.models.comparativo_models import OfertaIn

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


# --------------------------------------------------------------------------- #
# T8 · cuadre (R24): solo compara; casos anonimos de M94-M95
# --------------------------------------------------------------------------- #

TASAS = {"I21": Decimal("0.21"), "I21RCC": Decimal("0.21"), "I10": Decimal("0.10")}


def _oferta(precios: list[dict[str, Any]], **totales: float) -> OfertaIn:
    return OfertaIn.model_validate({
        "ente": 1, "forma_pago": "P120", "estado": 1, "fecha": 20261126, "resumen": "x",
        "totales": totales, "precios": precios,
    })


def _m94() -> tuple[OfertaIn, dict[int, Decimal]]:
    """`can` 31.918,06, `tar` 3,5, 5,43 % -> `tot` 105.647,18 y `pre` 3,3099499155;
    y una linea de `I21RCC` de 100 (M94, M95)."""
    precios = [
        {"necesidad": 1, "precio": 3.5, "dto": 5.43, "precio_neto": 3.3099499155, "importe": 105647.18,
         "iva": "I21", "cuota_iva": 22185.91},
        {"necesidad": 2, "precio": 25.0, "importe": 100.0, "iva": "I21RCC", "cuota_iva": 21.0},
    ]
    oferta = _oferta(precios, importe_bruto=111813.21, base=105747.18, cuota_iva=22206.91, total=127954.09)
    return oferta, {1: Decimal("31918.06"), 2: Decimal(4)}


def test_f020_r24_los_ejemplos_de_m94_y_m95_cuadran() -> None:
    oferta, cantidades = _m94()
    assert fallos_de_cuadre(oferta, cantidades, TASAS) == []


def _con(oferta: OfertaIn, indice: int | None, **cambios: Any) -> OfertaIn:
    datos = oferta.model_dump(exclude_none=True)
    if indice is None:
        datos["totales"].update(cambios)
    else:
        datos["precios"][indice].update(cambios)
    return OfertaIn.model_validate(datos)


def _reglas(fallos: list[dict[str, Any]]) -> set[str]:
    return {f["regla"] for f in fallos}


def test_f020_r24_l1_un_centimo_de_tolerancia_y_dos_no() -> None:
    oferta, cantidades = _m94()
    # can 4 x 25 = 100: 100,01 cabe en el centimo de L1; 100,02 no.
    fallos = fallos_de_cuadre(_con(oferta, 1, importe=100.02, cuota_iva=21.0), cantidades, TASAS)
    l1 = [f for f in fallos if f["regla"] == "L1"]
    assert l1 == [{"regla": "L1", "campo": "precios.importe", "necesidad": 2,
                   "esperado": 100.0, "diferencia": 0.02}]
    ok = fallos_de_cuadre(_con(oferta, 1, importe=100.01, cuota_iva=21.0), cantidades, TASAS)
    assert "L1" not in _reglas(ok)


def test_f020_r24_l2_importe_con_dto_un_centimo_de_mas_falla() -> None:
    oferta, cantidades = _m94()
    fallos = fallos_de_cuadre(_con(oferta, 0, importe=105647.20, cuota_iva=22185.91), cantidades, TASAS)
    assert "L2" in _reglas(fallos)


def test_f020_r24_l2_neto_a_medio_centimo_de_la_linea() -> None:
    oferta, cantidades = _m94()
    fallos = fallos_de_cuadre(_con(oferta, 0, precio_neto=3.31), cantidades, TASAS)
    neto = [f for f in fallos if f["campo"] == "precios.precio_neto"]
    assert neto and neto[0]["regla"] == "L2" and neto[0]["necesidad"] == 1


def test_f020_r24_l2_con_can_cero_el_neto_es_exacto() -> None:
    precios = [{"necesidad": 1, "precio": 10.0, "dto": 10.0, "precio_neto": 9.0, "importe": 0.0,
                "iva": "I21", "cuota_iva": 0.0}]
    oferta = _oferta(precios, importe_bruto=0.0, base=0.0, cuota_iva=0.0, total=0.0)
    assert fallos_de_cuadre(oferta, {1: Decimal(0)}, TASAS) == []
    mal = _con(oferta, 0, precio_neto=9.01)
    assert [f["regla"] for f in fallos_de_cuadre(mal, {1: Decimal(0)}, TASAS)] == ["L2"]


def test_f020_r24_l3_cuota_exacta_mitad_hacia_arriba() -> None:
    precios = [{"necesidad": 1, "precio": 0.5, "importe": 0.5, "iva": "I21", "cuota_iva": 0.11}]
    oferta = _oferta(precios, importe_bruto=0.5, base=0.5, cuota_iva=0.11, total=0.61)
    # 0,5 x 0,21 = 0,105 -> 0,11 (ROUND_HALF_UP).
    assert fallos_de_cuadre(oferta, {1: Decimal(1)}, TASAS) == []
    mal = _con(_con(oferta, 0, cuota_iva=0.10), None, cuota_iva=0.10, total=0.60)
    assert _reglas(fallos_de_cuadre(mal, {1: Decimal(1)}, TASAS)) == {"L3", "T3"}


def test_f020_r24_sin_iva_la_cuota_es_cero_d23() -> None:
    precios = [{"necesidad": 1, "precio": 10.0, "importe": 10.0, "cuota_iva": 0.0}]
    oferta = _oferta(precios, importe_bruto=10.0, base=10.0, cuota_iva=0.0, total=10.0)
    assert fallos_de_cuadre(oferta, {1: Decimal(1)}, TASAS) == []
    mal = _con(_con(oferta, 0, cuota_iva=2.1), None, cuota_iva=2.1, total=12.1)
    assert "L3" in _reglas(fallos_de_cuadre(mal, {1: Decimal(1)}, TASAS))


def test_f020_r24_l3_iva_desconocido_no_se_cuadra_aqui() -> None:
    """El IVA que no existe es `iva_no_valido` (R20), no un descuadre."""
    precios = [{"necesidad": 1, "precio": 10.0, "importe": 10.0, "iva": "IXX", "cuota_iva": 2.1}]
    oferta = _oferta(precios, importe_bruto=10.0, base=10.0, cuota_iva=2.1, total=12.1)
    assert fallos_de_cuadre(oferta, {1: Decimal(1)}, TASAS) == []


@pytest.mark.parametrize("campo,valor,regla", [
    ("base", 105747.19, "T1"), ("importe_bruto", 111813.22, "T2"),
    ("cuota_iva", 22206.92, "T3"), ("total", 127954.10, "T4"),
])
def test_f020_r24_totales_exactos_un_centimo_de_mas_falla(campo: str, valor: float, regla: str) -> None:
    oferta, cantidades = _m94()
    fallos = fallos_de_cuadre(_con(oferta, None, **{campo: valor}), cantidades, TASAS)
    assert regla in _reglas(fallos)
    propio = next(f for f in fallos if f["regla"] == regla)
    assert propio["campo"] == f"totales.{campo}" and "necesidad" not in propio
    assert propio["diferencia"] == pytest.approx(0.01)


def test_f020_r24_t3_por_iva_no_suma_de_cuotas() -> None:
    """Dos lineas I21 de 0,05: cuotas 0,01 + 0,01, pero el total es R(0,10 x 0,21) = 0,02."""
    precios = [
        {"necesidad": 1, "precio": 0.05, "importe": 0.05, "iva": "I21", "cuota_iva": 0.01},
        {"necesidad": 2, "precio": 0.05, "importe": 0.05, "iva": "I21", "cuota_iva": 0.01},
        {"necesidad": 3, "precio": 0.04, "importe": 0.04, "iva": "I10", "cuota_iva": 0.0},
    ]
    cantidades = {1: Decimal(1), 2: Decimal(1), 3: Decimal(1)}
    oferta = _oferta(precios, importe_bruto=0.14, base=0.14, cuota_iva=0.02, total=0.16)
    assert fallos_de_cuadre(oferta, cantidades, TASAS) == []
    mal = _con(_con(oferta, None, cuota_iva=0.03, total=0.17), None)
    t3 = [f for f in fallos_de_cuadre(mal, cantidades, TASAS) if f["regla"] == "T3"]
    assert t3 and t3[0]["esperado"] == 0.02


def test_f020_r24_no_toca_la_oferta() -> None:
    oferta, cantidades = _m94()
    antes = oferta.model_dump()
    fallos_de_cuadre(_con(oferta, None, total=1.0), cantidades, TASAS)
    assert oferta.model_dump() == antes


# --------------------------------------------------------------------------- #
# T10 · INSERT por bloques (R8b)
# --------------------------------------------------------------------------- #


def _filas(columnas: tuple[str, ...], n: int) -> list[dict[str, Any]]:
    return [{c: f"{c}{i}" for c in columnas} for i in range(n)]


def test_f020_r8b_topes_de_sigrid() -> None:
    assert MAX_PARAMETROS == 2099 and MAX_FILAS_POR_SENTENCIA == 1000


@pytest.mark.parametrize("ncols,por_sentencia", [(71, 29), (145, 14), (19, 110), (2, 1000)])
def test_f020_r8b_filas_por_sentencia(ncols: int, por_sentencia: int) -> None:
    columnas = tuple(f"c{i}" for i in range(ncols))
    bloques = en_bloques("dcopro", columnas, _filas(columnas, 1200))
    tamanos = [len(params) // ncols for _sql, params in bloques]
    assert tamanos[0] == por_sentencia
    assert sum(tamanos) == 1200
    assert all(len(params) <= MAX_PARAMETROS for _sql, params in bloques)
    assert all(t <= MAX_FILAS_POR_SENTENCIA for t in tamanos)


def test_f020_r8b_dcopro_al_tope_son_42_sentencias() -> None:
    columnas = tuple(f"c{i}" for i in range(71))
    assert len(en_bloques("dcopro", columnas, _filas(columnas, 1200))) == 42


def test_f020_r8b_sql_con_marcadores_y_parametros_en_orden() -> None:
    columnas = ("ide", "can", "pre")
    filas = [{"pre": 3, "ide": 1, "can": 2}, {"can": 5, "pre": 6, "ide": 4}]
    [(sql, params)] = en_bloques("comlin", columnas, filas)
    assert sql == "INSERT INTO dbo.comlin (ide, can, pre) VALUES (?, ?, ?), (?, ?, ?)"
    assert params == [1, 2, 3, 4, 5, 6]


def test_f020_r8b_el_orden_de_las_filas_se_mantiene_entre_bloques() -> None:
    columnas = tuple(f"c{i}" for i in range(145))
    filas = _filas(columnas, 30)
    params = [p for _s, ps in en_bloques("dco", columnas, filas) for p in ps]
    assert params == [fila[c] for fila in filas for c in columnas]


def test_f020_r8b_fila_con_columnas_de_mas_o_de_menos() -> None:
    with pytest.raises(ValueError):
        en_bloques("comlin", ("ide", "can"), [{"ide": 1}])
    with pytest.raises(ValueError):
        en_bloques("comlin", ("ide",), [{"ide": 1, "sobra": 2}])


def test_f020_r8b_sin_filas_no_hay_sentencias() -> None:
    assert en_bloques("rac", ("ide",), []) == []


@pytest.mark.parametrize("tabla", ["dnc", "dncpro", "confir", "con; DROP", "dbo.con"])
def test_f020_r32_solo_las_tablas_del_alta(tabla: str) -> None:
    with pytest.raises(ValueError):
        en_bloques(tabla, ("ide",), [{"ide": 1}])


def test_f020_r8b_columnas_que_no_caben_en_una_sentencia() -> None:
    with pytest.raises(ValueError):
        en_bloques("dco", tuple(f"c{i}" for i in range(2100)), [])


# --------------------------------------------------------------------------- #
# T6 · validar_lineas (R14-R17)
# --------------------------------------------------------------------------- #

from application.use_cases.comparativo_statements import validar_lineas
from domain.models.comparativo_models import (
    ComparativoError,
    LineaComparativoIn,
)

OBRA = 4040


def necesidad(ide: int, **cambios: Any) -> dict[str, Any]:
    base = {
        "ide": ide, "dncide": 900, "obride": OBRA, "proide": 300, "pro_cod": "SM9999", "paride": 355,
        "nivpad": 0, "adjctride": 0, "cenide": 80, "caaide": 191, "unimed": "M3", "res": "Hormigon",
        "tex": None, "cod2": "D01", "prepma": 0.0,
    }
    base.update(cambios)
    return base


#: proide -> fila L15A valida (ide, cod, numemp, fecbaj, caagascod, cuacomcod) o None.
NATURALEZAS = {300: (50, "SM99", 0, 0, "MOD.SM", "6000000000"), 301: None, 302: (51, "QA99", 0, 0, "", "6990")}
CUENTAS = {"6000000000": [600], "6990": [690, 691]}
NATURALEZA_DE_FICHA = {300: "SM99", 301: "", 302: "QA99"}


def _lineas(*necesidades: int) -> list[LineaComparativoIn]:
    return [LineaComparativoIn(necesidad=n, cantidad=2.0, precio_referencia=9.5) for n in necesidades]


def _validar(lineas, filas, *, en_otro=frozenset()):
    return validar_lineas(
        lineas, {f["ide"]: f for f in filas}, OBRA, naturalezas=NATURALEZAS, cuentas=CUENTAS,
        naturaleza_de_ficha=NATURALEZA_DE_FICHA, en_otro_comparativo=en_otro,
    )


def _fallos(error: pytest.ExceptionInfo[ComparativoError]) -> list[tuple[int, str]]:
    return [(f["indice"], f["codigo"]) for f in error.value.details["lineas"]]


def test_f020_r16_r23_linea_valida_copia_de_la_necesidad_y_de_la_ficha() -> None:
    resueltas, avisos = _validar(_lineas(11), [necesidad(11)])
    [linea] = resueltas
    assert (linea.necesidad, linea.dncide, linea.natide, linea.cueide) == (11, 900, 50, 600)
    assert linea.copia["proide"] == 300 and linea.copia["cod2"] == "D01" and linea.copia["paride"] == 355
    assert avisos == []


def test_f020_r14_todos_los_fallos_juntos_con_su_indice() -> None:
    filas = [
        necesidad(12, obride=1), necesidad(13, nivpad=1), necesidad(14, proide=0),
        necesidad(15, paride=0), necesidad(16, proide=301, pro_cod="XA9999"),
        necesidad(17, proide=302, pro_cod="QA9999"), necesidad(18),
    ]
    with pytest.raises(ComparativoError) as error:
        _validar(_lineas(10, 12, 13, 14, 15, 16, 17, 18), filas)
    assert error.value.codigo == "lineas_no_validas"
    assert _fallos(error) == [
        (0, "necesidad_no_encontrada"), (1, "necesidad_de_otra_obra"), (2, "necesidad_no_comprable"),
        (3, "necesidad_no_comprable"), (4, "necesidad_no_comprable"), (5, "naturaleza_no_valida"),
        (6, "cuenta_no_resuelta"),
    ]
    por_indice = {f["indice"]: f for f in error.value.details["lineas"]}
    assert por_indice[5]["producto"] == "XA9999" and por_indice[6]["producto"] == "QA9999"
    assert por_indice[6]["naturaleza"] == "QA99" and por_indice[0]["necesidad"] == 10


def test_f020_r15_necesidades_de_varias_dnc() -> None:
    with pytest.raises(ComparativoError) as error:
        _validar(_lineas(11, 12), [necesidad(11), necesidad(12, dncide=901)])
    assert error.value.codigo == "necesidades_de_varios_documentos"


def test_f020_r17_avisos_sin_rechazar() -> None:
    _r, avisos = _validar(_lineas(11, 12), [necesidad(11, adjctride=77), necesidad(12)], en_otro={12, 11})
    assert [(a["indice"], a["codigo"]) for a in avisos] == [
        (0, "necesidad_en_otro_comparativo"), (0, "necesidad_adjudicada"), (1, "necesidad_en_otro_comparativo"),
    ]


# --------------------------------------------------------------------------- #
# T7 · emparejar_precios y validar_ofertas (R2, R12, R19-R21)
# --------------------------------------------------------------------------- #

from application.use_cases.comparativo_statements import (
    emparejar_precios,
    validar_ofertas,
)
from domain.models.comparativo_models import PrecioOfertaIn

HOY = date(2026, 11, 26)
ENTES = {700: {"ide": 700, "tip": 40, "fecbaj": 0}, 500: {"ide": 500, "tip": 5, "fecbaj": 0},
         501: {"ide": 501, "tip": 5, "fecbaj": 20250101}, 502: {"ide": 502, "tip": 42, "fecbaj": 0}}
FORMAS = {"p120": {"ide": 23, "res": "Pagare 120", "formul": "120", "efeide": 7}}
IVAS = {"i21": (777740, Decimal("0.21")), "i21rcc": (887908, Decimal("0.21"))}
EMPLEADOS = {"e1": 10, "e2": 20}
CANTIDADES = {11: Decimal(2), 12: Decimal(1)}


def oferta_ok(**cambios: Any) -> OfertaIn:
    datos: dict[str, Any] = {
        "ente": 700, "forma_pago": "P120", "estado": 1, "fecha": 20261126, "resumen": "Oferta",
        "totales": {"importe_bruto": 30.0, "base": 30.0, "cuota_iva": 6.3, "total": 36.3},
        "precios": [
            {"necesidad": 12, "precio": 10.0, "importe": 10.0, "iva": "I21", "cuota_iva": 2.1},
            {"necesidad": 11, "precio": 10.0, "importe": 20.0, "iva": "I21", "cuota_iva": 4.2},
        ],
    }
    datos.update(cambios)
    return OfertaIn.model_validate(datos)


def _ofertas(ofertas: list[OfertaIn]):
    return validar_ofertas(
        ofertas, entes=ENTES, formas_pago=FORMAS, ivas=IVAS, conest=CONEST, empleados=EMPLEADOS,
        empide_comparativo=10, hoy=HOY, cantidades=CANTIDADES,
    )


def test_f020_r2_emparejar_por_necesidad_en_otro_orden() -> None:
    oferta = oferta_ok()
    emparejados = emparejar_precios(_lineas(11, 12), oferta.precios)
    assert emparejados is not None and [emparejados[n].importe for n in (11, 12)] == [20.0, 10.0]


def test_f020_r2_emparejar_falta_sobra_o_repite() -> None:
    p = PrecioOfertaIn(necesidad=11, precio=1.0, importe=2.0, cuota_iva=0.0)
    q = PrecioOfertaIn(necesidad=13, precio=1.0, importe=1.0, cuota_iva=0.0)
    assert emparejar_precios(_lineas(11, 12), [p]) is None
    assert emparejar_precios(_lineas(11), [p, q]) is None
    assert emparejar_precios(_lineas(11, 12), [p, p]) is None


def test_f020_r20_oferta_valida_y_empleado_del_comparativo_por_defecto() -> None:
    [resuelta] = _ofertas([oferta_ok()])
    assert resuelta.empide == 10 and resuelta.forma_pago["ide"] == 23
    assert resuelta.ivaides == {12: 777740, 11: 777740}


def test_f020_r12_empleado_propio_de_la_oferta() -> None:
    [resuelta] = _ofertas([oferta_ok(empleado="E2")])
    assert resuelta.empide == 20


def test_f020_d23_linea_sin_iva_da_ivaide_cero() -> None:
    oferta = oferta_ok(
        totales={"importe_bruto": 30.0, "base": 30.0, "cuota_iva": 4.2, "total": 34.2},
        precios=[{"necesidad": 12, "precio": 10.0, "importe": 10.0, "cuota_iva": 0.0},
                 {"necesidad": 11, "precio": 10.0, "importe": 20.0, "iva": "I21", "cuota_iva": 4.2}],
    )
    [resuelta] = _ofertas([oferta])
    assert resuelta.ivaides == {12: 0, 11: 777740}


def test_f020_r20_fallos_de_cada_oferta_con_su_indice() -> None:
    malas = [
        oferta_ok(),
        oferta_ok(ente=999),
        oferta_ok(ente=501),
        oferta_ok(ente=502),
        oferta_ok(forma_pago="XX"),
        oferta_ok(fecha=20260101),
        oferta_ok(empleado="NADIE"),
        oferta_ok(estado=4),
        oferta_ok(estado=6),
        oferta_ok(estado=5),
    ]
    with pytest.raises(ComparativoError) as error:
        _ofertas(malas)
    assert error.value.codigo == "ofertas_no_validas"
    assert [(f["indice"], f["codigo"]) for f in error.value.details["ofertas"]] == [
        (1, "ente_no_encontrado"), (2, "ente_no_encontrado"), (3, "ente_no_encontrado"),
        (4, "forma_pago_no_valida"), (5, "fecha_fuera_de_margen"), (6, "empleado_no_encontrado"),
        (7, "estado_no_valido"), (8, "estado_no_admitido"), (9, "estado_no_admitido"),
    ]


def test_f020_r20_iva_no_valido_con_la_necesidad() -> None:
    oferta = oferta_ok(precios=[
        {"necesidad": 12, "precio": 10.0, "importe": 10.0, "iva": "IXX", "cuota_iva": 2.1},
        {"necesidad": 11, "precio": 10.0, "importe": 20.0, "iva": "I21", "cuota_iva": 4.2},
    ])
    with pytest.raises(ComparativoError) as error:
        _ofertas([oferta])
    assert error.value.details["ofertas"] == [
        {"indice": 0, "codigo": "iva_no_valido", "necesidad": 12, "mensaje": "El IVA 'IXX' no existe en la empresa."}
    ]


def test_f020_r24_totales_no_cuadran_con_campo_esperado_y_diferencia() -> None:
    oferta = oferta_ok(totales={"importe_bruto": 30.0, "base": 30.0, "cuota_iva": 6.3, "total": 36.31})
    with pytest.raises(ComparativoError) as error:
        _ofertas([oferta])
    [fallo] = error.value.details["ofertas"]
    assert fallo["codigo"] == "totales_no_cuadran" and fallo["campo"] == "totales.total"
    assert fallo["esperado"] == 36.3 and fallo["diferencia"] == pytest.approx(0.01)


def test_f020_r20_mismo_ente_dos_veces_se_admite() -> None:
    assert len(_ofertas([oferta_ok(), oferta_ok()])) == 2


def test_f020_r20_un_prv_vale_igual() -> None:
    [resuelta] = _ofertas([oferta_ok(ente=500)])
    assert resuelta.ente["tip"] == 5


# --------------------------------------------------------------------------- #
# T9 · constructores de filas (R12d, R18, R22-R29): copian, no calculan
# --------------------------------------------------------------------------- #

import json as _json
from pathlib import Path as _Path

from application.use_cases.albaran_compra_statements import DCA_COLUMNAS
from application.use_cases.comparativo_statements import (
    COLUMNAS_DE_ALTA,
    LineaResuelta,
    construir_com,
    construir_comlin,
    construir_comprv,
    construir_con,
    construir_dco,
    construir_dcopro,
    construir_log,
    construir_rac,
)

_ESQUEMA = _json.loads((_Path(__file__).resolve().parents[1] / "progress" / "esquema_F-020.json")
                       .read_text(encoding="utf-8"))["rows"]


def _vivas(tabla: str) -> tuple[str, ...]:
    return tuple(r[2] for r in sorted((r for r in _ESQUEMA if r[0] == tabla), key=lambda r: r[1]))


@pytest.mark.parametrize("tabla", ["con", "com", "comlin", "comprv", "dco", "dcopro", "rac", "log"])
def test_f020_t0_listas_blancas_iguales_al_esquema_vivo(tabla: str) -> None:
    assert COLUMNAS_DE_ALTA[tabla] == _vivas(tabla)


def test_f020_t0_dco_son_las_columnas_de_dca() -> None:
    assert COLUMNAS_DE_ALTA["dco"] == DCA_COLUMNAS


def _vacio_del_tipo(tabla: str, columna: str) -> Any:
    tipo = next(r[3] for r in _ESQUEMA if r[0] == tabla and r[2] == columna)
    return None if tipo in ("text", "image") else "" if tipo == "varchar" else 0


def _resto_vacio(tabla: str, fila: dict[str, Any], nombradas: set[str]) -> None:
    for columna in COLUMNAS_DE_ALTA[tabla]:
        if columna not in nombradas:
            assert fila[columna] == _vacio_del_tipo(tabla, columna), (tabla, columna, fila[columna])


def test_f020_r26_r28_con_del_comparativo_y_de_la_oferta() -> None:
    fila = construir_con(tip=46, emp=1, res="Hormigon", fec=20261126, est=1, tiemod=46000.5)
    assert tuple(fila) == COLUMNAS_DE_ALTA["con"]
    assert (fila["tip"], fila["res"], fila["fec"], fila["est"], fila["tiemod"]) == (
        46, "Hormigon", 20261126, 1, 46000.5)
    assert fila["ide"] is None and fila["cod"] is None
    _resto_vacio("con", fila, {"ide", "cod", "emp", "tip", "res", "fec", "est", "tiemod"})


def test_f020_r29_com() -> None:
    fila = construir_com(dncide=900, obride=4040, empide=10, natide=50, cocide=0)
    assert tuple(fila) == COLUMNAS_DE_ALTA["com"]
    assert (fila["dncide"], fila["obride"], fila["empide"], fila["natide"], fila["cocide"]) == (
        900, 4040, 10, 50, 0)
    _resto_vacio("com", fila, {"ide", "dncide", "obride", "empide", "natide", "cocide"})


def test_f020_r18_comlin_en_orden_con_pos_64k_y_sin_calcular() -> None:
    fila = construir_comlin(k=3, dncproide=11, dncide=900, can=1234.567891, pre=0.123457)
    assert tuple(fila) == COLUMNAS_DE_ALTA["comlin"]
    assert (fila["pos"], fila["numlin"], fila["can"], fila["pre"]) == (192, 3, 1234.567891, 0.123457)
    assert fila["comide"] is None and fila["dncproide"] == 11 and fila["dncide"] == 900
    _resto_vacio("comlin", fila, {"ide", "comide", "dncproide", "dncide", "pos", "numlin", "can", "pre"})


FICHA_PRV = {"entcod": "P500", "entres": "PROVEEDOR UNO SL", "entcif": "B00000001", "entciftip": "01",
             "entcifpai": "ES", "diremp1": "PROVEEDOR UNO SL", "cueide": 4001, "eioide": 0, "banban": 1111,
             "bansuc": 2222, "bandig": "33", "bancue": "4444444444", "ban": "ES11", "bantipide": 1,
             "dirdir1": "Calle 1"}
TOTALES_RAROS = TOTALES = {"importe_bruto": 123.45, "base": 111.11, "cuota_iva": 23.33, "total": 134.44}


def test_f020_r24b_r25_dco_por_lista_blanca_con_los_totales_tal_cual() -> None:
    fila = construir_dco(
        entide=500, entref="REF-9", pago={"ide": 23, "res": "Pagare 120", "formul": "120", "efeide": 7},
        empide=20, ficha=FICHA_PRV, obride=4040, cenide=80, almide=70, cocide=5, hor=101500,
        synckey="CMP-1", totales=TOTALES_RAROS,
    )
    assert tuple(fila) == DCA_COLUMNAS
    assert (fila["impbru"], fila["totbas"], fila["impnet"], fila["totiva"]) == (123.45, 111.11, 111.11, 23.33)
    assert fila["totdoc"] == fila["tot"] == fila["totpag"] == 134.44
    assert (fila["pagide"], fila["pagtex"], fila["pagfor"], fila["efeide"]) == (23, "Pagare 120", "120", 7)
    assert (fila["cla"], fila["tipgar"], fila["synckey"], fila["hor"]) == (0, -1, "CMP-1", 101500)
    assert (fila["obride"], fila["cenide"], fila["almide"], fila["cocide"], fila["empide"]) == (
        4040, 80, 70, 5, 20)
    assert fila["entref"] == "REF-9" and fila["ban"] == "ES11" and fila["dirdir1"] == "Calle 1"
    nombradas = {"ide", "comide", "entide", "entref", "pagide", "pagtex", "pagfor", "efeide", "empide",
                 "obride", "cenide", "almide", "cocide", "hor", "synckey", "cla", "tipgar", "impbru",
                 "impnet", "totbas", "totiva", "totdoc", "tot", "totpag", *FICHA_PRV}
    _resto_vacio("dco", fila, nombradas)


def test_f020_r25_dco_rechaza_lo_que_la_ficha_no_puede_traer() -> None:
    with pytest.raises(ValueError):
        construir_dco(entide=1, entref="", pago={"ide": 1, "res": "", "formul": "", "efeide": 0}, empide=1,
                      ficha={"totbas": 1.0}, obride=1, cenide=1, almide=1, cocide=0, hor=1, synckey="x",
                      totales=TOTALES_RAROS)


def _linea_resuelta(**cambios: Any) -> LineaResuelta:
    datos: dict[str, Any] = {
        "indice": 0, "necesidad": 11, "cantidad": 31918.06, "precio_referencia": 3.4, "dncide": 900,
        "obride": 4040, "natide": 50, "cueide": 600, "prepma": 1.5,
        "copia": {"proide": 300, "paride": 355, "cenide": 80, "caaide": 191, "unimed": "M3", "res": "Horm",
                  "tex": None, "cod2": "D01"},
    }
    datos.update(cambios)
    return LineaResuelta(**datos)


def test_f020_r22_r23_dcopro_sin_recalcular() -> None:
    precio = PrecioOfertaIn(necesidad=11, precio=3.5, dto=5.43, precio_neto=3.3099499155,
                            importe=105647.18, iva="I21", cuota_iva=22185.91)
    fila = construir_dcopro(linea=_linea_resuelta(), precio=precio, ivaide=777740, almide=70, k=2)
    assert tuple(fila) == COLUMNAS_DE_ALTA["dcopro"]
    assert (fila["can"], fila["tar"], fila["pre"], fila["dto"]) == (31918.06, 3.5, 3.3099499155, "5,43%")
    assert (fila["tot"], fila["ivacuo"], fila["ivaide"]) == (105647.18, 22185.91, 777740)
    assert (fila["pos"], fila["numlin"], fila["dncproide"], fila["dncide"], fila["obride"]) == (
        128, 2, 11, 900, 4040)
    assert (fila["natide"], fila["cueide"], fila["prepma"], fila["almide"]) == (50, 600, 1.5, 70)
    assert fila["proide"] == 300 and fila["cod2"] == "D01" and fila["unimed"] == "M3"
    nombradas = {"ide", "docide", "comide", "comlinide", "can", "tar", "pre", "dto", "tot", "ivacuo",
                 "ivaide", "pos", "numlin", "dncproide", "dncide", "obride", "natide", "cueide", "prepma",
                 "almide", "proide", "paride", "cenide", "caaide", "unimed", "res", "tex", "cod2"}
    _resto_vacio("dcopro", fila, nombradas)


def test_f020_r22_dcopro_sin_dto_y_sin_iva() -> None:
    precio = PrecioOfertaIn(necesidad=11, precio=7.77, importe=1.23, cuota_iva=0.0)
    fila = construir_dcopro(linea=_linea_resuelta(), precio=precio, ivaide=0, almide=70, k=1)
    assert (fila["tar"], fila["pre"], fila["dto"], fila["tot"], fila["ivaide"]) == (7.77, 7.77, "", 1.23, 0)


@pytest.mark.parametrize("tip,prvide,refide", [(5, 500, 0), (40, 0, 500)])
def test_f020_r27_comprv_prv_o_ref(tip: int, prvide: int, refide: int) -> None:
    fila = construir_comprv(tip_ente=tip, entide=500, k=2)
    assert tuple(fila) == COLUMNAS_DE_ALTA["comprv"]
    assert (fila["prvide"], fila["refide"], fila["pos"]) == (prvide, refide, 128)
    _resto_vacio("comprv", fila, {"ide", "comide", "docide", "prvide", "refide", "pos"})


def test_f020_r27_comprv_de_otro_tip_falla() -> None:
    with pytest.raises(ValueError):
        construir_comprv(tip_ente=42, entide=500, k=1)


def test_f020_r12d_rac_de_oferta_recibida() -> None:
    fila = construir_rac(conproide=1622, res="Oferta recibida", est1=1, est2=3, usu="prueba",
                         fec=20261126, hor=101500)
    assert tuple(fila) == COLUMNAS_DE_ALTA["rac"]
    assert (fila["conproide"], fila["res"], fila["est1"], fila["est2"], fila["usu"]) == (
        1622, "Oferta recibida", 1, 3, "prueba")
    _resto_vacio("rac", fila, {"ide", "conide", "conproide", "res", "est1", "est2", "usu", "fec", "hor"})


def test_f020_r30_r12d_log_de_alta_y_de_proceso() -> None:
    alta = construir_log(emp=1, tip=12, usu="prueba", fec=20261126, hor=101500)
    assert tuple(alta) == COLUMNAS_DE_ALTA["log"]
    assert (alta["ope"], alta["tab"], alta["est"], alta["ori"], alta["res"], alta["tex"]) == (
        1, "con", 1, 0, "", None)
    proceso = construir_log(emp=1, tip=12, usu="prueba", fec=20261126, hor=101500, ope=5,
                            tex="Oferta recibida")
    assert (proceso["ope"], proceso["tex"]) == (5, "Oferta recibida")


# --------------------------------------------------------------------------- #
# T3 · SQL constante (design §6-§7): solo `?`, guardia de bases, sin LIKE sobre
# el `cod` de la DNC, sin UPDATE/DELETE, MAX con UPDLOCK, HOLDLOCK
# --------------------------------------------------------------------------- #

import re as _re

from application.use_cases.comparativo_statements import (
    ComparativoStatements,
)

_SENTENCIAS = ComparativoStatements.todas_las_sentencias()


def test_f020_t3_todas_pasan_el_guardia_de_bases() -> None:
    ComparativoStatements(database="ruesma")
    assert len(_SENTENCIAS) >= 28


def test_f020_t3_otra_base_nombrada_se_rechaza() -> None:
    from infrastructure.security.database_reference_guard import (
        DatabaseReferenceError,
        DatabaseReferenceGuard,
    )

    with pytest.raises(DatabaseReferenceError):
        DatabaseReferenceGuard.validate(
            "SELECT 1 FROM otra.dbo.con WHERE ide = ?", allowed=["ruesma"], contexto="escritura")


@pytest.mark.parametrize("sql", _SENTENCIAS)
def test_f020_t3_solo_marcadores_sin_literales_ni_borrados(sql: str) -> None:
    assert "'" not in sql and '"' not in sql
    assert not _re.search(r"\b(UPDATE|DELETE|MERGE|TRUNCATE|EXEC|DROP)\b", sql, _re.IGNORECASE)
    sin_max = sql.replace("ISNULL(MAX(ide), 0) + 1", "").replace("TOP (1)", "").replace("LEN(?) + 1, 40", "")
    assert not _re.search(r"(?<![A-Za-z_])\d", sin_max), sql
    for nombre in ("confir", "conext", "comlinpar", "dcorec", "dcopropar", "dcoproana", "dcoprodes", "rcg"):
        assert not _re.search(rf"\bdbo\.{nombre}\b", sql)


def test_f020_t3_max_del_comparativo_sin_like_sobre_el_prefijo() -> None:
    for sql in (ComparativoStatements.LC14_MAX_COD, ComparativoStatements.EC2_MAX_COD):
        assert "LEFT(cod, LEN(?)) = ?" in sql and "cod LIKE" not in sql
        assert "NOT LIKE ?" in sql
    assert "WITH (UPDLOCK, HOLDLOCK)" in ComparativoStatements.EC2_MAX_COD
    assert "UPDLOCK" not in ComparativoStatements.LC14_MAX_COD


def test_f020_t3_parametros_del_max_por_serie() -> None:
    s = ComparativoStatements(database="ruesma")
    sql, params = s.max_cod(emp=1, tip=46, prefijo="0730.0_", bloquear=True)
    assert sql == s.EC2_MAX_COD
    assert params == ["0730.0_", 1, 46, "0730.0_", "0730.0_", "0730.0_", 4, "0730.0_", "%[^0-9]%"]
    sql, _ = s.max_cod(emp=1, tip=12, prefijo="OC26/", bloquear=False)
    assert sql == s.LC14_MAX_COD and sql.count("?") == 9


@pytest.mark.parametrize("tabla", ["con", "comlin", "comprv", "dcopro", "rac", "log"])
def test_f020_t3_un_max_de_ide_por_tabla_con_bloqueo(tabla: str) -> None:
    sql = ComparativoStatements.EC_IDE[tabla]
    assert sql == f"SELECT ISNULL(MAX(ide), 0) + 1 FROM dbo.{tabla} WITH (UPDLOCK, HOLDLOCK)"


def test_f020_t3_listas_in_y_vacias() -> None:
    s = ComparativoStatements(database="ruesma")
    sql, params = s.necesidades([11, 12])
    assert sql.count("?") == 3 and params == [0, 11, 12] and "IN (?, ?)" in sql
    with pytest.raises(ValueError):
        s.necesidades([])
    sql, params = s.ivas(1, ["I21", "I21RCC"])
    assert params == [23, 1, "I21", "I21RCC"]
    sql, params = s.empleados(1, ["E1"])
    assert params == [43, 1, 0, "E1"]


def test_f020_t3_cada_metodo_cuadra_marcadores_y_parametros() -> None:
    s = ComparativoStatements(database="ruesma")
    llamadas = [
        s.usuario("prueba"), s.ute(), s.obra(1, "0730"), s.serie(5), s.actividad("SM99"),
        s.tipo_contrato("SM"), s.empleados(1, ["E1", "E2"]), s.necesidades([1]), s.en_otro_comparativo([1, 2]),
        s.naturalezas_de_ficha([3]), s.cuentas(1, ["600"]), s.entes([7, 8]), s.proveedores([7]),
        s.referencias([8]), s.formas_pago(["P120"]), s.ivas(1, ["I21"]), s.estados(),
        s.idempotencia(1, "CMP-1", bloquear=False), s.idempotencia(1, "CMP-1", bloquear=True),
        s.comparativo_existente(9), s.lineas_existentes(9), s.ofertas_existentes(9),
        s.max_cod(emp=1, tip=46, prefijo="X_", bloquear=False), s.max_ide("con"),
        s.relectura_con(10, 12), s.relectura_com(10), s.contar_por_comide("comlin", 10),
        s.contar_por_comide("comprv", 10), s.relectura_dco(10), s.contar_dcopro(10, [11, 12]),
        s.contar_rango("rac", 5, 6), s.contar_rango("log", 5, 9),
    ]
    for sql, params in llamadas:
        assert sql.count("?") == len(params), sql
    assert s.idempotencia(1, "x", bloquear=True)[0] == s.EC1_IDEMPOTENCIA
    with pytest.raises(ValueError):
        s.contar_por_comide("dco", 1)
    with pytest.raises(ValueError):
        s.contar_rango("com", 1, 2)
    with pytest.raises(KeyError):
        s.max_ide("dco")


def test_f020_r23_copia_con_una_columna_ajena_falla() -> None:
    precio = PrecioOfertaIn(necesidad=11, precio=1.0, importe=1.0, cuota_iva=0.0)
    linea = _linea_resuelta(copia={"proide": 300, "inventada": 1})
    with pytest.raises(ValueError):
        construir_dcopro(linea=linea, precio=precio, ivaide=0, almide=0, k=1)


def test_f020_valor_vacio_por_tipo() -> None:
    from application.use_cases.comparativo_statements import valor_vacio

    assert (valor_vacio("dco", "entciftip"), valor_vacio("dco", "dirdir1"), valor_vacio("dco", "cueide")) == (
        "", None, 0)


def test_f020_cr1_2_max_con_substring_que_nunca_da_longitud_negativa() -> None:
    sufijo = "SUBSTRING(cod, LEN(?) + 1, 40)"
    for sql in (ComparativoStatements.LC14_MAX_COD, ComparativoStatements.EC2_MAX_COD,
                ComparativoStatements.EC3_MAX_COD):
        assert "RIGHT(" not in sql
        assert f"MAX(TRY_CONVERT(int, {sufijo}))" in sql and f"AND {sufijo} NOT LIKE ?" in sql


def test_f020_cr1_3_r19_precio_neto_sin_dto_distinto_del_precio() -> None:
    from domain.models.comparativo_models import CODIGOS_OFERTA

    assert "precio_neto_sin_dto" in CODIGOS_OFERTA
    mala = oferta_ok(precios=[
        {"necesidad": 12, "precio": 10.0, "importe": 10.0, "iva": "I21", "cuota_iva": 2.1},
        {"necesidad": 11, "precio": 10.0, "precio_neto": 9.5, "importe": 20.0, "iva": "I21", "cuota_iva": 4.2},
    ])
    with pytest.raises(ComparativoError) as error:
        _ofertas([oferta_ok(), mala])
    neto = [f for f in error.value.details["ofertas"] if f["codigo"] == "precio_neto_sin_dto"]
    assert [(f["indice"], f["necesidad"]) for f in neto] == [(1, 11)]
    igual = oferta_ok(precios=[
        {"necesidad": 12, "precio": 10.0, "precio_neto": 10.0, "importe": 10.0, "iva": "I21", "cuota_iva": 2.1},
        {"necesidad": 11, "precio": 10.0, "importe": 20.0, "iva": "I21", "cuota_iva": 4.2},
    ])
    assert len(_ofertas([igual])) == 1


def test_f020_cr1_recomendado_ec1_sin_updlock_y_l15_importadas_de_f008() -> None:
    """EC1 ya corre bajo el applock de la referencia: sin UPDLOCK, HOLDLOCK sobre `dco`.
    LC15A y LC15B son las L15D y L15C de F-008, importadas y no copiadas."""
    from application.use_cases import albaran_compra_statements as f008

    assert ComparativoStatements.EC1_IDEMPOTENCIA == ComparativoStatements.LC13_IDEMPOTENCIA
    assert "UPDLOCK" not in ComparativoStatements.EC1_IDEMPOTENCIA
    assert ComparativoStatements.LC15A_NATURALEZA_DE_FICHA is f008.L15D_NATURALEZA_DE_FICHA
    assert ComparativoStatements.LC15B_CUENTAS is f008.L15C_CUENTAS


def test_f020_cr1_recomendado_t3_agrupa_por_ivaide_no_por_como_se_escribe() -> None:
    """`I21` e `i21` son el mismo IVA (777740): T3 redondea una sola base de 0,04."""
    oferta = oferta_ok(
        precios=[{"necesidad": 11, "precio": 0.01, "importe": 0.02, "iva": "I21", "cuota_iva": 0.0},
                 {"necesidad": 12, "precio": 0.02, "importe": 0.02, "iva": "i21", "cuota_iva": 0.0}],
        totales={"importe_bruto": 0.04, "base": 0.04, "cuota_iva": 0.01, "total": 0.05})
    assert len(_ofertas([oferta])) == 1
    sueltos = fallos_de_cuadre(oferta, CANTIDADES, {"I21": Decimal("0.21"), "i21": Decimal("0.21")})
    assert [f["regla"] for f in sueltos] == ["T3"]  # sin `ivaides`, por `cod`: 0,00 + 0,00
