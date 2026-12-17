# tests/test_f023_statements.py
"""
F-023 T3 · el SQL de `sigrid/presupuesto` (R32, R33, R35): constantes solo con
`?`, validadas con `DatabaseReferenceGuard`; `LE4` paginado y con `formul`;
columnas por defecto en el SQL; los filtros de R33 en cada `UPDATE`; ninguna
sentencia `DELETE` ni `INSERT` en `dncpro`; relecturas con `UPDLOCK, HOLDLOCK`.
"""
from __future__ import annotations

import re

import pytest

from application.use_cases.presupuesto_statements import (
    COLUMNAS_OBRPARPAR,
    COLUMNAS_OBRPARPRE,
    PresupuestoStatements,
)
from infrastructure.security.database_reference_guard import DatabaseReferenceGuard

S = PresupuestoStatements(database="ruesma")
TODAS = PresupuestoStatements.todas_las_sentencias()


def test_f023_r33_todas_las_sentencias_pasan_el_guardia() -> None:
    for sql in TODAS:
        DatabaseReferenceGuard.validate(sql, allowed=["ruesma"], contexto="escritura")


def test_f023_r35_ningun_delete_ni_insert_en_dncpro_ni_escritura_prohibida() -> None:
    for sql in TODAS:
        mayus = sql.upper()
        assert "DELETE" not in mayus
        assert not re.search(r"INSERT\s+INTO\s+DBO\.DNCPRO", mayus)
        for tabla in ("OBRFASAMB", "OBRAMB"):
            assert not re.search(rf"(UPDATE|INSERT\s+INTO)\s+DBO\.{tabla}\b", mayus)
        assert "PLANIF =" not in mayus


def test_f023_r35_en_dncpro_solo_se_escribe_can() -> None:
    sql = S.EE_UPDATE_COMPRAS
    assert re.search(r"SET can = v\.can FROM dbo\.dncpro d", sql)
    assert sql.count("SET ") == 1 and sql.split(" FROM ")[0] == "UPDATE d SET can = v.can"
    assert sql.endswith("WHERE d.dncide = ?")


def test_f023_r35_en_los_nodos_solo_res_unimed_y_tex() -> None:
    sql = S.EE_UPDATE_NODOS
    assert "SET res = v.res, unimed = v.unimed, tex = CAST(v.tex AS varchar(max)) FROM dbo.obrparpar p" in sql
    for columna in ("cod", "padide", "pos"):
        assert f" {columna} =" not in sql
    assert sql.endswith("WHERE p.obride = ?")


def test_f023_r33_los_update_de_filas_filtran_obra_ambito_y_fase() -> None:
    for sql in (S.EE_UPDATE_CANPRE, S.EE_UPDATE_DES, S.EE_BORRAR_MED):
        assert sql.endswith("WHERE pp.obride = ? AND pp.amb = ? AND pp.fas = ?")
        assert "FROM dbo.obrparpre pp JOIN (VALUES {valores})" in sql
    assert "SET med = NULL, haymed = 0 " in S.EE_BORRAR_MED
    assert "SET can = v.can, pre = v.pre " in S.EE_UPDATE_CANPRE
    assert "SET des = CAST(v.des AS varchar(max)), haydes = v.haydes " in S.EE_UPDATE_DES


def test_f023_r32_las_relecturas_de_la_transaccion_bloquean() -> None:
    for sql in (S.EE_CABECERAS, S.EE_ARBOL, S.EE_FILAS, S.EE_COMPRAS, S.EE_MAX_OBRPARPAR, S.EE_MAX_OBRPARPRE,
                S.EE_MAX_LOG):
        assert "WITH (UPDLOCK, HOLDLOCK)" in sql
    for sql in (S.LE3_CABECERAS, S.LE4_ARBOL, S.LE5_FILAS, S.LE8_COMPRAS):
        assert "UPDLOCK" not in sql


def test_f023_r32_el_applock_es_el_del_repositorio() -> None:
    assert "sp_getapplock @Resource = ?, @LockMode = 'Exclusive', @LockOwner = 'Transaction'" in S.EE_APPLOCK
    assert S.applock("SIGRID_IDE_obrparpar", 5000) == (S.EE_APPLOCK, ["SIGRID_IDE_obrparpar", 5000])


def test_f023_t3_le4_paginado_por_ide_y_con_formul() -> None:
    sql, params = S.arbol(1263034, desde=0, pagina=5000)
    assert sql.startswith("SELECT TOP (?) ide, padide, tip, cod, pos, res, unimed, CAST(tex AS varchar(max)), formul, ")
    assert sql.endswith("WHERE obride = ? AND ide > ? ORDER BY ide")
    assert params == [5000, 1263034, 0]


