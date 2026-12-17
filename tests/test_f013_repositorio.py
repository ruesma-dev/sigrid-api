# tests/test_f013_repositorio.py
"""
F-013 · R1-R3 y R7-R10: `SqlServerRepository.execute_read_query` fija el plazo
de la CONSULTA (`connection.timeout`) antes de crear el cursor y traduce su
vencimiento (SQLSTATE `HYT00`/`HYT01`) a `QueryTimeoutError`.

pyodbc copia `Connection.timeout` al cursor solo al crearlo (`Cursor_New`,
5.2.0): por eso el orden importa y se comprueba. `pyodbc.connect` se sustituye
por un doble (patron de `tests/test_f011_repositorio.py`) que devuelve una
conexion de mentira que graba lo que se le hace: ni red ni base de datos.
"""
from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pyodbc
import pytest

from domain.models.sql_models import QueryTimeoutError, SqlReadRequest
from infrastructure.repositories import sql_server_repository as adaptador

_DEFECTO = 37
_TECHO = 230


def _ajustes(techo: int = _TECHO) -> SimpleNamespace:
    return SimpleNamespace(
        sql_driver="ODBC Driver 18 for SQL Server",
        sql_server_host="servidor.falso",
        sql_server_port=1433,
        sql_server_username="lector",
        sql_server_password="no-es-una-clave",
        default_query_timeout_seconds=_DEFECTO,
        query_timeout_ceiling_seconds=techo,
        default_max_rows=10,
    )


class CursorFalso:
    def __init__(self, conexion: ConexionFalsa) -> None:
        self._conexion = conexion
        self.description = [("a",), ("b",)]

    def execute(self, sql: str, *parametros: Any) -> None:
        self._conexion.eventos.append(("execute", sql, parametros))
        if self._conexion.falla_en == "execute":
            raise self._conexion.error

    def fetchmany(self, cuantas: int) -> list[tuple[Any, ...]]:
        self._conexion.eventos.append(("fetchmany", cuantas))
        if self._conexion.falla_en == "fetchmany":
            raise self._conexion.error
        return list(self._conexion.filas)


class ConexionFalsa:
    def __init__(self, *, falla_en: str | None = None, error: BaseException | None = None,
                 filas: list[tuple[Any, ...]] | None = None) -> None:
        self.eventos: list[Any] = []
        self.falla_en = falla_en
        self.error = error
        self.filas = filas if filas is not None else [(1, "x"), (2, "y")]
        self.cerrada = False
        self._timeout = 0

    @property
    def timeout(self) -> int:
        return self._timeout

    @timeout.setter
    def timeout(self, valor: int) -> None:
        self.eventos.append(("timeout", valor))
        self._timeout = valor

    def cursor(self) -> CursorFalso:
        self.eventos.append(("cursor", self._timeout))
        return CursorFalso(self)

    def close(self) -> None:
        self.cerrada = True


class Doble:
    """Sustituye a `pyodbc.connect`: graba sus argumentos y da la conexion."""

    def __init__(self, conexion: ConexionFalsa | None = None, *, lanza: BaseException | None = None) -> None:
        self.conexion = conexion or ConexionFalsa()
        self.lanza = lanza
        self.llamadas: list[dict[str, Any]] = []

    def __call__(self, cadena: str, **kwargs: Any) -> ConexionFalsa:
        self.llamadas.append(kwargs)
        if self.lanza is not None:
            raise self.lanza
        return self.conexion


def _peticion(timeout_seconds: int | None, max_rows: int | None = 5) -> SqlReadRequest:
    # model_construct: como las lecturas internas de los endpoints de dominio, y
    # para no depender de get_settings() en la validacion.
    return SqlReadRequest.model_construct(
        database="ruesma", sql="SELECT a, b FROM t WHERE c = ?", parameters=[7],
        max_rows=max_rows, timeout_seconds=timeout_seconds,
    )


