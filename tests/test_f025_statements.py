# tests/test_f025_statements.py
"""
F-025 · T4: la `dcapro` sobre una base FIJA de 71 columnas (R10, R11, R13,
R15) y la lectura del catalogo de IVA, L18 (R21). Funciones puras: sin red ni
base de datos.
"""
from __future__ import annotations

import inspect
from typing import Any

import pytest

from application.use_cases import albaran_compra_statements as modulo
from application.use_cases.albaran_compra_statements import AlbaranCompraStatements

#: M112: las 71 columnas de `dcapro`, en el orden fisico de INFORMATION_SCHEMA.COLUMNS.
M112 = (
    "ide", "docide", "proide", "pos", "pre", "can", "tar", "dto", "tot", "fec", "pla", "res",
    "tex", "cueide", "envide", "almide", "ivaide", "ivacuo", "reqcuo", "prepma", "lintip",
    "cenide", "caaide", "anades", "serdes", "tardiv", "totdiv", "cod2", "refent", "garfec",
    "gardes", "unimed", "docoritip", "docoricod", "docoriide", "linoriide", "canser", "canfac",
    "cancan", "canorilin", "canoriant", "canoriori", "imporiant", "imporiori", "taride",
    "cuoman", "dncide", "dncproide", "obride", "paride", "natide", "parcandes", "med", "canmed",
    "pac", "item", "desesp", "nueusa", "edilin", "texcom", "anexo", "fecimp", "canped",
    "imporiantdiv", "imporioridiv", "cansub", "ico", "ivaope", "vmg", "mesrevpre", "ejerevpre",
)
#: varchar y text (M112): su vacio es `''`; `med` (image), `NULL`; el resto, 0.
TEXTO = {"dto", "res", "tex", "cod2", "refent", "unimed", "docoricod", "pac", "desesp", "texcom", "ico"}
#: Las 12 que hasta F-025 heredaban TODAS las sin vincular (M112).
NUNCA_TOCADAS = ("envide", "reqcuo", "lintip", "tardiv", "totdiv", "gardes", "cuoman", "nueusa",
                 "cansub", "ico", "ivaope", "vmg")
ORIGENES = {"peticion", "ctrpro", "calculada", "resuelta", "fija"}


def _vacio(columna: str) -> Any:
    if columna == "med":
        return None
    return "" if columna in TEXTO else 0


def _sucio(columna: str) -> Any:
    """Un valor que nunca es el vacio de su columna."""
    if columna == "med":
        return b"medicion ajena"
    return f"ajeno-{columna}" if columna in TEXTO else 7


#: Un `ctrpro` con TODAS las columnas de `dcapro` con valor, mas las suyas.
def _ctrpro_sucio(**extra: Any) -> dict[str, Any]:
    return {
        **{c: _sucio(c) for c in M112},
        "ide": 9001, "docide": 300, "pos": 64, "proide": 55, "pre": 10.5, "tar": 12.0, "dto": "",
        "can": 100.0, "canser": 20.0, "tot": 1050.0, "ivaide": 3, "res": "Hormigon",
        "unimed": "m3", "almide": 70, "cenide": 80, "caaide": 90, "paride": 5, "natide": 1001,
        "cueide": 1002, "anexo": 3, "cod2": "PLAN-7", "dncide": 41, "dncproide": 42,
        "tex": "texto del contrato", **extra,
    }


def _ctrpro_limpio(**extra: Any) -> dict[str, Any]:
    return {
        "ide": 9001, "docide": 300, "proide": 55, "pre": 10.5, "tar": 12.0, "dto": "",
        "can": 100.0, "canser": 20.0, "tot": 1050.0, "ivaide": 3, "res": "Hormigon",
        "unimed": "m3", "almide": 70, "cenide": 80, "caaide": 90, "paride": 5, **extra,
    }


def _vinculada(**extra: Any) -> dict[str, Any]:
    argumentos = {
        "indice": 0, "ctrpro": _ctrpro_sucio(), "ivaide": 3, "referencia_linea": "L1",
        "cantidad": 2.0, "precio": 10.5, "descripcion": None, "unidad": None,
        "cod_contrato": "CTSU16/0206", "ctride": 300, "obride": 5000, "almide": 70,
        "cenide": 80, "paride": 0, "iva": 0.21, "prepma": 0.0, **extra,
    }
    return modulo.construir_dcapro_vinculada(**argumentos)


