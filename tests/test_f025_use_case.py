# tests/test_f025_use_case.py
"""
F-025 · T6: el IVA mandado por la app en el caso de uso de `sigrid/albaran`
(R2-R9, R12, R18, R20; R22 de T10) con el doble de F-009 SIN modificarlo: una subclase que
responde L18 con un catalogo de IVA por empresa. R14 (`del_contrato`, solo en
proformas) va en `test_f025_proforma.py`. Sin red ni base de datos.
"""
from __future__ import annotations

import re
from typing import Any

import pytest
from f009_dobles import (
    CTR,
    OBRA,
    IntegrityError,
    RepositorioDoble,
    SettingsDoble,
    ctrpro,
    plantilla_dcapro,
)
from test_f009_use_case import (
    _EXISTENTE,
    _LINEAS_EXISTENTE,
    _SECUENCIA_COMPLETA,
    avisos,
    dcapro,
    ejecutar,
    fallos,
    sin_vincular,
    trazar,
    vinculada,
)
from test_f015_use_case import ctrrec_fila

from application.use_cases.albaran_compra_statements import (
    DCAPRO_COLUMNAS,
    L18_IVAS,
    AlbaranCompraStatements,
)
from domain.models.albaran_compra_models import AlbaranCompraError

_IN = re.compile(r"IN \(\?(?:, \?)*\)")
_L18 = L18_IVAS.format(marcadores="(?)")

#: El catalogo de IVA (`con` `tip` 23 + `dbo.iva`) por empresa: `(ide, cod, fecbaj, iva)`.
#: `IC21` es el `ivaide` 3 de los `ctrpro` del doble; `I21` e `I21NDED` comparten tasa
#: (M113); `I10  ` lleva espacios de cola, como un `char`; `I16` esta de baja.
IVAS: dict[int, list[tuple[Any, ...]]] = {
    1: [
        (777740, "I21", 0, 0.21), (777741, "I21NDED", 0, 0.21), (3, "IC21", 0, 0.21),
        (777750, "I10  ", 0, 0.10), (777700, "i0", 0, 0.0), (777760, "I16", 38000.5, 0.16),
    ],
    2: [(888840, "I21", 0, 0.21)],
}


class RepositorioConIvas(RepositorioDoble):
    """El doble de F-009 mas L18: filtra por empresa y por codigo como el ERP
    (sin mayusculas ni espacios de cola)."""

    def __init__(self, lecturas: dict[str, Any] | None = None, *,
                 ivas: dict[int, list[tuple[Any, ...]]] | None = None, **kwargs: Any) -> None:
        super().__init__(lecturas, **kwargs)
        self.ivas = IVAS if ivas is None else ivas

    def execute_read_query(self, request: Any) -> tuple[list[str], list[tuple[Any, ...]], bool]:
        if _IN.sub("IN (?)", request.sql) != _L18:
            return super().execute_read_query(request)
        parametros = list(request.parameters)
        self.llamadas.append(("leer", ("ivas", parametros, request.max_rows)))
        tip, emp, *codigos = parametros
        assert tip == 23
        pedidos = {str(c).strip().casefold() for c in codigos}
        filas = [f for f in self.ivas.get(emp, []) if f[1].strip().casefold() in pedidos]
        return ["ide", "cod", "fecbaj", "iva"], filas, False


def _ejecutar(lineas: list[dict[str, Any]], **kwargs: Any) -> tuple[Any, RepositorioConIvas]:
    kwargs.setdefault("repo", RepositorioConIvas())
    return ejecutar(lineas, **kwargs)


def _fallos(lineas: list[dict[str, Any]], **kwargs: Any) -> list[tuple[int, str, str]]:
    kwargs.setdefault("repo", RepositorioConIvas())
    return fallos(lineas, **kwargs)


