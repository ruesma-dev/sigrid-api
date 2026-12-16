# tests/test_f020_use_case.py
"""F-020 T11 · `CreateComparativoUseCase` en previa: orden de validacion,
cabecera, idempotencia, lineas y ofertas, respuesta y traza. Sin red ni BBDD."""
from __future__ import annotations

import json
import logging
from typing import Any

import pytest

from application.use_cases.create_comparativo_use_case import CreateComparativoUseCase
from domain.models.comparativo_models import ComparativoError, ComparativoRequest
from tests.f020_dobles import (
    AHORA,
    AjustesComparativo,
    Mundo,
    Repositorio,
    ajustes_de_escritura,
    oferta,
    peticion,
)


def ejecutar(repo: Repositorio | None = None, ajustes: Any = None, **cambios: Any) -> dict[str, Any]:
    repo = repo or Repositorio()
    caso = CreateComparativoUseCase(repo, ajustes or AjustesComparativo(), ahora_utc=lambda: AHORA)
    return caso.run(ComparativoRequest.model_validate(peticion(**cambios)))


def fallo(repo: Repositorio | None = None, ajustes: Any = None, **cambios: Any) -> ComparativoError:
    with pytest.raises(ComparativoError) as error:
        ejecutar(repo, ajustes, **cambios)
    return error.value


def test_f020_r3_r34_previa_completa_sin_escribir() -> None:
    repo = Repositorio()
    r = ejecutar(repo)
    assert (r["estado"], r["committed"], r["dry_run"]) == ("previsto", False, True)
    assert r["cod"] == "0730.0_0005" and r["con_ide"] == 9000
    assert r["dnc"] == {"ide": 900, "cod": "0730.0"}
    assert [(o["cod"], o["con_ide"], o["entide"], o["estado"]) for o in r["ofertas"]] == [
        ("OC26/8647", 9001, 700, 1), ("OC26/8648", 9002, 500, 1)]
    assert [(l["necesidad"], l["comlin_ide"]) for l in r["lineas"]] == [(11, 5000), (12, 5001)]
    assert r["filas"] == {"con": 3, "com": 1, "comlin": 2, "dco": 2, "dcopro": 4, "comprv": 2, "rac": 0,
                          "log": 3}
    assert [a["codigo"] for a in r["avisos"]] == ["cod_provisional"]
    assert repo.transacciones == [] and repo.sentencias == []
    assert set(repo.peeks) == {"con", "comlin", "comprv", "dcopro", "rac", "log"}


def test_f020_r12d_oferta_en_reb_anade_rac_y_log_de_proceso() -> None:
    r = ejecutar(ofertas=[oferta(estado=3), oferta(ente=500)])
    assert r["filas"]["rac"] == 1 and r["filas"]["log"] == 4


def test_f020_r7_orden_de_lecturas_ute_antes_que_la_obra() -> None:
    repo = Repositorio()
    ejecutar(repo)
    nombres = repo.nombres()
    assert nombres[:4] == ["usuario", "ute", "obra", "serie"]
    assert nombres.index("idempotencia") < nombres.index("necesidades") < nombres.index("entes")


@pytest.mark.parametrize("campo,tope,codigo", [
    ("sigrid_comparativo_max_lineas", 1, "demasiadas_lineas"),
    ("sigrid_comparativo_max_ofertas", 1, "demasiadas_ofertas"),
    ("sigrid_comparativo_max_lineas_oferta", 3, "demasiadas_lineas_de_oferta"),
])
def test_f020_r8_topes_aun_en_previa(campo: str, tope: int, codigo: str) -> None:
    ajustes = AjustesComparativo()
    setattr(ajustes, campo, tope)
    repo = Repositorio()
    assert fallo(repo, ajustes).codigo == codigo
    assert repo.lecturas == []


def test_f020_r8_en_el_tope_pasa() -> None:
    ajustes = AjustesComparativo(sigrid_comparativo_max_lineas=2, sigrid_comparativo_max_ofertas=2,
                                 sigrid_comparativo_max_lineas_oferta=4)
    assert ejecutar(ajustes=ajustes)["estado"] == "previsto"


def test_f020_r6_prefijo_no_admitido_y_lista_vacia() -> None:
    assert fallo(referencia_externa="OTRA-1").codigo == "referencia_no_permitida"
    vacia = AjustesComparativo(sigrid_comparativo_prefijos_referencia=[])
    assert fallo(ajustes=vacia).codigo == "referencia_no_permitida"