def _sin_vincular(**extra: Any) -> dict[str, Any]:
    argumentos = {
        "indice": 1, "ivaide": 777740, "proide": 66, "referencia_linea": "L2", "cantidad": 3.0,
        "precio": 2.675, "descripcion": "Arena de rio", "unidad": "m3", "natide": 501,
        "cueide": 601, "caaide": 701, "obride": 5000, "almide": 70, "cenide": 80, "paride": 0,
        "iva": 0.21, "prepma": 0.0, **extra,
    }
    return modulo.construir_dcapro_sin_vincular(**argumentos)


# --- R10, R15: las 71 columnas y su base ------------------------------------------------


def test_f025_r10_dcapro_columnas_son_las_71_de_m112_en_su_orden() -> None:
    assert modulo.DCAPRO_COLUMNAS == M112
    assert len(M112) == 71 == len(set(M112))


@pytest.mark.parametrize("indice", [0, 1, 4])
def test_f025_r10_base_dcapro_es_el_vacio_del_alta_a_mano(indice: int) -> None:
    base = modulo.base_dcapro(indice)
    esperado = {c: _vacio(c) for c in M112} | {"ide": None, "docide": None, "pos": (indice + 1) * 64}
    assert base == esperado
    assert list(base) == list(M112)
    # Cada llamada da una fila nueva: nadie comparte la base.
    assert modulo.base_dcapro(indice) is not base


@pytest.mark.parametrize("construir", [_vinculada, _sin_vincular], ids=["vinculada", "sin_vincular"])
def test_f025_r15_toda_linea_lleva_las_71_columnas_en_su_orden(construir: Any) -> None:
    assert list(construir()) == list(M112)


@pytest.mark.parametrize(
    "funcion", [modulo.construir_dcapro_vinculada, modulo.construir_dcapro_sin_vincular],
    ids=["vinculada", "sin_vincular"],
)
def test_f025_r10_los_constructores_ya_no_reciben_plantilla(funcion: Any) -> None:
    parametros = inspect.signature(funcion).parameters
    assert "plantilla" not in parametros
    assert parametros["ivaide"].kind is inspect.Parameter.KEYWORD_ONLY
    assert all(p.kind is inspect.Parameter.KEYWORD_ONLY for p in parametros.values())


def test_f025_r10_lo_absorbido_por_la_base_ya_no_existe() -> None:
    for nombre in ("_RESETEO_SIN_VINCULAR", "_DCAPRO_SIN_PLANTILLA", "_base_de_linea"):
        assert not hasattr(modulo, nombre), nombre


def test_f025_r15_insert_de_71_columnas_es_el_texto_de_hoy_con_plantilla() -> None:
    """El texto que daba `insertar_clonada` con una plantilla de Sigrid (`SELECT *`,
    las 71 en su orden), ahora tambien sin plantilla."""
    s = AlbaranCompraStatements(database="ruesma")
    for fila in (_vinculada(), _sin_vincular(), modulo.base_dcapro(0)):
        sql, params = s.insertar_dcapro(fila)
        assert sql == s.insertar_clonada("dcapro", dict.fromkeys(M112))[0]
        assert sql == (
            "INSERT INTO dbo.dcapro (" + ", ".join(f"[{c}]" for c in M112) + ") VALUES ("
            + ", ".join(["?"] * 71) + ")"
        )
        assert params == list(fila.values())


# --- R11: la vinculada --------------------------------------------------------------


def test_f025_r11_vinculada_natide_cueide_anexo_del_ctrpro_y_med_vacio() -> None:
    fila = _vinculada()
    assert (fila["natide"], fila["cueide"], fila["anexo"]) == (1001, 1002, 3)
    assert (fila["med"], fila["canmed"]) == (None, 0)


def test_f025_r11_vinculada_sin_esas_columnas_en_el_ctrpro_da_0() -> None:
    fila = _vinculada(ctrpro=_ctrpro_limpio(natide=None, cueide=None, anexo=None))
    assert (fila["natide"], fila["cueide"], fila["anexo"]) == (0, 0, 0)
    fila = _vinculada(ctrpro=_ctrpro_limpio())
    assert (fila["natide"], fila["cueide"], fila["anexo"]) == (0, 0, 0)


@pytest.mark.parametrize("ivaide", [3, 777740, 0])
def test_f025_r6_vinculada_escribe_el_ivaide_que_le_dan(ivaide: int) -> None:
    """El caso de uso decide (el pedido o el del `ctrpro`); el constructor lo escribe."""
    assert _vinculada(ivaide=ivaide)["ivaide"] == ivaide


