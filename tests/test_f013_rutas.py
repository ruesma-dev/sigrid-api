# tests/test_f013_rutas.py
"""
F-013 · `QueryTimeoutError` (R11, R13) y la respuesta de `sql/read` cuando la
consulta agota su tope (R5, R12, R14-R16).

Sin red y sin base: la ruta se llama con `build_dependencies` doblado (patron de
`tests/test_f012_rutas.py`) y R16 usa el repositorio doble de F-026.
"""
from __future__ import annotations

import pytest

from domain.models.sql_models import QueryTimeoutError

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
