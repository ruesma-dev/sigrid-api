# tests/f025_compat_casos.py
"""
F-025 · casos de compatibilidad (R17) y su foto. No es un fichero de tests: lo
importa `test_f025_compatibilidad.py`.

Las peticiones son las de F-009, F-015, F-018, F-007 y F-016, importadas de
sus tests y dobles sin tocarlos, y algunas más con los mismos dobles para
cubrir lo que F-025 cambia (vinculada sin plantilla, sin vincular con la
plantilla de otro proveedor o sin ninguna). La foto es todo lo observable de
una ejecución: respuesta (`model_dump(mode="json")`), lecturas, sentencias de
la transacción con sus parámetros y trazas.

`tests/fixtures/f025_instantanea_hoy.json` es la foto de estos casos con el
código de ANTES de F-025 (T1, sobre `dev`): se regenera solo con ese código,
nunca con el de F-025, con

    python -c "import sys; sys.path[:0] = ['.', 'tests']; import f025_compat_casos as m; m.escribir()"

Sin red ni base de datos.
"""
from __future__ import annotations

import json
import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

from f007_dobles import SettingsProforma
from f009_dobles import AHORA, RepositorioDoble, SettingsDoble
from test_f009_use_case import RelojDoble, sin_vincular, vinculada
from test_f009_use_case import peticion as peticion_albaran
from test_f018_compatibilidad import _ALBARANES, _PROFORMAS

from application.use_cases.create_albaran_compra_use_case import CreateAlbaranCompraUseCase
from application.use_cases.create_proforma_use_case import CreateProformaUseCase
from domain.models.proforma_models import ProformaRequest

INSTANTANEA = Path(__file__).parent / "fixtures" / "f025_instantanea_hoy.json"

_LOGGERS = (
    "application.use_cases.create_albaran_compra_use_case",
    "application.use_cases.create_proforma_use_case",
)

#: (lineas, cambios de la peticion, lecturas del doble). Las de F-009/F-015 que
#: ya usa F-018 y, con los mismos dobles, las que tocan lo que cambia F-025.
ALBARANES: dict[str, tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]] = {
    **_ALBARANES,
    "f018_dto_vinculada": ([vinculada(precio=12.0, dto=10)], {}, {}),
    "f018_dto_sin_vincular": ([sin_vincular(dto=15.5)], {}, {}),
    # Vinculada cuyo producto (57) no tiene `dcapro` previa: hoy `producto_sin_historico`.
    "vinculada_sin_plantilla": ([vinculada("L1", 9003, cantidad=1.0, precio=100.0)], {}, {}),
    # Sin vincular con la plantilla de otro proveedor (`iva_de_otro_proveedor`).
    "sin_vincular_de_otro_proveedor": ([sin_vincular(producto="QA9999")], {}, {}),
    # Sin vincular sin ninguna plantilla (`producto_sin_historico`, IVA 0).
    "sin_vincular_sin_plantilla": ([sin_vincular(producto="XA9999")], {}, {}),
}

#: Las proformas de F-018 (F-007 de mes y F-016 a origen).
PROFORMAS: dict[str, tuple[Callable[[], dict[str, Any]], type]] = dict(_PROFORMAS)


class _Trazas(logging.Handler):
    def __init__(self) -> None:
        super().__init__(logging.INFO)
        self.mensajes: list[dict[str, Any]] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.mensajes.append(json.loads(record.getMessage()))


def _con_trazas(ejecutar: Callable[[], Any]) -> tuple[Any, list[dict[str, Any]]]:
    manejador = _Trazas()
    registros = [logging.getLogger(nombre) for nombre in _LOGGERS]
    niveles = [registro.level for registro in registros]
    for registro in registros:
        registro.addHandler(manejador)
        registro.setLevel(logging.INFO)
    try:
        return ejecutar(), manejador.mensajes
    finally:
        for registro, nivel in zip(registros, niveles, strict=True):
            registro.removeHandler(manejador)
            registro.setLevel(nivel)


def _json(valor: Any) -> Any:
    """Lo mismo que leer la foto del fichero: tuplas a listas, bytes a texto."""
    return json.loads(json.dumps(valor, default=lambda v: v.decode() if isinstance(v, bytes) else str(v)))


def _foto(repo: Any, respuesta: Any, trazas: list[dict[str, Any]]) -> dict[str, Any]:
    return _json({
        "respuesta": respuesta.model_dump(mode="json"),
        "lecturas": [[tipo, datos] for tipo, datos in repo.llamadas],
        "transaccion": [[i, c, sql, p] for i, c, sql, p in repo.en_transaccion],
        "trazas": trazas,
    })


def foto_albaran(caso: str, commit: bool, repo: Any | None = None) -> dict[str, Any]:
    lineas, cambios, lecturas = ALBARANES[caso]
    repo = repo or RepositorioDoble(lecturas)
    uso = CreateAlbaranCompraUseCase(repo, SettingsDoble(), ahora_utc=lambda: AHORA,
                                     reloj=RelojDoble(100.0, 100.25))
    respuesta, trazas = _con_trazas(
        lambda: uso.run(peticion_albaran(lineas, **{**cambios, "commit": commit}))
    )
    return _foto(repo, respuesta, trazas)


def foto_proforma(caso: str, repo: Any | None = None) -> dict[str, Any]:
    cuerpo, clase = PROFORMAS[caso]
    repo = repo or clase()
    uso = CreateProformaUseCase(repo, SettingsProforma(), ahora_utc=lambda: AHORA,
                                reloj=RelojDoble(100.0, 100.25))
    respuesta, trazas = _con_trazas(lambda: uso.run(ProformaRequest(**cuerpo())))
    return _foto(repo, respuesta, trazas)


def claves() -> list[str]:
    return [f"albaran/{c}/{'commit' if k else 'previa'}" for c in ALBARANES for k in (False, True)] + [
        f"proforma/{c}" for c in PROFORMAS
    ]


def foto(clave: str) -> dict[str, Any]:
    partes = clave.split("/")
    if partes[0] == "albaran":
        return foto_albaran(partes[1], partes[2] == "commit")
    return foto_proforma(partes[1])


def escribir() -> None:
    """Regenera la instantanea: SOLO con el codigo de antes de F-025."""
    fotos = {clave: foto(clave) for clave in claves()}
    INSTANTANEA.write_text(json.dumps(fotos, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                           encoding="utf-8")