def _leer(monkeypatch: pytest.MonkeyPatch, doble: Doble, timeout_seconds: int | None,
          techo: int = _TECHO, max_rows: int | None = 5) -> Any:
    monkeypatch.setattr(adaptador.pyodbc, "connect", doble)
    repo = adaptador.SqlServerRepository(_ajustes(techo))
    return repo.execute_read_query(_peticion(timeout_seconds, max_rows))


# =====================================================================================
# R1: el tope se fija ANTES de crear el cursor
# =====================================================================================


def test_f013_r1_el_tope_se_fija_antes_del_cursor(monkeypatch: pytest.MonkeyPatch) -> None:
    doble = Doble()
    _leer(monkeypatch, doble, 45)
    eventos = doble.conexion.eventos
    assert eventos[0] == ("timeout", 45)
    assert eventos[1] == ("cursor", 45)
    assert [e[0] for e in eventos] == ["timeout", "cursor", "execute", "fetchmany"]


# =====================================================================================
# R2: tope = min(timeout_seconds, techo); sin timeout_seconds, el techo
# =====================================================================================


@pytest.mark.parametrize(
    ("pedido", "techo", "tope"),
    [
        (45, 230, 45),
        (229, 230, 229),
        (230, 230, 230),
        (230, 200, 200),
        (201, 200, 200),
        (5, 3, 3),
        (None, 230, 230),
        (None, 150, 150),
    ],
)
def test_f013_r2_el_tope_es_el_menor_de_lo_pedido_y_el_techo(
    monkeypatch: pytest.MonkeyPatch, pedido: int | None, techo: int, tope: int
) -> None:
    doble = Doble()
    _leer(monkeypatch, doble, pedido, techo=techo)
    assert doble.conexion.timeout == tope
    assert doble.conexion.eventos[1] == ("cursor", tope)


# =====================================================================================
# R3: el plazo de login no cambia
# =====================================================================================


@pytest.mark.parametrize(("pedido", "login"), [(45, 45), (230, 230), (None, _DEFECTO)])
def test_f013_r3_el_login_recibe_lo_mismo_que_hoy(
    monkeypatch: pytest.MonkeyPatch, pedido: int | None, login: int
) -> None:
    doble = Doble()
    _leer(monkeypatch, doble, pedido)
    assert doble.llamadas == [{"timeout": login, "autocommit": True}]


# =====================================================================================
# R7 y R8: HYT00/HYT01 en execute o fetchmany -> QueryTimeoutError, sin filas,
# y la conexion se cierra igual
# =====================================================================================


@pytest.mark.parametrize("sqlstate", ["HYT00", "HYT01"])
@pytest.mark.parametrize("donde", ["execute", "fetchmany"])
@pytest.mark.parametrize(("pedido", "tope"), [(45, 45), (230, _TECHO), (None, _TECHO)])
def test_f013_r7_r8_el_vencimiento_del_tope_es_query_timeout_error(
    monkeypatch: pytest.MonkeyPatch, sqlstate: str, donde: str, pedido: int | None, tope: int
) -> None:
    original = pyodbc.OperationalError(sqlstate, f"[{sqlstate}] Query timeout expired (0) (SQLExecDirectW)")
    doble = Doble(ConexionFalsa(falla_en=donde, error=original))
    with pytest.raises(QueryTimeoutError) as error:
        _leer(monkeypatch, doble, pedido)
    assert error.value.timeout_seconds == tope
    assert error.value.__cause__ is original
    assert doble.conexion.cerrada is True


