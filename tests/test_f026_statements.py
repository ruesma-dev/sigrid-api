# tests/test_f026_statements.py
"""
F-026 · funciones puras de `planificacion_statements` (T3, T5, T7, T8, T9,
T11, T12). Sin red ni base. Cadenas y cifras anonimas o de M110/M112/M116.
"""
from __future__ import annotations

import re

import pytest

from application.use_cases.planificacion_statements import (
    FASE,
    PlanificacionStatements,
)
from infrastructure.security.database_reference_guard import DatabaseReferenceError

# --------------------------------------------------------------------------- #
# T3 · SQL (R22, R23)
# --------------------------------------------------------------------------- #

S = PlanificacionStatements(database="ruesma")


def _todas() -> tuple[str, ...]:
    return PlanificacionStatements.todas_las_sentencias()


def test_f026_r23_sql_solo_con_marcadores_y_sin_literales_de_texto() -> None:
    for sql in _todas():
        assert "'" not in sql and '"' not in sql, sql
        assert "--" not in sql and "/*" not in sql, sql
        assert "?" in sql or sql == S.EP5_MAX_LOG, sql


def test_f026_r23_sin_delete_y_solo_un_insert_en_log() -> None:
    for sql in _todas():
        assert not re.search(r"\bDELETE\b", sql), sql
        if re.search(r"\bINSERT\b", sql):
            assert sql.startswith("INSERT INTO dbo.log ("), sql


def test_f026_r23_los_dos_update_y_lo_que_tocan() -> None:
    updates = [sql for sql in _todas() if re.search(r"\bUPDATE\b", sql)]
    assert updates == [S.EP3_CABECERA, S.EP4_PLANIF.format(valores="(?, ?)")]
    assert S.EP3_CABECERA == (
        "UPDATE dbo.obrfasamb SET plafec = ?, planif = ? WHERE ide = ? AND plafec = ? AND planif = ?"
    )
    ep4 = S.EP4_PLANIF.format(valores="(?, ?)")
    assert ep4.startswith("UPDATE pp SET planif = CAST(v.t AS varchar(max)) FROM dbo.obrparpre pp ")
    assert ep4.endswith("WHERE pp.obride = ? AND pp.amb = ? AND pp.fas = ?")
    assert ep4.count(" SET ") == 1 and "," not in ep4.split(" SET ")[1].split(" FROM ")[0]


def test_f026_r22_las_relecturas_de_dentro_bloquean() -> None:
    for sql in (S.EP1_CABECERA, S.EP2_FILAS, S.EP5_MAX_LOG):
        assert "WITH (UPDLOCK, HOLDLOCK)" in sql, sql
    assert S.EP1_CABECERA.count("WITH (UPDLOCK, HOLDLOCK)") == 2
    for sql in (S.LP1_USUARIO, S.LP2_OBRA, S.LP3_FASE, S.LP4_ARBOL, S.LP5_FILAS):
        assert "UPDLOCK" not in sql


def test_f026_r22_lp4_el_arbol_entero_y_lp5_todas_las_filas_del_ambito() -> None:
    assert S.arbol(1263034) == ("SELECT ide, padide, tip, cod FROM dbo.obrparpar WHERE obride = ?", [1263034])
    sql, params = S.filas(1263034, 3)
    assert sql == (
        "SELECT ide, paride, can, pre, CAST(planif AS varchar(max)) FROM dbo.obrparpre "
        "WHERE obride = ? AND amb = ? AND fas = ?"
    )
    assert params == [1263034, 3, FASE] and FASE == 0
    assert S.filas_bloqueadas(1263034, 7) == (S.EP2_FILAS, [1263034, 7, 0])
    assert S.EP2_FILAS == S.LP5_FILAS.replace("FROM dbo.obrparpre ", "FROM dbo.obrparpre WITH (UPDLOCK, HOLDLOCK) ")


def test_f026_r6_r8_r10_lecturas_con_sus_parametros() -> None:
    assert S.usuario("prueba") == (S.LP1_USUARIO, ["prueba"])
    assert S.obra(1, "180501") == (S.LP2_OBRA, [42, 1, "180501", 0])
    assert "o.blofaspla, o.decp, o.deci" in S.LP2_OBRA and "c.res" in S.LP2_OBRA
    assert S.fase(1263034, 3) == (S.LP3_FASE, [1263034, 3, 0])
    assert S.LP3_FASE == "SELECT ide, act, est, plafec, planif FROM dbo.obrfasamb WHERE obride = ? AND amb = ? AND fas = ?"
    assert S.cabecera_bloqueada(1263034, 3) == (S.EP1_CABECERA, [1263034, 3, 0])