@pytest.mark.parametrize("cambio", [
    {"sigrid_comparativo_write_enabled": False}, {"sigrid_domain_write_enabled": False},
    {"sql_server_write_username": None}, {"sql_server_write_password": ""},
])
def test_f020_r4_r5_commit_sin_llaves(cambio: dict[str, Any]) -> None:
    repo = Repositorio()
    assert fallo(repo, ajustes_de_escritura(**cambio), commit=True).codigo == "escritura_comparativos_deshabilitada"
    assert repo.lecturas == []


def test_f020_r5_base_no_permitida_y_lista_vacia() -> None:
    assert fallo(ajustes=ajustes_de_escritura(allowed_write_databases=[]), commit=True).codigo == (
        "base_de_datos_no_permitida")


def test_f020_r7_usuario_no_valido() -> None:
    assert fallo(usu="nadie").codigo == "usuario_no_valido"


@pytest.mark.parametrize("empresa", [25, 27, 31])
def test_f020_r9c_empresa_en_ute_antes_de_leer_la_obra(empresa: int) -> None:
    repo = Repositorio()
    assert fallo(repo, empresa=empresa).codigo == "empresa_en_ute"
    assert "obra" not in repo.nombres()


def test_f020_r9_obra_no_encontrada_y_de_otra_empresa() -> None:
    assert fallo(cod_obra="9999").codigo == "obra_no_encontrada"
    assert fallo(empresa=3).codigo == "obra_no_encontrada"


@pytest.mark.parametrize("serie", [99, 9, 10, 8])
def test_f020_r10_serie_no_valida(serie: int) -> None:
    assert fallo(serie=serie).codigo == "serie_no_valida"


def test_f020_r28_serie_com_con_el_anio_de_la_fecha() -> None:
    mundo = Mundo()
    mundo.maximos[(46, "COM26/")] = 15
    assert ejecutar(Repositorio(mundo=mundo), serie=6)["cod"] == "COM26/0016"


def test_f020_r12c_cominst_nace_en_100() -> None:
    assert ejecutar(serie=7, estado=100)["cod"] == "COMINST26/0001"
    assert fallo(serie=7, estado=1).codigo == "estado_no_admitido"


def test_f020_r12b_r12c_estado_del_comparativo() -> None:
    assert fallo(estado=9).codigo == "estado_no_valido"
    assert fallo(estado=2).codigo == "estado_no_admitido"


def test_f020_r9b_fecha_del_comparativo_fuera_de_margen() -> None:
    assert fallo(fecha=20261025).codigo == "fecha_fuera_de_margen"
    assert ejecutar(fecha=20261026)["estado"] == "previsto"


def test_f020_r11_actividad_y_tipo_de_contrato() -> None:
    assert fallo(actividad="NADA").codigo == "actividad_no_valida"
    assert fallo(actividad="XX99").codigo == "actividad_no_valida"
    assert fallo(tipo_contrato="ZZ").codigo == "tipo_contrato_no_valido"


def test_f020_r11_tipo_de_contrato_valido() -> None:
    assert ejecutar(tipo_contrato="SM")["estado"] == "previsto"


def test_f020_r12_empleado_del_comparativo() -> None:
    assert fallo(empleado="NADIE").codigo == "empleado_no_encontrado"
    assert fallo(empleado="BAJA").codigo == "empleado_no_encontrado"
    assert ejecutar(empleado="e1")["estado"] == "previsto"


def _existente(**cambios: Any) -> dict[str, Any]:
    datos = {"cod": "0730.0_0004", "res": "Hormigones", "obride": 4040, "dncide": 900, "lineas": [11, 12],
             "ofertas": [(8001, "OC26/8001", 1, 700), (8002, "OC26/8002", 1, 500)], "synckey": "CMP-0001",
             "emp": 1}
    datos.update(cambios)
    return datos


def test_f020_r31_idempotente_sin_leer_mas() -> None:
    mundo = Mundo()
    mundo.existentes[8000] = _existente()
    repo = Repositorio(mundo=mundo)
    r = ejecutar(repo)
    assert (r["estado"], r["cod"], r["con_ide"], r["dnc"]) == ("idempotente", "0730.0_0004", 8000, {"ide": 900})
    assert [o["cod"] for o in r["ofertas"]] == ["OC26/8001", "OC26/8002"]
    assert "necesidades" not in repo.nombres() and repo.peeks == []


