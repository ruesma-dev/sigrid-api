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
