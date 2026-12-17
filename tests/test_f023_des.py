# tests/test_f023_des.py
"""
F-023 T9 · el texto `obrparpre.des` (R20, R22-R26; formatos.md §2): 38
elementos con el campo 36 a `0` (el literal de formatos.md), lectura de la
variante de 37, `<factor>x<rendimiento>`, base acumulada de los porcentajes,
naturaleza, regla de legible, lineas sin rendimiento o sin campo 4 intactas,
cambios por posicion con huella, linea que ya tiene los valores sin mirar la
huella, altas ya presentes sin repetir, `\\r` quitado del campo 9 y redondeos
en el filo. Lo escrito se relee igual con el troceado del datamart
(`tests/f023_oraculo_datamart.py`).

T0 (escritorio) sin hacer: el formato sale de lo medido en produccion (PR10,
PR17, Fh6) y del datamart; T0 lo confirma o PARA.
"""
from __future__ import annotations

from decimal import Decimal
from typing import Any

import pytest

from application.use_cases.presupuesto_textos import (
    DesNoLegible,
    Registro,
    aplicar_cambios_des,
    descomposicion_entera,
    formato_numero,
    huella,
    leer_des,
    lineas,
    precio_des,
    recalcular_cantidades,
    redondear,
    texto_des,
    tiene_enlace_de_compras,
)
from domain.models.presupuesto_models import LineaDesIn
from tests.f023_oraculo_datamart import POSICIONES, factor_rendimiento, trocear_des

LITERAL_MO01 = "~D|MO01|Oficial|25|0.24|h|||||||||1.2x0.1||8||||||||||||||||||||0|"


def reg(campos: dict[int, str], total: int = 36) -> str:
    """Un registro `~D|` con los campos 1..`total` (36: 38 elementos; 35: la variante de 37)."""
    return "~D|" + "|".join(campos.get(n, "") for n in range(1, total + 1)) + "|"


NATURALEZAS = {"mat": ("MAT", "Materiales")}
DECC, DECP = 3, 2


def linea(**campos: Any) -> LineaDesIn:
    return LineaDesIn.model_validate(campos)


EJEMPLO_A = [
    linea(codigo="MT01", resumen="Material", unidad="ud", precio=10, rendimiento=1, tipo=10,
          codigo_alternativo="HORM", texto="Texto largo\nde dos líneas", naturaleza="mat"),
    linea(codigo="MO01", resumen="Oficial", unidad="h", precio=25, rendimiento=0.1, factor=1.2, tipo=8),
    linea(codigo="%MA", resumen="Medios auxiliares", rendimiento=0.02, tipo=13),
]


def entera(lineas_in: list[LineaDesIn], can: str = "2") -> list[Registro]:
    return descomposicion_entera(lineas_in, NATURALEZAS, Decimal(can), DECC, DECP)


# --------------------------------------------------------------------------- #
# Numeros (R26)
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize(("valor", "texto"), [
    ("25", "25"), ("25.000", "25"), ("0.240", "0.24"), ("-0", "0"), ("-0.000", "0"), ("1E+2", "100"),
    ("0.0000001", "0.0000001"), ("-1.50", "-1.5"), ("1234567890.123456", "1234567890.123456"),
])
def test_f023_r26_formato_numero(valor: str, texto: str) -> None:
    assert formato_numero(Decimal(valor)) == texto


@pytest.mark.parametrize(("valor", "decimales", "esperado"), [
    ("0.0005", 3, "0.001"), ("0.00049", 3, "0"), ("-0.0005", 3, "-0.001"), ("0.005", 2, "0.01"), ("2.675", 2, "2.68"),
])
def test_f023_r26_redondeo_mitad_hacia_arriba_en_el_filo(valor: str, decimales: int, esperado: str) -> None:
    assert formato_numero(redondear(Decimal(valor), decimales)) == esperado


# --------------------------------------------------------------------------- #
# Lectura, legible, huella (R20, R24)
# --------------------------------------------------------------------------- #

def test_f023_r22_el_literal_de_formatos_y_su_huella() -> None:
    assert LITERAL_MO01 == reg({1: "MO01", 2: "Oficial", 3: "25", 4: "0.24", 5: "h", 14: "1.2x0.1", 16: "8",
                                36: "0"})
    registros = entera(EJEMPLO_A)
    assert registros[1].texto == LITERAL_MO01
    assert len(registros[1].texto.split("|")) == 38
    assert huella(registros[1]) == "171f4cd1bf2ea713"