@pytest.mark.parametrize("cambios,diferencias", [
    ({"obride": 1}, ["obra"]), ({"res": "Otro"}, ["resumen"]), ({"lineas": [11]}, ["lineas", "necesidades"]),
    ({"lineas": [11, 13]}, ["necesidades"]), ({"ofertas": [(8001, "OC26/8001", 1, 700)]}, ["ofertas", "entes"]),
    ({"ofertas": [(8001, "OC26/8001", 1, 700), (8002, "OC26/8002", 1, 701)]}, ["entes"]),
])
def test_f020_r31_referencia_en_conflicto_con_las_diferencias(cambios: dict[str, Any], diferencias: list[str]) -> None:
    mundo = Mundo()
    mundo.existentes[8000] = _existente(**cambios)
    error = fallo(Repositorio(mundo=mundo))
    assert error.codigo == "referencia_en_conflicto" and error.details == {"diferencias": diferencias}


def test_f020_r31_otra_empresa_no_cuenta() -> None:
    mundo = Mundo()
    mundo.existentes[8000] = _existente(emp=2)
    assert ejecutar(Repositorio(mundo=mundo))["estado"] == "previsto"


def test_f020_r14_lineas_no_validas_por_el_caso_de_uso() -> None:
    mundo = Mundo()
    del mundo.necesidades[12]
    error = fallo(Repositorio(mundo=mundo))
    assert error.codigo == "lineas_no_validas"
    assert [(f["indice"], f["codigo"]) for f in error.details["lineas"]] == [(1, "necesidad_no_encontrada")]


def test_f020_r16_naturaleza_y_cuenta_por_el_caso_de_uso() -> None:
    mundo = Mundo()
    mundo.cuentas.append((601, 1, "6000000000"))
    error = fallo(Repositorio(mundo=mundo))
    assert {f["codigo"] for f in error.details["lineas"]} == {"cuenta_no_resuelta"}
    mundo = Mundo()
    mundo.fichas_pro[300] = (300, 50, "SM99", 0, 20250101, "MOD.SM", "6000000000")
    error = fallo(Repositorio(mundo=mundo))
    assert {f["codigo"] for f in error.details["lineas"]} == {"naturaleza_no_valida"}


def test_f020_r17_avisos_de_linea_en_la_previa() -> None:
    mundo = Mundo()
    mundo.en_comlin.add(11)
    mundo.necesidades[12]["adjctride"] = 5
    r = ejecutar(Repositorio(mundo=mundo))
    assert [a["codigo"] for a in r["avisos"]] == ["necesidad_en_otro_comparativo", "necesidad_adjudicada",
                                                   "cod_provisional"]


def test_f020_r15_necesidades_de_dos_dnc() -> None:
    mundo = Mundo()
    mundo.necesidades[12]["dncide"] = 901
    assert fallo(Repositorio(mundo=mundo)).codigo == "necesidades_de_varios_documentos"


def test_f020_r20_ente_de_otra_empresa_o_sin_ficha() -> None:
    mundo = Mundo()
    mundo.entes[703] = (703, 40, 1, 0, "R0005", "Sin ficha")
    error = fallo(Repositorio(mundo=mundo), ofertas=[oferta(ente=702), oferta(ente=703), oferta(ente=701)])
    # CR1.4: el 701 tiene `emp` 0, no es de la empresa (R20; M116: ninguna oferta de 2026 lo usa).
    assert [(f["indice"], f["codigo"]) for f in error.details["ofertas"]] == [
        (0, "ente_no_encontrado"), (1, "ente_no_encontrado"), (2, "ente_no_encontrado")]


def test_f020_r20_r24_fallos_de_oferta_por_el_caso_de_uso() -> None:
    mala = oferta(forma_pago="XX", empleado="NADIE", fecha=20260101, estado=6,
                  totales={"importe_bruto": 30.0, "base": 30.0, "cuota_iva": 6.3, "total": 36.4})
    error = fallo(ofertas=[oferta(), mala])
    assert error.codigo == "ofertas_no_validas"
    assert [f["codigo"] for f in error.details["ofertas"]] == [
        "forma_pago_no_valida", "fecha_fuera_de_margen", "empleado_no_encontrado", "estado_no_admitido",
        "totales_no_cuadran"]
    assert {f["indice"] for f in error.details["ofertas"]} == {1}