def test_f026_r23_r24_r25_escrituras_y_relecturas_con_sus_parametros() -> None:
    assert S.actualizar_cabecera(ide=9171, plafec=20260501, planif=10, plafec_antes=20260401, planif_antes=9) == (
        S.EP3_CABECERA, [20260501, 10, 9171, 20260401, 9])
    assert S.max_log() == (S.EP5_MAX_LOG, [])
    assert S.EP5_MAX_LOG == "SELECT ISNULL(MAX(ide), 0) + 1 FROM dbo.log WITH (UPDLOCK, HOLDLOCK)"
    assert S.EP6_LOG.startswith("INSERT INTO dbo.log (ide, emp, ori, ope, fec, hor, usu, tab, tip, cod, res, tex, est, err)")
    assert S.EP6_LOG.count("?") == 14
    assert S.releer_cabecera(9171) == (S.EP7_CABECERA, [9171])
    assert S.releer_filas(1263034, 3) == (S.EP7_FILAS, [1263034, 3, 0])
    assert S.releer_log(55) == (S.EP7_LOG, [55])
    assert "UPDLOCK" not in S.EP7_FILAS and "CAST(tex AS varchar(max))" in S.EP7_LOG


def test_f026_r25_ep7_log_relee_las_columnas_en_el_orden_de_log_columnas() -> None:
    """O1 del ciclo 1: el doble contesta en el orden de `LOG_COLUMNAS` sea cual
    sea el SELECT; contra Sigrid, un SELECT reordenado revertiria toda grabacion."""
    from application.use_cases.planificacion_statements import LOG_COLUMNAS

    texto = {"tex", "err"}
    columnas = [f"CAST({c} AS varchar(max))" if c in texto else c for c in LOG_COLUMNAS]
    assert S.EP7_LOG == f"SELECT {', '.join(columnas)} FROM dbo.log WHERE ide = ?"


def test_f026_r23_otra_base_nombrada_en_la_sql_se_rechaza() -> None:
    with pytest.raises(DatabaseReferenceError):
        PlanificacionStatements(database="ruesma")._validar("SELECT * FROM ruesma_rep.dbo.gra WHERE ide = ?")
    assert PlanificacionStatements(database=" ruesma ").database == "ruesma"


# --------------------------------------------------------------------------- #
# T5 · cabecera del ambito y posiciones (R9-R11b)
# --------------------------------------------------------------------------- #

from application.use_cases.planificacion_statements import (
    Cabecera,
    mes_de_posicion,
    meses_con_reparto,
    meses_entre,
    posicion_de_mes,
    posiciones_con_reparto,
    validar_cabecera,
)
from domain.models.planificacion_models import PlanificacionError

FASE_BUENA = (9171, 1, 0, 20260401, 9)


def _codigo(blofaspla: int, filas: list[tuple[int, ...]]) -> str:
    with pytest.raises(PlanificacionError) as error:
        validar_cabecera(blofaspla, filas)
    return error.value.codigo


def test_f026_r10_la_fila_del_ambito_buena() -> None:
    assert validar_cabecera(0, [FASE_BUENA]) == Cabecera(ide=9171, act=1, est=0, plafec=20260401, planif=9)


def test_f026_r9_bloqueo_de_la_planificacion() -> None:
    assert _codigo(1, [FASE_BUENA]) == "planificacion_bloqueada"
    assert _codigo(-1, [FASE_BUENA]) == "planificacion_bloqueada"


def test_f026_r10_sin_fila_varias_inactiva_o_cerrada() -> None:
    assert _codigo(0, []) == "fase_sin_cabecera"
    assert _codigo(0, [FASE_BUENA, FASE_BUENA]) == "fase_ambigua"
    assert _codigo(0, [(9171, 0, 0, 20260401, 9)]) == "fase_no_activa"
    assert _codigo(0, [(9171, 2, 0, 20260401, 9)]) == "fase_no_activa"
    assert _codigo(0, [(9171, 1, 2, 20260401, 9)]) == "fase_cerrada"
    assert _codigo(0, [(9171, 1, 1, 20260401, 9)]) == "fase_cerrada"


