# tests/test_f025_proforma.py
"""
F-025 · T8: `sigrid/proforma` hereda la base fija de `dcapro` sin interruptor
(R16): sus vinculadas no copian nada de otra `dcapro`; la sin vincular del
contrato toma naturaleza, cuenta y analitica de su plantilla y el IVA de su
`ctrpro` (R14); las arrastradas a origen (F-016 R12) no cambian; y la peticion
no admite `iva`. Con los dobles de F-007 y F-016 sin tocarlos. Sin red ni BBDD.
"""
from __future__ import annotations

import json
from typing import Any

import pytest
from f007_dobles import SM1004, RepositorioProforma, SettingsProforma, ctrpro_0719
from f007_dobles import peticion as hoja
from f009_dobles import AHORA, ENTIDE, plantilla_dcapro
from f025_compat_casos import INSTANTANEA, foto_proforma
from pydantic import ValidationError

from application.use_cases.albaran_compra_statements import DCAPRO_COLUMNAS
from application.use_cases.create_proforma_use_case import CreateProformaUseCase
from domain.models.proforma_models import ProformaRequest

#: Una L8 «sucia»: lo que hoy copiaban las vinculadas de la proforma (M111).
_SUCIA = {"med": b"medicion ajena", "canmed": 5.0, "anexo": 7, "envide": 6, "vmg": 1, "ico": "x"}


def _ejecutar(cuerpo: dict[str, Any], repo: RepositorioProforma) -> Any:
    caso = CreateProformaUseCase(repo, SettingsProforma(), ahora_utc=lambda: AHORA)
    return caso.run(ProformaRequest(**cuerpo))


def _repo(**lecturas: Any) -> RepositorioProforma:
    repo = RepositorioProforma(lecturas={
        "plantilla_linea": lambda p: [plantilla_dcapro(p[0], **_SUCIA)], **lecturas,
    })
    # El primer `ctrpro` con naturaleza, cuenta y anexo; los demas, sin esas columnas.
    filas = ctrpro_0719("CTSB26/0472")
    filas[0].update(natide=8101, cueide=8102, anexo=2)
    repo.ctrpro_filas = filas
    return repo


def _por_refent(respuesta: Any) -> dict[str, dict[str, Any]]:
    return {f["refent"]: f for f in respuesta.filas["dcapro"]}


# =====================================================================================
# R16 · proforma de mes: vinculadas sobre la base fija
# =====================================================================================


@pytest.mark.parametrize("commit", [False, True], ids=["previa", "commit"])
def test_f025_r16_mes_vinculadas_sobre_la_base_fija(commit: bool) -> None:
    repo = _repo()
    respuesta = _ejecutar(hoja(otra_del_mes=True, commit=commit), repo)
    filas = _por_refent(respuesta)
    vinculadas = [filas[r] for r in ("F09", "F11", "F15", "F16", "F21")]
    for fila in vinculadas:
        assert list(fila) == list(DCAPRO_COLUMNAS)
        assert (fila["med"], fila["canmed"], fila["envide"], fila["vmg"], fila["ico"]) == (None, 0, 0, 0, "")
        assert (fila["tex"], fila["cod2"], fila["prepma"]) == ("", "", 0.0)
    # `natide`, `cueide` y `anexo` del `ctrpro` (262990, F09); sin ellos, 0. Nunca 999/888 de L8.
    assert [(f["natide"], f["cueide"], f["anexo"]) for f in vinculadas] == [(8101, 8102, 2)] + [(0, 0, 0)] * 4
    # R12: ninguna vinculada lee L8.
    assert repo.parametros_de("plantilla_linea") == []
    assert repo.parametros_de("plantilla_linea_proveedor") == [[SM1004, ENTIDE]]
    assert all(a.codigo != "producto_sin_historico" for l in respuesta.lineas for a in l.avisos)


def test_f025_r16_mes_el_insert_de_dcapro_lleva_las_71() -> None:
    repo = _repo()
    _ejecutar(hoja(otra_del_mes=True, commit=True), repo)
    inserts = [(sql, p) for _i, clave, sql, p in repo.en_transaccion if clave == "insert_dcapro"]
    assert len(inserts) == 6
    cabecera = "INSERT INTO dbo.dcapro (" + ", ".join(f"[{c}]" for c in DCAPRO_COLUMNAS) + ")"
    assert all(sql.startswith(cabecera) and len(p) == 71 for sql, p in inserts)


# =====================================================================================
# R14 · la sin vincular del contrato
# =====================================================================================


