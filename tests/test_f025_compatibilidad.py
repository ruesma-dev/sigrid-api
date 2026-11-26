# tests/test_f025_compatibilidad.py
"""
F-025 · T11 · R17: sin `iva` en ninguna linea, las peticiones de hoy (F-009,
F-015, F-018 y las proformas de F-007 y F-016) dan lo MISMO que antes de F-025,
contra la foto tomada con el codigo de antes (`tests/fixtures/f025_instantanea_hoy.json`,
ver `f025_compat_casos.py`). Solo puede cambiar, y se declara:

- en cada `dcapro` nueva, las columnas `fija` de `ORIGEN_DCAPRO_*` (R10, R13, R15)
  y `natide`/`cueide`/`anexo` de las vinculadas (R11), siempre hacia su vacio,
  que es lo que dan los `ctrpro` de los dobles; las que la fila de hoy no traia
  (plantilla de menos columnas), tambien a su vacio; las arrastradas de F-016,
  nada;
- las lecturas L8 de las vinculadas (R12), que desaparecen;
- el aviso `producto_sin_historico` de las vinculadas (R12), en la respuesta,
  `warnings` y los `codigos` de la traza.

R23 (`git diff dev` vacio en el clasico y `albaran-directo`) se comprueba a mano
en T11 (`progress/impl_F-025.md`), como F-018. Sin red ni base de datos.
"""
from __future__ import annotations

import json
from typing import Any

import pytest
from f025_compat_casos import INSTANTANEA, claves, foto
from test_f025_statements import _vacio

from application.use_cases.albaran_compra_statements import (
    DCAPRO_COLUMNAS,
    ORIGEN_DCAPRO_SIN_VINCULAR,
    ORIGEN_DCAPRO_VINCULADA,
)

_DECLARADAS_VINCULADA = {c for c, o in ORIGEN_DCAPRO_VINCULADA.items() if o == "fija"} | {
    "natide", "cueide", "anexo"}
_DECLARADAS_SIN_VINCULAR = {c for c, o in ORIGEN_DCAPRO_SIN_VINCULAR.items() if o == "fija"}
_AUSENTE = object()


def _hoy() -> dict[str, Any]:
    return json.loads(INSTANTANEA.read_text(encoding="utf-8"))


_HOY = _hoy()


def _vacio_json(columna: str) -> Any:
    """El vacio de M112 (el de `test_f025_statements.py`), no el de `base_dcapro`:
    la prueba no se fia del codigo que prueba."""
    return json.loads(json.dumps(_vacio(columna)))


def _diferencias_dcapro(antes: dict[str, Any], ahora: dict[str, Any]) -> dict[str, tuple[Any, Any]]:
    """Columna -> (antes, ahora) de las que cambian, contando las que faltaban."""
    columnas = list(dict.fromkeys([*antes, *ahora]))
    return {
        c: (antes.get(c, _AUSENTE), ahora.get(c, _AUSENTE))
        for c in columnas if antes.get(c, _AUSENTE) != ahora.get(c, _AUSENTE)
    }


def _comprobar_dcapro(antes: dict[str, Any], ahora: dict[str, Any], donde: str) -> None:
    if list(ahora) != list(DCAPRO_COLUMNAS):
        # Arrastrada de F-016 (clona su anterior, F-016 R12): ni una columna distinta.
        assert ahora == antes, donde
        return
    declaradas = _DECLARADAS_VINCULADA if ahora["linoriide"] else _DECLARADAS_SIN_VINCULAR
    for columna, (viejo, nuevo) in _diferencias_dcapro(antes, ahora).items():
        assert columna in declaradas, (donde, columna, viejo, nuevo)
        assert nuevo == _vacio_json(columna), (donde, columna, viejo, nuevo)


def _vinculadas(respuesta: dict[str, Any]) -> set[str]:
    return {l["referencia_linea"] for l in respuesta.get("lineas", []) if l.get("tipo") == "vinculada"}


