# tests/test_f020_models.py
"""
F-020 · contrato de `POST /api/sigrid/comparativo` (R1, R2, R9b, R13, R19,
R24, R34, R35): un caso por regla de R2 y de R19. Sin red ni base.
"""
from __future__ import annotations

import copy
from typing import Any

import pytest
from pydantic import ValidationError

from domain.models.comparativo_models import (
    CODIGOS_AVISO,
    CODIGOS_COMPARATIVO,
    CODIGOS_LINEA,
    CODIGOS_OFERTA,
    ComparativoError,
    ComparativoRequest,
    ComparativoResultado,
)


def oferta(**cambios: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "ente": 700, "forma_pago": "P120", "estado": 1, "fecha": 20261126, "resumen": "Oferta 1",
        "totales": {"importe_bruto": 30.0, "base": 30.0, "cuota_iva": 6.3, "total": 36.3},
        "precios": [
            {"necesidad": 11, "precio": 10.0, "importe": 20.0, "iva": "I21", "cuota_iva": 4.2},
            {"necesidad": 12, "precio": 10.0, "importe": 10.0, "iva": "I21", "cuota_iva": 2.1},
        ],
    }
    base.update(cambios)
    return base


def peticion(**cambios: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "database": "ruesma", "usu": "prueba", "referencia_externa": "CMP-1", "empresa": 1,
        "cod_obra": "0730", "serie": 199, "estado": 1, "fecha": 20261126, "resumen": "Hormigon",
        "actividad": "SM99", "empleado": "E1",
        "lineas": [
            {"necesidad": 11, "cantidad": 2.0, "precio_referencia": 9.5},
            {"necesidad": 12, "cantidad": 1.0, "precio_referencia": 9.0},
        ],
        "ofertas": [oferta()],
    }
    base.update(cambios)
    return base


def invalida(cuerpo: dict[str, Any]) -> ValidationError:
    with pytest.raises(ValidationError) as error:
        ComparativoRequest.model_validate(cuerpo)
    return error.value


def test_f020_r1_peticion_valida_y_previa_por_defecto() -> None:
    req = ComparativoRequest.model_validate(peticion())
    assert req.commit is False
    assert req.tipo_contrato is None
    assert req.ofertas[0].empleado is None
    assert req.ofertas[0].precios[0].dto is None


def test_f020_r1_extra_forbid_en_todos_los_niveles() -> None:
    invalida(peticion(sobra=1))
    cuerpo = peticion()
    cuerpo["lineas"][0]["sobra"] = 1
    invalida(cuerpo)
    cuerpo = peticion()
    cuerpo["ofertas"][0]["precios"][0]["sobra"] = 1
    invalida(cuerpo)
    cuerpo = peticion()
    cuerpo["ofertas"][0]["totales"]["sobra"] = 1
    invalida(cuerpo)


def test_f020_r1_numeros_estrictos() -> None:
    invalida(peticion(empresa="1"))
    invalida(peticion(serie="199"))
    cuerpo = peticion()
    cuerpo["lineas"][0]["cantidad"] = "2"
    invalida(cuerpo)
    invalida(peticion(commit="true"))


def test_f020_r2_lineas_u_ofertas_vacias() -> None:
    invalida(peticion(lineas=[]))
    invalida(peticion(ofertas=[]))


def test_f020_r2_necesidad_repetida_en_lineas() -> None:
    cuerpo = peticion()
    cuerpo["lineas"][1]["necesidad"] = 11
    invalida(cuerpo)


def test_f020_r2_precio_que_falta() -> None:
    cuerpo = peticion()
    del cuerpo["ofertas"][0]["precios"][1]
    invalida(cuerpo)


def test_f020_r2_precio_que_sobra() -> None:
    cuerpo = peticion()
    cuerpo["ofertas"][0]["precios"].append(
        {"necesidad": 13, "precio": 1.0, "importe": 0.0, "cuota_iva": 0.0}
    )
    invalida(cuerpo)


def test_f020_r2_precio_repetido_aunque_cuenten_igual() -> None:
    cuerpo = peticion()
    cuerpo["ofertas"][0]["precios"][1]["necesidad"] = 11
    invalida(cuerpo)