def _error(lineas: list[dict[str, Any]], **kwargs: Any) -> AlbaranCompraError:
    kwargs.setdefault("repo", RepositorioConIvas())
    with pytest.raises(AlbaranCompraError) as excinfo:
        ejecutar(lineas, **kwargs)
    return excinfo.value


# =====================================================================================
# R2, R4 · L18: una lectura con todos los codigos, en la empresa de la obra
# =====================================================================================


def test_f025_r2_l18_una_sola_vez_con_todos_los_codigos() -> None:
    _r, repo = _ejecutar([
        sin_vincular("L1", iva="I21"), vinculada("L2", iva="I10"), sin_vincular("L3", iva="I21"),
        sin_vincular("L4"),
    ])
    assert repo.parametros_de("ivas") == [[23, 1, "I21", "I10"]]


def test_f025_r2_sin_iva_no_se_lee_l18() -> None:
    _r, repo = _ejecutar([vinculada(), sin_vincular()])
    assert "ivas" not in repo.lecturas_hechas()


def test_f025_r2_l18_fuera_de_la_transaccion() -> None:
    _r, repo = _ejecutar([sin_vincular(iva="I21")], commit=True)
    tipos = [tipo if tipo != "leer" else datos[0] for tipo, datos in repo.llamadas]
    assert "transaccion" in tipos
    assert tipos.index("ivas") < tipos.index("transaccion")
    assert repo.sentencias().count("ivas") == 0


def test_f025_r2_compara_como_el_erp() -> None:
    respuesta, _ = _ejecutar([sin_vincular("L1", iva="i10"), vinculada("L2", iva=" i21nded ")])
    assert (dcapro(respuesta, 0)["ivaide"], dcapro(respuesta, 1)["ivaide"]) == (777750, 777741)


def test_f025_r2_el_iva_es_de_la_empresa_de_la_obra() -> None:
    repo = RepositorioConIvas({"obra": [(OBRA, 2, "0404")]}, contratos=[{"ide": CTR, "obride": OBRA}])
    settings = SettingsDoble(sigrid_albaran_empresas_obra=[2])
    respuesta, repo = _ejecutar([vinculada(iva="I21")], repo=repo, settings=settings)
    assert repo.parametros_de("ivas") == [[23, 2, "I21"]]
    assert dcapro(respuesta)["ivaide"] == 888840
    repo = RepositorioConIvas({"obra": [(OBRA, 2, "0404")]}, contratos=[{"ide": CTR, "obride": OBRA}])
    assert _fallos([vinculada(iva="I10")], repo=repo, settings=settings) == [(0, "L1", "iva_no_valido")]


@pytest.mark.parametrize(("codigo", "ivaide"), [("I21", 777740), ("I21NDED", 777741), ("i0", 777700)])
def test_f025_r4_vale_cualquier_iva_vigente_sin_lista(codigo: str, ivaide: int) -> None:
    respuesta, _ = _ejecutar([sin_vincular(iva=codigo)])
    assert dcapro(respuesta)["ivaide"] == ivaide


# =====================================================================================
# R3 · `iva_no_valido`, junto a los demas fallos
# =====================================================================================


@pytest.mark.parametrize("codigo", ["I99", "I16"], ids=["inexistente", "de_baja"])
@pytest.mark.parametrize("linea", [sin_vincular, vinculada], ids=["sin_vincular", "vinculada"])
def test_f025_r3_inexistente_o_de_baja_es_iva_no_valido(linea: Any, codigo: str) -> None:
    exc = _error([linea("L1", iva=codigo)])
    assert exc.codigo == "lineas_no_validas"
    assert [(f.indice, f.referencia_linea, f.codigo) for f in exc.lineas] == [(0, "L1", "iva_no_valido")]
    assert codigo in exc.lineas[0].mensaje