def _sin_aviso_r12(respuesta: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """La respuesta de hoy sin `producto_sin_historico` en las vinculadas (R12), y
    los mensajes quitados."""
    copia = json.loads(json.dumps(respuesta))
    quitados: list[str] = []
    for linea in copia.get("lineas", []):
        if linea.get("tipo") != "vinculada":
            continue
        quitados += [a["mensaje"] for a in linea["avisos"] if a["codigo"] == "producto_sin_historico"]
        linea["avisos"] = [a for a in linea["avisos"] if a["codigo"] != "producto_sin_historico"]
    copia["warnings"] = [w for w in copia.get("warnings", []) if w not in quitados]
    return copia, quitados


def _proides_vinculadas(respuesta: dict[str, Any]) -> set[int]:
    return {f["proide"] for f in (respuesta.get("filas") or {}).get("dcapro", []) if f["linoriide"]}


def _comprobar_lecturas(antes: list[Any], ahora: list[Any], proides: set[int], clave: str) -> None:
    """`ahora` = `antes` sin algunas L8 (`plantilla_linea`) de productos de vinculadas."""
    restantes = iter(ahora)
    siguiente = next(restantes, None)
    for lectura in antes:
        if lectura == siguiente:
            siguiente = next(restantes, None)
            continue
        tipo, datos = lectura
        assert tipo == "leer" and datos[0] == "plantilla_linea" and datos[1][0] in proides, (clave, lectura)
    assert siguiente is None, (clave, "lecturas nuevas", siguiente)


def _columnas_del_insert(sql: str) -> list[str]:
    return [c.strip("[]") for c in sql[sql.index("(") + 1: sql.index(")")].split(", ")]


@pytest.mark.parametrize("clave", claves())
def test_f025_r17_sin_iva_lo_mismo_que_hoy_salvo_lo_declarado(clave: str) -> None:
    antes, ahora = _HOY[clave], foto(clave)
    respuesta_hoy, quitados = _sin_aviso_r12(antes["respuesta"])
    respuesta = ahora["respuesta"]

    # Respuesta: igual salvo `filas.dcapro` (columna a columna) y los avisos de R12.
    filas_hoy, filas = dict(respuesta_hoy.pop("filas")), dict(respuesta.pop("filas"))
    assert respuesta == respuesta_hoy, clave
    dcapro_hoy, dcapro = filas_hoy.pop("dcapro", []), filas.pop("dcapro", [])
    assert filas == filas_hoy, clave
    assert len(dcapro) == len(dcapro_hoy), clave
    for i, (viejo, nuevo) in enumerate(zip(dcapro_hoy, dcapro, strict=True)):
        _comprobar_dcapro(viejo, nuevo, f"{clave} dcapro[{i}]")

    # Lecturas: las de hoy sin L8 de las vinculadas.
    _comprobar_lecturas(antes["lecturas"], ahora["lecturas"],
                        _proides_vinculadas(antes["respuesta"]), clave)

    # Transaccion: mismas sentencias; el `INSERT` de `dcapro`, con sus 71 columnas.
    assert [(e[0], e[1]) for e in ahora["transaccion"]] == [(e[0], e[1]) for e in antes["transaccion"]]
    for viejo, nuevo in zip(antes["transaccion"], ahora["transaccion"], strict=True):
        if viejo[1] != "insert_dcapro":
            assert nuevo == viejo, clave
            continue
        fila_vieja = dict(zip(_columnas_del_insert(viejo[2]), viejo[3], strict=True))
        fila_nueva = dict(zip(_columnas_del_insert(nuevo[2]), nuevo[3], strict=True))
        _comprobar_dcapro(fila_vieja, fila_nueva, f"{clave} {viejo[1]}")

    # Traza: la misma salvo los codigos de R12.
    quitar = ["producto_sin_historico"] * len(quitados)
    for traza_hoy, traza in zip(antes["trazas"], ahora["trazas"], strict=True):
        codigos = list(traza_hoy.get("codigos", []))
        for codigo in quitar:
            codigos.remove(codigo)
        assert traza == {**traza_hoy, **({"codigos": codigos} if "codigos" in traza_hoy else {})}, clave


def test_f025_r17_lo_declarado_es_lo_que_cambia() -> None:
    """Control de la prueba: las diferencias declaradas existen (si la foto
    coincidiera entera, el test de arriba no probaria nada)."""
    cambiadas: set[str] = set()
    sin_aviso = 0
    for clave in claves():
        antes, ahora = _HOY[clave], foto(clave)
        sin_aviso += len(_sin_aviso_r12(antes["respuesta"])[1])
        for viejo, nuevo in zip((antes["respuesta"].get("filas") or {}).get("dcapro", []),
                                (ahora["respuesta"].get("filas") or {}).get("dcapro", []), strict=True):
            cambiadas |= set(_diferencias_dcapro(viejo, nuevo))
    assert {"med", "natide", "cueide", "envide", "vmg"} <= cambiadas
    assert sin_aviso >= 2  # `vinculada_sin_plantilla`, previa y commit
