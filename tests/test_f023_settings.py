# tests/test_f023_settings.py
"""
F-023 T1 · los cuatro ajustes de `sigrid/presupuesto` (R4, R7, R34, R40): llave
cerrada por defecto, tope de nodos 10.000 (D11), tope de filas al confirmar
2.000 y presupuesto de 120 s (D24, hasta medir en T23).

Sin red ni base: antes de cada test se borra del entorno toda clave que
`Settings` reconozca y se construye con `_env_file=None` (como F-026).
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from config.settings import Settings

_RAIZ = Path(__file__).resolve().parents[1]

_MINIMO = {
    "SQL_DRIVER": "ODBC Driver 18 for SQL Server",
    "SQL_SERVER_HOST": "servidor.de.mentira",
    "SQL_SERVER_PORT": 1433,
    "SQL_SERVER_USERNAME": "usuario_de_mentira",
    "SQL_SERVER_PASSWORD": "no-es-una-credencial",
}

_CLAVES_NUEVAS = (
    "SIGRID_PRESUPUESTO_WRITE_ENABLED",
    "SIGRID_PRESUPUESTO_MAX_NODOS",
    "SIGRID_PRESUPUESTO_MAX_FILAS_COMMIT",
    "SIGRID_PRESUPUESTO_SEGUNDOS",
)


def _claves_que_settings_reconoce() -> frozenset[str]:
    nombres: set[str] = set()
    for nombre, campo in Settings.model_fields.items():
        for candidato in (nombre, campo.alias, campo.validation_alias):
            if isinstance(candidato, str):
                nombres.update({candidato, candidato.upper(), candidato.lower()})
    return frozenset(nombres)


@pytest.fixture(autouse=True)
def _entorno_limpio(monkeypatch: pytest.MonkeyPatch) -> None:
    for clave in _claves_que_settings_reconoce() | set(_CLAVES_NUEVAS):
        monkeypatch.delenv(clave, raising=False)


def ajustes(**extra: object) -> Settings:
    return Settings(_env_file=None, **{**_MINIMO, **extra})


def test_f023_r40_los_ajustes_arrancan_ausentes_con_la_llave_cerrada() -> None:
    settings = ajustes()
    assert settings.sigrid_presupuesto_write_enabled is False
    assert settings.sigrid_presupuesto_max_nodos == 10000
    assert settings.sigrid_presupuesto_max_filas_commit == 2000
    assert settings.sigrid_presupuesto_segundos == 120


def test_f023_r4_la_llave_se_abre_solo_con_un_verdadero(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SIGRID_PRESUPUESTO_WRITE_ENABLED", "true")
    assert ajustes().sigrid_presupuesto_write_enabled is True
    monkeypatch.setenv("SIGRID_PRESUPUESTO_WRITE_ENABLED", "false")
    assert ajustes().sigrid_presupuesto_write_enabled is False


def test_f023_r7_r34_los_topes_llegan_por_el_entorno(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SIGRID_PRESUPUESTO_MAX_NODOS", "12")
    monkeypatch.setenv("SIGRID_PRESUPUESTO_MAX_FILAS_COMMIT", "34")
    monkeypatch.setenv("SIGRID_PRESUPUESTO_SEGUNDOS", "56")
    settings = ajustes()
    assert (settings.sigrid_presupuesto_max_nodos, settings.sigrid_presupuesto_max_filas_commit,
            settings.sigrid_presupuesto_segundos) == (12, 34, 56)


def test_f023_r40_solo_hay_cuatro_ajustes_de_presupuesto() -> None:
    nuevos = {n for n in Settings.model_fields if n.startswith("sigrid_presupuesto_")}
    assert nuevos == {"sigrid_presupuesto_write_enabled", "sigrid_presupuesto_max_nodos",
                      "sigrid_presupuesto_max_filas_commit", "sigrid_presupuesto_segundos"}


def test_f023_r40_la_muestra_trae_la_llave_cerrada_y_los_topes() -> None:
    valores = json.loads((_RAIZ / "local.settings.sample.json").read_text(encoding="utf-8"))["Values"]
    assert valores["SIGRID_PRESUPUESTO_WRITE_ENABLED"] == "false"
    assert valores["SIGRID_PRESUPUESTO_MAX_NODOS"] == "10000"
    assert valores["SIGRID_PRESUPUESTO_MAX_FILAS_COMMIT"] == "2000"
    assert valores["SIGRID_PRESUPUESTO_SEGUNDOS"] == "120"
