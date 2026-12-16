# tests/test_f009_statements.py
"""
F-009 · el constructor PURO del modo extendido de `sigrid/albaran`
(`application/use_cases/albaran_compra_statements.py`): sentencias (T4, R31),
funciones puras (T5) y filas (T6).

Sin red y sin base de datos. El SQL se compara carácter a carácter: cambiar una
coma es cambiar el contrato con el ERP y tiene que verse en el diff de este
fichero. Las sentencias salen de `specs/F-009-alta-albaran-compra/design.md`
§Sentencias (v8.1: sin L12b, L12c ni E7b).
"""

from __future__ import annotations

import dataclasses
import re
from decimal import Decimal

import pytest
from f009_dobles import ctr, dca_plantilla, prv

import application.use_cases.albaran_compra_statements as modulo
from application.use_cases.albaran_compra_statements import (
    APPLOCKS,
    CTRPRODES_COLUMNAS,
    LOG_COLUMNAS,
    MOV_COLUMNAS,
    AlbaranCompraStatements,
)
from infrastructure.security.database_reference_guard import (
    DatabaseReferenceError,
    DatabaseReferenceGuard,
)
from infrastructure.security.identifier_guard import IdentifierValidationError


@pytest.fixture
def sentencias() -> AlbaranCompraStatements:
    return AlbaranCompraStatements(database="ruesma")


# --- T4 · lecturas de cabecera (L1, L5, L11, L13, L14) -----------------------------


def test_f009_sql_l1_obra_por_tipo_y_codigo(
    sentencias: AlbaranCompraStatements,
) -> None:
    """Sin `emp`: se filtra por `SIGRID_ALBARAN_EMPRESAS_OBRA` en Python (H2)."""
    assert sentencias.leer_obra("0404") == (
        "SELECT ide, emp, cod FROM dbo.con WHERE tip = ? AND cod = ?",
        [42, "0404"],
    )


def test_f009_sql_l5_plantilla_de_cabecera_del_proveedor_en_la_empresa(
    sentencias: AlbaranCompraStatements,
) -> None:
    # F-015 R6: serie `AC`, clase 0 y sin proformas (lo fija `test_f015_statements.py`).
    assert sentencias.leer_plantilla_cabecera(1, 77) == (
        (
            "SELECT TOP 1 c.ide FROM dbo.con c JOIN dbo.dca d ON d.ide = c.ide "
            "WHERE c.tip = ? AND c.emp = ? AND d.entide = ? AND c.cod LIKE ? AND d.cla = ? "
            "AND ISNULL(d.entref, '') NOT LIKE ? ORDER BY c.ide DESC"
        ),
        [14, 1, 77, "AC__/%", 0, "PROF%"],
    )


def test_f009_sql_l5_sin_contrato_por_cif(sentencias: AlbaranCompraStatements) -> None:
    # F-015 R6: los mismos filtros que por `entide`.
    assert sentencias.leer_plantilla_cabecera_por_cif(1, "B12345678") == (
        (
            "SELECT TOP 1 c.ide FROM dbo.con c JOIN dbo.dca d ON d.ide = c.ide "
            "WHERE c.tip = ? AND c.emp = ? AND d.entcif = ? AND c.cod LIKE ? AND d.cla = ? "
            "AND ISNULL(d.entref, '') NOT LIKE ? ORDER BY c.ide DESC"
        ),
        [14, 1, "B12345678", "AC__/%", 0, "PROF%"],
    )


def test_f009_sql_l11_idempotencia_por_synckey(
    sentencias: AlbaranCompraStatements,
) -> None:
    # F-015 R18: y el `tot` al final.
    assert sentencias.buscar_referencia("ALB-123") == (
        (
            "SELECT c.ide, c.cod, c.fec, d.entide, d.obride, d.totbas, d.totdoc, d.tot "
            "FROM dbo.dca d JOIN dbo.con c ON c.ide = d.ide WHERE c.tip = ? AND d.synckey = ?"
        ),
        [14, "ALB-123"],
    )


def test_f009_sql_l11_lineas_del_albaran_existente_con_refent(
    sentencias: AlbaranCompraStatements,
) -> None:
    assert sentencias.leer_lineas_de_albaran(100) == (
        (
            "SELECT pos, proide, can, pre, tot, paride, almide, refent FROM dbo.dcapro "
            "WHERE docide = ? ORDER BY pos"
        ),
        [100],
    )


def test_f009_sql_l13_estado_inicial_y_usuario(
    sentencias: AlbaranCompraStatements,
) -> None:
    assert sentencias.leer_estado_inicial() == (
        "SELECT est FROM dbo.conest WHERE tip = ? AND est = ?",
        [14, 1],
    )
    assert sentencias.leer_usuario("prueba") == (
        "SELECT TOP (1) cod FROM dbo.usu WHERE cod = ?",
        ["prueba"],
    )


def test_f009_sql_l14_cod_provisional_sin_bloqueos(
    sentencias: AlbaranCompraStatements,
) -> None:
    assert sentencias.ultimo_cod(1, "AC26/") == (
        (
            "SELECT MAX(TRY_CONVERT(int, SUBSTRING(cod, ?, 40))) FROM dbo.con "
            "WHERE emp = ? AND tip = ? AND cod LIKE ?"
        ),
        [6, 1, 14, "AC26/%"],
    )


# --- T4 · lecturas de línea (L6-L10, L12, L15) ---------------------------------------


def test_f009_sql_l6_partidas_de_la_obra(sentencias: AlbaranCompraStatements) -> None:
    assert sentencias.leer_partidas(5000, ["01.02", "03"]) == (
        "SELECT ide, cod, tip, tipdes, tipvis FROM dbo.obrparpar WHERE obride = ? AND cod IN (?, ?)",
        [5000, "01.02", "03"],
    )


def test_f009_sql_l7_productos_sin_natide(sentencias: AlbaranCompraStatements) -> None:
    assert sentencias.leer_productos(1, ["MA9999"]) == (
        (
            "SELECT c.ide, c.cod, c.fecbaj, p.tipmov FROM dbo.con c JOIN dbo.pro p ON p.ide = c.ide "
            "WHERE c.emp = ? AND c.tip = ? AND c.cod IN (?)"
        ),
        [1, 3, "MA9999"],
    )


def test_f009_sql_l7b_tipmov_de_los_productos_de_los_ctrpro(
    sentencias: AlbaranCompraStatements,
) -> None:
    assert sentencias.leer_tipmov([55, 56, 57]) == (
        "SELECT ide, tipmov FROM dbo.pro WHERE ide IN (?, ?, ?)",
        [55, 56, 57],
    )


def test_f009_sql_l8_y_l8b_plantillas_de_linea(
    sentencias: AlbaranCompraStatements,
) -> None:
    assert sentencias.leer_plantilla_linea(55) == (
        "SELECT TOP 1 * FROM dbo.dcapro WHERE proide = ? ORDER BY ide DESC",
        [55],
    )
    assert sentencias.leer_plantilla_linea_del_proveedor(55, 77) == (
        (
            "SELECT TOP 1 p.* FROM dbo.dcapro p JOIN dbo.dca d ON d.ide = p.docide "
            "WHERE p.proide = ? AND d.entide = ? ORDER BY p.ide DESC"
        ),
        [55, 77],
    )


def test_f009_sql_l9_tasas_de_iva(sentencias: AlbaranCompraStatements) -> None:
    assert sentencias.leer_tasas_iva([3, 4]) == (
        "SELECT ide, iva FROM dbo.iva WHERE ide IN (?, ?)",
        [3, 4],
    )


def test_f009_sql_l10_almacen_de_la_obra(sentencias: AlbaranCompraStatements) -> None:
    assert sentencias.leer_almacen_de_obra(5000) == (
        "SELECT almide, cenide FROM dbo.obr WHERE ide = ?",
        [5000],
    )
    assert sentencias.leer_almacenes(5000, [7, 8]) == (
        "SELECT ide, obride, cenide FROM dbo.alm WHERE obride = ? OR ide IN (?, ?)",
        [5000, 7, 8],
    )


def test_f009_sql_l10_sin_almacenes_resueltos_solo_los_de_la_obra(
    sentencias: AlbaranCompraStatements,
) -> None:
    """`ide IN ()` no es SQL: sin almacenes resueltos queda la primera mitad."""
    assert sentencias.leer_almacenes(5000, []) == (
        "SELECT ide, obride, cenide FROM dbo.alm WHERE obride = ?",
        [5000],
    )


def test_f009_sql_l12_balance_del_producto_en_el_almacen(
    sentencias: AlbaranCompraStatements,
) -> None:
    assert sentencias.leer_balance(55, 7) == (
        (
            "SELECT TOP 1 almcan, almpma FROM dbo.mov WHERE proide = ? AND almide = ? "
            "ORDER BY fechor DESC, ide DESC"
        ),
        [55, 7],
    )


def test_f009_sql_l15_naturaleza_analitica_y_cuenta(
    sentencias: AlbaranCompraStatements,
) -> None:
    assert sentencias.leer_naturalezas(["MA99", "QA99"]) == (
        (
            "SELECT ide, cod, numemp, fecbaj, caagascod, cuacomcod FROM dbo.auxpronat "
            "WHERE cod IN (?, ?)"
        ),
        ["MA99", "QA99"],
    )
    assert sentencias.leer_analiticas(["0404.CDSB37"]) == (
        (
            "SELECT c.ide, c.cod, a.cenide FROM dbo.con c JOIN dbo.caa a ON a.ide = c.ide "
            "WHERE c.cod IN (?)"
        ),
        ["0404.CDSB37"],
    )
    assert sentencias.leer_cuentas(1, ["60000001", "60000002"]) == (
        (
            "SELECT c.ide, c.cod FROM dbo.con c JOIN dbo.cua a ON a.ide = c.ide "
            "WHERE c.emp = ? AND c.cod IN (?, ?)"
        ),
        [1, "60000001", "60000002"],
    )