def test_f023_r22_el_ejemplo_a_entero() -> None:
    registros = entera(EJEMPLO_A)
    assert registros[0].texto == reg({1: "MT01", 2: "Material", 3: "10", 4: "2", 5: "ud", 7: "HORM",
                                      9: "Texto largo\nde dos líneas", 11: "MAT", 14: "1", 16: "10",
                                      17: "Materiales", 36: "0"})
    assert registros[2].texto == reg({1: "%MA", 2: "Medios auxiliares", 3: "13", 4: "0.04", 14: "0.02", 16: "13",
                                      36: "0"})
    assert precio_des(registros, DECP) == Decimal("13.26")
    assert texto_des(registros) == "".join(r.texto + "\n" for r in registros)


def test_f023_r22_lista_vacia_es_null() -> None:
    assert entera([]) == []
    assert texto_des([]) is None


def test_f023_r9_el_campo_9_pierde_el_retorno_de_carro() -> None:
    registro = entera([linea(codigo="X", rendimiento=1, texto="a\r\nb\rc")])[0]
    assert registro.campo(9) == "a\nbc"


def test_f023_r25_sin_precio_es_0_y_sin_tipo_vacio() -> None:
    registro = entera([linea(codigo="X", rendimiento=1)])[0]
    assert (registro.campo(3), registro.campo(16), registro.campo(36)) == ("0", "", "0")


def test_f023_r20_leer_des_con_textos_de_varias_lineas_y_la_variante_de_37() -> None:
    des = LITERAL_MO01 + "\n" + reg({1: "A", 2: "B", 3: "1", 4: "2", 5: "u", 9: "uno\ndos", 14: "1", 16: "10"},
                                    total=35) + "\n"
    registros = leer_des(des)
    assert [r.campo(1) for r in registros] == ["MO01", "A"]
    assert registros[1].campo(9) == "uno\ndos"
    assert len(registros[1].texto.split("|")) == 37
    assert registros[1].campo(36) == ""
    assert texto_des(registros) == des
    assert leer_des(None) == [] and leer_des("") == []


def test_f023_r24_lineas_con_su_posicion_y_huella() -> None:
    registros = entera(EJEMPLO_A)
    assert lineas(registros)[1] == {"linea": 2, "huella": "171f4cd1bf2ea713"}
    assert [x["linea"] for x in lineas(registros)] == [1, 2, 3]


def test_f023_r23_enlace_de_compras() -> None:
    assert not tiene_enlace_de_compras(entera(EJEMPLO_A))
    con_enlace = leer_des(LITERAL_MO01[:-2] + "4711|\n")
    assert tiene_enlace_de_compras(con_enlace)
    assert not tiene_enlace_de_compras(leer_des(reg({1: "A", 14: "1"}, total=35) + "\n"))
    assert not tiene_enlace_de_compras(leer_des(reg({1: "A", 14: "1"}) + "\n"))


# --------------------------------------------------------------------------- #
# R20 · campo 4 al cambiar la medicion: las tres formas reales de Fh8
# --------------------------------------------------------------------------- #

CON_RENDIMIENTO = reg({1: "DEMOL", 2: "Demoler", 3: "42", 4: "30", 5: "m3", 14: "0.15", 16: "8", 36: "0"})
SIN_RENDIMIENTO_NI_CAMPO_4 = reg({1: "SUB", 2: "Subcontrata", 3: "1200", 5: "ud", 16: "11", 36: "0"})
CON_RENDIMIENTO_SIN_CAMPO_4 = reg({1: "MAT", 2: "Material", 3: "3", 5: "m2", 14: "0.5", 16: "10", 36: "0"})
CON_FACTOR = reg({1: "MO", 2: "Oficial", 3: "20", 4: "0.6", 5: "h", 14: "1.2x0.25", 16: "8", 36: "0"})


def test_f023_r20_solo_el_campo_4_de_las_lineas_con_rendimiento_y_campo_4() -> None:
    des = "".join(t + "\n" for t in (CON_RENDIMIENTO, SIN_RENDIMIENTO_NI_CAMPO_4, CON_RENDIMIENTO_SIN_CAMPO_4,
                                     CON_FACTOR))
    nuevos = recalcular_cantidades(leer_des(des), Decimal(1200), DECC)
    assert nuevos[0].texto == CON_RENDIMIENTO.replace("|42|30|", "|42|180|")
    assert nuevos[1].texto == SIN_RENDIMIENTO_NI_CAMPO_4
    assert nuevos[2].texto == CON_RENDIMIENTO_SIN_CAMPO_4
    assert nuevos[3].texto == CON_FACTOR.replace("|20|0.6|", "|20|360|")


