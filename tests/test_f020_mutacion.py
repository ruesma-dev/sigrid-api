# tests/test_f020_mutacion.py
"""F-020 T15 · tests que cierran los supervivientes de la campaña de mutación
(`progress/mutacion_F-020.md`). Cada test nombra la línea y el mutante que mata.
Sin red ni BBDD."""
from __future__ import annotations

import dataclasses
import json
import logging
from decimal import Decimal
from typing import Any

import pytest
from pydantic import ValidationError

from application.use_cases.comparativo_statements import (
    TIP_COMPARATIVO,
    ComparativoStatements,
    estado_admitido,
    fallos_de_cuadre,
)
from application.use_cases.create_comparativo_use_case import _Obra
from domain.models.comparativo_models import (
    ComparativoRequest,
    OfertaIn,
    PrecioOfertaIn,
)
from tests.f020_dobles import BD, Mundo, Repositorio, oferta, peticion
from tests.test_f020_statements import (
    _lineas,
    _oferta,
    _ofertas,
    _validar,
    necesidad,
    oferta_ok,
)
from tests.test_f020_transaccion import _filas, grabar
from tests.test_f020_use_case import _existente, ejecutar, fallo

# --------------------------------------------------------------------------- #
# comparativo_statements.py
# --------------------------------------------------------------------------- #


def test_f020_t15_serie_sin_estini_es_la_inicial_por_defecto() -> None:
    """:130 `if serie is None` -> `if not serie`: una serie leida sin `estini` no es «sin serie»."""
    assert estado_admitido(TIP_COMPARATIVO, 1, {}) is True
    assert estado_admitido(TIP_COMPARATIVO, 1, None) is False


def test_f020_t15_l2_admite_justo_un_centimo() -> None:
    """:232 `>` -> `>=`: R24 L2 es «± 0,01», el centimo exacto cuadra."""
    oferta_l2 = _oferta(
        [{"necesidad": 1, "precio": 10.0, "dto": 10.0, "precio_neto": 9.01, "importe": 9.01, "cuota_iva": 0.0}],
        importe_bruto=10.0, base=9.01, cuota_iva=0.0, total=9.01)
    assert fallos_de_cuadre(oferta_l2, {1: Decimal(1)}, {}) == []


def test_f020_t15_l2_el_neto_esperado_es_importe_entre_cantidad() -> None:
    """:239 `importe / can` -> `importe * can`: el `esperado` del neto es 18 / 2."""
    mala = _oferta(
        [{"necesidad": 1, "precio": 10.0, "dto": 10.0, "precio_neto": 9.5, "importe": 18.0, "cuota_iva": 0.0}],
        importe_bruto=20.0, base=18.0, cuota_iva=0.0, total=18.0)
    neto = [f for f in fallos_de_cuadre(mala, {1: Decimal(2)}, {}) if f["campo"] == "precios.precio_neto"]
    assert [(f["regla"], f["esperado"]) for f in neto] == [("L2", 9.0)]


def test_f020_t15_cuenta_no_resuelta_nombra_la_naturaleza() -> None:
    """:402 `naturaleza[1]` -> `naturaleza[2]`: el mensaje lleva el `cod` de la naturaleza, no `numemp`."""
    with pytest.raises(Exception) as error:
        _validar(_lineas(17), [necesidad(17, proide=302, pro_cod="QA9999")])
    [linea] = error.value.details["lineas"]
    assert linea["codigo"] == "cuenta_no_resuelta" and "La naturaleza 'QA99' " in linea["mensaje"]


def test_f020_t15_prepma_nulo_es_cero() -> None:
    """:417 `or 0` -> `or 1`: un `prepma` NULL de la necesidad pasa como 0."""
    [linea], _avisos = _validar(_lineas(11), [necesidad(11, prepma=None)])
    assert linea.prepma == 0.0


def test_f020_t15_resueltas_y_obra_inmutables() -> None:
    """:444 y use case :112 `frozen=True` -> `False`: lo resuelto no se toca despues de validar."""
    [resuelta] = _ofertas([oferta_ok()])
    with pytest.raises(dataclasses.FrozenInstanceError):
        resuelta.empide = 99  # type: ignore[misc]
    obra = _Obra(ide=1, cenide=2, almide=3)
    with pytest.raises(dataclasses.FrozenInstanceError):
        obra.ide = 9  # type: ignore[misc]