def test_f023_t3_lecturas_y_sus_parametros() -> None:
    assert S.usuario("prueba") == (S.LE1_USUARIO, ["prueba"])
    assert S.obra(1, "180501") == (S.LE2_OBRA, [42, 1, "180501", 0])
    assert "o.decc, o.decp, o.decmd, o.dncide" in S.LE2_OBRA
    assert S.cabeceras(9) == (S.LE3_CABECERAS, [9, 0, 3, 5, 7])
    sql, params = S.filas(9, 7, [1, 2])
    assert sql == S.LE5_FILAS.format(marcas="?, ?") and params == [9, 7, 0, 1, 2]
    assert "CAST(des AS varchar(max))" in sql and "DATALENGTH(med)" in sql and "CAST(planif AS varchar(max))" in sql
    sql, params = S.ambitos(9, [1])
    assert sql == S.LE6_AMBITOS.format(marcas="?") and params == [9, 1]
    sql, params = S.naturalezas(["N1", "N2"])
    assert sql == S.LE7_NATURALEZAS.format(marcas="?, ?") and params == ["N1", "N2"]
    sql, params = S.compras(77, [1])
    assert sql == S.LE8_COMPRAS.format(marcas="?") and params == [77, 1]
    assert "canren, factip, faccan, pre, can, adjctride" in sql


def test_f023_t3_la_fila_nueva_de_obrparpar_lleva_las_48_columnas_sin_null() -> None:
    assert len(COLUMNAS_OBRPARPAR) == 48
    assert len({c for c, _v in COLUMNAS_OBRPARPAR}) == 48
    parametros = [c for c, v in COLUMNAS_OBRPARPAR if "?" in v]
    assert parametros == ["ide", "obride", "padide", "pos", "tip", "cod", "res", "tex", "tipcos", "ctride", "caaide",
                          "unimed", "haydes"]
    for columna, valor in COLUMNAS_OBRPARPAR:
        assert valor in ("?", "0", "''", "CAST(? AS varchar(max))") or columna == "tex", columna
    assert dict(COLUMNAS_OBRPARPAR)["formul"] == "''"
    assert "NULL" not in S.EE_INSERT_OBRPARPAR


def test_f023_t3_la_fila_nueva_de_obrparpre_lleva_las_22_columnas() -> None:
    assert len(COLUMNAS_OBRPARPRE) == 22
    columnas = dict(COLUMNAS_OBRPARPRE)
    assert [c for c, v in COLUMNAS_OBRPARPRE if "?" in v] == ["ide", "obride", "paride", "amb", "can", "pre", "des",
                                                               "haydes"]
    assert (columnas["fas"], columnas["med"], columnas["haymed"], columnas["tex"], columnas["planif"]) == (
        "0", "NULL", "0", "NULL", "NULL")
    for columna in ("totinc", "totinc2", "coepas", "varest", "tipdes", "marseg", "canedi", "impcoe", "impOcoe"):
        assert columnas[columna] == "0"


def test_f023_t3_insert_con_n_filas() -> None:
    sql = S.insertar_obrparpar(3)
    assert sql.count("CAST(? AS varchar(max))") == 3 and sql.count("?") == 3 * 13
    sql = S.insertar_obrparpre(2)
    assert sql.count("?") == 2 * 8


def test_f023_t3_solo_marcadores() -> None:
    for sql in TODAS:
        assert "'" not in sql.replace("''", "").replace("'Exclusive'", "").replace("'Transaction'", "")


# --------------------------------------------------------------------------- #
# T4 · obra y cabecera (R8)
# --------------------------------------------------------------------------- #

from application.use_cases.presupuesto_statements import (
    Obra,
    obra_unica,
    validar_cabecera,
)
from domain.models.presupuesto_models import PresupuestoError


def _codigo(funcion, *args) -> str:  # type: ignore[no-untyped-def]
    try:
        funcion(*args)
    except PresupuestoError as error:
        return error.codigo
    return "sin_error"


def test_f023_r8_obra_ninguna_o_varias() -> None:
    assert _codigo(obra_unica, []) == "obra_no_encontrada"
    fila = (1263034, "180501  ", "OBRA PRUEBA 5", 3, 2, 2, 1263053)
    assert _codigo(obra_unica, [fila, fila]) == "obra_no_encontrada"
    assert obra_unica([fila]) == Obra(ide=1263034, cod="180501", res="OBRA PRUEBA 5", decc=3, decp=2, decmd=2,
                                      dncide=1263053)


def test_f023_r8_obra_con_decimales_nulos_toma_los_de_sigrid() -> None:
    obra = obra_unica([(1, "X", None, None, None, None, None)])
    assert (obra.decc, obra.decp, obra.decmd, obra.dncide) == (3, 2, 2, 0)


def test_f023_r8_cabecera_del_ambito_pedido() -> None:
    assert _codigo(validar_cabecera, [], 7) == "fase_sin_cabecera"
    assert _codigo(validar_cabecera, [(3, 1, 0)], 7) == "fase_sin_cabecera"
    assert _codigo(validar_cabecera, [(7, 0, 0)], 7) == "fase_no_activa"
    assert _codigo(validar_cabecera, [(7, 1, 2)], 7) == "fase_cerrada"
    assert _codigo(validar_cabecera, [(7, 0, 2)], 7) == "fase_no_activa"


