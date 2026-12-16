# tests/test_f013_rutas.py
"""
F-013 · `QueryTimeoutError` (R11, R13) y la respuesta de `sql/read` cuando la
consulta agota su tope (R5, R12, R14-R16).

Sin red y sin base: la ruta se llama con `build_dependencies` doblado (patron de
`tests/test_f012_rutas.py`) y R16 usa el repositorio doble de F-026.
"""
from __future__ import annotations

import json
import logging
from types import SimpleNamespace
from typing import Any

import azure.functions as func
import pytest
from test_f009_route import CasoDoble, RepositorioIntocable

import function_app
from application.use_cases.execute_sql_query_use_case import ExecuteSqlQueryUseCase
from application.use_cases.update_planificacion_use_case import (
    UpdatePlanificacionUseCase,
)
from config.settings import Settings
from domain.models import sql_models
from domain.models.planificacion_models import PlanificacionRequest
from domain.models.sql_models import QueryTimeoutError
from tests.f026_dobles import AHORA, Ajustes, Repositorio, peticion

#: Limites de validacion de la instancia `dev`: MAX_QUERY_TIMEOUT_SECONDS = 230.
_LIMITES = SimpleNamespace(
    default_max_rows=1000, max_allowed_rows=1000,
    default_query_timeout_seconds=30, max_query_timeout_seconds=230,
)

_SQL = "SELECT secreto_columna FROM tabla_secreta WHERE clave = ?"
_PARAMETRO = "valor-secreto-del-parametro"
_CUERPO = {"database": "ruesma", "sql": _SQL, "parameters": [_PARAMETRO], "timeout_seconds": 45}

# =====================================================================================
# R11 y R13: la excepcion de dominio
# =====================================================================================


def test_f013_r11_no_es_un_value_error_y_guarda_el_tope() -> None:
    error = QueryTimeoutError(45)
    assert isinstance(error, Exception)
    assert not isinstance(error, ValueError)
    assert error.timeout_seconds == 45
    assert type(error.timeout_seconds) is int


@pytest.mark.parametrize("tope", [1, 30, 200])
def test_f013_r13_el_mensaje_explica_que_paso_y_que_hacer(tope: int) -> None:
    mensaje = str(QueryTimeoutError(tope))
    assert mensaje == (
        f"La consulta supero el tope de {tope} s y el servidor la cancelo; no se devuelve ninguna fila. "
        "Acotala (filtros, TOP, agregacion en SQL) o pagina con OFFSET/FETCH."
    )


# =====================================================================================
# Ruta sql/read: dobles
# =====================================================================================


class RepositorioDeLectura:
    """Repositorio doble: devuelve filas o lanza; graba las peticiones."""

    def __init__(self, *, filas: list[tuple[Any, ...]] | None = None, lanza: BaseException | None = None,
                 truncado: bool = False) -> None:
        self.peticiones: list[Any] = []
        self._filas = filas if filas is not None else [(1, "x"), (2, None)]
        self._lanza = lanza
        self._truncado = truncado

    def execute_read_query(self, request: Any) -> tuple[list[str], list[tuple[Any, ...]], bool]:
        self.peticiones.append(request)
        if self._lanza is not None:
            raise self._lanza
        return ["a", "b"], list(self._filas), self._truncado


def _settings_reales() -> Settings:
    return Settings(
        _env_file=None,
        SQL_DRIVER="ODBC Driver 18 for SQL Server", SQL_SERVER_HOST="servidor.de.mentira",
        SQL_SERVER_PORT=1433, SQL_SERVER_USERNAME="usuario_de_mentira",
        SQL_SERVER_PASSWORD="no-es-una-credencial",
        ALLOWED_DATABASES=["ruesma"], ALLOWED_QUERY_PREFIXES=["SELECT", "WITH"],
        # El guardia de sql/read tambien mira el maximo: el de la instancia `dev`.
        MAX_QUERY_TIMEOUT_SECONDS=230,
    )


def _montar(monkeypatch: pytest.MonkeyPatch, caso: Any) -> None:
    tupla = (SimpleNamespace(), RepositorioIntocable(), caso, *[CasoDoble() for _ in range(5)])
    monkeypatch.setattr(function_app, "build_dependencies", lambda: tupla)
    monkeypatch.setattr(sql_models, "get_settings", lambda: _LIMITES)


def _con_repositorio(monkeypatch: pytest.MonkeyPatch, repo: RepositorioDeLectura) -> None:
    """La ruta con el caso de uso REAL sobre un repositorio doble."""
    _montar(monkeypatch, ExecuteSqlQueryUseCase(repo, _settings_reales()))  # type: ignore[arg-type]


def llamar(cuerpo: Any) -> tuple[int, dict[str, Any]]:
    ruta = function_app.sql_read._function.get_user_function()
    respuesta = ruta(func.HttpRequest(
        method="POST", url="/api/sql/read", body=json.dumps(cuerpo).encode(),
        headers={"Content-Type": "application/json"},
    ))
    return respuesta.status_code, json.loads(respuesta.get_body().decode("utf-8"))


# =====================================================================================
# R12 y R13: 504 con details exacto y sin filas
# =====================================================================================


@pytest.mark.parametrize("tope", [1, 45, 200])
def test_f013_r12_el_tope_agotado_responde_504_sin_filas(monkeypatch: pytest.MonkeyPatch, tope: int) -> None:
    _con_repositorio(monkeypatch, RepositorioDeLectura(lanza=QueryTimeoutError(tope)))
    estado, cuerpo = llamar(_CUERPO)
    assert estado == 504
    assert cuerpo == {
        "ok": False,
        "error": str(QueryTimeoutError(tope)),
        "details": {"type": "QueryTimeoutError", "timeout_seconds": tope},
    }


