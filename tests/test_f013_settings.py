# tests/test_f013_settings.py
"""
F-013 T1 · el techo del tope de consulta (R4) y el tope por defecto (R6).

`QUERY_TIMEOUT_CEILING_SECONDS` vale 230 por defecto y admite de 1 a 230 (el
corte del balanceador; decision del humano del 2026-12-16, techo 230);
`DEFAULT_QUERY_TIMEOUT_SECONDS` sigue en 30 (D1 (a)).

Sin red ni base: antes de cada test se borra del entorno toda clave que
`Settings` reconozca y se construye con `_env_file=None` (como F-020 y F-026).
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from config.settings import Settings

_RAIZ = Path(__file__).resolve().parents[1]

_MINIMO = {
    "SQL_DRIVER": "ODBC Driver 18 for SQL Server",
    "SQL_SERVER_HOST": "servidor.de.mentira",
    "SQL_SERVER_PORT": 1433,
    "SQL_SERVER_USERNAME": "usuario_de_mentira",
    "SQL_SERVER_PASSWORD": "no-es-una-credencial",
}

_CLAVE = "QUERY_TIMEOUT_CEILING_SECONDS"


def _claves_que_settings_reconoce() -> frozenset[str]:
    nombres: set[str] = set()
    for nombre, campo in Settings.model_fields.items():
        for candidato in (nombre, campo.alias, campo.validation_alias):
            if isinstance(candidato, str):
                nombres.update({candidato, candidato.upper(), candidato.lower()})
    return frozenset(nombres)


@pytest.fixture(autouse=True)
def _entorno_limpio(monkeypatch: pytest.MonkeyPatch) -> None:
    for clave in _claves_que_settings_reconoce() | {_CLAVE, _CLAVE.lower()}:
        monkeypatch.delenv(clave, raising=False)


def ajustes(**extra: object) -> Settings:
    return Settings(_env_file=None, **{**_MINIMO, **extra})


def test_f013_r4_el_techo_vale_230_por_defecto() -> None:
    assert ajustes().query_timeout_ceiling_seconds == 230


@pytest.mark.parametrize("valor", [1, 230])
def test_f013_r4_los_limites_1_y_230_son_validos(valor: int) -> None:
    assert ajustes(**{_CLAVE: valor}).query_timeout_ceiling_seconds == valor


@pytest.mark.parametrize("valor", [0, 231])
def test_f013_r4_fuera_de_1_a_230_cargar_settings_falla(valor: int) -> None:
    with pytest.raises(ValidationError) as error:
        ajustes(**{_CLAVE: valor})
    assert _CLAVE in str(error.value)


def test_f013_r4_el_techo_llega_por_el_entorno(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(_CLAVE, "150")
    assert ajustes().query_timeout_ceiling_seconds == 150


def test_f013_r6_el_tope_por_defecto_sigue_en_30() -> None:
    settings = ajustes()
    assert settings.default_query_timeout_seconds == 30
    assert settings.max_query_timeout_seconds == 120


def test_f013_r4_la_muestra_de_ajustes_trae_el_techo() -> None:
    muestra = json.loads((_RAIZ / "local.settings.sample.json").read_text(encoding="utf-8"))
    assert muestra["Values"][_CLAVE] == "230"