def test_f025_r3_junto_a_los_demas_fallos_de_la_linea_y_de_otras() -> None:
    assert _fallos([
        vinculada("L1", ctrpro_ide=1, iva="I99", partida="99"),
        sin_vincular("L2", producto="ZZ0000", iva="I16"),
        sin_vincular("L3", iva="I21", precio=-1.0),
        vinculada("L4", iva="I21"),
    ]) == [
        (0, "L1", "linea_no_es_del_contrato"), (0, "L1", "partida_no_encontrada"),
        (0, "L1", "iva_no_valido"),
        (1, "L2", "producto_no_permitido"), (1, "L2", "iva_no_valido"),
        (2, "L3", "precio_negativo"),
    ]


def test_f025_r3_con_commit_no_llega_a_la_transaccion() -> None:
    repo = RepositorioConIvas()
    assert _fallos([sin_vincular(iva="I99")], repo=repo, commit=True) == [(0, "L2", "iva_no_valido")]
    assert not any(tipo in ("transaccion", "peek") for tipo, _ in repo.llamadas)


# =====================================================================================
# R5, R9 · sin vincular: con `iva`, sin plantilla; sin el, como hoy
# =====================================================================================


@pytest.mark.parametrize("producto", ["MA9999", "QA9999", "XA9999"],
                         ids=["con_plantilla_del_proveedor", "de_otro_proveedor", "sin_historico"])
def test_f025_r5_sin_vincular_con_iva_sin_plantilla_ni_sus_avisos(producto: str) -> None:
    respuesta, repo = _ejecutar([sin_vincular(producto=producto, iva="I10")])
    fila = dcapro(respuesta)
    assert (fila["ivaide"], fila["tot"], fila["ivacuo"]) == (777750, 8.03, 0.8)
    assert respuesta.lineas[0].iva_cuota == 0.8
    assert avisos(respuesta.lineas[0]) == []
    hechas = repo.lecturas_hechas()
    assert "plantilla_linea_proveedor" not in hechas and "plantilla_linea" not in hechas
    # La tasa viene de L18: no hace falta L9.
    assert "iva" not in hechas


@pytest.mark.parametrize(
    ("producto", "ivaide", "ivacuo", "codigos"),
    [("MA9999", 3, 1.69, []), ("QA9999", 4, 0.8, ["iva_de_otro_proveedor"]),
     ("XA9999", 0, 0.0, ["producto_sin_historico"])],
    ids=["del_proveedor", "de_otro_proveedor", "sin_historico"],
)
def test_f025_r9_sin_vincular_sin_iva_como_hoy(producto: str, ivaide: int, ivacuo: float,
                                               codigos: list[str]) -> None:
    respuesta, _ = _ejecutar([sin_vincular(producto=producto)])
    assert (dcapro(respuesta)["ivaide"], dcapro(respuesta)["ivacuo"]) == (ivaide, ivacuo)
    assert avisos(respuesta.lineas[0]) == codigos


def test_f025_r9_mezcla_solo_lee_la_plantilla_de_las_que_no_traen_iva() -> None:
    respuesta, repo = _ejecutar([
        sin_vincular("L1", iva="I21"), sin_vincular("L2", producto="QA9999"),
        sin_vincular("L3", producto="XA9999", iva="i0"),
    ])
    assert repo.parametros_de("plantilla_linea_proveedor") == [[67, 77]]
    assert repo.parametros_de("plantilla_linea") == [[67]]
    assert repo.parametros_de("iva") == [[4]]
    assert [dcapro(respuesta, i)["ivaide"] for i in range(3)] == [777740, 4, 777700]
    assert [avisos(l) for l in respuesta.lineas] == [[], ["iva_de_otro_proveedor"], []]


# =====================================================================================
# R6, R7, R12 · vinculadas
# =====================================================================================


def test_f025_r6_vinculada_con_el_iva_de_su_ctrpro_sin_aviso() -> None:
    # Con la partida del `ctrpro` (5, `01.01`): sin `sin_partida_en_linea_con_partida`.
    respuesta, repo = _ejecutar([vinculada(iva="IC21", partida="01.01")])
    fila = dcapro(respuesta)
    assert (fila["ivaide"], fila["ivacuo"]) == (3, 4.41)
    assert avisos(respuesta.lineas[0]) == []
    assert "iva" not in repo.lecturas_hechas()


