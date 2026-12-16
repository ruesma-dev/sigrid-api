# tests/test_f020_settings.py
"""
F-020 · los cinco ajustes de `sigrid/comparativo` (R4, R6, R8, R37): llave
cerrada, prefijos vacios y topes tecnicos 400 / 20 / 1.200. Ningun ajuste de
negocio (ficticios, IVA, estados, tolerancias ni margen de fechas).

Sin red ni base: antes de cada test se borra del entorno toda clave que
`Settings` reconozca y se construye con `_env_file=None` (como F-008).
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
    "SIGRID_COMPARATIVO_WRITE_ENABLED",
    "SIGRID_COMPARATIVO_PREFIJOS_REFERENCIA",
    "SIGRID_COMPARATIVO_MAX_LINEAS",
    "SIGRID_COMPARATIVO_MAX_OFERTAS",
    "SIGRID_COMPARATIVO_MAX_LINEAS_OFERTA",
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


def test_f020_r37_los_cinco_ajustes_arrancan_ausentes_y_cerrados() -> None:
    settings = ajustes()

    assert settings.sigrid_comparativo_write_enabled is False
    assert settings.sigrid_comparativo_prefijos_referencia == []
    assert settings.sigrid_comparativo_max_lineas == 400
    assert settings.sigrid_comparativo_max_ofertas == 20
    assert settings.sigrid_comparativo_max_lineas_oferta == 1200


def test_f020_r4_la_llave_se_abre_solo_con_un_verdadero(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SIGRID_COMPARATIVO_WRITE_ENABLED", "true")
    assert ajustes().sigrid_comparativo_write_enabled is True
    monkeypatch.setenv("SIGRID_COMPARATIVO_WRITE_ENABLED", "false")
    assert ajustes().sigrid_comparativo_write_enabled is False


def test_f020_r6_r8_los_valores_llegan_por_el_entorno(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SIGRID_COMPARATIVO_PREFIJOS_REFERENCIA", '["CMP-", "OTRA-"]')
    monkeypatch.setenv("SIGRID_COMPARATIVO_MAX_LINEAS", "100")
    monkeypatch.setenv("SIGRID_COMPARATIVO_MAX_OFERTAS", "5")
    monkeypatch.setenv("SIGRID_COMPARATIVO_MAX_LINEAS_OFERTA", "300")

    settings = ajustes()

    assert settings.sigrid_comparativo_prefijos_referencia == ["CMP-", "OTRA-"]
    assert settings.sigrid_comparativo_max_lineas == 100
    assert settings.sigrid_comparativo_max_ofertas == 5
    assert settings.sigrid_comparativo_max_lineas_oferta == 300


def test_f020_r6_los_prefijos_pasan_por_el_validador_de_listas() -> None:
    settings = ajustes(SIGRID_COMPARATIVO_PREFIJOS_REFERENCIA=" CMP- , ,X- ")
    assert settings.sigrid_comparativo_prefijos_referencia == ["CMP-", "X-"]


def test_f020_r37_no_hay_ajustes_de_negocio() -> None:
    """Solo llave, prefijos y topes: nada de ficticios, IVA, estados,
    tolerancias ni margen de fechas por configuracion."""
    nuevos = {n for n in Settings.model_fields if n.startswith("sigrid_comparativo_")}
    assert nuevos == {
        "sigrid_comparativo_write_enabled",
        "sigrid_comparativo_prefijos_referencia",
        "sigrid_comparativo_max_lineas",
        "sigrid_comparativo_max_ofertas",
        "sigrid_comparativo_max_lineas_oferta",
    }


def test_f020_r37_la_muestra_trae_los_cinco_cerrados() -> None:
    valores = json.loads((_RAIZ / "local.settings.sample.json").read_text(encoding="utf-8"))["Values"]
    assert valores["SIGRID_COMPARATIVO_WRITE_ENABLED"] == "false"
    assert valores["SIGRID_COMPARATIVO_PREFIJOS_REFERENCIA"] == "[]"
    assert valores["SIGRID_COMPARATIVO_MAX_LINEAS"] == "400"
    assert valores["SIGRID_COMPARATIVO_MAX_OFERTAS"] == "20"
    assert valores["SIGRID_COMPARATIVO_MAX_LINEAS_OFERTA"] == "1200"