def test_f026_r10_none_en_la_fila_cuenta_como_cero() -> None:
    assert _codigo(0, [(9171, None, 0, 20260401, 9)]) == "fase_no_activa"
    assert _codigo(None, [(9171, 1, None, None, 9)]) == "planificacion_no_creada"  # type: ignore[arg-type]


@pytest.mark.parametrize("plafec, planif", [(0, 9), (20260401, 0), (0, 0), (-1, 9), (20260401, -3), (None, None)])
def test_f026_r11b_sin_planificacion_creada(plafec: int, planif: int) -> None:
    assert _codigo(0, [(9171, 1, 0, plafec, planif)]) == "planificacion_no_creada"


def test_f026_r11b_con_plafec_y_planif_positivos_no_salta() -> None:
    assert validar_cabecera(0, [(9171, 1, 0, 20260929, 1)]).planif == 1


def test_f026_r9_el_bloqueo_va_antes_que_la_fila() -> None:
    assert _codigo(1, []) == "planificacion_bloqueada"


def test_f026_r11_posicion_de_mes_y_vuelta() -> None:
    assert posicion_de_mes(202604, 20260401) == 1
    assert posicion_de_mes(202612, 20260401) == 9
    assert posicion_de_mes(202701, 20260401) == 10
    assert posicion_de_mes(202603, 20260401) == 0
    assert posicion_de_mes(202512, 20260401) == -3
    assert posicion_de_mes(202609, 20260929) == 1
    assert posicion_de_mes(202710, 20260929) == 14
    assert mes_de_posicion(1, 20260929) == 202609
    assert mes_de_posicion(4, 20261001) == 202701
    assert mes_de_posicion(0, 20260101) == 202512
    assert meses_entre(202604, 202606) == 2 and meses_entre(202606, 202604) == -2
    assert meses_entre(202612, 202701) == 1 and meses_entre(202701, 202612) == -1
    for mes in (200001, 202512, 202601, 210012):
        assert mes_de_posicion(posicion_de_mes(mes, 20260601), 20260601) == mes


@pytest.mark.parametrize("texto, esperado", [
    (None, None), ("", None), ("   ", None), ("0", None), ("0|0|0", None), ("0|0.0|0.000", None),
    ("1", (202604, 202604)), ("0|0|0.5|1|0|0|0|0|0", (202606, 202607)),
    ("0|0|0|0|0|0|0|0|0.3|0.6|1", (202612, 202702)), ("-0.1|0.5|1|0", (202604, 202606)),
    ("0|0.33|0|1|0", (202605, 202607)), ("0||0.5|0", (202606, 202606)), ("0|x|0", (202605, 202605)),
])
def test_f026_r11_meses_con_reparto(texto: str | None, esperado: tuple[int, int] | None) -> None:
    assert meses_con_reparto(texto, 20260401) == esperado


def test_f026_r11_meses_con_reparto_con_plafec_a_mitad_de_mes() -> None:
    assert meses_con_reparto("0|1", 20260929) == (202610, 202610)
    assert posiciones_con_reparto("0|1|0") == (2, 2)
    assert posiciones_con_reparto("0|0") is None


# --------------------------------------------------------------------------- #
# T7 · total de la partida (R14, M112)
# --------------------------------------------------------------------------- #

from decimal import Decimal

from application.use_cases.planificacion_statements import (
    decimal_de_sigrid,
    total_de_partida,
)


@pytest.mark.parametrize("valor, esperado", [
    (30503.350000000002, "30503.35"), (None, "0"), (0.1 + 0.2, "0.3"), (-75245.0, "-75245"),
    (1e-20, "1E-20"), (123456789012.34567, "123456789012.346"),
])
def test_f026_r14_decimal_de_sigrid_con_15_cifras(valor: float | None, esperado: str) -> None:
    assert decimal_de_sigrid(valor) == Decimal(esperado)


def test_f026_r14_total_del_caso_de_m112() -> None:
    assert total_de_partida(2.0, 30503.350000000002, 3, 2) == Decimal("61006.70")
    assert total_de_partida(1.0, 30503.350000000002, 4, 2) == Decimal("30503.35")


def test_f026_r14_mitad_hacia_arriba_en_precio_y_en_importe() -> None:
    assert total_de_partida(1.0, 1.005, 2, 2) == Decimal("1.01")
    assert total_de_partida(3.0, 0.333, 3, 2) == Decimal("1.00")
    assert total_de_partida(1.0, 0.125, 2, 2) == Decimal("0.13")
    assert total_de_partida(0.5, 0.25, 2, 1) == Decimal("0.1")