def test_f025_r7_vinculada_con_otro_iva_lo_escribe_y_avisa() -> None:
    repo = RepositorioConIvas()
    respuesta, _ = _ejecutar([vinculada(iva="I10", partida="01.01")], repo=repo)
    fila = dcapro(respuesta)
    assert (fila["ivaide"], fila["tot"], fila["ivacuo"]) == (777750, 21.0, 2.1)
    assert avisos(respuesta.lineas[0]) == ["iva_distinto_del_contrato"]
    mensaje = respuesta.lineas[0].avisos[0].mensaje
    assert "I10" in mensaje and "3" in mensaje
    # El `ctrpro` no se toca.
    assert repo.ctrpro_filas == ctrpro()


def test_f025_r7_el_aviso_va_tras_los_del_contrato() -> None:
    respuesta, _ = _ejecutar([vinculada(ctrpro_ide=9002, precio=11.0, iva="I21")])
    assert avisos(respuesta.lineas[0]) == ["precio_distinto_del_contrato", "iva_distinto_del_contrato"]


def test_f025_r12_vinculada_no_lee_l8() -> None:
    for linea in (vinculada(), vinculada(iva="I21")):
        _r, repo = _ejecutar([linea])
        assert "plantilla_linea" not in repo.lecturas_hechas()


def test_f025_r12_vinculada_sin_historico_sin_aviso() -> None:
    """El producto 57 (`ctrpro` 9003) no tiene `dcapro` previa: hoy
    `producto_sin_historico`; desde F-025, nada."""
    respuesta, _ = _ejecutar([vinculada("L1", 9003, cantidad=1.0, precio=100.0)])
    assert avisos(respuesta.lineas[0]) == []
    assert dcapro(respuesta)["ivaide"] == 3


def test_f025_r11_vinculada_del_ctrpro_y_nada_de_la_plantilla_sucia() -> None:
    """La plantilla L8 del doble trae `med`, `natide` 999, `cueide` 888, `tex`
    ajeno...: ninguna llega; `natide`, `cueide` y `anexo` salen del `ctrpro`."""
    filas = ctrpro()
    filas[0].update(natide=1001, cueide=1002, anexo=2)
    repo = RepositorioConIvas({"plantilla_linea": lambda p: [plantilla_dcapro(p[0], envide=6, vmg=1)]},
                              ctrpro_filas=filas)
    respuesta, _ = _ejecutar([vinculada(), vinculada("L2", 9002, cantidad=1.0, precio=3.0)], repo=repo)
    primera, segunda = dcapro(respuesta, 0), dcapro(respuesta, 1)
    assert (primera["natide"], primera["cueide"], primera["anexo"]) == (1001, 1002, 2)
    assert (segunda["natide"], segunda["cueide"], segunda["anexo"]) == (0, 0, 0)
    for fila in (primera, segunda):
        assert (fila["med"], fila["canmed"], fila["envide"], fila["vmg"]) == (None, 0, 0, 0)
        assert len(fila) == 71


# =====================================================================================
# R8 · el IVA pedido solo cambia la tasa
# =====================================================================================


def _sin_ivaide(respuesta: Any) -> dict[str, Any]:
    filas = respuesta.model_dump(mode="json")["filas"]
    filas["dcapro"] = [{k: v for k, v in f.items() if k != "ivaide"} for f in filas["dcapro"]]
    return filas