@pytest.mark.parametrize(
    "llamada",
    [
        lambda s: s.leer_partidas(1, []),
        lambda s: s.leer_productos(1, []),
        lambda s: s.leer_tipmov([]),
        lambda s: s.leer_tasas_iva([]),
        lambda s: s.leer_naturalezas([]),
        lambda s: s.leer_analiticas([]),
        lambda s: s.leer_cuentas(1, []),
    ],
)
def test_f009_sql_una_lista_vacia_no_genera_sql(
    llamada, sentencias: AlbaranCompraStatements
) -> None:
    with pytest.raises(ValueError, match="vacia"):
        llamada(sentencias)


def test_f009_sql_las_listas_no_se_copian_por_referencia(
    sentencias: AlbaranCompraStatements,
) -> None:
    codigos = ["01"]
    _sql, params = sentencias.leer_partidas(5000, codigos)
    codigos.append("02")
    assert params == [5000, "01"]


# --- T4 · dentro de la transacción (E1-E12) -----------------------------------------


def test_f009_sql_e1_es_l11(sentencias: AlbaranCompraStatements) -> None:
    assert sentencias.buscar_referencia("X")[0] in sentencias.todas_las_sentencias()


def test_f009_r26_sql_e2_cod_bajo_bloqueo(sentencias: AlbaranCompraStatements) -> None:
    assert sentencias.reservar_cod(1, "AC26/") == (
        (
            "SELECT MAX(TRY_CONVERT(int, SUBSTRING(cod, ?, 40))) FROM dbo.con WITH (UPDLOCK, HOLDLOCK) "
            "WHERE emp = ? AND tip = ? AND cod LIKE ?"
        ),
        [6, 1, 14, "AC26/%"],
    )


def test_f009_r26_sql_e3_a_e6_y_e11b_ide_bajo_bloqueo(
    sentencias: AlbaranCompraStatements,
) -> None:
    assert sentencias.reservar_ide_con() == (
        "SELECT ISNULL(MAX(ide), 0) + 1 FROM dbo.con WITH (UPDLOCK, HOLDLOCK)",
        [],
    )
    assert sentencias.reservar_ide_dcapro() == (
        "SELECT ISNULL(MAX(ide), 0) + 1 FROM dbo.dcapro WITH (UPDLOCK, HOLDLOCK)",
        [],
    )
    assert sentencias.reservar_ide_ctrprodes() == (
        "SELECT ISNULL(MAX(ide), 0) + 1 FROM dbo.ctrprodes WITH (UPDLOCK, HOLDLOCK)",
        [],
    )
    assert sentencias.reservar_ide_mov() == (
        "SELECT ISNULL(MAX(ide), 0) + 1 FROM dbo.mov WITH (UPDLOCK, HOLDLOCK)",
        [],
    )
    assert sentencias.reservar_ide_log() == (
        "SELECT ISNULL(MAX(ide), 0) + 1 FROM dbo.log WITH (UPDLOCK, HOLDLOCK)",
        [],
    )


def test_f009_r26_sql_e7_balance_bajo_bloqueo(
    sentencias: AlbaranCompraStatements,
) -> None:
    assert sentencias.reservar_balance(55, 7) == (
        (
            "SELECT TOP 1 almcan, almpma FROM dbo.mov WITH (UPDLOCK, HOLDLOCK) "
            "WHERE proide = ? AND almide = ? ORDER BY fechor DESC, ide DESC"
        ),
        [55, 7],
    )


def test_f009_r25_sql_e9_a_e11_medicion_del_contrato(
    sentencias: AlbaranCompraStatements,
) -> None:
    assert sentencias.sumar_servido(9001, -2.5) == (
        "UPDATE dbo.ctrpro SET canser = canser + ? WHERE ide = ?",
        [-2.5, 9001],
    )
    assert sentencias.leer_sumas_contrato(300) == (
        "SELECT SUM(can), SUM(canser), SUM(canfac) FROM dbo.ctrpro WHERE docide = ?",
        [300],
    )
    assert sentencias.actualizar_estados_contrato(300, 1, 0) == (
        "UPDATE dbo.ctr SET estser = ?, estfac = ? WHERE ide = ?",
        [1, 0, 300],
    )


def test_f009_r28_sql_e12_relecturas_por_clave(
    sentencias: AlbaranCompraStatements,
) -> None:
    assert sentencias.releer_con(1, "AC26/15953") == (
        "SELECT COUNT(*) FROM dbo.con WHERE emp = ? AND tip = ? AND cod = ?",
        [1, 14, "AC26/15953"],
    )
    assert sentencias.releer_dca(100) == (
        "SELECT COUNT(*) FROM dbo.dca WHERE ide = ?",
        [100],
    )
    assert sentencias.releer_dcapro(100) == (
        "SELECT COUNT(*) FROM dbo.dcapro WHERE docide = ?",
        [100],
    )
    assert sentencias.releer_ctrprodes(100) == (
        "SELECT COUNT(*) FROM dbo.ctrprodes WHERE docdeside = ? AND docdestip = ?",
        [100, 14],
    )
    assert sentencias.releer_mov(100) == (
        "SELECT COUNT(*) FROM dbo.mov WHERE docide = ? AND doctip = ?",
        [100, 14],
    )
    assert sentencias.releer_log(900) == (
        "SELECT COUNT(*) FROM dbo.log WHERE ide = ?",
        [900],
    )


def test_f009_r26_sql_applocks_en_su_orden() -> None:
    assert APPLOCKS == (
        "SIGRID_REFEXT_14",
        "SIGRID_SERIE_14",
        "SIGRID_IDE_con",
        "SIGRID_IDE_dcapro",
        "SIGRID_IDE_ctrprodes",
        "SIGRID_IDE_mov",
        "SIGRID_IDE_dcarec",  # F-015 R21
        "SIGRID_IDE_log",
    )


# --- T4 · E8: inserciones -------------------------------------------------------------


def test_f009_r25_sql_columnas_de_las_tablas_de_columnas_fijas() -> None:
    """`mov` y `ctrprodes`, las del clásico; `log`, la de F-006."""
    assert MOV_COLUMNAS == (
        "ide",
        "emp",
        "docide",
        "linide",
        "tip",
        "oritip",
        "oriide",
        "destip",
        "deside",
        "proide",
        "doctip",
        "fec",
        "hor",
        "fecdoc",
        "canent",
        "cansal",
        "pre",
        "prc",
        "prepma",
        "nueusa",
        "almide",
        "almcan",
        "almpma",
        "fecblo",
        "fechor",
    )
    assert CTRPRODES_COLUMNAS == (
        "ide",
        "docproide",
        "can",
        "docdestip",
        "docdescod",
        "docdeside",
        "lindeside",
        "ctrproactide",
    )
    assert LOG_COLUMNAS == (
        "ide",
        "emp",
        "ori",
        "ope",
        "fec",
        "hor",
        "usu",
        "tab",
        "tip",
        "cod",
        "res",
        "tex",
        "est",
        "err",
    )


def test_f009_r25_sql_insert_de_las_tablas_de_columnas_fijas(
    sentencias: AlbaranCompraStatements,
) -> None:
    fila_mov = {columna: i for i, columna in enumerate(MOV_COLUMNAS)}
    sql, params = sentencias.insertar_mov(fila_mov)
    assert sql == (
        "INSERT INTO dbo.mov (ide, emp, docide, linide, tip, oritip, oriide, destip, deside, "
        "proide, doctip, fec, hor, fecdoc, canent, cansal, pre, prc, prepma, nueusa, almide, "
        "almcan, almpma, fecblo, fechor) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, "
        "?, ?, ?, ?, ?, ?, ?, ?, ?)"
    )
    assert params == list(range(len(MOV_COLUMNAS)))

    fila_ctrprodes = {columna: columna for columna in reversed(CTRPRODES_COLUMNAS)}
    assert sentencias.insertar_ctrprodes(fila_ctrprodes) == (
        (
            "INSERT INTO dbo.ctrprodes (ide, docproide, can, docdestip, docdescod, docdeside, "
            "lindeside, ctrproactide) VALUES (?, ?, ?, ?, ?, ?, ?, ?)"
        ),
        list(CTRPRODES_COLUMNAS),
    )

    fila_log = {columna: columna for columna in LOG_COLUMNAS}
    assert sentencias.insertar_log(fila_log) == (
        (
            "INSERT INTO dbo.log (ide, emp, ori, ope, fec, hor, usu, tab, tip, cod, res, tex, est, "
            "err) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
        ),
        list(LOG_COLUMNAS),
    )