def test_f026_r14_negativos_y_nulos() -> None:
    assert total_de_partida(1.0, -75245.0, 2, 2) == Decimal("-75245.00")
    assert total_de_partida(1.0, -0.125, 2, 2) == Decimal("-0.13")
    assert total_de_partida(None, 10.0, 2, 2) == Decimal(0)
    assert total_de_partida(2.0, None, 2, 2) == Decimal(0)
    assert total_de_partida(1.0, 1.005, None, None) == Decimal("1.01")
    assert total_de_partida(0.0, 99.0, 2, 2) == Decimal(0)


# --------------------------------------------------------------------------- #
# T8 · conversion a % acumulado, total cero, suma y lectura del datamart (R13-R16)
# --------------------------------------------------------------------------- #

from application.use_cases.planificacion_statements import (
    TOLERANCIA_IMPORTE,
    TOLERANCIA_PORCENTAJE,
    acumulados,
    avisos_de_reparto,
    fallo_de_total,
    lectura_datamart,
)
from domain.models.planificacion_models import MesIn

D = Decimal
PLAFEC_EJEMPLO = 20261001  # design §7: N 8, mes 1 = 202610


def meses(*pares: tuple[int, float]) -> list[MesIn]:
    return [MesIn(mes=mes, valor=valor) for mes, valor in pares]


def test_f026_r13_porcentaje_del_ejemplo_del_diseno() -> None:
    r = acumulados(meses((202611, 40), (202612, 35.5), (202702, 24.5)), "porcentaje", 8, PLAFEC_EJEMPLO, None)
    assert r.acumulados == [D(0), D("0.4"), D("0.755"), D("0.755"), D(1), D(1), D(1), D(1)]
    assert (r.primera, r.ultima, r.suma, r.esperado, r.dentro) == (2, 5, D(100), D(100), True)


def test_f026_r15_porcentaje_que_no_suma_100_escribe_el_acumulado_real() -> None:
    r = acumulados(meses((202611, 40), (202612, 35.5), (202702, 14.5)), "porcentaje", 8, PLAFEC_EJEMPLO, None)
    assert r.acumulados[4:] == [D("0.9")] * 4 and not r.dentro
    texto = "0|0.4|0.755|0.755|0.9|0|0|0"
    assert avisos_de_reparto(7, meses((202611, 40), (202612, 35.5), (202702, 14.5)), r, texto,
                             PLAFEC_EJEMPLO, "porcentaje", None) == [
        {"codigo": "reparto_no_suma_total", "partida": 7, "esperado": 100.0, "suma": 90.0, "diferencia": -10.0}]


@pytest.mark.parametrize("ultimo, dentro", [
    (60.0001, True), (59.9999, True), (60.000101, False), (59.999899, False), (60, True)])
def test_f026_r15_borde_de_la_tolerancia_del_porcentaje(ultimo: float, dentro: bool) -> None:
    assert TOLERANCIA_PORCENTAJE == D("0.0001")
    r = acumulados(meses((202610, 40), (202611, ultimo)), "porcentaje", 3, PLAFEC_EJEMPLO, None)
    assert r.dentro is dentro
    assert (r.acumulados[1] == 1) is dentro


@pytest.mark.parametrize("ultimo, dentro", [(500.01, True), (499.99, True), (500.02, False), (499.98, False)])
def test_f026_r15_borde_de_la_tolerancia_del_importe(ultimo: float, dentro: bool) -> None:
    assert TOLERANCIA_IMPORTE == D("0.01")
    r = acumulados(meses((202610, 250), (202611, 250), (202612, ultimo)), "importe", 4, PLAFEC_EJEMPLO, D(1000))
    assert r.dentro is dentro and r.esperado == D(1000)
    assert r.acumulados[:2] == [D("0.25"), D("0.5")]
    assert (r.acumulados[2] == 1) is dentro and (r.acumulados[3] == 1) is dentro


def test_f026_r14_importe_a_ocho_decimales_dividiendo_el_acumulado() -> None:
    r = acumulados(meses((202610, 1), (202611, 1), (202612, 1)), "importe", 3, PLAFEC_EJEMPLO, D(3))
    assert r.acumulados == [D("0.33333333"), D("0.66666667"), D(1)]
    r = acumulados(meses((202610, -1), (202612, -2)), "importe", 3, PLAFEC_EJEMPLO, D(-3))
    assert r.acumulados == [D("0.33333333"), D("0.33333333"), D(1)]