def test_f023_r13_devuelve_los_ambitos_abiertos() -> None:
    filas = [(3, 1, 0), (5, 1, 2), (7, 1, 0)]
    assert validar_cabecera(filas, 7) == frozenset({3, 7})
    assert validar_cabecera([(7, 1, 0), (5, 0, 0)], 7) == frozenset({7})
    assert validar_cabecera([(7, None, None), (3, 1, 0)], 3) == frozenset({3})


# --------------------------------------------------------------------------- #
# T14 · bloques (R33) y fila del `log` (R36)
# --------------------------------------------------------------------------- #

from datetime import UTC, datetime

from application.use_cases.presupuesto_statements import (
    LOG_COLUMNAS,
    MAX_FILAS_POR_SENTENCIA,
    MAX_PARAMETROS,
    construir_log,
    en_bloques_insert_obrparpar,
    en_bloques_insert_obrparpre,
    en_bloques_update,
)


def _fila_obrparpar(i: int) -> dict:  # type: ignore[type-arg]
    return {"ide": i, "obride": 1, "padide": 0, "pos": 128, "tip": 1, "cod": "X", "res": "r", "tex": None,
            "tipcos": 0, "ctride": 0, "caaide": 0, "unimed": "", "haydes": 0}


@pytest.mark.parametrize(("n", "sentencias"), [(1, 1), (161, 1), (162, 2), (200, 2), (201, 2), (10000, 63)])
def test_f023_r33_insert_de_obrparpar_por_bloques(n: int, sentencias: int) -> None:
    bloques = en_bloques_insert_obrparpar(S, [_fila_obrparpar(i) for i in range(n)])
    assert len(bloques) == sentencias
    assert sum(len(p) for _s, p in bloques) == 13 * n
    for sql, params in bloques:
        assert sql.count("?") == len(params) <= MAX_PARAMETROS
        assert len(params) // 13 <= MAX_FILAS_POR_SENTENCIA
    assert bloques[0][1][:13] == list(_fila_obrparpar(0).values())


@pytest.mark.parametrize(("n", "sentencias"), [(1, 1), (200, 1), (201, 2), (10000, 50)])
def test_f023_r33_insert_de_obrparpre_por_bloques(n: int, sentencias: int) -> None:
    filas = [{"ide": i, "obride": 1, "paride": 5, "amb": 7, "can": 1.0, "pre": 2.0, "des": None, "haydes": 0}
             for i in range(n)]
    bloques = en_bloques_insert_obrparpre(S, filas)
    assert len(bloques) == sentencias
    for sql, params in bloques:
        assert sql.count("?") == len(params) <= MAX_PARAMETROS


@pytest.mark.parametrize(("n", "sentencias"), [(1, 1), (200, 1), (201, 2), (10000, 50)])
def test_f023_r33_update_por_bloques_con_sus_filtros(n: int, sentencias: int) -> None:
    filas = [(i, f"t{i}", 1) for i in range(n)]
    bloques = en_bloques_update(S, S.EE_UPDATE_DES, filas, [1263034, 7, 0])
    assert len(bloques) == sentencias
    for sql, params in bloques:
        assert sql.count("?") == len(params) <= MAX_PARAMETROS
        assert params[-3:] == [1263034, 7, 0]
    assert bloques[0][1][:3] == [0, "t0", 1]
    assert en_bloques_update(S, S.EE_UPDATE_DES, [], [1, 7, 0]) == []


def test_f023_r36_la_fila_del_log() -> None:
    fila = construir_log(emp=1, usu="prueba", obra_cod="180501", obra_res="OBRA PRUEBA 5",
                         resumen={"ambito": 7, "creados": 3, "editados": 1, "filas": 7, "compras": 0},
                         referencia="PRE-180501-0001", instante=datetime(2026, 12, 9, 9, 0, tzinfo=UTC))
    assert tuple(fila) == LOG_COLUMNAS
    assert fila == {"ide": None, "emp": 1, "ori": 0, "ope": 6, "fec": 20261209, "hor": 100000, "usu": "prueba",
                    "tab": "con", "tip": 42, "cod": "180501", "res": "OBRA PRUEBA 5",
                    "tex": "Acción : Presupuesto (API), ámbito 7, creados 3, editados 1, filas 7, compras 0, "
                           "ref PRE-180501-0001", "est": 1, "err": None}


@pytest.mark.parametrize("resumen", [
    {"ambito": 7, "creados": 3, "editados": 1, "filas": 7},
    {"ambito": 7, "creados": 3, "editados": 1, "filas": 7, "compras": 0, "texto": 1},
    {"creados": 3, "ambito": 7, "editados": 1, "filas": 7, "compras": 0},
])
def test_f023_r36_el_log_solo_lleva_codigos_y_cifras(resumen: dict) -> None:  # type: ignore[type-arg]
    # La guarda de `construir_log` es defensiva (R36): se mata con un test, no se quita (RM6).
    with pytest.raises(ValueError, match="solo lleva ambito, creados, editados, filas y compras"):
        construir_log(emp=1, usu="prueba", obra_cod="180501", obra_res="OBRA PRUEBA 5", resumen=resumen,
                      referencia="PRE-180501-0001", instante=datetime(2026, 12, 9, 9, 0, tzinfo=UTC))