def test_f020_r2_se_empareja_por_necesidad_no_por_posicion() -> None:
    cuerpo = peticion()
    cuerpo["ofertas"][0]["precios"].reverse()
    assert [p.necesidad for p in ComparativoRequest.model_validate(cuerpo).ofertas[0].precios] == [12, 11]


@pytest.mark.parametrize("fecha", [2026112, 20261131, 20260229, 202611260])
def test_f020_r9b_fecha_de_calendario(fecha: int) -> None:
    invalida(peticion(fecha=fecha))
    invalida(peticion(ofertas=[oferta(fecha=fecha)]))


def test_f020_r9b_fecha_obligatoria_sin_defecto() -> None:
    cuerpo = peticion()
    del cuerpo["fecha"]
    invalida(cuerpo)
    cuerpo = peticion()
    del cuerpo["ofertas"][0]["fecha"]
    invalida(cuerpo)


@pytest.mark.parametrize("campo,valor", [
    ("cantidad", -1.0), ("cantidad", 1.0000001), ("precio_referencia", -0.01),
    ("precio_referencia", 0.1234567),
])
def test_f020_r13_cantidad_y_precio_de_referencia(campo: str, valor: float) -> None:
    cuerpo = peticion()
    cuerpo["lineas"][0][campo] = valor
    invalida(cuerpo)


def test_f020_r13_seis_decimales_y_cero_valen() -> None:
    cuerpo = peticion()
    cuerpo["lineas"][0].update(cantidad=0.0, precio_referencia=1.123456)
    ComparativoRequest.model_validate(cuerpo)


def test_f020_r19_ente_forma_pago_estado_resumen_obligatorios() -> None:
    for campo in ("ente", "forma_pago", "estado", "resumen", "totales", "precios"):
        cuerpo = peticion()
        del cuerpo["ofertas"][0][campo]
        invalida(cuerpo)


def test_f020_r19_resumen_y_referencia_de_oferta_largos() -> None:
    invalida(peticion(ofertas=[oferta(resumen="")]))
    invalida(peticion(ofertas=[oferta(resumen="x" * 129)]))
    invalida(peticion(ofertas=[oferta(referencia_oferta="x" * 129)]))
    ComparativoRequest.model_validate(peticion(ofertas=[oferta(referencia_oferta="x" * 128)]))


def test_f020_r19_precio_bruto_no_negativo_y_cero_es_no_ofertada() -> None:
    cuerpo = peticion()
    cuerpo["ofertas"][0]["precios"][0]["precio"] = -1.0
    invalida(cuerpo)
    cuerpo = peticion()
    cuerpo["ofertas"][0]["precios"][0].update(precio=0.0)
    ComparativoRequest.model_validate(cuerpo)


@pytest.mark.parametrize("dto", [0.0, 100.0, -5.0, 10.123])
def test_f020_r19_dto_entre_0_y_100_con_dos_decimales(dto: float) -> None:
    cuerpo = peticion()
    cuerpo["ofertas"][0]["precios"][0].update(dto=dto, precio_neto=9.0)
    invalida(cuerpo)


def test_f020_r19_precio_neto_obligatorio_con_dto() -> None:
    cuerpo = peticion()
    cuerpo["ofertas"][0]["precios"][0]["dto"] = 10.0
    invalida(cuerpo)
    cuerpo["ofertas"][0]["precios"][0]["precio_neto"] = 9.0
    req = ComparativoRequest.model_validate(cuerpo)
    assert req.ofertas[0].precios[0].dto == 10.0


def test_f020_r19_precio_neto_como_mucho_diez_decimales() -> None:
    cuerpo = peticion()
    cuerpo["ofertas"][0]["precios"][0].update(dto=5.43, precio_neto=3.3099499155)
    ComparativoRequest.model_validate(cuerpo)
    cuerpo["ofertas"][0]["precios"][0]["precio_neto"] = 3.30994991551
    invalida(cuerpo)