def test_f026_r15_vaciar_con_meses_vacios_o_a_cero() -> None:
    for entrada in ([], meses((202611, 0), (202612, 0))):
        r = acumulados(entrada, "porcentaje", 8, PLAFEC_EJEMPLO, None)
        assert r.acumulados == [D(0)] * 8 and r.primera is None and r.ultima is None
        assert avisos_de_reparto(7, entrada, r, "0|0|0|0|0|0|0|0", PLAFEC_EJEMPLO, "porcentaje", None) == []
    r = acumulados(meses((202611, 0)), "importe", 2, PLAFEC_EJEMPLO, D(0))
    assert r.acumulados == [D(0), D(0)]


def test_f026_r14_total_partida_cero() -> None:
    assert fallo_de_total({"lista": "partidas", "indice": 2, "codigo": "11.02"},
                          meses((202611, 10), (202612, -2.5)), D(0)) == {
        "lista": "partidas", "indice": 2, "codigo": "11.02", "codigo_fallo": "total_partida_cero",
        "esperado": 0.0, "diferencia": 7.5}
    assert fallo_de_total({"lista": "partidas", "indice": 0, "partida": 5}, meses((202611, 0)), D(0)) is None
    assert fallo_de_total({"lista": "partidas", "indice": 0, "partida": 5}, meses((202611, 3)), D(1)) is None


def test_f026_r13_meses_a_cero_fuera_del_periodo_se_ignoran() -> None:
    r = acumulados(meses((202001, 0), (202611, 100), (203001, 0)), "porcentaje", 3, PLAFEC_EJEMPLO, None)
    assert r.acumulados == [D(0), D(1), D(1)]


def test_f026_r13_un_mes_con_movimiento_fuera_del_periodo_es_un_error_interno() -> None:
    with pytest.raises(ValueError):
        acumulados(meses((202701, 100)), "porcentaje", 3, PLAFEC_EJEMPLO, None)


@pytest.mark.parametrize("texto, esperado", [
    ("0|0|0.15|0.85|1", {1: D(0), 2: D(0), 3: D("0.15"), 4: D("0.85"), 5: D(1)}),
    ("0.33|0.33|0|1", {1: D("0.33"), 2: D("0.33"), 3: D(0), 4: D(1)}),
    ("0|0.5|1|0", {1: D(0), 2: D("0.5"), 3: D(1), 4: D(1)}),
    ("0.5|-0.3|0.3", {1: D("0.5"), 2: D(0), 3: D("0.3")}),
    ("0.5|-0.3", {1: D("0.5"), 2: D("0.5")}),
    ("-0.1|1", {1: D(0), 2: D(1)}),
    ("3|0", {1: None, 2: None}),
    ("0,5|1", {1: D("0.5"), 2: D(1)}),
    ("0.12345650|x| 1", {1: D("0.123457"), 2: D("0.123457"), 3: D("0.123457")}),
    ("0||1", {1: D(0), 3: D(1)}),
    ("", {}),
    (None, {}),
])
def test_f026_r16_lectura_datamart(texto: str | None, esperado: dict[int, Decimal | None]) -> None:
    assert lectura_datamart(texto) == esperado


def _avisos_datamart(valores: list[tuple[int, float]], texto: str, n: int) -> list[dict[str, object]]:
    entrada = meses(*valores)
    r = acumulados(entrada, "porcentaje", n, PLAFEC_EJEMPLO, None)
    return [a for a in avisos_de_reparto(9, entrada, r, texto, PLAFEC_EJEMPLO, "porcentaje", None)
            if a["codigo"] == "lectura_datamart_distinta"]


def test_f026_r16_negativo_con_positivo_despues() -> None:
    assert _avisos_datamart([(202610, 50), (202611, -80), (202612, 60)], "0.5|-0.3|0.3", 3) == [
        {"codigo": "lectura_datamart_distinta", "partida": 9, "meses": [
            {"mes": 202611, "acumulado": -0.3, "datamart": 0.0, "motivo": "negativo"}]}]


def test_f026_r16_negativo_sin_positivo_despues_y_sin_positivo_antes() -> None:
    assert _avisos_datamart([(202610, 50), (202611, -80)], "0.5|-0.3|0", 3)[0]["meses"] == [
        {"mes": 202611, "acumulado": -0.3, "datamart": 0.5, "motivo": "negativo"}]
    assert _avisos_datamart([(202610, 50), (202611, -80), (202612, 0)], "0.5|-0.3|0", 3)[0]["meses"] == [
        {"mes": 202611, "acumulado": -0.3, "datamart": 0.5, "motivo": "negativo"},
        {"mes": 202612, "acumulado": -0.3, "datamart": 0.5, "motivo": "negativo"}]
    avisos = _avisos_datamart([(202610, -10), (202611, 110)], "-0.1|1|0", 3)
    assert avisos[0]["meses"] == [{"mes": 202610, "acumulado": -0.1, "datamart": 0.0, "motivo": "negativo"}]