def test_f013_r7_un_pyodbc_error_generico_con_hyt00_tambien_se_traduce(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    doble = Doble(ConexionFalsa(falla_en="execute", error=pyodbc.Error("HYT00", "Query timeout expired")))
    with pytest.raises(QueryTimeoutError):
        _leer(monkeypatch, doble, 10)


# =====================================================================================
# R9: cualquier otro SQLSTATE se propaga sin convertir
# =====================================================================================


@pytest.mark.parametrize(
    "original",
    [
        pyodbc.ProgrammingError("42S02", "[42S02] Invalid object name 't'. (208)"),
        pyodbc.Error("40001", "[40001] Transaction was deadlocked ... chosen as the deadlock victim. (1205)"),
        pyodbc.OperationalError("08S01", "[08S01] Communication link failure"),
        pyodbc.Error(),
        pyodbc.Error("hyt00", "minusculas: no es el SQLSTATE"),
    ],
    ids=["42S02", "1205", "08S01", "sin-args", "minusculas"],
)
@pytest.mark.parametrize("donde", ["execute", "fetchmany"])
def test_f013_r9_otro_error_se_propaga_sin_convertir(
    monkeypatch: pytest.MonkeyPatch, original: pyodbc.Error, donde: str
) -> None:
    doble = Doble(ConexionFalsa(falla_en=donde, error=original))
    with pytest.raises(pyodbc.Error) as error:
        _leer(monkeypatch, doble, 45)
    assert error.value is original
    assert doble.conexion.cerrada is True


# =====================================================================================
# R10: el HYT00 del login no es un QueryTimeoutError
# =====================================================================================


def test_f013_r10_el_plazo_de_login_vencido_no_se_convierte(monkeypatch: pytest.MonkeyPatch) -> None:
    original = pyodbc.OperationalError("HYT00", "[HYT00] Login timeout expired (0) (SQLDriverConnect)")
    doble = Doble(lanza=original)
    with pytest.raises(pyodbc.OperationalError) as error:
        _leer(monkeypatch, doble, 45)
    assert error.value is original
    assert not isinstance(error.value, QueryTimeoutError)


# =====================================================================================
# Camino normal sin cambios (R15 en el adaptador)
# =====================================================================================


def test_f013_r15_el_exito_devuelve_lo_de_siempre(monkeypatch: pytest.MonkeyPatch) -> None:
    doble = Doble(ConexionFalsa(filas=[(1, "x"), (2, "y"), (3, "z")]))
    columnas, filas, truncado = _leer(monkeypatch, doble, 45, max_rows=2)
    assert columnas == ["a", "b"]
    assert filas == [(1, "x"), (2, "y")]
    assert truncado is True
    assert ("execute", "SELECT a, b FROM t WHERE c = ?", (7,)) in doble.conexion.eventos
    assert ("fetchmany", 3) in doble.conexion.eventos
    assert doble.conexion.cerrada is True


# =====================================================================================
# R6: sin `timeout_seconds`, la consulta tiene 30 s de tope (cadena completa)
# =====================================================================================


def test_f013_r6_sin_timeout_la_peticion_rellena_30_y_la_consulta_lo_lleva(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Recorre la cadena real de R6 (CR1 de la revision): `SqlReadRequest` valida la
    # peticion de `sql/read` sin `timeout_seconds` y rellena el defecto (30), y el
    # adaptador lo aplica como tope de la consulta (min(30, 230)), al cursor y al login.
    from domain.models import sql_models

    ajustes = _ajustes()
    ajustes.default_query_timeout_seconds = 30
    ajustes.max_query_timeout_seconds = 230
    ajustes.max_allowed_rows = 500000
    monkeypatch.setattr(sql_models, "get_settings", lambda: ajustes)
    peticion = SqlReadRequest.model_validate({"database": "ruesma", "sql": "SELECT 1"})

    doble = Doble()
    monkeypatch.setattr(adaptador.pyodbc, "connect", doble)
    adaptador.SqlServerRepository(ajustes).execute_read_query(peticion)

    assert doble.conexion.timeout == 30
    assert doble.conexion.eventos[1] == ("cursor", 30)
    assert doble.llamadas == [{"timeout": 30, "autocommit": True}]
    assert peticion.timeout_seconds == 30
