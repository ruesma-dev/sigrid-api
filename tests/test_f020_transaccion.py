# tests/test_f020_transaccion.py
"""F-020 T12 · La transaccion del alta: applocks en orden, un MAX por tabla con
bloqueo, INSERT por bloques en orden, idempotencia dentro, relectura que revierte,
reintento ante choque de clave, duracion y sentencias en la traza. Sin red ni BBDD."""
from __future__ import annotations

import json
import logging
from typing import Any

import pytest

from application.use_cases.comparativo_statements import (
    APPLOCKS_COMPARATIVO,
    TABLAS_DEL_ALTA,
)
from application.use_cases.create_comparativo_use_case import CreateComparativoUseCase
from domain.models.comparativo_models import ComparativoError, ComparativoRequest
from tests.f020_dobles import (
    AHORA,
    HOY,
    Mundo,
    Repositorio,
    ajustes_de_escritura,
    con_transaccion,
    oferta,
    peticion,
)


def grabar(repo: Repositorio | None = None, reloj: Any = None, **cambios: Any) -> tuple[dict[str, Any], Repositorio]:
    repo = con_transaccion(repo or Repositorio())
    extra = {"reloj": reloj} if reloj else {}
    caso = CreateComparativoUseCase(repo, ajustes_de_escritura(), ahora_utc=lambda: AHORA, **extra)
    return caso.run(ComparativoRequest.model_validate(peticion(commit=True, **cambios))), repo


def _filas(repo: Repositorio, tabla: str) -> list[dict[str, Any]]:
    return repo.mundo.insertadas.get(tabla, [])


def test_f020_r30_crea_todo_en_una_transaccion() -> None:
    r, repo = grabar()
    assert (r["estado"], r["committed"], r["dry_run"], r["cod"], r["con_ide"]) == (
        "creado", True, False, "0730.0_0005", 9000)
    assert [o["cod"] for o in r["ofertas"]] == ["OC26/8647", "OC26/8648"]
    assert {t: len(_filas(repo, t)) for t in TABLAS_DEL_ALTA} == r["filas"] == {
        "con": 3, "com": 1, "comlin": 2, "dco": 2, "dcopro": 4, "comprv": 2, "rac": 0, "log": 3}
    assert r["avisos"] == [] and len(repo.transacciones) == 1 and repo.intentos == 1


def test_f020_design7_applocks_en_orden_y_ajustes_de_la_transaccion() -> None:
    _r, repo = grabar()
    [tx] = repo.transacciones
    assert tuple(tx["applock_resources"]) == APPLOCKS_COMPARATIVO
    assert (tx["database"], tx["timeout_seconds"], tx["applock_timeout_ms"], tx["max_retries"]) == (
        "ruesma", 30, 10000, 3)


def test_f020_design7_orden_de_las_sentencias() -> None:
    _r, repo = grabar()
    nombres = [n for n, _p in repo.sentencias]
    assert nombres[0] == "tx_idempotencia"
    assert nombres[1:3] == ["tx_max_cod", "tx_max_cod"]
    assert nombres[3:9] == [f"tx_ide_{t}" for t in ("con", "comlin", "comprv", "dcopro", "rac", "log")]
    inserts = [n.removeprefix("insertar_") for n in nombres if n.startswith("insertar_")]
    assert inserts == ["con", "com", "comlin", "dco", "dcopro", "comprv", "log"]
    assert nombres.index("insertar_log") < nombres.index("tx_releer_con")
    assert all(not n.startswith("insertar_") for n in nombres[nombres.index("tx_releer_con"):])