def test_f026_r16_cero_tras_positivo() -> None:
    assert _avisos_datamart([(202610, 50), (202611, -50)], "0.5|0|0", 3)[0]["meses"] == [
        {"mes": 202611, "acumulado": 0.0, "datamart": 0.5, "motivo": "cero_tras_positivo"}]


def test_f026_r16_mayor_de_250() -> None:
    assert _avisos_datamart([(202610, 300)], "3|0|0", 3)[0]["meses"] == [
        {"mes": 202610, "acumulado": 3.0, "datamart": None, "motivo": "mayor_250"}]


def test_f026_r16_d9b_lo_normal_no_avisa_y_nada_se_rechaza() -> None:
    assert _avisos_datamart([(202610, 40), (202612, 60)], "0.4|0.4|1", 3) == []
    assert _avisos_datamart([(202610, 0), (202611, 100), (202612, 0)], "0|1|0", 3) == []


# --------------------------------------------------------------------------- #
# T9 · el texto de `planif` (R17, M110)
# --------------------------------------------------------------------------- #

from application.use_cases.planificacion_statements import formato_numero, texto_planif


@pytest.mark.parametrize("valor, texto", [
    ("0", "0"), ("1", "1"), ("0.5", "0.5"), ("0.755", "0.755"), ("0.035714285714", "0.03571429"),
    ("1.000022971", "1.00002297"), ("-0.000000001", "0"), ("-0.000000004999", "0"), ("-0.5", "-0.5"),
    ("1E+2", "100"), ("1E-9", "0"), ("0.000000005", "0.00000001"), ("1E-8", "0.00000001"),
    ("12345678.123456789", "12345678.12345679"), ("2.50000000", "2.5"), ("10", "10"), ("-0", "0"),
    ("0.99999999", "0.99999999"), ("0.999999995", "1"), ("-1.5", "-1.5"),
])
def test_f026_r17_formato_numero(valor: str, texto: str) -> None:
    assert formato_numero(Decimal(valor)) == texto


def test_f026_r17_formato_sin_exponente_ni_coma_ni_ceros_a_la_derecha() -> None:
    for valor in ("1E-7", "3.14159265358979", "123.4", "7E+5", "0.10000000"):
        texto = formato_numero(Decimal(valor))
        assert "E" not in texto and "e" not in texto and "," not in texto
        assert not ("." in texto and texto.endswith("0")) and not texto.endswith(".")
        assert re.fullmatch(r"-?[0-9]+(\.[0-9]{1,8})?", texto)


def _texto(valores: list[tuple[int, float]], n: int = 8, unidad: str = "porcentaje",
           total: Decimal | None = None) -> str:
    r = acumulados(meses(*valores), unidad, n, PLAFEC_EJEMPLO, total)
    return texto_planif(r.acumulados, r.primera, r.ultima, n, r.dentro)


def test_f026_r17_ejemplo_del_diseno() -> None:
    assert _texto([(202611, 40), (202612, 35.5), (202702, 24.5)]) == "0|0.4|0.755|0.755|1|0|0|0"
    assert _texto([(202611, 40), (202612, 35.5), (202702, 14.5)]) == "0|0.4|0.755|0.755|0.9|0|0|0"


def test_f026_r17_exactamente_n_posiciones() -> None:
    for n in (1, 2, 8, 39, 120):
        assert _texto([(202610, 100)], n=n).count("|") == n - 1
    assert _texto([], n=5) == "0|0|0|0|0"


def test_f026_r17_negativos_intermedios_y_ceros() -> None:
    assert _texto([(202610, 50), (202611, -80), (202612, 60)], n=4) == "0.5|-0.3|0.3|0"
    assert _texto([(202610, 50), (202611, -50)], n=3) == "0.5|0|0"
    assert _texto([(202610, 0), (202612, 100), (202701, 0)], n=4) == "0|0|1|0"