def test_f025_r11_lo_de_hoy_de_la_vinculada_sigue_igual() -> None:
    fila = _vinculada(paride=5, almide=71, cenide=81, prepma=9.0)
    assert {c: fila[c] for c in (
        "proide", "can", "pre", "tar", "dto", "tot", "ivacuo", "res", "tex", "almide", "obride",
        "cenide", "caaide", "paride", "docoritip", "docoricod", "docoriide", "linoriide",
        "canoriori", "imporiori", "refent", "cod2", "dncide", "dncproide", "prepma", "unimed",
    )} == {
        "proide": 55, "can": 2.0, "pre": 10.5, "tar": 12.0, "dto": "", "tot": 21.0,
        "ivacuo": 4.41, "res": "Hormigon", "tex": "texto del contrato", "almide": 71,
        "obride": 5000, "cenide": 81, "caaide": 90, "paride": 5, "docoritip": 44,
        "docoricod": "CTSU16/0206", "docoriide": 300, "linoriide": 9001, "canoriori": 100.0,
        "imporiori": 1050.0, "refent": "L1", "cod2": "PLAN-7", "dncide": 41, "dncproide": 42,
        "prepma": 9.0, "unimed": "m3",
    }


def test_f025_r11_vinculada_sin_unidad_en_ningun_sitio_va_vacia() -> None:
    assert _vinculada(ctrpro=_ctrpro_limpio(unimed=None))["unimed"] == ""


# --- R13: la sin vincular -----------------------------------------------------------


def test_f025_r13_sin_vincular_las_12_que_nadie_tocaba_a_su_vacio() -> None:
    fila = _sin_vincular()
    assert {c: fila[c] for c in NUNCA_TOCADAS} == {c: _vacio(c) for c in NUNCA_TOCADAS}


def test_f025_r13_sin_vincular_escribe_el_ivaide_que_le_dan() -> None:
    assert _sin_vincular()["ivaide"] == 777740
    assert _sin_vincular(ivaide=0)["ivaide"] == 0


def test_f025_r13_lo_de_hoy_de_la_sin_vincular_sigue_igual() -> None:
    fila = _sin_vincular(paride=8, prepma=2.0)
    assert {c: fila[c] for c in (
        "proide", "can", "pre", "tar", "dto", "tot", "ivacuo", "res", "unimed", "natide",
        "cueide", "caaide", "obride", "almide", "cenide", "paride", "docoritip", "docoricod",
        "docoriide", "linoriide", "refent", "prepma", "canoriori", "imporiori", "cod2",
        "dncide", "dncproide", "med", "canmed", "anexo",
    )} == {
        "proide": 66, "can": 3.0, "pre": 2.675, "tar": 2.675, "dto": "", "tot": 8.03,
        "ivacuo": 1.69, "res": "Arena de rio", "unimed": "m3", "natide": 501, "cueide": 601,
        "caaide": 701, "obride": 5000, "almide": 70, "cenide": 80, "paride": 8,
        "docoritip": 0, "docoricod": "", "docoriide": 0, "linoriide": 0, "refent": "L2",
        "prepma": 2.0, "canoriori": 0, "imporiori": 0, "cod2": "", "dncide": 0,
        "dncproide": 0, "med": None, "canmed": 0, "anexo": 0,
    }
    assert _sin_vincular(unidad=None)["unimed"] == ""


@pytest.mark.parametrize("construir", [_vinculada, _sin_vincular], ids=["vinculada", "sin_vincular"])
def test_f025_r10_con_dto_sigue_la_regla_de_f018(construir: Any) -> None:
    fila = construir(precio=18.625, cantidad=1.0, dto=40.0)
    assert (fila["tar"], fila["dto"], fila["tot"]) == (18.625, "40%", 11.18)


# --- R10: el inventario de origenes, ejecutable ----------------------------------------


@pytest.mark.parametrize("nombre", ["ORIGEN_DCAPRO_VINCULADA", "ORIGEN_DCAPRO_SIN_VINCULAR"])
def test_f025_r10_los_origenes_cubren_las_71(nombre: str) -> None:
    origen = getattr(modulo, nombre)
    assert list(origen) == list(M112)
    assert set(origen.values()) <= ORIGENES


def test_f025_r10_un_origen_de_una_columna_que_no_existe_se_rechaza_con_su_nombre() -> None:
    """La guarda de `_origenes_dcapro`: una errata en el inventario no se pierde
    en silencio (el dict sale de `DCAPRO_COLUMNAS`), sale con el nombre que sobra.
    Mata el superviviente 1 de la campana de F-025 (mensaje del `assert`)."""
    with pytest.raises(AssertionError, match="columna_inventada"):
        modulo._origenes_dcapro(ide="calculada", columna_inventada="peticion")