def test_f023_r20_redondeo_del_campo_4_a_decc_en_el_filo() -> None:
    registro = leer_des(reg({1: "X", 3: "1", 4: "1", 14: "0.0003", 16: "10", 36: "0"}) + "\n")
    assert recalcular_cantidades(registro, Decimal("2.5"), 3)[0].campo(4) == "0.001"
    assert recalcular_cantidades(registro, Decimal("1.6"), 3)[0].campo(4) == "0"


@pytest.mark.parametrize("registro", [
    "~D|corto|1|2|\n",
    reg({1: "X", 3: "1", 4: "1", 14: "0.1"}).replace("~D|", "XX|") + "\n",
    reg({1: "X", 3: "1", 4: "1", 14: "uno"}) + "\n",
    reg({1: "X", 3: "1", 4: "1", 14: "1x"}) + "\n",
])
def test_f023_r20_registro_no_legible(registro: str) -> None:
    with pytest.raises(DesNoLegible):
        recalcular_cantidades(leer_des(registro), Decimal(2), DECC)


def test_f023_r28_suma_calculable_solo_si_todas_tienen_rendimiento() -> None:
    des = leer_des(CON_RENDIMIENTO + "\n" + CON_FACTOR + "\n")
    assert precio_des(des, DECP) == Decimal("6.30") + Decimal(6)
    assert precio_des(leer_des(CON_RENDIMIENTO + "\n" + SIN_RENDIMIENTO_NI_CAMPO_4 + "\n"), DECP) is None
    assert precio_des([], DECP) is None


def test_f023_r28_importe_redondeado_a_decp() -> None:
    des = leer_des(reg({1: "X", 3: "0.5", 4: "1", 14: "0.01", 36: "0"}) + "\n")
    assert precio_des(des, 2) == Decimal("0.01")


# --------------------------------------------------------------------------- #
# R24 · cambios por posicion con huella y altas ya presentes (ejemplo C, Fh1)
# --------------------------------------------------------------------------- #

def cambios(registros: list[Registro], lista: list[LineaDesIn], can: str = "2",  # type: ignore[no-untyped-def]
            recalcular: bool = False):
    return aplicar_cambios_des(registros, lista, NATURALEZAS, Decimal(can), DECC, DECP, recalcular=recalcular)


C = [linea(linea=2, huella="171f4cd1bf2ea713", precio=26),
     linea(codigo="MT02", resumen="Otro", unidad="ud", precio=4, rendimiento=1, tipo=10)]


def test_f023_r24_ejemplo_c_primera_llamada() -> None:
    resultado = cambios(entera(EJEMPLO_A), C)
    assert resultado.fallos == [] and resultado.ya_presentes == 0
    registros = resultado.registros
    assert registros[1].campo(3) == "26"
    assert registros[2].campo(3) == "13.12"
    assert registros[3].campo(1) == "MT02" and registros[3].campo(4) == "2"
    assert len(registros) == 4


def test_f023_r24_ejemplo_c_reintento_sin_cambios_y_aviso() -> None:
    primera = cambios(entera(EJEMPLO_A), C).registros
    segunda = cambios(primera, C)
    assert segunda.fallos == []
    assert segunda.registros == primera
    assert segunda.ya_presentes == 1


def test_f023_r24_linea_que_ya_tiene_los_valores_no_mira_la_huella() -> None:
    primera = cambios(entera(EJEMPLO_A), C[:1]).registros
    resultado = cambios(primera, [linea(linea=2, huella="0000000000000000", precio=26)])
    assert resultado.fallos == [] and resultado.registros == primera


def test_f023_r24_huella_vieja_da_linea_no_coincide() -> None:
    otro = cambios(entera(EJEMPLO_A), C[:1]).registros
    resultado = cambios(otro, [linea(linea=2, huella="171f4cd1bf2ea713", precio=30)])
    assert resultado.fallos == [(1, "linea_no_coincide")]


def test_f023_r24_linea_no_encontrada() -> None:
    resultado = cambios(entera(EJEMPLO_A), [linea(linea=4, huella="171f4cd1bf2ea713", precio=1),
                                            linea(linea=1, huella="171f4cd1bf2ea713", precio=1)])
    assert resultado.fallos == [(1, "linea_no_encontrada"), (2, "linea_no_coincide")]


def test_f023_r24_solo_cambian_los_campos_que_llegan() -> None:
    registros = entera(EJEMPLO_A)
    resultado = cambios(registros, [linea(linea=2, huella=huella(registros[1]), rendimiento=0.2)])
    nuevo = resultado.registros[1]
    assert nuevo.campo(14) == "1.2x0.2" and nuevo.campo(4) == "0.48"
    assert [nuevo.campo(n) for n in (1, 2, 3, 5, 16, 36)] == ["MO01", "Oficial", "25", "h", "8", "0"]
    assert resultado.registros[2].campo(3) == "16"