def test_f026_r17_uno_exacto_solo_dentro_de_la_tolerancia() -> None:
    assert _texto([(202610, 33.33333), (202611, 66.66667)], n=3) == "0.3333333|1|0"
    assert _texto([(202610, 33.333), (202611, 66.666)], n=3) == "0.33333|0.99999|0"
    assert texto_planif([Decimal("0.4"), Decimal("0.99999")], 1, 2, 3, True) == "0.4|1|0"
    assert texto_planif([Decimal("0.4"), Decimal("0.99999")], 1, 2, 3, False) == "0.4|0.99999|0"


def test_f026_r17_importe_con_ocho_decimales() -> None:
    assert _texto([(202610, 1), (202611, 1), (202612, 1)], n=4, unidad="importe", total=Decimal(3)) == (
        "0.33333333|0.66666667|1|0")
    assert _texto([(202610, 10), (202612, 10)], n=4, unidad="importe", total=Decimal(30)) == (
        "0.33333333|0.33333333|0.66666667|0")


# --------------------------------------------------------------------------- #
# T11 · redondeo de `planif` y `tiene_reparto` (R19, R20)
# --------------------------------------------------------------------------- #

from application.use_cases.planificacion_statements import tiene_reparto


def _redondeos(valores: list[tuple[int, float]], total: Decimal) -> list[dict[str, object]]:
    entrada = meses(*valores)
    r = acumulados(entrada, "importe", 4, PLAFEC_EJEMPLO, total)
    texto = texto_planif(r.acumulados, r.primera, r.ultima, 4, r.dentro)
    return [a for a in avisos_de_reparto(3, entrada, r, texto, PLAFEC_EJEMPLO, "importe", total)
            if a["codigo"] == "redondeo_de_planif"]


def test_f026_r19_partida_de_mas_de_2_millones_avisa() -> None:
    total = total_de_partida(1.0, 5_000_000.0, 2, 2)
    assert _redondeos([(202610, 1_000_000.02), (202611, 3_999_999.98)], total) == [
        {"codigo": "redondeo_de_planif", "partida": 3, "mes": 202610, "diferencia": -0.02}]


def test_f026_r19_el_peor_mes_y_negativos() -> None:
    total = Decimal(-5000000)
    avisos = _redondeos([(202610, -1_000_000.02), (202611, -1_000_000.07), (202612, -2_999_999.91)], total)
    assert avisos == [{"codigo": "redondeo_de_planif", "partida": 3, "mes": 202610, "diferencia": 0.02}]


def test_f026_r19_partida_de_10000_no_avisa() -> None:
    total = total_de_partida(1.0, 10_000.0, 2, 2)
    assert _redondeos([(202610, 3333.33), (202611, 3333.33), (202612, 3333.34)], total) == []
    assert _redondeos([(202610, 1234.57), (202612, 4321.09)], total) == []


def test_f026_r19_con_porcentaje_no_hay_aviso_de_redondeo() -> None:
    entrada = meses((202610, 33.333333), (202611, 66.666667))
    r = acumulados(entrada, "porcentaje", 2, PLAFEC_EJEMPLO, None)
    texto = texto_planif(r.acumulados, r.primera, r.ultima, 2, r.dentro)
    assert avisos_de_reparto(3, entrada, r, texto, PLAFEC_EJEMPLO, "porcentaje", None) == []


@pytest.mark.parametrize("texto, esperado", [
    (None, False), ("", False), ("0", False), ("0|0|0", False), ("0.0|0|0.00", False), ("0||0", False),
    ("0|0.5", True), ("-0.1", True), ("1", True), ("0|0.00000001|0", True),
])
def test_f026_r20_tiene_reparto(texto: str | None, esperado: bool) -> None:
    assert tiene_reparto(texto) is esperado


# --------------------------------------------------------------------------- #
# T12 · UPDATE por bloques y la fila del `log` (R23, R24)
# --------------------------------------------------------------------------- #

from datetime import datetime, timezone

from application.use_cases.planificacion_statements import (
    LOG_COLUMNAS,
    MAX_FILAS_POR_UPDATE,
    construir_log,
    en_bloques_update,
    texto_del_log,
)