def test_f020_t15_t3_agrupa_por_el_ide_del_iva_no_por_su_tasa() -> None:
    """:528 `int(iva[0])` -> `int(iva[1])`: `I21` e `I21RCC` son dos IVA (dos bases), aunque
    ambos tengan tasa 0,21; con la tasa como clave se fundirian en una."""
    dos = oferta_ok(
        precios=[{"necesidad": 11, "precio": 0.01, "importe": 0.02, "iva": "I21", "cuota_iva": 0.0},
                 {"necesidad": 12, "precio": 0.02, "importe": 0.02, "iva": "I21RCC", "cuota_iva": 0.0}],
        totales={"importe_bruto": 0.04, "base": 0.04, "cuota_iva": 0.0, "total": 0.04})
    assert len(_ofertas([dos])) == 1


def test_f020_t15_todas_las_sentencias_con_un_solo_marcador() -> None:
    """:883 `_marcadores(1)` -> `(2)`: las de `IN` se comprueban con un marcador."""
    todas = ComparativoStatements.todas_las_sentencias()
    assert ComparativoStatements.LC9_ENTES.format(marcadores="(?)") in todas
    assert ComparativoStatements.LC9_ENTES.format(marcadores="(?, ?)") not in todas


def test_f020_t15_contar_dcopro_solo_lineas_con_comlin() -> None:
    """:990 `[comide, 0, ...]` -> `[comide, 1, ...]`: `comlinide > 0`, no `> 1`."""
    assert ComparativoStatements(database=BD).contar_dcopro(10, [11, 12])[1] == [10, 0, 11, 12]


# --------------------------------------------------------------------------- #
# create_comparativo_use_case.py
# --------------------------------------------------------------------------- #


def test_f020_t15_duracion_desde_un_reloj_que_no_empieza_en_cero(caplog: pytest.LogCaptureFixture) -> None:
    """:214 `- arranque` -> `+ arranque`: con el reloj en 0 los dos dan lo mismo."""
    caplog.set_level(logging.INFO, logger="application.use_cases.create_comparativo_use_case")
    instantes = iter([100.0, 101.0, 101.1, 101.3, 101.5, 102.0])
    grabar(reloj=lambda: next(instantes))
    assert json.loads(caplog.records[-1].getMessage())["duracion_ms"] == 2000.0


def test_f020_t15_traza_sin_escapar_lo_que_no_es_ascii(caplog: pytest.LogCaptureFixture) -> None:
    """:215 `ensure_ascii=False` -> `True`: la traza se lee tal cual en Application Insights."""
    caplog.set_level(logging.INFO, logger="application.use_cases.create_comparativo_use_case")
    mundo = Mundo()
    mundo.usuarios.add("peña")
    ejecutar(Repositorio(mundo=mundo), usu="peña")
    assert '"usu": "peña"' in caplog.records[-1].getMessage()


def _una_linea() -> dict[str, Any]:
    return oferta(precios=[{"necesidad": 11, "precio": 10.0, "importe": 20.0, "iva": "I21", "cuota_iva": 4.2}],
                  totales={"importe_bruto": 20.0, "base": 20.0, "cuota_iva": 4.2, "total": 24.2})


def test_f020_t15_comparativo_de_una_sola_linea() -> None:
    """:274 `lineas[0]` -> `lineas[1]`: con una linea no hay `lineas[1]`."""
    r = ejecutar(lineas=[{"necesidad": 11, "cantidad": 2.0, "precio_referencia": 9.5}], ofertas=[_una_linea()])
    assert r["estado"] == "previsto" and r["dnc"]["ide"] == 900 and len(r["lineas"]) == 1


def test_f020_t15_naturaleza_no_valida_lleva_el_cod_de_la_ficha() -> None:
    """:427 `f[2]` -> `f[3]`: la naturaleza del fallo es `auxpronat.cod`, no `numemp`."""
    mundo = Mundo()
    mundo.fichas_pro[300] = (300, 50, "SM99", 7, 20250101, "MOD.SM", "6000000000")
    [linea, _otra] = fallo(Repositorio(mundo=mundo)).details["lineas"]
    assert (linea["codigo"], linea["naturaleza"]) == ("naturaleza_no_valida", "SM99")


def test_f020_t15_iva_sin_tasa_es_cero() -> None:
    """:455 `or 0` -> `or 1`: un `iva.iva` NULL es tasa 0, no 1."""
    mundo = Mundo()
    mundo.ivas.append((888000, 1, "I0", None))
    sin_tasa = oferta(precios=[
        {"necesidad": 12, "precio": 10.0, "importe": 10.0, "iva": "I0", "cuota_iva": 0.0},
        {"necesidad": 11, "precio": 10.0, "importe": 20.0, "iva": "I21", "cuota_iva": 4.2}],
        totales={"importe_bruto": 30.0, "base": 30.0, "cuota_iva": 4.2, "total": 34.2})
    assert ejecutar(Repositorio(mundo=mundo), ofertas=[sin_tasa])["estado"] == "previsto"


