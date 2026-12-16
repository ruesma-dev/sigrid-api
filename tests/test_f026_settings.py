# tests/test_f026_settings.py
"""
F-026 T1 · los dos ajustes de `sigrid/planificacion` (R4, R7, R29): llave
cerrada por defecto y tope tecnico de partidas 8.000. Ningun ajuste de
tolerancia, cota ni de los 120 periodos: son constantes medidas.

Sin red ni base: antes de cada test se borra del entorno toda clave que
`Settings` reconozca y se construye con `_env_file=None` (como F-020).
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

_CLAVES_NUEVAS = ("SIGRID_PLANIFICACION_WRITE_ENABLED", "SIGRID_PLANIFICACION_MAX_PARTIDAS")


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


def test_f026_r29_los_dos_ajustes_arrancan_ausentes_y_cerrados() -> None:
    settings = ajustes()
    assert settings.sigrid_planificacion_write_enabled is False
    assert settings.sigrid_planificacion_max_partidas == 8000


def test_f026_r4_la_llave_se_abre_solo_con_un_verdadero(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SIGRID_PLANIFICACION_WRITE_ENABLED", "true")
    assert ajustes().sigrid_planificacion_write_enabled is True
    monkeypatch.setenv("SIGRID_PLANIFICACION_WRITE_ENABLED", "false")
    assert ajustes().sigrid_planificacion_write_enabled is False


def test_f026_r7_el_tope_llega_por_el_entorno(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SIGRID_PLANIFICACION_MAX_PARTIDAS", "12")
    assert ajustes().sigrid_planificacion_max_partidas == 12


def test_f026_r29_no_hay_ajustes_de_tolerancia_ni_de_periodos() -> None:
    """Solo la llave y el tope: tolerancias, cotas y los 120 periodos son
    constantes del codigo, no configuracion."""
    nuevos = {n for n in Settings.model_fields if n.startswith("sigrid_planificacion_")}
    assert nuevos == {"sigrid_planificacion_write_enabled", "sigrid_planificacion_max_partidas"}


def test_f026_r29_la_muestra_trae_la_llave_cerrada_y_el_tope() -> None:
    valores = json.loads((_RAIZ / "local.settings.sample.json").read_text(encoding="utf-8"))["Values"]
    assert valores["SIGRID_PLANIFICACION_WRITE_ENABLED"] == "false"
    assert valores["SIGRID_PLANIFICACION_MAX_PARTIDAS"] == "8000"