def test_f013_r13_el_504_no_repite_el_sql_ni_los_parametros(monkeypatch: pytest.MonkeyPatch) -> None:
    _con_repositorio(monkeypatch, RepositorioDeLectura(lanza=QueryTimeoutError(45)))
    _estado, cuerpo = llamar(_CUERPO)
    texto = json.dumps(cuerpo)
    assert "secreto" not in texto and _PARAMETRO not in texto


def test_f013_r12_el_504_no_es_el_400_del_value_error_ni_el_500(monkeypatch: pytest.MonkeyPatch) -> None:
    """Con el caso de uso doble lanzando: la ruta lo distingue de ValueError y Exception."""
    _montar(monkeypatch, CasoDoble(lanza=QueryTimeoutError(30)))
    estado, cuerpo = llamar(_CUERPO)
    assert (estado, cuerpo["details"]["type"]) == (504, "QueryTimeoutError")


# =====================================================================================
# R14: warning con base y tope, sin SQL ni parametros
# =====================================================================================


def test_f013_r14_traza_un_warning_sin_sql_ni_parametros(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    _con_repositorio(monkeypatch, RepositorioDeLectura(lanza=QueryTimeoutError(45)))
    with caplog.at_level(logging.DEBUG):
        llamar(_CUERPO)
    registros = [r for r in caplog.records if "QueryTimeoutError" in r.getMessage()]
    assert len(registros) == 1
    registro = registros[0]
    assert registro.levelno == logging.WARNING
    assert registro.exc_info is None
    mensaje = registro.getMessage()
    assert "base=ruesma" in mensaje and "tope=45 s" in mensaje
    todo = "\n".join(r.getMessage() for r in caplog.records)
    assert "secreto" not in todo and _PARAMETRO not in todo


# =====================================================================================
# R5: la validacion de timeout_seconds no cambia
# =====================================================================================


def test_f013_r5_230_con_maximo_230_se_acepta(monkeypatch: pytest.MonkeyPatch) -> None:
    """Caracterizacion: ya pasaba antes de F-013 (el recorte vive en el adaptador)."""
    repo = RepositorioDeLectura()
    _con_repositorio(monkeypatch, repo)
    estado, _cuerpo = llamar({**_CUERPO, "timeout_seconds": 230})
    assert estado == 200
    assert repo.peticiones[0].timeout_seconds == 230


def test_f013_r5_231_da_el_400_de_hoy(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = RepositorioDeLectura()
    _con_repositorio(monkeypatch, repo)
    estado, cuerpo = llamar({**_CUERPO, "timeout_seconds": 231})
    assert estado == 400
    assert cuerpo["error"] == "Solicitud invalida."
    assert cuerpo["details"]["type"] == "ValidationError"
    [error] = cuerpo["details"]["validation"]
    assert error["loc"] == ["timeout_seconds"]
    assert error["type"] == "less_than_equal"
    assert error["ctx"]["le"] == 230
    assert repo.peticiones == []


# =====================================================================================
# R15: el exito, identico
# =====================================================================================


@pytest.mark.parametrize("truncado", [False, True])
def test_f013_r15_el_exito_trae_las_mismas_claves(monkeypatch: pytest.MonkeyPatch, truncado: bool) -> None:
    """Caracterizacion: el cuerpo de exito es el de siempre."""
    _con_repositorio(monkeypatch, RepositorioDeLectura(truncado=truncado))
    estado, cuerpo = llamar(_CUERPO)
    assert estado == 200
    assert cuerpo == {
        "ok": True, "database": "ruesma", "columns": ["a", "b"],
        "rows": [[1, "x"], [2, None]], "row_count": 2, "truncated": truncado,
    }


def test_f013_r15_el_caso_de_uso_no_captura_el_tope(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = RepositorioDeLectura(lanza=QueryTimeoutError(45))
    monkeypatch.setattr(sql_models, "get_settings", lambda: _LIMITES)
    caso = ExecuteSqlQueryUseCase(repo, _settings_reales())  # type: ignore[arg-type]
    with pytest.raises(QueryTimeoutError):
        caso.run(sql_models.SqlReadRequest.model_validate(_CUERPO))


# =====================================================================================
# R16: los endpoints de dominio no cambian de contrato
# =====================================================================================


class _RepositorioQueFalla(Repositorio):
    def __init__(self, error: BaseException) -> None:
        super().__init__()
        self.error = error

    def execute_read_query(self, request: Any) -> tuple[list[str], list[tuple[Any, ...]], bool]:
        raise self.error


@pytest.mark.parametrize("error", [QueryTimeoutError(200), RuntimeError("fallo de lectura")],
                         ids=["QueryTimeoutError", "RuntimeError"])
def test_f013_r16_planificacion_relanza_el_tope_como_cualquier_error_de_lectura(
    error: BaseException,
) -> None:
    caso = UpdatePlanificacionUseCase(
        _RepositorioQueFalla(error), Ajustes(), ahora_utc=lambda: AHORA, reloj=lambda: 1.0
    )
    with pytest.raises(type(error)) as capturado:
        caso.run(PlanificacionRequest.model_validate(peticion(cabecera={"inicio": {"modo": "mover", "mes": 202606}})))
    assert capturado.value is error
