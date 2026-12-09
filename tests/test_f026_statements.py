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