def test_f025_r10_vinculada_lo_fijo_no_depende_de_nada_leido_ni_pedido() -> None:
    """Con un `ctrpro` sucio y otro limpio, y otros datos pedidos y resueltos, las
    columnas `fija` no cambian; las de `ctrpro`, si, y son las del `ctrpro`."""
    sucia = _vinculada()
    limpia = _vinculada(
        ctrpro=_ctrpro_limpio(ide=9002, proide=56, caaide=91, tex="otro", natide=2, cueide=4,
                              anexo=1, cod2="X", dncide=1, dncproide=2, can=5.0, tot=50.0),
        referencia_linea="L9", cantidad=-1.0, precio=99.0, descripcion="otra", unidad="kg",
        cod_contrato="OTRO", ctride=301, obride=5001, almide=71, cenide=81, paride=6,
        ivaide=4, iva=0.1, prepma=3.0, indice=3, dto=10.0,
    )
    origen = modulo.ORIGEN_DCAPRO_VINCULADA
    fijas = [c for c, o in origen.items() if o == "fija"]
    assert {c: sucia[c] for c in fijas} == {c: limpia[c] for c in fijas}
    assert {c: sucia[c] for c in fijas if c != "docoritip"} == {
        c: _vacio(c) for c in fijas if c != "docoritip"}
    assert sucia["docoritip"] == 44
    # `ide` y `docide` los pone `numerar`: aqui, `None` en las dos.
    variables = [c for c, o in origen.items() if o != "fija" and c not in ("ide", "docide")]
    assert all(sucia[c] != limpia[c] for c in variables), [
        c for c in variables if sucia[c] == limpia[c]]
    assert {c for c, o in origen.items() if o == "ctrpro"} == {
        "proide", "tex", "caaide", "linoriide", "canoriori", "imporiori", "cod2", "dncide",
        "dncproide", "natide", "cueide", "anexo"}


def test_f025_r10_sin_vincular_lo_fijo_no_depende_de_nada_leido_ni_pedido() -> None:
    una = _sin_vincular()
    otra = _sin_vincular(
        indice=4, ivaide=3, proide=67, referencia_linea="L7", cantidad=-2.0, precio=5.0,
        descripcion="otra", unidad="kg", natide=502, cueide=602, caaide=702, obride=5001,
        almide=71, cenide=81, paride=9, iva=0.1, prepma=1.0, dto=10.0,
    )
    origen = modulo.ORIGEN_DCAPRO_SIN_VINCULAR
    fijas = [c for c, o in origen.items() if o == "fija"]
    assert {c: una[c] for c in fijas} == {c: otra[c] for c in fijas} == {c: _vacio(c) for c in fijas}
    # `ide` y `docide` los pone `numerar`: aqui, `None` en las dos.
    variables = [c for c, o in origen.items() if o != "fija" and c not in ("ide", "docide")]
    assert all(una[c] != otra[c] for c in variables), [c for c in variables if una[c] == otra[c]]
    assert "ctrpro" not in origen.values()


# --- R21: L18 ------------------------------------------------------------------------


def test_f025_r21_l18_lee_el_catalogo_de_iva_de_la_empresa_con_marcadores() -> None:
    assert modulo.TIP_IVA == 23
    assert modulo.L18_IVAS == (
        "SELECT c.ide, c.cod, c.fecbaj, i.iva FROM dbo.con c JOIN dbo.iva i ON i.ide = c.ide "
        "WHERE c.tip = ? AND c.emp = ? AND c.cod IN {marcadores}"
    )
    s = AlbaranCompraStatements(database="ruesma")
    sql, params = s.leer_ivas(1, ["I21", "i0"])
    assert sql == modulo.L18_IVAS.format(marcadores="(?, ?)")
    assert params == [23, 1, "I21", "i0"]
    with pytest.raises(ValueError, match="Lista vacia"):
        s.leer_ivas(1, [])


def test_f025_r21_l18_esta_entre_las_sentencias_validadas() -> None:
    assert modulo.L18_IVAS.format(marcadores="(?)") in AlbaranCompraStatements.todas_las_sentencias()


def test_f025_r21_l18_pasa_por_el_guardia_de_bases(monkeypatch: pytest.MonkeyPatch) -> None:
    vistas: list[str] = []
    original = modulo.DatabaseReferenceGuard.validate

    def espia(sql: str, **kwargs: Any) -> Any:
        vistas.append(sql)
        return original(sql, **kwargs)

    monkeypatch.setattr(modulo.DatabaseReferenceGuard, "validate", staticmethod(espia))
    s = AlbaranCompraStatements(database="ruesma")
    assert modulo.L18_IVAS.format(marcadores="(?)") in vistas
    vistas.clear()
    s.leer_ivas(1, ["I21", "I10", "i4"])
    assert vistas == [modulo.L18_IVAS.format(marcadores="(?, ?, ?)")]