def test_f020_r19_sin_dto_el_neto_si_viene_es_el_precio() -> None:
    cuerpo = peticion()
    cuerpo["ofertas"][0]["precios"][0]["precio_neto"] = 10.0
    ComparativoRequest.model_validate(cuerpo)
    cuerpo["ofertas"][0]["precios"][0]["precio_neto"] = 9.99
    # CR1.3: el modelo lo admite; lo rechaza `validar_ofertas` con `precio_neto_sin_dto` (R19, T7).
    ComparativoRequest.model_validate(cuerpo)


@pytest.mark.parametrize("campo,valor", [
    ("importe", -0.01), ("importe", 1.001), ("cuota_iva", -1.0), ("cuota_iva", 0.123),
])
def test_f020_r19_importe_y_cuota_dos_decimales_no_negativos(campo: str, valor: float) -> None:
    cuerpo = peticion()
    cuerpo["ofertas"][0]["precios"][0][campo] = valor
    invalida(cuerpo)


def test_f020_r19_iva_opcional_d23() -> None:
    cuerpo = peticion()
    del cuerpo["ofertas"][0]["precios"][0]["iva"]
    assert ComparativoRequest.model_validate(cuerpo).ofertas[0].precios[0].iva is None


def test_f020_r19_empleado_de_oferta_opcional() -> None:
    req = ComparativoRequest.model_validate(peticion(ofertas=[oferta(empleado="E2")]))
    assert req.ofertas[0].empleado == "E2"


@pytest.mark.parametrize("campo,valor", [
    ("importe_bruto", -1.0), ("base", 1.001), ("cuota_iva", -0.01), ("total", 0.005),
])
def test_f020_r24_totales_dos_decimales_no_negativos(campo: str, valor: float) -> None:
    cuerpo = peticion()
    cuerpo["ofertas"][0]["totales"][campo] = valor
    invalida(cuerpo)


def test_f020_r24_totales_obligatorios() -> None:
    for campo in ("importe_bruto", "base", "cuota_iva", "total"):
        cuerpo = peticion()
        del cuerpo["ofertas"][0]["totales"][campo]
        invalida(cuerpo)


def test_f020_r6_referencia_externa_de_1_a_128() -> None:
    invalida(peticion(referencia_externa=""))
    invalida(peticion(referencia_externa="x" * 129))


def test_f020_r28_resumen_del_comparativo_de_1_a_128() -> None:
    invalida(peticion(resumen=""))
    invalida(peticion(resumen="x" * 129))


def test_f020_r35_error_de_dominio_con_codigo_conocido() -> None:
    error = ComparativoError("x", codigo="ofertas_no_validas", details={"ofertas": []})
    assert error.codigo == "ofertas_no_validas" and error.details == {"ofertas": []}
    with pytest.raises(ValueError):
        ComparativoError("x", codigo="no_existe")


def test_f020_r35_los_conjuntos_de_codigos() -> None:
    assert {"lineas_no_validas", "ofertas_no_validas", "empresa_en_ute", "referencia_en_conflicto",
            "escritura_comparativos_deshabilitada", "colision_de_clave"} <= CODIGOS_COMPARATIVO
    assert "varias_ofertas_adef" not in CODIGOS_COMPARATIVO | CODIGOS_OFERTA  # D20 (b)
    assert {"cuenta_no_resuelta", "necesidad_no_comprable"} <= CODIGOS_LINEA
    assert {"totales_no_cuadran", "fecha_fuera_de_margen", "estado_no_admitido"} <= CODIGOS_OFERTA
    assert CODIGOS_AVISO == {"necesidad_en_otro_comparativo", "necesidad_adjudicada", "cod_provisional"}


def test_f020_r34_resultado() -> None:
    resultado = ComparativoResultado(
        database="ruesma", estado="previsto", committed=False, dry_run=True, cod="0730.0_0001",
        con_ide=1, referencia_externa="CMP-1", dnc={"ide": 5, "cod": "0730.0"}, lineas=[],
        ofertas=[{"cod": "OC26/0001", "con_ide": 2, "entide": 700, "estado": 1}], filas={},
        avisos=[],
    )
    assert resultado.model_dump()["estado"] == "previsto"


def test_f020_r2_la_peticion_no_se_muta() -> None:
    cuerpo = peticion()
    copia = copy.deepcopy(cuerpo)
    ComparativoRequest.model_validate(cuerpo)
    assert cuerpo == copia