def test_f020_r8b_bloques_de_como_mucho_2099_parametros() -> None:
    lineas = [{"necesidad": 100 + k, "cantidad": 1.0, "precio_referencia": 1.0} for k in range(40)]
    mundo = Mundo()
    for k in range(40):
        mundo.necesidades[100 + k] = {**mundo.necesidades[11], "ide": 100 + k}
    precios = [{"necesidad": 100 + k, "precio": 1.0, "importe": 1.0, "iva": "I21", "cuota_iva": 0.21}
               for k in range(40)]
    of = oferta(precios=precios, totales={"importe_bruto": 40.0, "base": 40.0, "cuota_iva": 8.4, "total": 48.4})
    _r, repo = grabar(Repositorio(mundo=mundo), lineas=lineas, ofertas=[of])
    dcopro = [p for n, p in repo.sentencias if n == "insertar_dcopro"]
    assert [len(p) // 71 for p in dcopro] == [29, 11]
    assert len(_filas(repo, "dcopro")) == 40


def test_f020_r18_r21_r22_r23_filas_y_enlaces_sin_recalcular() -> None:
    _r, repo = grabar(ofertas=[oferta(estado=3), oferta(ente=500, resumen="Oferta dos", empleado="E2")])
    con = _filas(repo, "con")
    assert [(c["ide"], c["tip"], c["cod"], c["est"], c["fec"]) for c in con] == [
        (9000, 46, "0730.0_0005", 1, HOY), (9001, 12, "OC26/8647", 3, HOY), (9002, 12, "OC26/8648", 1, HOY)]
    [com] = _filas(repo, "com")
    assert (com["ide"], com["dncide"], com["obride"], com["empide"], com["natide"], com["cocide"]) == (
        9000, 900, 4040, 10, 50, 0)
    comlin = _filas(repo, "comlin")
    assert [(c["ide"], c["comide"], c["dncproide"], c["pos"], c["numlin"], c["can"], c["pre"]) for c in comlin] == [
        (5000, 9000, 11, 64, 1, 2.0, 9.5), (5001, 9000, 12, 128, 2, 1.0, 9.0)]
    dcopro = _filas(repo, "dcopro")
    assert [(d["ide"], d["docide"], d["comlinide"], d["dncproide"], d["can"], d["tot"], d["ivacuo"]) for d in dcopro] == [
        (7000, 9001, 5000, 11, 2.0, 20.0, 4.2), (7001, 9001, 5001, 12, 1.0, 10.0, 2.1),
        (7002, 9002, 5000, 11, 2.0, 20.0, 4.2), (7003, 9002, 5001, 12, 1.0, 10.0, 2.1)]
    assert {(d["ivaide"], d["natide"], d["cueide"], d["almide"], d["prepma"]) for d in dcopro} == {
        (777740, 50, 600, 70, 1.5)}
    comprv = _filas(repo, "comprv")
    assert [(c["ide"], c["comide"], c["docide"], c["prvide"], c["refide"], c["pos"]) for c in comprv] == [
        (3000, 9000, 9001, 0, 700, 64), (3001, 9000, 9002, 500, 0, 128)]


def test_f020_r24b_r25_r31_cabecera_de_la_oferta() -> None:
    _r, repo = grabar(ofertas=[oferta(referencia_oferta="Oferta 12/26"),
                               oferta(ente=500, resumen="Oferta dos", empleado="E2")])
    ref, prv = _filas(repo, "dco")
    assert (ref["ide"], ref["comide"], ref["entide"], ref["entcod"], ref["entres"], ref["diremp1"]) == (
        9001, 9000, 700, "R0001", "OBJETIVO", "OBJETIVO")
    assert (ref["entref"], ref["entciftip"], ref["cueide"], ref["ban"], ref["dirdir1"], ref["empide"]) == (
        "Oferta 12/26", "", 0, "", None, 10)
    assert (prv["cueide"], prv["ban"], prv["dirdir1"], prv["entciftip"], prv["empide"]) == (
        4001, "ES11", "Calle Uno", "01", 20)
    for dco in (ref, prv):
        assert (dco["synckey"], dco["pagide"], dco["pagtex"], dco["efeide"], dco["cla"], dco["tipgar"]) == (
            "CMP-0001", 23, "Pagare 120", 7, 0, -1)
        assert (dco["impbru"], dco["totbas"], dco["impnet"], dco["totiva"], dco["totdoc"], dco["tot"],
                dco["totpag"]) == (30.0, 30.0, 30.0, 6.3, 36.3, 36.3, 36.3)
        assert (dco["obride"], dco["cenide"], dco["almide"], dco["hor"]) == (4040, 80, 70, 100000)


def test_f020_r12d_r30_rac_y_log_de_las_ofertas_en_reb() -> None:
    _r, repo = grabar(ofertas=[oferta(estado=3), oferta(ente=500, estado=2)])
    [rac] = _filas(repo, "rac")
    assert (rac["ide"], rac["conide"], rac["conproide"], rac["res"], rac["est1"], rac["est2"], rac["usu"],
            rac["fec"], rac["hor"]) == (100, 9001, 1622, "Oferta recibida", 1, 3, "prueba", HOY, 100000)
    logs = _filas(repo, "log")
    assert [(l["ide"], l["ope"], l["tip"], l["cod"], l["tex"]) for l in logs] == [
        (60000, 1, 46, "0730.0_0005", None), (60001, 1, 12, "OC26/8647", None),
        (60002, 1, 12, "OC26/8648", None), (60003, 5, 12, "OC26/8647", "Oferta recibida")]
    assert {(l["emp"], l["usu"], l["tab"], l["est"], l["fec"]) for l in logs} == {(1, "prueba", "con", 1, HOY)}


def test_f020_r31_idempotencia_dentro_bajo_el_applock() -> None:
    repo = Repositorio()

    def alta_simultanea(mundo: Mundo) -> None:
        mundo.existentes[8000] = {"cod": "0730.0_0004", "res": "Hormigones", "obride": 4040, "dncide": 900,
                                  "lineas": [11, 12], "ofertas": [(8001, "OC26/8001", 1, 700),
                                                                  (8002, "OC26/8002", 1, 500)],
                                  "synckey": "CMP-0001", "emp": 1}

    repo.mundo.antes_de["tx_idempotencia"] = alta_simultanea
    r, repo = grabar(repo)
    assert (r["estado"], r["cod"], r["committed"]) == ("idempotente", "0730.0_0004", False)
    assert repo.mundo.insertadas == {}


def test_f020_r30_reintento_ante_choque_de_clave() -> None:
    repo = Repositorio()
    repo.mundo.colisiones = 2
    r, repo = grabar(repo)
    assert r["estado"] == "creado" and repo.intentos == 3 and len(_filas(repo, "con")) == 3


def test_f020_r30_colision_de_clave_agotados_los_reintentos() -> None:
    repo = Repositorio()
    repo.mundo.colisiones = 9
    with pytest.raises(ComparativoError) as error:
        grabar(repo)
    assert error.value.codigo == "colision_de_clave" and repo.intentos == 4
    assert repo.mundo.insertadas == {}


@pytest.mark.parametrize("sentencia,retoque", [
    ("tx_releer_con", lambda m: m.insertadas["con"].pop()),
    ("tx_releer_con", lambda m: m.insertadas["con"][0].update(cod="OTRO")),
    ("tx_releer_com", lambda m: m.insertadas["com"].clear()),
    ("tx_contar_comlin", lambda m: m.insertadas["comlin"].pop()),
    ("tx_contar_comprv", lambda m: m.insertadas["comprv"].pop()),
    ("tx_releer_dco", lambda m: m.insertadas["dco"][0].update(synckey="")),
    ("tx_releer_dco", lambda m: m.insertadas["dco"][1].update(totdoc=0.0)),
    ("tx_contar_dcopro", lambda m: m.insertadas["dcopro"][0].update(comlinide=0)),
    ("tx_contar_rac", lambda m: m.insertadas["rac"].clear()),
    ("tx_contar_log", lambda m: m.insertadas["log"].pop()),
])
def test_f020_r33_relectura_que_no_cuadra_revierte(sentencia: str, retoque: Any) -> None:
    repo = Repositorio()
    repo.mundo.antes_de[sentencia] = retoque
    with pytest.raises(ComparativoError) as error:
        grabar(repo, ofertas=[oferta(estado=3), oferta(ente=500)])
    assert error.value.codigo == "filas_afectadas_inesperadas"
    assert repo.mundo.insertadas == {}


def test_f020_r8c_duracion_y_sentencias_en_la_traza(caplog: pytest.LogCaptureFixture) -> None:
    """CR1.6: la transaccion entera (con conexion y applocks), el trabajo (de tras los
    applocks a antes del COMMIT), todas las sentencias y los INSERT aparte."""
    caplog.set_level(logging.INFO, logger="application.use_cases.create_comparativo_use_case")
    instantes = iter([0.0, 1.0, 1.1, 1.3, 1.5, 2.0])
    _r, repo = grabar(reloj=lambda: next(instantes))
    traza = json.loads(caplog.records[-1].getMessage())
    assert (traza["duracion_ms"], traza["duracion_transaccion_ms"], traza["duracion_trabajo_ms"]) == (
        2000.0, 500.0, 200.0)
    assert traza["sentencias"] == len(repo.sentencias) == 23 and traza["sentencias_insert"] == 7
    assert traza["estado"] == "creado"


def test_f020_r8c_duracion_tambien_si_falla(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger="application.use_cases.create_comparativo_use_case")
    repo = Repositorio()
    repo.mundo.colisiones = 9
    instantes = iter([0.0, 1.0, *[1.1, 1.2] * 4, 1.5, 2.0])
    with pytest.raises(ComparativoError):
        grabar(repo, reloj=lambda: next(instantes))
    traza = json.loads(caplog.records[-1].getMessage())
    assert traza["duracion_transaccion_ms"] == 500.0 and traza["codigo"] == "colision_de_clave"
    assert traza["duracion_trabajo_ms"] == 100.0 and traza["sentencias_insert"] == 1


def test_f020_r32_ni_update_ni_delete_ni_tablas_prohibidas() -> None:
    _r, repo = grabar(ofertas=[oferta(estado=3)])
    tablas = {n.removeprefix("insertar_") for n, _p in repo.sentencias if n.startswith("insertar_")}
    assert tablas <= set(TABLAS_DEL_ALTA)


def test_f020_otra_excepcion_se_propaga_sin_disfrazar() -> None:
    repo = Repositorio()

    def rompe(mundo: Mundo) -> None:
        raise RuntimeError("fallo de red")

    repo.mundo.antes_de["tx_max_cod"] = rompe
    with pytest.raises(RuntimeError):
        grabar(repo)


def test_f020_cr1_5_entres_es_la_razon_de_la_ficha_o_el_res_del_ente() -> None:
    """M117: `entres` = `raz` de la ficha si no esta vacia; si lo esta, `con.res`; `diremp1` = `entres`."""
    _r, repo = grabar(ofertas=[oferta(), oferta(ente=704, resumen="OT"), oferta(ente=500, resumen="P")])
    assert [(d["entide"], d["entres"], d["diremp1"]) for d in _filas(repo, "dco")] == [
        (700, "OBJETIVO", "OBJETIVO"), (704, "OFICINA TECNICA", "OFICINA TECNICA"),
        (500, "PROVEEDOR UNO", "PROVEEDOR UNO")]