def test_f020_t15_texto_vacio_de_la_ficha_pasa_tal_cual() -> None:
    """:478 `v is None` -> `not v`: un `''` de la ficha no es NULL (`dirdir1` es `text`)."""
    mundo = Mundo()
    mundo.prv[500] = (*mundo.prv[500][:-1], "")
    _r, repo = grabar(Repositorio(mundo=mundo))
    assert [d["dirdir1"] for d in _filas(repo, "dco") if d["entide"] == 500] == [""]


def test_f020_t15_idempotente_devuelve_el_estado_de_cada_oferta() -> None:
    """:528 `f[2]` -> `f[3]`: el `estado` es `con.est`, no el `entide`."""
    mundo = Mundo()
    mundo.existentes[8000] = _existente(ofertas=[(8001, "OC26/8001", 3, 700), (8002, "OC26/8002", 1, 500)])
    r = ejecutar(Repositorio(mundo=mundo))
    assert [(o["entide"], o["estado"]) for o in r["ofertas"]] == [(700, 3), (500, 1)]


def test_f020_t15_rac_con_ides_seguidos() -> None:
    """:738 `ide_rac += 1` -> `+= 2`: dos ofertas en REB, dos `rac` con `ide` consecutivos."""
    _r, repo = grabar(ofertas=[oferta(estado=3), oferta(ente=500, resumen="Oferta dos", empleado="E2", estado=3)])
    assert [r["ide"] for r in _filas(repo, "rac")] == [100, 101]


# --------------------------------------------------------------------------- #
# comparativo_models.py: limites exactos de R13 y R19
# --------------------------------------------------------------------------- #


def _valida(**cambios: Any) -> ComparativoRequest:
    return ComparativoRequest.model_validate(peticion(**cambios))


def _invalida(**cambios: Any) -> None:
    with pytest.raises(ValidationError):
        _valida(**cambios)


def test_f020_t15_necesidad_estricta() -> None:
    """:105 `strict=True` -> `False`: `"11"` no es una necesidad."""
    _invalida(lineas=[{"necesidad": "11", "cantidad": 2.0, "precio_referencia": 9.5},
                      {"necesidad": 12, "cantidad": 1.0, "precio_referencia": 9.0}])


def test_f020_t15_iva_y_precio_neto_en_su_limite() -> None:
    """:123 `min_length=1` -> `2` y :134 `is None` -> `not valor`: un IVA de una letra y un neto 0."""
    assert PrecioOfertaIn(necesidad=1, precio=1.0, importe=0.0, iva="X", cuota_iva=0.0).iva == "X"
    precio = PrecioOfertaIn(necesidad=1, precio=1.0, dto=50.0, precio_neto=0.0, importe=0.0, cuota_iva=0.0)
    assert precio.precio_neto == 0.0


def test_f020_t15_oferta_en_sus_limites() -> None:
    """:171-173: `forma_pago` hasta 24; `estado` y `fecha` estrictos."""
    assert _valida(ofertas=[oferta(forma_pago="P" * 24)]).ofertas[0].forma_pago == "P" * 24
    _invalida(ofertas=[oferta(forma_pago="P" * 25)])
    _invalida(ofertas=[oferta(estado="1")])
    _invalida(ofertas=[oferta(fecha="20261126")])


def test_f020_t15_cabecera_en_sus_limites() -> None:
    """:187-199: minimos de 1, maximos de 24, `serie` desde 1 y `estado` estricto."""
    r = _valida(database="X", serie=1, actividad="A", tipo_contrato="T", cod_obra="O" * 24, empleado="E" * 24)
    assert (r.database, r.serie, r.actividad, r.tipo_contrato) == ("X", 1, "A", "T")
    _invalida(cod_obra="O" * 25)
    _invalida(empleado="E" * 25)
    _invalida(estado="1")


def test_f020_t15_empleado_vacio_no_llega_al_caso_de_uso() -> None:
    """Prueba de la equivalencia de use case :402 (`is not None` -> truthy): el modelo no deja
    pasar un empleado vacio ni en blanco, asi que los dos filtros ven lo mismo."""
    for vacio in ("", "   "):
        with pytest.raises(ValidationError):
            OfertaIn.model_validate(oferta(empleado=vacio))