def test_f025_r14_del_contrato_naturaleza_de_su_plantilla_e_iva_del_ctrpro() -> None:
    """F23 (`SM1004`, producto del contrato): `natide`, `cueide`, `caaide` de su L8b
    (4101-4103), el IVA del `ctrpro` (3, no el 4 de la plantilla) y nada mas de ella."""
    lecturas = {"plantilla_linea_proveedor": lambda p: [plantilla_dcapro(
        p[0], ide=5004, natide=4101, cueide=4102, caaide=4103, ivaide=4, **_SUCIA)]}
    respuesta = _ejecutar(hoja(otra_del_mes=True), _repo(**lecturas))
    fila = _por_refent(respuesta)["F23"]
    assert (fila["natide"], fila["cueide"], fila["caaide"], fila["ivaide"]) == (4101, 4102, 4103, 3)
    assert list(fila) == list(DCAPRO_COLUMNAS)
    assert (fila["med"], fila["canmed"], fila["anexo"], fila["envide"], fila["vmg"], fila["ico"]) == (
        None, 0, 0, 0, 0, "")
    assert (fila["tex"], fila["cod2"], fila["docoritip"], fila["linoriide"]) == ("", "", 0, 0)


def test_f025_r14_del_contrato_sin_plantilla_todo_a_0_con_el_iva_del_ctrpro() -> None:
    respuesta = _ejecutar(hoja(otra_del_mes=True), _repo(
        plantilla_linea_proveedor=lambda p: [], plantilla_linea=lambda p: []))
    fila = _por_refent(respuesta)["F23"]
    assert (fila["natide"], fila["cueide"], fila["caaide"], fila["ivaide"]) == (0, 0, 0, 3)
    linea = next(l for l in respuesta.lineas if l.referencia_linea == "F23")
    assert [a.mensaje for a in linea.avisos] == [
        f"El producto {SM1004} no tiene lineas previas de albaran: cuenta a 0 e IVA de su linea de contrato."
    ]


# =====================================================================================
# R16 · a origen: las arrastradas, como hoy
# =====================================================================================


def _hoy(clave: str) -> dict[str, Any]:
    return json.loads(INSTANTANEA.read_text(encoding="utf-8"))[clave]


_ARRASTRADAS = ("F13", "F09B")


@pytest.mark.parametrize("caso", ["origen_encadenada", "origen_commit"])
def test_f025_r16_a_origen_las_arrastradas_identicas_a_las_de_hoy(caso: str) -> None:
    ahora, hoy = foto_proforma(caso), _hoy(f"proforma/{caso}")
    def arrastradas(foto: dict[str, Any]) -> list[dict[str, Any]]:
        return [f for f in foto["respuesta"]["filas"]["dcapro"] if f["refent"] in _ARRASTRADAS]

    assert [f["refent"] for f in arrastradas(hoy)] == list(_ARRASTRADAS)
    assert arrastradas(ahora) == arrastradas(hoy)
    nuevas = [f for f in ahora["respuesta"]["filas"]["dcapro"] if f["refent"] not in _ARRASTRADAS]
    assert len(nuevas) == 6 and all(list(f) == list(DCAPRO_COLUMNAS) for f in nuevas)
    assert all((f["med"], f["natide"], f["cueide"]) == (None, 0, 0) for f in nuevas if f["linoriide"])


def test_f025_r16_a_origen_el_insert_de_las_arrastradas_como_hoy() -> None:
    ahora, hoy = foto_proforma("origen_commit"), _hoy("proforma/origen_commit")

    def inserts(foto: dict[str, Any]) -> list[list[Any]]:
        return [e for e in foto["transaccion"]
                if e[1] == "insert_dcapro" and set(_ARRASTRADAS) & set(map(str, e[3]))]

    assert len(inserts(hoy)) == 2
    assert inserts(ahora) == inserts(hoy)


# =====================================================================================
# R16 · la peticion no admite `iva`
# =====================================================================================


@pytest.mark.parametrize("valor", ["I21", None])
def test_f025_r16_la_peticion_de_proforma_no_admite_iva(valor: Any) -> None:
    cuerpo = hoja()
    cuerpo["lineas"] = [{**cuerpo["lineas"][0], "iva": valor}, *cuerpo["lineas"][1:]]
    with pytest.raises(ValidationError) as excinfo:
        ProformaRequest.model_validate(cuerpo)
    assert [(e["type"], e["loc"][-1]) for e in excinfo.value.errors()] == [("extra_forbidden", "iva")]