@pytest.mark.parametrize("commit", [False, True], ids=["previa", "commit"])
def test_f025_r8_los_calculos_de_hoy_con_la_tasa_del_iva_pedido(commit: bool) -> None:
    """Con `I10` pedido, lo mismo que hoy con un `ctrpro`/plantilla cuyo IVA es
    al 10 %: `ivacuo`, `totiva`, `totdoc`, `tot`, la retencion, `mov` y estados."""
    lineas = [vinculada(), sin_vincular(cantidad=-1.0), vinculada("L3", 9002, cantidad=1.0, precio=3.0)]
    hoy, _ = ejecutar(lineas, commit=commit, repo=RepositorioDoble(
        {"retenciones": [ctrrec_fila()], "iva": [(3, 0.10)]}))
    pedido, _ = _ejecutar([{**l, "iva": "I10"} for l in lineas], commit=commit, repo=RepositorioConIvas(
        {"retenciones": [ctrrec_fila()]}))
    assert _sin_ivaide(pedido) == _sin_ivaide(hoy)
    assert [l.iva_cuota for l in pedido.lineas] == [l.iva_cuota for l in hoy.lineas] == [2.1, -0.27, 0.3]
    assert (pedido.totales, pedido.estados_contrato) == (hoy.totales, hoy.estados_contrato)
    assert [f["ivaide"] for f in pedido.filas["dcapro"]] == [777750] * 3


# =====================================================================================
# R18 · la respuesta no gana claves; `idempotente` como hoy
# =====================================================================================


def test_f025_r18_la_respuesta_no_gana_claves() -> None:
    sin, _ = _ejecutar([vinculada(), sin_vincular()])
    con, _ = _ejecutar([vinculada(iva="I10"), sin_vincular(iva="I21")])
    assert con.model_dump().keys() == sin.model_dump().keys()
    assert [l.model_dump().keys() for l in con.lineas] == [l.model_dump().keys() for l in sin.lineas]
    assert all("iva" not in l.model_dump() for l in con.lineas)


@pytest.mark.parametrize("codigo", ["I21", "I99"], ids=["valido", "no_valido"])
def test_f025_r18_idempotente_como_hoy(codigo: str) -> None:
    lecturas = {"referencia": [_EXISTENTE], "lineas_del_existente": _LINEAS_EXISTENTE}
    hoy, repo_hoy = ejecutar([vinculada(), sin_vincular()], repo=RepositorioDoble(lecturas))
    con, repo = _ejecutar([vinculada(iva=codigo), sin_vincular(iva=codigo)],
                          repo=RepositorioConIvas(lecturas))
    assert con.estado == "idempotente"
    assert con.model_dump() == hoy.model_dump()
    assert repo.lecturas_hechas() == repo_hoy.lecturas_hechas()


# =====================================================================================
# R20 · la traza
# =====================================================================================


def test_f025_r20_traza_con_n_lineas_con_iva(caplog: pytest.LogCaptureFixture) -> None:
    _r, trazas = trazar(caplog, [vinculada(iva="I10"), sin_vincular(), sin_vincular("L3", iva="I21")],
                        repo=RepositorioConIvas())
    assert trazas[0]["n_lineas_con_iva"] == 2
    for prohibido in ("I10", "I21", "777750", "777740", "0.21"):
        assert prohibido not in caplog.text, prohibido


def test_f025_r20_sin_iva_la_traza_no_cambia(caplog: pytest.LogCaptureFixture) -> None:
    _r, trazas = trazar(caplog, [vinculada(), sin_vincular()], repo=RepositorioConIvas())
    assert "n_lineas_con_iva" not in trazas[0]


def test_f025_r20_error_sin_codigos_de_iva(caplog: pytest.LogCaptureFixture) -> None:
    """Como `n_lineas_con_dto` (F-018 R18): solo en las que terminan bien."""
    _exc, trazas = trazar(caplog, [sin_vincular(iva="I99")], repo=RepositorioConIvas())
    assert (trazas[0]["resultado"], trazas[0]["codigos"]) == ("error", ["iva_no_valido"])
    assert "n_lineas_con_iva" not in trazas[0]
    assert "I99" not in caplog.text