@pytest.mark.parametrize(
    "metodo, columnas",
    [
        ("insertar_mov", MOV_COLUMNAS),
        ("insertar_ctrprodes", CTRPRODES_COLUMNAS),
        ("insertar_log", LOG_COLUMNAS),
    ],
)
def test_f009_r25_sql_una_fila_de_columnas_fijas_que_no_cuadra_no_se_inserta(
    sentencias: AlbaranCompraStatements, metodo: str, columnas: tuple[str, ...]
) -> None:
    """Ni de menos (quedaría NULL) ni de más (se perdería en silencio)."""
    completa = dict.fromkeys(columnas, 0)
    falta = {k: v for k, v in completa.items() if k != columnas[-1]}
    sobra = {**completa, "otra": 1}
    for fila in (falta, sobra):
        with pytest.raises(ValueError, match="columnas"):
            getattr(sentencias, metodo)(fila)


def test_f009_r25_sql_insert_de_las_tablas_clonadas_con_las_columnas_de_la_fila(
    sentencias: AlbaranCompraStatements,
) -> None:
    """`dcapro` se clona de su plantilla (`SELECT *`): las columnas son las de
    la fila, en su orden, entre corchetes y validadas. F-015 R1: `con` y `dca`
    ya no se clonan; una fila que no trae sus columnas fijas no se inserta."""
    fila = {"ide": 100, "tip": 14, "cod": "AC26/1", "del": "", "res": "x"}
    with pytest.raises(ValueError, match="columnas"):
        sentencias.insertar_con(fila)
    with pytest.raises(ValueError, match="columnas"):
        sentencias.insertar_dca({"ide": 100, "synckey": "ALB-1"})
    for tabla in ("con", "dca"):
        with pytest.raises(ValueError, match="tabla"):
            sentencias.insertar_clonada(tabla, {"ide": 100})
    assert sentencias.insertar_dcapro({"ide": 7, "refent": "L1", "prepma": 1.5}) == (
        "INSERT INTO dbo.dcapro ([ide], [refent], [prepma]) VALUES (?, ?, ?)",
        [7, "L1", 1.5],
    )


@pytest.mark.parametrize(
    "columna",
    [
        "ide]) VALUES (1); DROP TABLE dbo.con; --",
        "a b",
        "1ide",
        "ruesma_rep.dbo.gra",
        "",
        "[ide]",
        "co-l",
    ],
)
def test_f009_r31_una_columna_que_no_es_un_identificador_se_rechaza(
    sentencias: AlbaranCompraStatements, columna: str
) -> None:
    with pytest.raises(IdentifierValidationError):
        sentencias.insertar_dcapro({"ide": 1, columna: 2})


@pytest.mark.parametrize("columna", [" ide", "ide ", "	ide"])
def test_f009_r31_una_columna_con_espacios_no_es_la_de_la_fila(
    sentencias: AlbaranCompraStatements, columna: str
) -> None:
    """El guardia recorta: `' ide'` pasaría como `ide` y el `INSERT` no sería el de la fila."""
    with pytest.raises(ValueError, match="Columnas no validas"):
        sentencias.insertar_dcapro({columna: 1})


def test_f009_r31_una_fila_clonada_vacia_no_se_inserta(
    sentencias: AlbaranCompraStatements,
) -> None:
    with pytest.raises(ValueError, match="vacia"):
        sentencias.insertar_dcapro({})  # F-015 R1: la unica clonada


# --- R31: SQL constante, con `?`, sin verbos prohibidos ni otra base ------------------


_PROHIBIDOS = re.compile(
    r"\b(DELETE|MERGE|DROP|ALTER|CREATE|TRUNCATE|EXEC|EXECUTE|GRANT|REVOKE|USE|OPENROWSET|"
    r"OPENDATASOURCE|INTO\s+#)\b",
    re.IGNORECASE,
)


def test_f009_r31_sin_delete_merge_ni_ddl(sentencias: AlbaranCompraStatements) -> None:
    todas = sentencias.todas_las_sentencias()
    # F-015 R24: + L16, L17, E6b, E12 de `dcarec` y los INSERT fijos de con, dca y dcarec.
    # F-008 enmienda 1 (R49): + L15D, la naturaleza de la ficha (solo lectura).
    # F-025 R21: + L18, el catalogo de IVA de la empresa (solo lectura).
    assert len(todas) == len(set(todas)) == 49
    for sql in todas:
        assert not _PROHIBIDOS.search(sql), sql
        assert sql.startswith(("SELECT ", "INSERT INTO dbo.", "UPDATE dbo.")), sql
        assert ";" not in sql, sql
        # Ningún literal: todo valor va como ?. F-015 R6: salvo el `''` de L5 (spec).
        assert "'" not in sql.replace("ISNULL(d.entref, '')", ""), sql
        assert "--" not in sql and "/*" not in sql, sql


def test_f009_r31_sin_mas_update_que_los_de_r25(
    sentencias: AlbaranCompraStatements,
) -> None:
    updates = [
        sql
        for sql in sentencias.todas_las_sentencias()
        if "UPDATE" in sql.upper().replace("UPDLOCK", "")
    ]
    assert updates == [
        "UPDATE dbo.ctrpro SET canser = canser + ? WHERE ide = ?",
        "UPDATE dbo.ctr SET estser = ?, estfac = ? WHERE ide = ?",
    ]


def test_f009_r31_solo_se_inserta_en_las_seis_tablas_del_albaran(
    sentencias: AlbaranCompraStatements,
) -> None:
    """R25: ni `dcapropar`, ni `dcaproana`, ni `pro`. F-015 R1, R21: `con` y
    `dca` pasan a columnas fijas y entra `dcarec` (`dcapro` sigue clonada)."""
    for sql in sentencias.todas_las_sentencias():
        if sql.startswith("INSERT"):
            assert re.match(r"INSERT INTO dbo\.(con|dca|mov|ctrprodes|dcarec|log) \(", sql), sql
        assert "dcapropar" not in sql and "dcaproana" not in sql, sql
    with pytest.raises(ValueError, match="tabla"):
        sentencias.insertar_clonada("dcapropar", {"ide": 1})
    with pytest.raises(ValueError, match="tabla"):
        sentencias.insertar_clonada("pro", {"ide": 1})


def test_f009_r31_las_retiradas_en_la_v8_1_no_estan(
    sentencias: AlbaranCompraStatements,
) -> None:
    """L12b, L12c y E7b (media ponderada global de `prepma`) se retiraron."""
    for sql in sentencias.todas_las_sentencias():
        if "FROM dbo.mov" in sql:
            assert "almide = ?" in sql or "docide = ?" in sql or "MAX(ide)" in sql, sql
        assert "prepma" not in sql or sql.startswith("INSERT INTO dbo.mov"), sql


def test_f009_r31_el_guardia_no_rechaza_ninguna(
    sentencias: AlbaranCompraStatements,
) -> None:
    for sql in sentencias.todas_las_sentencias():
        assert DatabaseReferenceGuard.extract_database_references(sql) == [], sql
        DatabaseReferenceGuard.validate(sql, allowed=["ruesma"], contexto="escritura")


def test_f009_r31_el_constructor_valida_todas(monkeypatch: pytest.MonkeyPatch) -> None:
    vistas: list[tuple[str, list[str]]] = []
    monkeypatch.setattr(
        DatabaseReferenceGuard,
        "validate",
        staticmethod(lambda sql, *, allowed, contexto: vistas.append((sql, allowed))),
    )
    sentencias = AlbaranCompraStatements(database=" ruesma ")
    assert [sql for sql, _ in vistas] == list(sentencias.todas_las_sentencias())
    assert {tuple(allowed) for _, allowed in vistas} == {("ruesma",)}