@pytest.mark.parametrize("cuantas, bloques", [(1, [1]), (1000, [1000]), (1001, [1000, 1]), (8000, [1000] * 8)])
def test_f026_r23_update_por_bloques(cuantas: int, bloques: list[int]) -> None:
    assert MAX_FILAS_POR_UPDATE == 1000
    filas = [(100 + i, f"0|{i}") for i in range(cuantas)]
    sentencias = en_bloques_update(filas, 1263034, 3)
    assert [(len(params) - 3) // 2 for _sql, params in sentencias] == bloques
    vistos: list[tuple[int, str]] = []
    for sql, params in sentencias:
        filas_bloque = (len(params) - 3) // 2
        assert sql == S.actualizar_planif(filas_bloque)
        assert sql.count("?") == len(params) <= 2099
        assert params[-3:] == [1263034, 3, 0]
        vistos += [(params[i], params[i + 1]) for i in range(0, len(params) - 3, 2)]
    assert vistos == filas


def test_f026_r23_sin_filas_no_hay_update() -> None:
    assert en_bloques_update([], 1, 3) == []


def test_f026_r24_texto_del_log_solo_codigos_y_cifras() -> None:
    assert texto_del_log({"ambito": 3, "editadas": 2, "paquetes": 0, "movida": 0, "adelantada": 0,
                          "alargada": False}) == "Acción : Planificación temporal (API), ámbito 3, partidas 2"
    assert texto_del_log({"ambito": 7, "editadas": 0, "paquetes": 2, "movida": -3, "adelantada": 1,
                          "alargada": True}) == (
        "Acción : Planificación temporal (API), ámbito 7, partidas 0, paquetes 2, movida -3, adelantada 1, alargada")
    assert texto_del_log({"ambito": 3, "editadas": 1, "paquetes": 1, "movida": 2, "adelantada": 0,
                          "alargada": False}).endswith("paquetes 1, movida +2")


def test_f026_r24_el_resumen_es_una_lista_blanca() -> None:
    with pytest.raises(ValueError):
        texto_del_log({"ambito": 3, "editadas": 1, "paquetes": 0, "movida": 0, "adelantada": 0,
                       "alargada": False, "planif": "0|1"})
    with pytest.raises(ValueError):
        texto_del_log({"ambito": 3})


def test_f026_r24_la_fila_del_log_como_las_del_escritorio() -> None:
    resumen = {"ambito": 3, "editadas": 1, "paquetes": 0, "movida": 0, "adelantada": 0, "alargada": True}
    fila = construir_log(emp=1, usu="prueba", obra_cod="180501", obra_res="OBRA PRUEBA 5", resumen=resumen,
                         instante=datetime(2026, 12, 9, 17, 30, 5, tzinfo=timezone.utc))
    assert tuple(fila) == LOG_COLUMNAS
    assert fila == {
        "ide": None, "emp": 1, "ori": 0, "ope": 6, "fec": 20261209, "hor": 183005, "usu": "prueba", "tab": "con",
        "tip": 42, "cod": "180501", "res": "OBRA PRUEBA 5",
        "tex": "Acción : Planificación temporal (API), ámbito 3, partidas 1, alargada", "est": 1, "err": None,
    }


def test_f026_r24_hora_de_madrid_en_verano_y_res_recortado() -> None:
    resumen = {"ambito": 7, "editadas": 0, "paquetes": 0, "movida": 1, "adelantada": 0, "alargada": False}
    fila = construir_log(emp=2, usu="u", obra_cod="0726", obra_res="R" * 300, resumen=resumen,
                         instante=datetime(2026, 7, 1, 22, 15, 0, tzinfo=timezone.utc))
    assert (fila["fec"], fila["hor"]) == (20260702, 1500)
    assert fila["res"] == "R" * 128
    fila = construir_log(emp=2, usu="u", obra_cod="0726", obra_res=None, resumen=resumen,
                         instante=datetime(2026, 7, 1, 22, 15, 0, tzinfo=timezone.utc))
    assert fila["res"] == ""


def test_f026_r24_insertar_log_exige_exactamente_sus_columnas() -> None:
    fila = dict.fromkeys(LOG_COLUMNAS, 1)
    assert S.insertar_log(fila)[1] == [1] * len(LOG_COLUMNAS)
    with pytest.raises(ValueError):
        S.insertar_log({**fila, "extra": 2})
    with pytest.raises(ValueError):
        S.insertar_log(dict(reversed(list(fila.items()))))


def test_f026_r16_un_mes_a_cero_fuera_del_periodo_no_se_compara() -> None:
    entrada = meses((202001, 0), (202610, 100), (203001, 0))
    r = acumulados(entrada, "porcentaje", 3, PLAFEC_EJEMPLO, None)
    assert avisos_de_reparto(1, entrada, r, "1|0|0", PLAFEC_EJEMPLO, "porcentaje", None) == []