# =====================================================================================
# R22 · con `commit:true`, la transaccion unica de F-009
# =====================================================================================

_IVAIDE = DCAPRO_COLUMNAS.index("ivaide")
_LINEAS_R22 = [vinculada(iva="I10"), sin_vincular(iva="I21")]


def test_f025_r22_commit_con_iva_en_la_transaccion_de_siempre() -> None:
    respuesta, repo = _ejecutar(_LINEAS_R22, commit=True)
    assert repo.transacciones == [{
        "database": "ruesma", "timeout_seconds": 30,
        "applock_resources": ["SIGRID_REFEXT_14", "SIGRID_SERIE_14", "SIGRID_IDE_con",
                              "SIGRID_IDE_dcapro", "SIGRID_IDE_ctrprodes", "SIGRID_IDE_mov",
                              "SIGRID_IDE_dcarec", "SIGRID_IDE_log"],
        "applock_timeout_ms": 10000, "max_retries": 3,
    }]
    assert repo.sentencias() == _SECUENCIA_COMPLETA
    inserts = [(sql, p) for _i, clave, sql, p in repo.en_transaccion if clave == "insert_dcapro"]
    cabecera = "INSERT INTO dbo.dcapro (" + ", ".join(f"[{c}]" for c in DCAPRO_COLUMNAS) + ") VALUES ("
    assert all(sql.startswith(cabecera) and len(p) == 71 for sql, p in inserts)
    assert [p[_IVAIDE] for _sql, p in inserts] == [777750, 777740]
    # Lo insertado es lo que se devuelve (relecturas de F-009).
    assert [p for _sql, p in inserts] == [list(f.values()) for f in respuesta.filas["dcapro"]]
    assert (respuesta.estado, respuesta.committed) == ("creado", True)
    assert [avisos(l) for l in respuesta.lineas] == [["sin_partida_en_linea_con_partida",
                                                      "iva_distinto_del_contrato"], []]


def test_f025_r22_el_reintento_es_reentrante_con_las_mismas_filas() -> None:
    repo = RepositorioConIvas(fallos={"insert_dcapro": lambda i: IntegrityError("2627") if i == 1 else None})
    respuesta, repo = _ejecutar(_LINEAS_R22, repo=repo, commit=True)
    assert len(repo.cursores) == 2
    (primero,) = repo.parametros_en_transaccion("insert_dcapro", intento=1)
    segundo = repo.parametros_en_transaccion("insert_dcapro", intento=2)
    assert segundo[0] == primero and len(segundo) == 2
    assert [p[_IVAIDE] for p in segundo] == [777750, 777740]
    # L18 una sola vez, fuera: el reintento no relee el catalogo.
    assert repo.parametros_de("ivas") == [[23, 1, "I10", "I21"]]
    assert respuesta.committed


def test_f025_r22_control_negativo_ninguna_sentencia_nueva_en_la_transaccion() -> None:
    """Con `iva` o sin el, la transaccion ejecuta el MISMO SQL (texto incluido):
    ninguna escritura nueva y nada de L18 dentro."""
    _r, con = _ejecutar(_LINEAS_R22, commit=True)
    _r, sin = _ejecutar([vinculada(), sin_vincular()], commit=True)
    assert [(c, sql) for _i, c, sql, _p in con.en_transaccion] == [
        (c, sql) for _i, c, sql, _p in sin.en_transaccion]
    escrituras = {sql for _i, _c, sql, _p in con.en_transaccion if sql.startswith(("INSERT", "UPDATE"))}
    conocidas = set(AlbaranCompraStatements.todas_las_sentencias())
    assert {sql for sql in escrituras if not sql.startswith("INSERT INTO dbo.dcapro ([")} <= conocidas
    assert all("dbo.iva" not in sql and "c.fecbaj, i.iva" not in sql for _i, _c, sql, _p in con.en_transaccion)