def test_f009_r31_control_negativo_una_sentencia_con_otra_base_no_construye(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Si una constante nombrara otra base, el constructor no llega a existir."""
    monkeypatch.setattr(
        modulo,
        "L13B_USUARIO",
        "SELECT TOP (1) cod FROM ruesma_rep.dbo.usu WHERE cod = ?",
    )
    with pytest.raises(DatabaseReferenceError):
        AlbaranCompraStatements(database="ruesma")


def test_f009_r31_control_negativo_tambien_en_las_generadas(
    monkeypatch: pytest.MonkeyPatch, sentencias: AlbaranCompraStatements
) -> None:
    """Las que llevan `IN (?, …)` o columnas de la plantilla se validan al generarse."""
    monkeypatch.setattr(
        modulo,
        "L9_TASAS_IVA",
        "SELECT ide, iva FROM msdb.dbo.iva WHERE ide IN {marcadores}",
    )
    with pytest.raises(DatabaseReferenceError):
        sentencias.leer_tasas_iva([1])
    monkeypatch.setattr(
        modulo, "_TABLAS_CLONADAS", frozenset({"con", "dca", "dcapro", "msdb.dbo.x"})
    )
    with pytest.raises(DatabaseReferenceError):
        sentencias.insertar_clonada("msdb.dbo.x", {"ide": 1})


# =====================================================================================
# T5 · funciones puras. Se usan por `modulo.<nombre>` a propósito: así la fase RED
# falla test a test (AttributeError) sin tumbar la recogida de los de T4.
# =====================================================================================


# --- R26: numeración de la serie -------------------------------------------------------


@pytest.mark.parametrize(
    "maximo, esperado",
    [(None, "AC26/1"), (0, "AC26/1"), (1, "AC26/2"), (15952, "AC26/15953")],
)
def test_f009_r26_siguiente_cod(maximo: int | None, esperado: str) -> None:
    """E2/L14 dan el MAX numérico tras el prefijo (`None` sin ninguno): + 1,
    sin ceros a la izquierda, como el clásico (`AC26/15950`)."""
    assert modulo.siguiente_cod("AC26/", maximo) == esperado


@pytest.mark.parametrize(
    "fecha, esperado",
    [
        (20261006, "AC26/"),
        (20270101, "AC27/"),
        (20001231, "AC00/"),
        (19991231, "AC99/"),
    ],
)
def test_f009_r22_prefijo_del_anio_de_la_fecha_del_albaran(
    fecha: int, esperado: str
) -> None:
    assert modulo.prefijo_de_serie(fecha) == esperado


# --- R17: importes con Decimal y ROUND_HALF_UP --------------------------------------------


def test_f009_r17_redondear_euros_empate_hacia_arriba() -> None:
    """H33: 2,675 → 2,68 (`round` da 2,67 por la representación binaria)."""
    assert round(2.675, 2) == 2.67
    assert modulo.redondear_euros(2.675) == Decimal("2.68")
    assert modulo.redondear_euros(-2.675) == Decimal("-2.68")
    assert modulo.redondear_euros(1.005) == Decimal("1.01")
    assert modulo.redondear_euros(Decimal("0.125")) == Decimal("0.13")
    assert modulo.redondear_euros(2.674999) == Decimal("2.67")
    assert modulo.redondear_euros(0) == Decimal("0.00")


@pytest.mark.parametrize(
    "cantidad, precio, iva, tot, ivacuo",
    [
        (1.0, 2.675, 0.21, "2.68", "0.56"),  # empate en tot
        (3.0, 0.895, 0.21, "2.69", "0.56"),  # 2,685 exacto en Decimal
        (2.0, 10.5, 0.21, "21.00", "4.41"),
        (10.0, 1.25, 0.10, "12.50", "1.25"),
        (1.0, 0.5, 0.21, "0.50", "0.11"),  # 0,105 → 0,11
        (-2.0, 10.5, 0.21, "-21.00", "-4.41"),  # devolución (R18)
        (-1.0, 2.675, 0.21, "-2.68", "-0.56"),
        (7.0, 33.333333, 0.21, "233.33", "49.00"),
        (1.0, 0.0, 0.21, "0.00", "0.00"),
        (5.0, 4.0, 0.0, "20.00", "0.00"),
    ],
)
def test_f009_r17_importe_linea(
    cantidad: float, precio: float, iva: float, tot: str, ivacuo: str
) -> None:
    """`tot` = cantidad·precio e `ivacuo` = tot·iva, a 2 decimales, con el IVA de
    `dbo.iva` en fracción (M11)."""
    assert modulo.importe_linea(cantidad, precio, iva) == (
        Decimal(tot),
        Decimal(ivacuo),
    )


def test_f009_r17_sumar_importes_sin_error_binario() -> None:
    importes = [(Decimal("0.10"), Decimal("0.02")), (Decimal("0.20"), Decimal("0.04"))]
    assert modulo.sumar_importes(importes) == {
        "totbas": 0.3,
        "totiva": 0.06,
        "totdoc": 0.36,
    }
    assert modulo.sumar_importes([]) == {"totbas": 0.0, "totiva": 0.0, "totdoc": 0.0}
    resultado = modulo.sumar_importes([(Decimal("-21.00"), Decimal("-4.41"))])
    assert resultado == {"totbas": -21.0, "totiva": -4.41, "totdoc": -25.41}


@pytest.mark.parametrize(
    "precio, pre_contrato, coincide",
    [
        (10.0, 10.0, True),
        (10.0001, 10.0, True),  # en el borde: ≤ 0,0001
        (9.9999, 10.0, True),
        (10.00010001, 10.0, False),
        (10.0002, 10.0, False),
        (33.333333, 33.3333, True),  # el cociente de sv9 frente al del contrato
        (0.0, 0.0001, True),
        (0.0, 0.00011, False),
    ],
)
def test_f009_r17_tolerancia_de_precio(
    precio: float, pre_contrato: float, coincide: bool
) -> None:
    """H14: |precio − ctrpro.pre| ≤ 0,0001 (M4), sin error binario en el borde."""
    assert modulo.precio_coincide(precio, pre_contrato) is coincide


# --- R19 y R18: balance de stock, PMP y `prepma` -------------------------------------------


def test_f009_r19_balance_de_entrada() -> None:
    balance = modulo.siguiente_balance((10.0, 2.0), 5.0, 3.0)
    assert balance == modulo.Balance(
        stock_anterior=10.0, pmp_anterior=2.0, almcan=15.0, almpma=(10 * 2 + 5 * 3) / 15
    )
    # `prepma` = el PMP de PARTIDA (design §prepma, v8.1), no el resultante.
    assert balance.prepma == 2.0


def test_f009_r19_sin_mov_anterior_parte_de_cero() -> None:
    balance = modulo.siguiente_balance(None, 4.0, 2.5)
    assert (balance.stock_anterior, balance.pmp_anterior) == (0.0, 0.0)
    assert (balance.almcan, balance.almpma, balance.prepma) == (4.0, 2.5, 0.0)


def test_f009_r19_almpma_sin_redondear() -> None:
    balance = modulo.siguiente_balance((3.0, 1.0), 1.0, 2.0)
    assert balance.almpma == 5.0 / 4.0
    balance = modulo.siguiente_balance((2.0, 1.0), 1.0, 1.0 / 3.0)
    assert balance.almpma == (2.0 + 1.0 / 3.0) / 3.0
    assert round(balance.almpma, 2) != balance.almpma


def test_f009_r19_con_denominador_cero_se_conserva_el_pmp() -> None:
    balance = modulo.siguiente_balance((5.0, 7.5), -5.0, 9.0)
    assert (balance.almcan, balance.almpma, balance.prepma) == (0.0, 7.5, 7.5)
    balance = modulo.siguiente_balance((-2.0, 4.0), 2.0, 9.0)
    assert (balance.almcan, balance.almpma) == (0.0, 4.0)


def test_f009_r19_residuo_binario_positivo_es_stock_cero() -> None:
    """0,1 + 0,2 − 0,3 = 5,55e-17 en binario: es el 0 de R19, no un stock que
    dispare el PMP a 1e17 (revisión del lote B, cambio 1)."""
    assert 0.1 + 0.2 - 0.3 != 0
    balance = modulo.siguiente_balance((0.1 + 0.2, 10.0), -0.3, 10.5)
    assert (balance.almcan, balance.almpma, balance.prepma) == (0.0, 10.0, 10.0)


def test_f009_r19_residuo_binario_negativo_es_stock_cero() -> None:
    assert 0.3 - 0.1 - 0.2 < 0
    balance = modulo.siguiente_balance((0.3, 4.0), -(0.1 + 0.2), 9.0)
    assert (balance.almcan, balance.almpma) == (0.0, 4.0)


def test_f009_r19_por_encima_del_epsilon_no_es_cero() -> None:
    assert modulo.EPSILON_STOCK == 1e-6
    balance = modulo.siguiente_balance((1.0, 2.0), -1.0 + 2e-6, 3.0)
    assert balance.almcan == pytest.approx(2e-6)
    assert balance.almcan != 0.0


def test_f009_r19_encadenado_con_residuo_binario() -> None:
    """+0,1, +0,2 y −0,3 del mismo par dejan el stock a 0 y el PMP conservado: la
    línea siguiente parte de ese PMP (`prepma`), no de uno disparado."""
    balances = modulo.encadenar_balances(
        [
            (55, 7, 0.1, 10.0),
            (55, 7, 0.2, 10.0),
            (55, 7, -0.3, 10.5),
            (55, 7, 1.0, 12.0),
        ],
        {},
    )
    assert (balances[2].almcan, balances[2].almpma) == (0.0, pytest.approx(10.0))
    assert balances[3].prepma == balances[2].almpma
    assert (balances[3].stock_anterior, balances[3].almcan, balances[3].almpma) == (
        0.0,
        1.0,
        12.0,
    )


def test_f009_r18_devolucion_regla_a() -> None:
    """M5: entrada con `canent` < 0 y PMP `(stock·pma + can·pre)/(stock + can)`."""
    balance = modulo.siguiente_balance((10.0, 2.0), -4.0, 3.0)
    assert balance.almcan == 6.0
    assert balance.almpma == (10 * 2 - 4 * 3) / 6
    assert balance.prepma == 2.0


def test_f009_r18_devolucion_que_deja_el_stock_negativo() -> None:
    balance = modulo.siguiente_balance((1.0, 2.0), -3.0, 2.0)
    assert balance.almcan == -2.0
    assert balance.almpma == (1 * 2 - 3 * 2) / -2
    balance = modulo.siguiente_balance(None, -1.0, 5.0)
    assert (balance.almcan, balance.almpma, balance.prepma) == (-1.0, 5.0, 0.0)


def test_f009_r19_encadenado_por_producto_y_almacen() -> None:
    """Varias líneas del mismo par se encadenan: cada una parte del resultado
    de la anterior; los pares distintos no se mezclan."""
    vigentes = {(55, 7): (10.0, 2.0), (55, 8): (1.0, 100.0)}
    balances = modulo.encadenar_balances(
        [
            (55, 7, 5.0, 3.0),
            (55, 8, 1.0, 50.0),
            (55, 7, -3.0, 4.0),
            (56, 7, 2.0, 1.0),
            (55, 7, 2.0, 1.0),
        ],
        vigentes,
    )
    primero = modulo.siguiente_balance((10.0, 2.0), 5.0, 3.0)
    tercero = modulo.siguiente_balance((primero.almcan, primero.almpma), -3.0, 4.0)
    quinto = modulo.siguiente_balance((tercero.almcan, tercero.almpma), 2.0, 1.0)
    assert balances == [
        primero,
        modulo.siguiente_balance((1.0, 100.0), 1.0, 50.0),
        tercero,
        modulo.siguiente_balance(None, 2.0, 1.0),
        quinto,
    ]
    assert tercero.prepma == primero.almpma
    assert quinto.prepma == tercero.almpma
    # Pura: los vigentes no se tocan.
    assert vigentes == {(55, 7): (10.0, 2.0), (55, 8): (1.0, 100.0)}


def test_f009_r19_encadenar_sin_lineas() -> None:
    assert modulo.encadenar_balances([], {(1, 1): (1.0, 1.0)}) == []


def test_f009_r19_el_balance_no_se_puede_cambiar() -> None:
    balance = modulo.siguiente_balance(None, 1.0, 1.0)
    with pytest.raises(dataclasses.FrozenInstanceError):
        balance.almcan = 3.0  # type: ignore[misc]


# --- R15: sufijo de la cuenta analítica -----------------------------------------------------


@pytest.mark.parametrize(
    "caagascod, sufijo",
    [
        ("MOD.CDSB37", "CDSB37"),
        ("MOD.CDQA12", "CDQA12"),
        ("CDXA01", "CDXA01"),  # sin MOD., entero (M16d)
        ("  MOD.CDSB37  ", "CDSB37"),
        ("CDXA01   ", "CDXA01"),
        ("MOD.", ""),
        ("", ""),
        ("   ", ""),
        (None, ""),
        ("MOD.MOD.X", "MOD.X"),  # solo un prefijo
        ("XMOD.CDSB37", "XMOD.CDSB37"),
        ("mod.cdsb37", "mod.cdsb37"),  # el prefijo medido va en mayúsculas
        (
            "CD.SB37",
            "CD.SB37",
        ),  # un punto que no es MOD. no corta (regla de la v7, descartada)
    ],
)
def test_f009_r15_sufijo_analitica(caagascod: str | None, sufijo: str) -> None:
    assert modulo.sufijo_analitica(caagascod) == sufijo


@pytest.mark.parametrize(
    "cod_obra, caagascod, codigo",
    [
        ("0678", "MOD.CDSB37", "0678.CDSB37"),
        ("0404", "CDXA01", "0404.CDXA01"),
        ("0676-B  ", "MOD.CDQA12", "0676-B.CDQA12"),  # RTRIM del código de obra
        ("0404", "MOD.", None),
        ("0404", "", None),
        ("0404", None, None),
    ],
)
def test_f009_r15_codigo_de_la_analitica(
    cod_obra: str, caagascod: str | None, codigo: str | None
) -> None:
    """`<cod_obra>.<sufijo>`; sin sufijo no hay código (→ `analitica_no_resuelta`)."""
    assert modulo.codigo_analitica(cod_obra, caagascod) == codigo


# --- R20: estados del contrato -----------------------------------------------------------------


@pytest.mark.parametrize(
    "can, canser, canfac, estados",
    [
        (10.0, 10.0, 0.0, (1, 0)),
        (10.0, 9.99, 10.0, (0, 1)),
        (10.0, 12.0, 12.0, (1, 1)),
        (10.0, -2.0, 0.0, (0, 0)),  # devolución que deja Σcanser < 0
        (0.0, 0.0, 0.0, (1, 1)),
        (0.0, -1.0, 0.0, (0, 1)),
        (10.0, 9.999, 0.0, (1, 0)),  # a 2 decimales, como el clásico
        (10.0, 9.994, 0.0, (0, 0)),
    ],
)
def test_f009_r20_estados_contrato(
    can: float, canser: float, canfac: float, estados: tuple[int, int]
) -> None:
    """`estser` = 1 si Σcanser ≥ Σcan (una devolución puede devolverlo a 0);
    `estfac` = 1 si Σcanfac ≥ Σcan. Sumas de E10, tras el `UPDATE` de `canser`."""
    assert modulo.estados_contrato(can, canser, canfac) == estados


def test_f009_r20_estados_con_sumas_nulas() -> None:
    """`SUM` de E10 sin filas da NULL: cuenta como 0."""
    assert modulo.estados_contrato(None, None, None) == (1, 1)


# =====================================================================================
# T6 · constructores de filas. Como en T5, por `modulo.<nombre>`.
# =====================================================================================

#: §Reseteo de las sin vincular (H11, H35, M14): columna -> valor escrito.
_RESETEO = {
    "med": None,
    **dict.fromkeys(
        (
            "canmed",
            "parcandes",
            "anades",
            "serdes",
            "fecimp",
            "item",
            "anexo",
            "taride",
            "fec",
            "pla",
            "dncide",
            "dncproide",
            "edilin",
            "garfec",
            "mesrevpre",
            "ejerevpre",
        ),
        0,
    ),
    **dict.fromkeys(("tex", "texcom", "desesp", "cod2", "pac"), ""),
}

#: Seguimiento del propio albarán (recién creado: nada servido ni facturado).
_SEGUIMIENTO = (
    "canser",
    "canfac",
    "cancan",
    "canped",
    "canorilin",
    "canoriant",
    "imporiant",
    "imporiantdiv",
    "imporioridiv",
)


def _plantilla_dcapro() -> dict:
    """Una `dcapro` de otro albarán, con todo lo que NO se debe arrastrar."""
    return {
        "ide": 4444,
        "docide": 3333,
        "pos": 640,
        "proide": 1,
        "can": 99.0,
        "pre": 99.0,
        "tar": 99.0,
        "dto": "5+5",
        "tot": 9801.0,
        "ivaide": 3,
        "ivacuo": 1.0,
        "res": "ajena",
        "unimed": "kg",
        "almide": 1,
        "cenide": 1,
        "obride": 1,
        "caaide": 1,
        "paride": 1,
        "natide": 999,
        "cueide": 888,
        "prepma": 77.7,
        "refent": "otra",
        "docoritip": 44,
        "docoricod": "CTR/OTRO",
        "docoriide": 1,
        "linoriide": 1,
        "canoriori": 5.0,
        "imporiori": 5.0,
        "envide": 6,
        "reqcuo": 0,
        "lintip": 0,
        "cuoman": 0,
        **{columna: 123 for columna in _SEGUIMIENTO},
        "med": b"medicion",
        **{
            c: 9
            for c in _RESETEO
            if c not in ("med", "tex", "texcom", "desesp", "cod2", "pac")
        },
        "tex": "texto ajeno",
        "texcom": "x",
        "desesp": "x",
        "cod2": "COD2AJENO",
        "pac": "x",
    }


def _ctrpro(**extra) -> dict:
    return {
        "ide": 9001,
        "docide": 300,
        "proide": 55,
        "pre": 10.5,
        "tar": 12.0,
        "dto": "10+2,5",
        "can": 100.0,
        "canser": 20.0,
        "tot": 1050.0,
        "ivacuo": 220.5,
        "res": "Hormigón HA-25",
        "tex": "texto del contrato",
        "ivaide": 3,
        "unimed": "m3",
        "almide": 70,
        "cenide": 80,
        "caaide": 90,
        "paride": 5,
        "cod2": "PLAN-7",
        "dncide": 41,
        "dncproide": 42,
        **extra,
    }


def _vinculada(**extra):
    # F-025 R10: sin plantilla; `ivaide` lo decide el caso de uso (el del `ctrpro`).
    argumentos = {
        "ivaide": 3,
        "indice": 0,
        "ctrpro": _ctrpro(),
        "referencia_linea": "L1",
        "cantidad": 2.0,
        "precio": 10.5,
        "descripcion": None,
        "unidad": None,
        "cod_contrato": "CTSU16/0206",
        "ctride": 300,
        "obride": 5000,
        "almide": 70,
        "cenide": 80,
        "paride": 0,
        "iva": 0.21,
        "prepma": 0.0,
        **extra,
    }
    return modulo.construir_dcapro_vinculada(**argumentos)


def _sin_vincular(**extra):
    # F-025 R10: sin plantilla; `ivaide` lo decide el caso de uso (el de L8b/L8).
    argumentos = {
        "ivaide": 3,
        "indice": 1,
        "proide": 66,
        "referencia_linea": "L2",
        "cantidad": 3.0,
        "precio": 2.675,
        "descripcion": "Arena de río",
        "unidad": "m3",
        "natide": 501,
        "cueide": 601,
        "caaide": 701,
        "obride": 5000,
        "almide": 70,
        "cenide": 80,
        "paride": 0,
        "iva": 0.21,
        "prepma": 0.0,
        **extra,
    }
    return modulo.construir_dcapro_sin_vincular(**argumentos)


# --- R22: sellos del alta, una vez por petición, en hora de Madrid --------------------------


def test_f009_r22_sellos_con_fecha_del_albaran() -> None:
    from datetime import datetime, timezone

    instante = datetime(2026, 10, 6, 12, 30, 5, tzinfo=timezone.utc)
    sellos = modulo.sellos_del_alta(instante, 20260930)
    assert sellos == modulo.SellosAlbaran(
        fec=20260930,
        hor=143005,
        fec_alta=20261006,
        fechor=20261006.143005,
        prefijo="AC26/",
        tiemod=modulo.fecha_ole_utc(instante),  # F-015 R8 (su valor, en test_f015_statements)
    )


def test_f009_r22_sin_fecha_es_hoy_en_madrid_y_cambia_de_dia_y_de_anio() -> None:
    """23:30 UTC del 31 de diciembre ya es 1 de enero en Madrid (invierno, UTC+1)."""
    from datetime import datetime, timezone

    sellos = modulo.sellos_del_alta(
        datetime(2026, 12, 31, 23, 30, 0, tzinfo=timezone.utc), None
    )
    assert (sellos.fec, sellos.fec_alta, sellos.hor, sellos.prefijo) == (
        20270101,
        20270101,
        3000,
        "AC27/",
    )
    assert sellos.fechor == 20270101.003


def test_f009_r22_el_prefijo_es_el_de_la_fecha_del_albaran_no_el_del_alta() -> None:
    from datetime import datetime, timezone

    sellos = modulo.sellos_del_alta(
        datetime(2027, 1, 2, 9, 0, 0, tzinfo=timezone.utc), 20261230
    )
    assert (sellos.prefijo, sellos.fec, sellos.fec_alta) == (
        "AC26/",
        20261230,
        20270102,
    )


def test_f009_r22_los_sellos_no_se_pueden_cambiar() -> None:
    from datetime import datetime, timezone

    sellos = modulo.sellos_del_alta(datetime(2026, 10, 6, tzinfo=timezone.utc), None)
    with pytest.raises(dataclasses.FrozenInstanceError):
        sellos.hor = 1  # type: ignore[misc]


# --- R11, R22: con -----------------------------------------------------------------------------


def test_f009_r11_con_con_lo_del_albaran() -> None:
    """F-015 R1, R8: ya no se clona la `con` del albaran anterior; lleva
    exactamente `CON_COLUMNAS` con lo del albaran y el `tiemod` del alta."""
    con = modulo.construir_con(
        emp=1, fec=20261006, entres="HORMIGONES SA", su_referencia="77/2026", tiemod=46301.5
    )
    assert con == {
        "ide": None,
        "emp": 1,
        "tip": 14,
        "subtip": 0,
        "cod": None,
        "res": "HORMIGONES SA. (77/2026)",
        "fec": 20261006,
        "tex": None,
        "cee": 0,
        "est": 1,
        "fecbaj": 0,
        "tiemod": 46301.5,
        "ico": "",
        "delo": "",
        "del": "",
        "obr": "",
        "doc": "",
        "serie": 0,
        "hor": 0,
    }


def test_f009_r11_res_del_con_recortado_a_128() -> None:
    # F-015 R8: misma regla, sin plantilla.
    con = modulo.construir_con(
        emp=1, fec=20261006, entres="  " + "P" * 200, su_referencia="x", tiemod=0.0
    )
    assert con["res"] == "P" * 128
    con = modulo.construir_con(emp=1, fec=20261006, entres=None, su_referencia="", tiemod=0.0)
    assert con["res"] == ". ()"


# --- R21: dca ----------------------------------------------------------------------------------


def _dca_por_lista(**cambios) -> dict:
    """F-015 R1-R10: la `dca` por lista blanca, con el contrato, el `prv` y el
    respaldo (la `dca` del albaran anterior) de `f009_dobles`."""
    argumentos = {
        "contrato": ctr(),
        "proveedor": prv(),
        "pago_proveedor": None,
        "respaldo": dca_plantilla(),
        "fec": 20261006,
        "hor": 143005,
        "su_referencia": "77/2026",
        "obride": 5000,
        "ctride": 300,
        "almide": 70,
        "cenide": 80,
        "empide": 2425207,
        "totales": {"totbas": 21.0, "totiva": 4.41, "totdoc": 25.41},
        "cuo": Decimal(0),
        "referencia_externa": "ALB-123",
        **cambios,
    }
    return modulo.construir_dca(**argumentos)[0]


def test_f009_r21_dca_con_pago_y_efecto_del_respaldo_y_lo_del_albaran() -> None:
    """F-015: la `dca` ya no se clona del albaran anterior. El pago, el efecto y
    el banco salen de el (el contrato del doble no los trae, R3); lo demas, del
    albaran (R8) o fijo (R9: facturacion, divisa y estados a 0, `cpacue1` vacio)."""
    respaldo = dca_plantilla()
    dca = _dca_por_lista(respaldo=respaldo)
    assert {columna: dca[columna] for columna in (
        "ide", "fecdoc", "hor", "entref", "eioide", "entide", "entcod", "entres", "entcif",
        "ctride", "obride", "almide", "cenide", "empide", "pagide", "efeide", "impbru",
        "impnet", "totbas", "totiva", "totdoc", "tot", "totpag", "totbasdiv", "totivadiv",
        "totdocdiv", "impdes", "imprec", "estser", "estfac", "synckey", "bancue", "cpacue1",
    )} == {
        "ide": None,
        "fecdoc": 20261006,
        "hor": 143005,
        "entref": "77/2026",
        "eioide": 1,
        "entide": 77,
        "entcod": "P0077",
        "entres": "PROVEEDOR PRUEBA SL",
        "entcif": "B12345678",
        "ctride": 300,
        "obride": 5000,
        "almide": 70,
        "cenide": 80,
        "empide": 2425207,
        "pagide": 12,
        "efeide": 13,
        "impbru": 21.0,
        "impnet": 21.0,
        "totbas": 21.0,
        "totiva": 4.41,
        "totdoc": 25.41,
        "tot": 25.41,
        "totpag": 25.41,
        "totbasdiv": 0,
        "totivadiv": 0,
        "totdocdiv": 0,
        "impdes": 0,
        "imprec": 0,
        "estser": 0,
        "estfac": 0,
        "synckey": "ALB-123",
        "bancue": "ES12",  # se escribe (H16); la respuesta la quita
        "cpacue1": "",
    }
    assert respaldo["synckey"] == "ALB-viejo"


def test_f009_r21_dca_sin_contrato_ctride_0_y_entidad_del_respaldo() -> None:
    """F-015 R4: sin contrato, la identidad del respaldo por CIF."""
    respaldo = dca_plantilla(entcod="P0099", entres="VIEJA SA", entcif="B00000000")
    dca = _dca_por_lista(contrato=None, respaldo=respaldo, ctride=0)
    assert (dca["ctride"], dca["entide"], dca["entcod"], dca["entres"], dca["entcif"]) == (
        0, 77, "P0099", "VIEJA SA", "B00000000",
    )


def test_f009_r21_dca_lleva_exactamente_sus_columnas() -> None:
    """F-015 R1: ni una de mas ni de menos, sea cual sea la fila del respaldo."""
    assert tuple(_dca_por_lista()) == modulo.DCA_COLUMNAS
    assert tuple(_dca_por_lista(respaldo=None)) == modulo.DCA_COLUMNAS


# --- R12, R16, R17, H35: dcapro vinculada --------------------------------------------------------


def test_f009_r12_dcapro_vinculada_desde_la_base_y_su_ctrpro() -> None:
    """F-025 R10, R11: sobre la base fija (antes, la plantilla L8)."""
    fila = _vinculada(paride=5, prepma=9.75)
    esperado = {
        **modulo.base_dcapro(0),
        "ide": None,
        "docide": None,
        "pos": 64,
        "proide": 55,
        "can": 2.0,
        "pre": 10.5,
        "tar": 12.0,
        "dto": "10+2,5",
        "tot": 21.0,
        "res": "Hormigón HA-25",
        "tex": "texto del contrato",
        "ivaide": 3,
        "ivacuo": 4.41,
        "unimed": "m3",
        "almide": 70,
        "obride": 5000,
        "cenide": 80,
        "caaide": 90,
        "paride": 5,
        "docoritip": 44,
        "docoricod": "CTSU16/0206",
        "docoriide": 300,
        "linoriide": 9001,
        "canoriori": 100.0,
        "imporiori": 1050.0,
        "refent": "L1",
        "cod2": "PLAN-7",
        "dncide": 41,
        "dncproide": 42,
        "prepma": 9.75,
        **dict.fromkeys(_SEGUIMIENTO, 0),
    }
    assert fila == esperado


def test_f009_r12_h35_cod2_y_planificacion_del_ctrpro_nunca_de_la_plantilla() -> None:
    fila = _vinculada(ctrpro=_ctrpro(cod2=None, dncide=None, dncproide=None))
    assert (fila["cod2"], fila["dncide"], fila["dncproide"]) == ("", 0, 0)
    sin_columnas = {
        k: v for k, v in _ctrpro().items() if k not in ("cod2", "dncide", "dncproide")
    }
    fila = _vinculada(ctrpro=sin_columnas)
    assert (fila["cod2"], fila["dncide"], fila["dncproide"]) == ("", 0, 0)


def test_f009_r12_descripcion_y_unidad_pedidas_mandan_sobre_el_ctrpro() -> None:
    fila = _vinculada(descripcion="Hormigón de la línea", unidad="m3b")
    assert (fila["res"], fila["unimed"]) == ("Hormigón de la línea", "m3b")


def test_f009_r12_sin_unidad_en_el_ctrpro_queda_vacia() -> None:
    """F-025 R10: sin plantilla, la unidad que no traen ni la línea ni el
    `ctrpro` es el vacío de la base (antes, la de la plantilla)."""
    fila = _vinculada(ctrpro=_ctrpro(unimed=None, res=None, tex=None))
    assert (fila["unimed"], fila["res"], fila["tex"]) == ("", "", "")


def test_f009_r12_dos_lineas_al_mismo_ctrpro_no_se_suman() -> None:
    primera = _vinculada(indice=0, referencia_linea="L1", cantidad=2.0)
    segunda = _vinculada(indice=1, referencia_linea="L1b", cantidad=3.0)
    assert (primera["pos"], primera["can"], primera["refent"]) == (64, 2.0, "L1")
    assert (segunda["pos"], segunda["can"], segunda["refent"]) == (128, 3.0, "L1b")


def test_f009_r12_sin_plantilla_minimo_del_clasico() -> None:
    """Producto sin `dcapro` previa. F-025 R10: toda vinculada es ya «sin
    plantilla» (y sin `producto_sin_historico`, R12)."""
    fila = _vinculada()
    for columna in (
        "cueide",
        "natide",
        "envide",
        "reqcuo",
        "lintip",
        "taride",
        "cuoman",
    ):
        assert fila[columna] == 0
    assert fila["prepma"] == 0.0
    assert fila["proide"] == 55


def test_f009_r16_partida_distinta_del_ctrpro_se_escribe_la_pedida_sin_tocarlo() -> (
    None
):
    ctrpro = _ctrpro()
    fila = _vinculada(ctrpro=ctrpro, paride=6)
    assert fila["paride"] == 6
    assert ctrpro == _ctrpro()


def test_f009_r14_vinculada_sin_partida_es_paride_0_aunque_el_ctrpro_la_tenga() -> None:
    assert _vinculada(paride=0)["paride"] == 0


def test_f009_r17_vinculada_con_precio_del_contrato_toma_pre_tar_y_dto() -> None:
    fila = _vinculada(precio=10.50009)
    assert (fila["pre"], fila["tar"], fila["dto"]) == (10.5, 12.0, "10+2,5")
    # `tot` = round(cantidad·pre, 2) con el `pre` del contrato (opción C).
    assert fila["tot"] == 21.0


@pytest.mark.parametrize(
    "cantidad, precio, pre_contrato, del_contrato",
    [
        (25000.0, 1.0495, 1.0494, False),  # en tolerancia, pero 26.237,50 ≠ 26.235,00
        (
            100.0,
            1.0495,
            1.0494,
            False,
        ),  # 104,95 ≠ 104,94: δ = 0,0001 ya mueve el céntimo
        (100.0, 1.049402, 1.0494, True),  # 104,94 = 104,94
        (25000.0, 1.049402, 1.0494, False),  # misma δ, 26.235,05 ≠ 26.235,00
        (1.0, 1.0495, 1.0494, True),  # 1,05 = 1,05 (ROUND_HALF_UP)
        (2.0, 10.50009, 10.5, True),
        (-25000.0, 1.049402, 1.0494, False),  # devolución: igual con signo
        (-100.0, 1.049402, 1.0494, True),
        (1.0, 10.0002, 10.0, False),  # fuera de tolerancia aunque el céntimo cuadre
        (3.0, 10.0, 10.0, True),
    ],
)
def test_f009_r17_opcion_c_precio_del_contrato_si_tolerancia_e_importe_coinciden(
    cantidad: float, precio: float, pre_contrato: float, del_contrato: bool
) -> None:
    """Decisión del humano (opción C, `review_F-009_loteB_2.md`): el precio del
    `ctrpro` solo si |precio − pre| ≤ 0,0001 Y round(can·precio, 2) ==
    round(can·pre, 2); si no, vía de `precio_distinto_del_contrato`."""
    assert (
        modulo.usa_precio_del_contrato(cantidad, precio, pre_contrato) is del_contrato
    )


def test_f009_r17_opcion_c_vinculada_25000_uds_va_por_precio_distinto() -> None:
    fila = _vinculada(
        cantidad=25000.0, precio=1.0495, ctrpro=_ctrpro(pre=1.0494, tar=1.2, dto="5")
    )
    assert (fila["pre"], fila["tar"], fila["dto"]) == (1.0495, 1.0495, "")
    assert fila["tot"] == 26237.5  # el importe aprobado


def test_f009_r17_opcion_c_vinculada_100_uds_toma_el_precio_del_contrato() -> None:
    fila = _vinculada(
        cantidad=100.0, precio=1.049402, ctrpro=_ctrpro(pre=1.0494, tar=1.2, dto="5")
    )
    assert (fila["pre"], fila["tar"], fila["dto"]) == (1.0494, 1.2, "5")
    # `tot` = round(can·pre, 2) del `pre` escrito: fila coherente, y por la
    # condición igual al importe aprobado (104,9402 → 104,94).
    assert (fila["tot"], fila["ivacuo"]) == (104.94, 22.04)


def test_f009_r17_opcion_c_tot_siempre_con_el_pre_escrito() -> None:
    """Con la condición de la opción C, cantidad·pre y cantidad·precio redondean
    igual: el `tot` de la fila es el de su `pre`."""
    for cantidad, precio, pre in [(3.0, 10.00004, 10.0), (7.0, 33.333333, 33.3333)]:
        fila = _vinculada(cantidad=cantidad, precio=precio, ctrpro=_ctrpro(pre=pre))
        assert fila["tot"] == float(
            modulo.redondear_euros(Decimal(repr(cantidad)) * Decimal(repr(fila["pre"])))
        )


def test_f009_r17_vinculada_con_otro_precio_tar_es_el_precio_y_sin_dto() -> None:
    fila = _vinculada(precio=11.0)
    assert (fila["pre"], fila["tar"], fila["dto"], fila["tot"], fila["ivacuo"]) == (
        11.0,
        11.0,
        "",
        22.0,
        4.62,
    )


def test_f009_r17_vinculada_sin_tar_ni_dto_en_el_ctrpro() -> None:
    fila = _vinculada(ctrpro=_ctrpro(tar=None, dto=None))
    assert (fila["pre"], fila["tar"], fila["dto"]) == (10.5, 10.5, "")


def test_f009_r17_importes_de_la_linea_con_redondeo_comercial() -> None:
    fila = _sin_vincular(cantidad=1.0, precio=2.675, iva=0.21)
    assert (fila["tot"], fila["ivacuo"]) == (2.68, 0.56)
    assert isinstance(fila["tot"], float)


# --- R13, R13b, R15, H11, H35: dcapro sin vincular ----------------------------------------------


def test_f009_r13_dcapro_sin_vincular_con_reseteo() -> None:
    """F-025 R10, R13: sobre la base fija (antes, la plantilla L8b/L8)."""
    fila = _sin_vincular(paride=33, prepma=4.5)
    esperado = {
        **modulo.base_dcapro(1),
        "ide": None,
        "docide": None,
        "pos": 128,
        "proide": 66,
        "can": 3.0,
        "pre": 2.675,
        "tar": 2.675,
        "dto": "",
        "tot": 8.03,
        "ivacuo": 1.69,
        "res": "Arena de río",
        "unimed": "m3",
        "ivaide": 3,
        "natide": 501,
        "cueide": 601,
        "caaide": 701,
        "obride": 5000,
        "almide": 70,
        "cenide": 80,
        "paride": 33,
        "refent": "L2",
        "prepma": 4.5,
        "docoritip": 0,
        "docoricod": "",
        "docoriide": 0,
        "linoriide": 0,
        "canoriori": 0,
        "imporiori": 0,
        **dict.fromkeys(_SEGUIMIENTO, 0),
        **_RESETEO,
    }
    assert fila == esperado


def test_f009_r13b_naturaleza_y_cuenta_del_mapeo_nunca_de_la_plantilla() -> None:
    fila = _sin_vincular(natide=502, cueide=602)
    assert (fila["natide"], fila["cueide"]) == (502, 602)


def test_f009_r13_iva_de_su_plantilla_y_sin_plantilla_a_0() -> None:
    """F-025: el `ivaide` de la plantilla lo pasa el caso de uso (R9)."""
    assert _sin_vincular(ivaide=4)["ivaide"] == 4
    fila = _sin_vincular(ivaide=0, iva=0.0)
    assert (fila["ivaide"], fila["ivacuo"]) == (0, 0.0)
    for columna, valor in _RESETEO.items():
        assert fila[columna] == valor, columna
    assert fila["refent"] == "L2"


def test_f009_r13_sin_unidad_queda_vacia() -> None:
    assert _sin_vincular(unidad=None)["unimed"] == ""


def test_f009_r15_almacen_centro_y_analitica_los_resueltos() -> None:
    fila = _sin_vincular(almide=71, cenide=81, caaide=702)
    assert (fila["almide"], fila["cenide"], fila["caaide"]) == (71, 81, 702)
    fila = _vinculada(almide=71, cenide=81)
    assert (fila["almide"], fila["cenide"], fila["caaide"]) == (71, 81, 90)


def test_f009_r14_sin_vincular_sin_partida_paride_0() -> None:
    assert _sin_vincular(paride=0)["paride"] == 0


def test_f009_r13_las_entradas_no_se_tocan() -> None:
    """F-025: ya no hay plantilla que copiar; el `ctrpro` sigue sin tocarse y
    cada fila es nueva."""
    ctrpro = _ctrpro()
    primera, segunda = _vinculada(ctrpro=ctrpro), _vinculada(ctrpro=ctrpro)
    assert ctrpro == _ctrpro()
    assert primera == segunda and primera is not segunda
    assert _sin_vincular() is not _sin_vincular()


# --- R12, R18: ctrprodes --------------------------------------------------------------------------


def test_f009_r12_ctrprodes_una_por_vinculada_con_signo() -> None:
    assert modulo.construir_ctrprodes(ctrpro_ide=9001, cantidad=-2.5) == {
        "ide": None,
        "docproide": 9001,
        "can": -2.5,
        "docdestip": 14,
        "docdescod": None,
        "docdeside": None,
        "lindeside": None,
        "ctrproactide": 0,
    }


# --- R19, R18, R21, R22: mov --------------------------------------------------------------------


def _sellos():
    return modulo.SellosAlbaran(
        fec=20260930,
        hor=143005,
        fec_alta=20261006,
        fechor=20261006.143005,
        prefijo="AC26/",
        tiemod=46301.5,  # F-015 R8: solo lo usa `con`
    )


def test_f009_r19_mov_fechado_en_el_alta_con_prepma_de_partida() -> None:
    balance = modulo.siguiente_balance((10.0, 2.0), 5.0, 3.0)
    assert modulo.construir_mov(
        emp=1,
        entide=77,
        almide=70,
        proide=55,
        cantidad=5.0,
        pre=3.0,
        balance=balance,
        sellos=_sellos(),
    ) == {
        "ide": None,
        "emp": 1,
        "docide": None,
        "linide": None,
        "tip": 1,
        "oritip": 5,
        "oriide": 77,
        "destip": 2,
        "deside": 70,
        "proide": 55,
        "doctip": 14,
        "fec": 20261006,
        "hor": 143005,
        "fecdoc": 0,
        "canent": 5.0,
        "cansal": 0.0,
        "pre": 3.0,
        "prc": 3.0,
        "prepma": 2.0,
        "nueusa": 0,
        "almide": 70,
        "almcan": 15.0,
        "almpma": balance.almpma,
        "fecblo": 0,
        "fechor": 20261006.143005,
    }


def test_f009_r18_mov_de_devolucion_es_entrada_negativa() -> None:
    balance = modulo.siguiente_balance((10.0, 2.0), -4.0, 3.0)
    mov = modulo.construir_mov(
        emp=1,
        entide=77,
        almide=70,
        proide=55,
        cantidad=-4.0,
        pre=3.0,
        balance=balance,
        sellos=_sellos(),
    )
    assert (mov["tip"], mov["oritip"], mov["destip"], mov["canent"], mov["cansal"]) == (
        1,
        5,
        2,
        -4.0,
        0.0,
    )
    assert (mov["almcan"], mov["almpma"], mov["prepma"]) == (6.0, (20 - 12) / 6, 2.0)


# --- R22: log de alta ------------------------------------------------------------------------------


def test_f009_r22_log_de_alta_con_est_1_y_ori_0() -> None:
    assert modulo.construir_log(
        emp=1, usu="prueba", res="HORMIGONES SA. (77)", sellos=_sellos()
    ) == {
        "ide": None,
        "emp": 1,
        "ori": 0,
        "ope": 1,
        "fec": 20261006,
        "hor": 143005,
        "usu": "prueba",
        "tab": "con",
        "tip": 14,
        "cod": None,
        "res": "HORMIGONES SA. (77)",
        "tex": None,
        "est": 1,
        "err": None,
    }


# --- R25: numeración reentrante y filas que se insertan tal cual ------------------------------------


def _filas():
    con = {"ide": None, "emp": 1, "tip": 14, "cod": None}
    dca = {"ide": None, "synckey": "ALB-1"}
    dcapro = [{"ide": None, "docide": None, "pos": 64 * (i + 1)} for i in range(3)]
    ctrprodes = [
        (0, modulo.construir_ctrprodes(ctrpro_ide=9001, cantidad=2.0)),
        (2, modulo.construir_ctrprodes(ctrpro_ide=9002, cantidad=1.0)),
    ]
    balance = modulo.siguiente_balance(None, 1.0, 1.0)
    mov = [
        (
            1,
            modulo.construir_mov(
                emp=1,
                entide=77,
                almide=70,
                proide=55,
                cantidad=1.0,
                pre=1.0,
                balance=balance,
                sellos=_sellos(),
            ),
        ),
        (
            2,
            modulo.construir_mov(
                emp=1,
                entide=77,
                almide=70,
                proide=56,
                cantidad=1.0,
                pre=1.0,
                balance=balance,
                sellos=_sellos(),
            ),
        ),
    ]
    log = modulo.construir_log(emp=1, usu="prueba", res="r", sellos=_sellos())
    return modulo.FilasAlbaran(
        con=con, dca=dca, dcapro=dcapro, ctrprodes=ctrprodes, mov=mov, log=log
    )


def test_f009_r25_numerar_enlaza_cada_fila_con_su_linea() -> None:
    filas = _filas()
    numeradas = modulo.numerar(
        filas,
        cod="AC26/15953",
        ide_con=100,
        ide_dcapro=500,
        ide_ctrprodes=800,
        ide_mov=900,
        ide_log=1000,
    )
    assert (numeradas.con["ide"], numeradas.con["cod"], numeradas.dca["ide"]) == (
        100,
        "AC26/15953",
        100,
    )
    assert [(f["ide"], f["docide"]) for f in numeradas.dcapro] == [
        (500, 100),
        (501, 100),
        (502, 100),
    ]
    assert [
        (i, f["ide"], f["docdeside"], f["lindeside"], f["docdescod"])
        for i, f in numeradas.ctrprodes
    ] == [(0, 800, 100, 500, "AC26/15953"), (2, 801, 100, 502, "AC26/15953")]
    assert [(i, f["ide"], f["docide"], f["linide"]) for i, f in numeradas.mov] == [
        (1, 900, 100, 501),
        (2, 901, 100, 502),
    ]
    assert (numeradas.log["ide"], numeradas.log["cod"]) == (1000, "AC26/15953")


def test_f009_r25_numerar_es_reentrante() -> None:
    """Cada intento de la transacción numera sobre las filas limpias (R27)."""
    filas = _filas()
    primera = modulo.numerar(
        filas,
        cod="AC26/1",
        ide_con=1,
        ide_dcapro=1,
        ide_ctrprodes=1,
        ide_mov=1,
        ide_log=1,
    )
    assert filas == _filas()
    segunda = modulo.numerar(
        filas,
        cod="AC26/2",
        ide_con=2,
        ide_dcapro=5,
        ide_ctrprodes=6,
        ide_mov=7,
        ide_log=9,
    )
    assert filas == _filas()
    assert (primera.con["cod"], segunda.con["cod"]) == ("AC26/1", "AC26/2")
    assert [f["ide"] for f in segunda.dcapro] == [5, 6, 7]
    assert [f["lindeside"] for _, f in segunda.ctrprodes] == [5, 7]


def test_f009_r25_sin_ctrprodes_ni_mov_no_hace_falta_reservar() -> None:
    filas = dataclasses.replace(_filas(), ctrprodes=[], mov=[])
    numeradas = modulo.numerar(
        filas,
        cod="AC26/1",
        ide_con=1,
        ide_dcapro=10,
        ide_ctrprodes=None,
        ide_mov=None,
        ide_log=3,
    )
    assert (numeradas.ctrprodes, numeradas.mov) == ([], [])
    with pytest.raises(ValueError, match="ide_ctrprodes"):
        modulo.numerar(
            _filas(),
            cod="AC26/1",
            ide_con=1,
            ide_dcapro=10,
            ide_ctrprodes=None,
            ide_mov=5,
            ide_log=3,
        )
    with pytest.raises(ValueError, match="ide_mov"):
        modulo.numerar(
            _filas(),
            cod="AC26/1",
            ide_con=1,
            ide_dcapro=10,
            ide_ctrprodes=5,
            ide_mov=None,
            ide_log=3,
        )


def test_f009_r25_las_filas_numeradas_se_insertan_tal_cual(
    sentencias: AlbaranCompraStatements,
) -> None:
    # F-015 R1: `con` y `dca` con sus columnas fijas, como las construye el alta.
    filas = dataclasses.replace(
        _filas(),
        con=modulo.construir_con(emp=1, fec=1, entres="X", su_referencia="", tiemod=0.0),
        dca=_dca_por_lista(referencia_externa="ALB-1"),
    )
    numeradas = modulo.numerar(
        filas,
        cod="AC26/1",
        ide_con=1,
        ide_dcapro=10,
        ide_ctrprodes=20,
        ide_mov=30,
        ide_log=40,
    )
    for _, fila in numeradas.ctrprodes:
        sentencias.insertar_ctrprodes(fila)
    for _, fila in numeradas.mov:
        sentencias.insertar_mov(fila)
    sentencias.insertar_log(numeradas.log)
    sentencias.insertar_con(numeradas.con)
    sentencias.insertar_dca(numeradas.dca)
    for fila in numeradas.dcapro:
        sentencias.insertar_dcapro(fila)


def test_f009_r23_filas_como_diccionario_para_la_respuesta() -> None:
    numeradas = modulo.numerar(
        _filas(),
        cod="AC26/1",
        ide_con=1,
        ide_dcapro=10,
        ide_ctrprodes=20,
        ide_mov=30,
        ide_log=40,
    )
    volcado = numeradas.como_dict()
    assert set(volcado) == {"con", "dca", "dcapro", "ctrprodes", "mov", "dcarec", "log"}  # F-015 R17
    assert volcado["ctrprodes"] == [fila for _, fila in numeradas.ctrprodes]
    assert volcado["mov"] == [fila for _, fila in numeradas.mov]
    assert volcado["dcapro"] == numeradas.dcapro
    assert (volcado["con"], volcado["dca"], volcado["log"]) == (
        numeradas.con,
        numeradas.dca,
        numeradas.log,
    )