def test_f020_t15_dentro_de_la_transaccion_el_max_va_bloqueado() -> None:
    """use case :563 `bloquear=True` -> `False`: EC2-EC8 llevan UPDLOCK, HOLDLOCK (el doble
    rechaza dentro de la transaccion cualquier lectura de fuera salvo EC1 = LC13)."""
    _r, repo = grabar()
    assert [n for n, _p in repo.sentencias].count("tx_max_cod") == 2


def test_f020_t15_totales_estrictos_y_referencia_de_una_letra() -> None:
    """models :158 `strict=True` -> `False` (cuota de los totales) y :189 `min_length=1` -> `2`."""
    totales = {"importe_bruto": 30.0, "base": 30.0, "cuota_iva": "6.3", "total": 36.3}
    _invalida(ofertas=[oferta(totales=totales)])
    assert _valida(referencia_externa="X").referencia_externa == "X"


def test_f020_t15_rm6_sin_raz_ni_res_entres_vacio() -> None:
    """RM6, use case :482 `or ""`: ficha sin `raz` y ente sin `res` -> `entres` y `diremp1` `''`
    (el vacio de un `varchar`), ni NULL ni otro texto."""
    mundo = Mundo()
    mundo.entes[705] = (705, 40, 1, 0, "R0005", None)
    mundo.ref[705] = (705, "", "", "", "ES")
    _r, repo = grabar(Repositorio(mundo=mundo), ofertas=[oferta(ente=705)])
    assert [(d["entres"], d["diremp1"]) for d in _filas(repo, "dco")] == [("", "")]


def test_f020_t15_rm6_con_dto_el_neto_distinto_es_lo_normal() -> None:
    """RM6, statements :514: `precio_neto_sin_dto` solo cuando NO hay `dto`."""
    con_dto = oferta_ok(
        precios=[{"necesidad": 12, "precio": 10.0, "dto": 10.0, "precio_neto": 9.0, "importe": 9.0, "iva": "I21",
                  "cuota_iva": 1.89},
                 {"necesidad": 11, "precio": 10.0, "importe": 20.0, "iva": "I21", "cuota_iva": 4.2}],
        totales={"importe_bruto": 30.0, "base": 29.0, "cuota_iva": 6.09, "total": 35.09})
    assert len(_ofertas([con_dto])) == 1


# --------------------------------------------------------------------------- #
# Pasada 3 (tras la cota de CR2)
# --------------------------------------------------------------------------- #


def test_f020_t15_p3_el_fallo_de_linea_lleva_su_necesidad_aunque_sea_0() -> None:
    """statements :183 `is not None` -> truthy: el fallo de linea lleva `necesidad` siempre que
    se la pasen (el ayudante no decide por el valor)."""
    from application.use_cases.comparativo_statements import _fallo

    assert _fallo("L1", "precios.importe", Decimal(1), Decimal(0), 0)["necesidad"] == 0
    assert "necesidad" not in _fallo("T1", "totales.base", Decimal(1), Decimal(0))


def test_f020_t15_p3_precios_estrictos() -> None:
    """models :113 y :125 `strict=True` -> `False`: `precio_referencia` y `precio` no llegan como texto."""
    _invalida(lineas=[{"necesidad": 11, "cantidad": 2.0, "precio_referencia": "9.5"},
                      {"necesidad": 12, "cantidad": 1.0, "precio_referencia": 9.0}])
    precios = [{"necesidad": 12, "precio": "10", "importe": 10.0, "iva": "I21", "cuota_iva": 2.1},
               {"necesidad": 11, "precio": 10.0, "importe": 20.0, "iva": "I21", "cuota_iva": 4.2}]
    _invalida(ofertas=[oferta(precios=precios)])


def test_f020_t15_p3_neto_cero_es_cero() -> None:
    """models :156 `is None` -> `not`: un `precio_neto` 0 (con `dto`) es el neto, no el `precio`."""
    precio = PrecioOfertaIn(necesidad=1, precio=10.0, dto=50.0, precio_neto=0.0, importe=0.0, cuota_iva=0.0)
    assert precio.neto == 0.0


def test_f020_t15_p3_mas_limites_de_la_peticion() -> None:
    """models :181 (empleado de la oferta ≤ 24), :201 (`fecha` estricta), :202 (`resumen` desde 1)
    y :203 (`actividad` ≤ 24)."""
    _invalida(ofertas=[oferta(empleado="E" * 25)])
    _invalida(fecha="20261126")
    _invalida(actividad="A" * 25)
    assert _valida(resumen="X", actividad="A" * 24).resumen == "X"