def test_f020_r20_iva_de_otra_empresa_no_vale() -> None:
    mundo = Mundo()
    mundo.ivas = [(777740, 2, "I21", 0.21)]
    error = fallo(Repositorio(mundo=mundo))
    assert {f["codigo"] for f in error.details["ofertas"]} == {"iva_no_valido"}


def test_f020_d23_sin_iva_no_lee_ivas() -> None:
    sin_iva = oferta(totales={"importe_bruto": 30.0, "base": 30.0, "cuota_iva": 0.0, "total": 30.0},
                     precios=[{"necesidad": 11, "precio": 10.0, "importe": 20.0, "cuota_iva": 0.0},
                              {"necesidad": 12, "precio": 10.0, "importe": 10.0, "cuota_iva": 0.0}])
    repo = Repositorio()
    assert ejecutar(repo, ofertas=[sin_iva])["estado"] == "previsto"
    assert "ivas" not in repo.nombres()


def test_f020_r36_traza_sin_textos_nombres_ni_importes(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger="application.use_cases.create_comparativo_use_case")
    ejecutar()
    [registro] = [r for r in caplog.records if r.name.endswith("create_comparativo_use_case")]
    traza = json.loads(registro.getMessage())
    assert traza["resultado"] == "ok" and traza["estado"] == "previsto" and traza["cod"] == "0730.0_0005"
    assert (traza["n_lineas"], traza["n_ofertas"], traza["prefijo"]) == (2, 2, "CMP-")
    texto = registro.getMessage()
    for prohibido in ("Hormigones", "Oferta uno", "OBJETIVO", "PROVEEDOR", "B0000", "36.3", "CMP-0001"):
        assert prohibido not in texto


def test_f020_r36_traza_de_un_error_con_sus_codigos(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger="application.use_cases.create_comparativo_use_case")
    with pytest.raises(ComparativoError):
        ejecutar(ofertas=[oferta(forma_pago="XX"), oferta(forma_pago="YY")])
    traza = json.loads(caplog.records[-1].getMessage())
    assert (traza["resultado"], traza["codigo"], traza["codigos"]) == (
        "error", "ofertas_no_validas", ["forma_pago_no_valida"])


def test_f020_r36_traza_de_una_excepcion_sin_mensaje(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger="application.use_cases.create_comparativo_use_case")

    class Roto(Repositorio):
        def execute_read_query(self, request: Any) -> Any:
            raise RuntimeError("Hormigones")

    with pytest.raises(RuntimeError):
        ejecutar(Roto())
    traza = json.loads(caplog.records[-1].getMessage())
    assert traza["codigo"] == "RuntimeError" and "Hormigones" not in caplog.records[-1].getMessage()


def test_f020_lectura_truncada_no_da_de_alta() -> None:
    class Truncado(Repositorio):
        def execute_read_query(self, request: Any) -> Any:
            columnas, filas, _t = super().execute_read_query(request)
            return columnas, filas, True

    with pytest.raises(ValueError):
        ejecutar(Truncado())


def test_f020_r31_dco_con_synckey_sin_su_comparativo_es_conflicto() -> None:
    mundo = Mundo()
    mundo.existentes[8000] = _existente(sin_com=True)
    error = fallo(Repositorio(mundo=mundo))
    assert error.codigo == "referencia_en_conflicto" and error.details["diferencias"][0] == "comparativo"


def test_f020_r2_segunda_barrera_de_emparejado() -> None:
    request = ComparativoRequest.model_validate(peticion())
    request.ofertas[1].precios.pop()
    caso = CreateComparativoUseCase(Repositorio(), AjustesComparativo(), ahora_utc=lambda: AHORA)
    with pytest.raises(ComparativoError) as error:
        caso.run(request)
    assert error.value.codigo == "ofertas_no_validas"
    assert error.value.details["ofertas"][0]["indice"] == 1


def test_f020_reloj_por_defecto_en_utc() -> None:
    from application.use_cases.create_comparativo_use_case import _ahora_utc

    assert _ahora_utc().utcoffset() is not None


def test_f020_cr1_1_el_doble_contesta_las_columnas_de_cada_sentencia() -> None:
    from tests.f020_dobles import aridad

    assert aridad("SELECT a, MAX(TRY_CONVERT(int, SUBSTRING(cod, LEN(?) + 1, 40))) FROM dbo.con") == 2
    assert aridad("SELECT TOP (1) d.comide FROM dbo.dco d") == 1
    assert aridad("SELECT DISTINCT x FROM dbo.comlin") == 1