def test_f023_r24_factor_nuevo_sobre_rendimiento_solo() -> None:
    registros = entera(EJEMPLO_A)
    resultado = cambios(registros, [linea(linea=1, huella=huella(registros[0]), factor=1.5, naturaleza="MAT",
                                          codigo_alternativo="", texto="otro\r\ntexto")])
    nuevo = resultado.registros[0]
    assert (nuevo.campo(14), nuevo.campo(4), nuevo.campo(7), nuevo.campo(9)) == ("1.5x1", "3", "", "otro\ntexto")
    assert (nuevo.campo(11), nuevo.campo(17)) == ("MAT", "Materiales")


def test_f023_r24_cambiar_el_tipo_de_una_linea_existente() -> None:
    # M8: el `tipo` de una linea existente va al campo 16.
    registros = entera(EJEMPLO_A)
    resultado = cambios(registros, [linea(linea=2, huella=huella(registros[1]), tipo=9)])
    assert resultado.fallos == [] and resultado.registros[1].campo(16) == "9"
    assert [r.campo(16) for r in resultado.registros] == ["10", "9", "13"]


def test_f023_r24_factor_sobre_una_linea_sin_rendimiento_no_inventa_el_campo_14() -> None:
    # Rama sin rendimiento pedido ni en la linea: el campo 14 se queda vacio (Fh8).
    sin_rendimiento = Registro(reg({1: "MQ01", 2: "Maquina", 3: "5", 4: "", 5: "h", 16: "8", 36: "0"}))
    resultado = cambios([sin_rendimiento], [linea(linea=1, huella=huella(sin_rendimiento), factor=2)])
    assert resultado.fallos == []
    assert (resultado.registros[0].campo(14), resultado.registros[0].campo(4)) == ("", "")


def test_f023_r25_la_base_se_recalcula_solo_tras_cambios_anteriores() -> None:
    registros = entera(EJEMPLO_A)
    resultado = cambios(registros, [linea(linea=3, huella=huella(registros[2]), rendimiento=0.05)])
    assert resultado.registros[2].campo(3) == "13" and resultado.registros[2].campo(14) == "0.05"


def test_f023_r24_un_porcentaje_ignora_el_precio() -> None:
    registros = entera(EJEMPLO_A)
    resultado = cambios(registros, [linea(linea=3, huella=huella(registros[2]), precio=99)])
    assert resultado.registros == registros


def test_f023_r24_alta_que_no_coincide_con_el_final_se_anade() -> None:
    registros = entera(EJEMPLO_A)
    resultado = cambios(registros, [linea(codigo="MT01", resumen="Material", rendimiento=1)])
    assert len(resultado.registros) == 4 and resultado.ya_presentes == 0


def test_f023_r24_el_campo_4_de_las_nuevas_y_de_las_demas_con_la_medicion_nueva() -> None:
    registros = entera(EJEMPLO_A, can="2")
    resultado = cambios(registros, [C[1]], can="3", recalcular=True)
    assert [r.campo(4) for r in cambios(registros, [C[1]], can="3").registros] == ["2", "0.24", "0.04", "3"]
    assert [r.campo(4) for r in resultado.registros] == ["3", "0.36", "0.06", "3"]


# --------------------------------------------------------------------------- #
# El datamart relee lo escrito igual (oraculo)
# --------------------------------------------------------------------------- #

def test_f023_t9_el_datamart_relee_lo_escrito() -> None:
    registros = cambios(entera(EJEMPLO_A), C).registros
    leidas = trocear_des(texto_des(registros))
    assert [r.orden for r in leidas] == [1, 2, 3, 4]
    mo = leidas[1]
    assert (mo.codigo_elemento, mo.precio, mo.cantidad_total, mo.factor, mo.rendimiento, mo.tipo_elemento_codigo,
            mo.dncpro_id) == ("MO01", Decimal(26), Decimal("0.24"), Decimal("1.2"), Decimal("0.1"), "8", None)
    mt = leidas[0]
    assert (mt.codigo_alternativo, mt.naturaleza_codigo, mt.naturaleza, mt.texto_largo) == (
        "HORM", "MAT", "Materiales", "Texto largo\nde dos líneas")
    ma = leidas[2]
    assert ma.es_porcentaje and ma.base_porcentaje == Decimal("13.12")
    assert factor_rendimiento(registros[1].campo(POSICIONES["factor_rendimiento"])) == (Decimal("1.2"),
                                                                                       Decimal("0.1"))


def test_f023_r20_cambios_sobre_un_des_no_legible() -> None:
    with pytest.raises(DesNoLegible):
        cambios(leer_des("~D|corto|1|2|\n"), [C[1]])
