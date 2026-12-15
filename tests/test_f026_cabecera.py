# tests/test_f026_cabecera.py
"""
F-026 T6 · `plan_de_cabecera` y `desplazar` (R11c-R11g, design §7): los seis
pasos en su orden y los ejemplos A-G de `design.md` §7, literales, sobre OBRA
PRUEBA 5 (COSTE: `plafec` 20260401, N 9 = abril a diciembre de 2026).

Sin red ni base: el plan es puro. Las filas se nombran por el `ide` de su fila
de `obrparpre` (P, Q, X, Y, ...).
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import pytest

from application.use_cases.planificacion_statements import (
    MAX_PERIODOS,
    Cabecera,
    PlanCabecera,
    desplazar,
    plan_de_cabecera,
)
from domain.models.planificacion_models import InicioIn, PlanificacionError

P, Q, X, Y, VACIA, NULA, CEROS, CAPITULO = 1, 2, 3, 4, 5, 6, 7, 8
CADENAS: dict[int, str | None] = {
    P: "0|0|0.5|1|0|0|0|0|0",
    Q: "1",
    X: "0|0|0|0|0.3|0.6|1|0|0",
    Y: "0|0|0|0|0|0|0.5|1|0",
    VACIA: "",
    NULA: None,
    CEROS: "0|0|0|0|0|0|0|0|0",
    CAPITULO: "0|0",
}
CAB = Cabecera(ide=9171, act=1, est=0, plafec=20260401, planif=9)
CAPITULO_12 = (X, Y)


def plan(
    *, inicio: tuple[str, int] | None = None, fin: int | None = None,
    editadas: Sequence[tuple[int, int]] = (), paquetes: Sequence[tuple[int, int, Sequence[int]]] = (),
    cadenas: Mapping[int, str | None] = CADENAS, cab: Cabecera = CAB, filas_editadas: Sequence[int] = (),
) -> PlanCabecera:
    entrada = InicioIn(modo=inicio[0], mes=inicio[1]) if inicio else None  # type: ignore[arg-type]
    return plan_de_cabecera(cab, entrada, fin, editadas, paquetes, cadenas, filas_editadas=filas_editadas)


def finales(resultado: PlanCabecera, cadenas: Mapping[int, str | None] = CADENAS) -> dict[int, str | None]:
    return {ide: resultado.cadenas.get(ide, texto) for ide, texto in cadenas.items()}


def avisos(resultado: PlanCabecera) -> list[str]:
    return [aviso["codigo"] for aviso in resultado.avisos]


# --- desplazar ----------------------------------------------------------------


@pytest.mark.parametrize("texto, d, n, esperado", [
    ("0|0|0.5|1", 2, None, "0|0|0|0|0.5|1"),
    ("1", 1, None, "0|1"),
    ("0|1", -1, None, "1"),
    ("0|0|0.3|1|0|0", -2, None, "0.3|1|0|0"),
    ("0|0|0|0|0.3|0.6|1|0|0", 2, 9, "0|0|0|0|0|0|0.3|0.6|1"),
    ("0|0|0|0|0|0|0.5|1|0", 2, 9, "0|0|0|0|0|0|0|0|0.5|1"),
    ("0|0.5|0|0|0", 1, 3, "0|0|0.5"),
    ("0.0|0|1", -2, 10, "1"),
    ("0||1", -2, 10, "1"),
    (None, 3, 9, None),
    ("", 3, 9, ""),
    ("0|0.25|0|0.12", 0, 9, "0|0.25|0|0.12"),
    ("0|0.1234|-0.5|1", 1, 9, "0|0|0.1234|-0.5|1"),
])
def test_f026_r11g_desplazar(texto: str | None, d: int, n: int | None, esperado: str | None) -> None:
    assert desplazar(texto, d, n) == esperado


@pytest.mark.parametrize("texto, d", [("1", -1), ("0|0.5|1", -2), ("-0.1|1", -1), ("0|x|1", -2)])
def test_f026_r11g_hacia_atras_solo_quita_ceros(texto: str, d: int) -> None:
    with pytest.raises(ValueError):
        desplazar(texto, d, 9)


# --- A · mover el bloque (R11f) -----------------------------------------------


def test_f026_r11f_ejemplo_a_mover_el_bloque_solo_cambia_plafec() -> None:
    r = plan(inicio=("mover", 202606))
    assert (r.plafec, r.periodos, r.cadenas) == (20260601, 9, {})
    assert r.movimiento == {"inicio_anterior": 202604, "inicio_pedido": 202606, "meses": 2}
    assert r.acciones == ["movida"] and r.movida == 2
    assert r.avisos == [{"codigo": "planificacion_movida", "inicio_anterior": 202604, "inicio": 202606, "meses": 2}]


def test_f026_r11f_ejemplo_a_deshacer_y_repetir() -> None:
    movida = Cabecera(ide=9171, act=1, est=0, plafec=20260601, planif=9)
    deshacer = plan(inicio=("mover", 202604), cab=movida)
    assert (deshacer.plafec, deshacer.movida, deshacer.cadenas) == (20260401, -2, {})
    assert deshacer.avisos[0]["meses"] == -2
    repetir = plan(inicio=("mover", 202606), cab=movida)
    assert (repetir.plafec, repetir.periodos, repetir.cadenas, repetir.avisos, repetir.acciones) == (
        20260601, 9, {}, [], [])
    assert repetir.movimiento == {"inicio_anterior": 202606, "inicio_pedido": 202606, "meses": 0}


def test_f026_r11f_mismo_mes_aunque_plafec_no_sea_dia_1() -> None:
    r = plan(inicio=("mover", 202609), cab=Cabecera(ide=1, act=1, est=0, plafec=20260929, planif=21))
    assert (r.plafec, r.cadenas, r.avisos) == (20260929, {}, [])
    assert r.movimiento == {"inicio_anterior": 202609, "inicio_pedido": 202609, "meses": 0}


def test_f026_r11f_mover_cruzando_el_anio_pone_el_dia_1() -> None:
    r = plan(inicio=("mover", 202511), cab=Cabecera(ide=1, act=1, est=0, plafec=20260229, planif=5))
    assert (r.plafec, r.periodos, r.movida) == (20251101, 5, -3)


# --- B · ampliar por delante (R11d) --------------------------------------------


def test_f026_r11d_ejemplo_b_ampliar_pone_ceros_delante_de_todas_las_no_vacias() -> None:
    r = plan(inicio=("ampliar", 202602))
    assert (r.plafec, r.periodos, r.adelantada, r.acciones) == (20260201, 11, 2, ["adelantada"])
    nuevas = finales(r)
    assert nuevas[P] == "0|0|0|0|0.5|1|0|0|0|0|0"
    assert nuevas[Q] == "0|0|1"
    assert nuevas[CEROS] == "0|0|" + CADENAS[CEROS] and nuevas[CAPITULO] == "0|0|0|0"
    assert nuevas[VACIA] == "" and nuevas[NULA] is None
    assert set(r.cadenas) == {P, Q, X, Y, CEROS, CAPITULO} and r.filas_ampliadas == 6
    assert r.movimiento is None
    assert r.avisos == [{"codigo": "planificacion_adelantada", "meses": 2, "filas_desplazadas": 6}]


@pytest.mark.parametrize("mes", [202604, 202603 + 2, 202612])
def test_f026_r11d_d15_ampliar_que_no_amplia_no_hace_nada(mes: int) -> None:
    r = plan(inicio=("ampliar", mes))
    assert (r.plafec, r.periodos, r.cadenas, r.avisos, r.acciones) == (20260401, 9, {}, [], [])


def test_f026_r11d_ejemplo_b_repetir_no_hace_nada() -> None:
    ampliada = Cabecera(ide=9171, act=1, est=0, plafec=20260201, planif=11)
    for mes in (202602, 202603):
        r = plan(inicio=("ampliar", mes), cab=ampliada)
        assert (r.plafec, r.periodos, r.cadenas, r.avisos) == (20260201, 11, {}, [])


def test_f026_r11d_ampliar_con_plafec_a_mitad_de_mes_lo_pone_al_dia_1() -> None:
    r = plan(inicio=("ampliar", 202608), cab=Cabecera(ide=1, act=1, est=0, plafec=20260929, planif=21))
    assert (r.plafec, r.periodos, r.adelantada) == (20260801, 22, 1)


# --- C · alargar (R11c) ----------------------------------------------------------


def test_f026_r11c_ejemplo_c_alargar_sin_tocar_cadenas() -> None:
    r = plan(fin=202703)
    assert (r.plafec, r.periodos, r.cadenas, r.alargada, r.acciones) == (20260401, 12, {}, True, ["alargada"])
    assert r.avisos == [{"codigo": "planificacion_alargada", "periodos_anteriores": 9, "periodos": 12}]


@pytest.mark.parametrize("fin", [202611, 202612, 202604, 202501])
def test_f026_r11c_d15_fin_dentro_no_acorta(fin: int) -> None:
    r = plan(fin=fin)
    assert (r.periodos, r.cadenas, r.avisos, r.alargada) == (9, {}, [], False)


# --- D · paquete adelante (R11g) --------------------------------------------------


def test_f026_r11g_ejemplo_d_capitulo_dos_meses_adelante() -> None:
    r = plan(paquetes=[(0, 202610, CAPITULO_12)])
    nuevas = finales(r)
    assert nuevas[X] == "0|0|0|0|0|0|0.3|0.6|1"
    assert nuevas[Y] == "0|0|0|0|0|0|0|0|0.5|1"
    assert (r.periodos, r.plafec, r.acciones) == (10, 20260401, ["alargada"])
    assert nuevas[P] == CADENAS[P] and nuevas[Q] == CADENAS[Q] and set(r.cadenas) == {X, Y}
    paquete = r.paquetes[0]
    assert (paquete.indice, paquete.inicio_anterior, paquete.inicio, paquete.meses, paquete.con_reparto) == (
        0, 202608, 202610, 2, [X, Y])
    assert r.avisos == [
        {"codigo": "paquete_movido", "indice": 0, "inicio_anterior": 202608, "inicio": 202610, "meses": 2,
         "partidas": 2},
        {"codigo": "planificacion_alargada", "periodos_anteriores": 9, "periodos": 10},
    ]


def test_f026_r11g_ejemplo_d_repetir_no_hace_nada() -> None:
    movidas = {**CADENAS, X: "0|0|0|0|0|0|0.3|0.6|1", Y: "0|0|0|0|0|0|0|0|0.5|1"}
    r = plan(paquetes=[(0, 202610, CAPITULO_12)], cadenas=movidas,
             cab=Cabecera(ide=9171, act=1, est=0, plafec=20260401, planif=10))
    assert (r.periodos, r.cadenas, r.avisos) == (10, {}, [])
    assert (r.paquetes[0].inicio_anterior, r.paquetes[0].meses) == (202610, 0)


# --- E · mover y editar antes del nuevo inicio (D13) ---------------------------------


@pytest.mark.parametrize("inicio, editadas, paquetes", [
    (("mover", 202605), [(202604, 202604)], []),
    (("mover", 202605), [(202606, 202606), (202512, 202605)], []),
    (("mover", 202606), [], [(0, 202605, [P])]),
    (("mover", 202606), [], [(0, 202601, [VACIA])]),
    (("mover", 202603), [(202601, 202603)], []),
    (("mover", 202604), [(202603, 202603)], []),
], ids=["ejemplo_e", "una_de_dos", "paquete", "paquete_sin_reparto", "atras", "mismo_mes"])
def test_f026_r11f_d13b_mover_y_algo_antes_del_nuevo_inicio_se_rechaza(
    inicio: tuple[str, int], editadas: list[tuple[int, int]], paquetes: list[Any],
) -> None:
    """D13 (b), v6.1: con `mover`, un mes editado o un `nuevo_inicio` antes de
    `inicio.mes` da `mes_antes_del_inicio` (tambien si `mover` no mueve)."""
    with pytest.raises(PlanificacionError) as error:
        plan(inicio=inicio, editadas=editadas, paquetes=paquetes)
    assert error.value.codigo == "mes_antes_del_inicio"


def test_f026_r11f_d13b_en_el_mismo_mes_del_nuevo_inicio_vale() -> None:
    r = plan(inicio=("mover", 202605), editadas=[(202605, 202605)], paquetes=[(0, 202605, [P])])
    assert (r.plafec, r.periodos, r.adelantada, r.acciones) == (20260501, 9, 0, ["movida"])


def test_f026_r11f_d13b_ejemplo_e_en_dos_peticiones() -> None:
    """El par de E: (1) mover; (2) editar antes del inicio ya movido: R11d sin `mover`."""
    primera = plan(inicio=("mover", 202605))
    assert (primera.plafec, primera.periodos, primera.cadenas) == (20260501, 9, {})
    movida = Cabecera(ide=9171, act=1, est=0, plafec=20260501, planif=9)
    segunda = plan(editadas=[(202604, 202604)], cab=movida)
    assert (segunda.plafec, segunda.periodos, segunda.acciones) == (20260401, 10, ["adelantada"])
    assert finales(segunda)[P] == "0|" + str(CADENAS[P])
    assert segunda.avisos == [{"codigo": "planificacion_adelantada", "meses": 1, "filas_desplazadas": 6}]
    ampliada = Cabecera(ide=9171, act=1, est=0, plafec=20260401, planif=10)
    repetir = plan(editadas=[(202604, 202604)], cab=ampliada, cadenas=finales(segunda))
    assert (repetir.plafec, repetir.periodos, repetir.cadenas, repetir.avisos) == (20260401, 10, {}, [])


# --- F · una partida atras con reparto en la posicion 1 -------------------------------


def test_f026_r11g_ejemplo_f_partida_atras_con_reparto_en_la_posicion_1() -> None:
    r = plan(paquetes=[(0, 202603, [Q])])
    assert (r.plafec, r.periodos, r.adelantada, r.acciones) == (20260301, 10, 1, ["adelantada"])
    nuevas = finales(r)
    assert nuevas[Q] == "1"
    assert nuevas[P] == "0|0|0|0.5|1|0|0|0|0|0" and nuevas[X] == "0|" + str(CADENAS[X])
    assert Q not in r.cadenas
    assert (r.paquetes[0].inicio_anterior, r.paquetes[0].inicio, r.paquetes[0].meses) == (202604, 202603, -1)
    assert avisos(r) == ["planificacion_adelantada", "paquete_movido"]


def test_f026_r11g_capitulo_atras_sin_ampliar() -> None:
    r = plan(paquetes=[(0, 202606, CAPITULO_12)])
    nuevas = finales(r)
    assert nuevas[X] == "0|0|0.3|0.6|1|0|0" and nuevas[Y] == "0|0|0|0|0.5|1|0"
    assert (r.plafec, r.periodos, r.paquetes[0].meses) == (20260401, 9, -2)


# --- G · paquete y partida editada dentro (D16 (b)) -----------------------------------


def test_f026_r11g_d16b_ejemplo_g_la_editada_ni_cuenta_para_s_ni_se_desplaza() -> None:
    """v6.1: S sale solo de Y (octubre); X, editada, no se desplaza (R17 la
    escribe entera en el paso 6)."""
    r = plan(paquetes=[(0, 202612, CAPITULO_12)], editadas=[(202605, 202605)], filas_editadas=[X])
    assert (r.periodos, r.plafec, r.acciones) == (10, 20260401, ["alargada"])
    paquete = r.paquetes[0]
    assert (paquete.inicio_anterior, paquete.inicio, paquete.meses, paquete.con_reparto) == (202610, 202612, 2, [Y])
    assert finales(r)[Y] == "0|0|0|0|0|0|0|0|0.5|1" and X not in r.cadenas
    assert r.avisos[0] == {"codigo": "paquete_movido", "indice": 0, "inicio_anterior": 202610, "inicio": 202612,
                           "meses": 2, "partidas": 1}


def test_f026_r11g_d16b_ejemplo_g_repetir_y_con_d_cero() -> None:
    movidas = {**CADENAS, X: "0|1|0|0|0|0|0|0|0|0", Y: "0|0|0|0|0|0|0|0|0.5|1"}
    repetir = plan(paquetes=[(0, 202612, CAPITULO_12)], editadas=[(202605, 202605)], filas_editadas=[X],
                   cadenas=movidas, cab=Cabecera(ide=9171, act=1, est=0, plafec=20260401, planif=10))
    assert (repetir.periodos, repetir.cadenas, repetir.avisos, repetir.paquetes[0].meses) == (10, {}, [], 0)
    d_cero = plan(paquetes=[(0, 202610, CAPITULO_12)], editadas=[(202605, 202605)], filas_editadas=[X])
    assert (d_cero.paquetes[0].inicio_anterior, d_cero.paquetes[0].meses, d_cero.cadenas) == (202610, 0, {})


@pytest.mark.parametrize("filas, editadas", [([X, Y], [X, Y]), ([P, NULA], [P])],
                         ids=["todas_editadas", "editada_y_sin_reparto"])
def test_f026_r11g_d16b_paquete_sin_no_editadas_con_reparto_no_mueve(filas: list[int], editadas: list[int]) -> None:
    r = plan(paquetes=[(0, 202602, filas)], filas_editadas=editadas)
    assert (r.plafec, r.periodos, r.cadenas, r.adelantada) == (20260401, 9, {}, 0)
    assert r.avisos == [{"codigo": "paquete_sin_reparto", "indice": 0}]
    assert (r.paquetes[0].inicio_anterior, r.paquetes[0].con_reparto) == (None, [])


def test_f026_r11g_un_paquete_lejos_alarga() -> None:
    solo_x = plan(paquetes=[(0, 202702, [X])])
    assert solo_x.periodos == 13 and finales(solo_x)[X] == "0|0|0|0|0|0|0|0|0|0|0.3|0.6|1"


# --- Paquetes sin reparto, combinaciones, rangos ---------------------------------------


def test_f026_r11g_paquete_sin_reparto_no_hace_nada() -> None:
    r = plan(paquetes=[(3, 202601, [VACIA, NULA, CEROS])])
    assert (r.plafec, r.periodos, r.cadenas) == (20260401, 9, {})
    assert r.avisos == [{"codigo": "paquete_sin_reparto", "indice": 3}]
    assert (r.paquetes[0].inicio_anterior, r.paquetes[0].inicio, r.paquetes[0].meses) == (None, None, 0)


def test_f026_r11d_sin_mover_un_paquete_antes_del_inicio_amplia() -> None:
    r = plan(paquetes=[(0, 202602, [P])])
    assert (r.plafec, r.periodos, r.movida, r.adelantada) == (20260201, 11, 0, 2)
    nuevas = finales(r)
    assert nuevas[P] == "0.5|1|0|0|0|0|0"
    assert nuevas[Q] == "0|0|1"


def test_f026_r11c_alargar_por_meses_editados() -> None:
    r = plan(editadas=[(202606, 202705)])
    assert (r.periodos, r.alargada, r.cadenas) == (14, True, {})


def test_f026_r11c_el_mas_tardio_de_fin_editadas_y_desplazadas() -> None:
    r = plan(fin=202701, editadas=[(202605, 202702)], paquetes=[(0, 202612, [Y])])
    assert r.periodos == 11


def test_f026_r11e_periodos_fuera_de_rango() -> None:
    assert MAX_PERIODOS == 120
    assert plan(fin=203603).periodos == 120
    with pytest.raises(PlanificacionError) as error:
        plan(fin=203604)
    assert error.value.codigo == "periodos_fuera_de_rango"
    with pytest.raises(PlanificacionError):
        plan(inicio=("ampliar", 201604))
    with pytest.raises(PlanificacionError):
        plan(cab=Cabecera(ide=1, act=1, est=0, plafec=20260401, planif=311219), fin=202605)


def test_f026_r11_nunca_crea_ni_acorta() -> None:
    r = plan(inicio=("ampliar", 202612), fin=202605, paquetes=[(0, 202604, [P])])
    assert r.periodos >= 9 and r.plafec <= 20260401


def test_f026_r11_los_seis_pasos_en_orden_con_la_peticion_combinada() -> None:
    """La peticion de ejemplo de design §6 sobre OBRA PRUEBA 5."""
    r = plan(inicio=("mover", 202605), fin=202703, editadas=[(202605, 202607)],
             paquetes=[(0, 202610, CAPITULO_12), (1, 202606, [P])])
    assert r.acciones == ["movida", "alargada"]
    assert (r.plafec, r.periodos) == (20260501, 11)
    assert [(p.inicio_anterior, p.meses) for p in r.paquetes] == [(202609, 1), (202607, -1)]
    assert avisos(r) == ["planificacion_movida", "paquete_movido", "paquete_movido", "planificacion_alargada"]
    nuevas = finales(r)
    assert nuevas[P] == "0|0.5|1|0|0|0|0|0"
    assert nuevas[X] == "0|0|0|0|0|0.3|0.6|1|0"


def test_f026_r11_avisos_con_sus_campos() -> None:
    r = plan(inicio=("ampliar", 202603), fin=202701, paquetes=[(0, 202609, [P])])
    claves: dict[str, set[str]] = {aviso["codigo"]: set(aviso) for aviso in r.avisos}
    assert claves == {
        "planificacion_adelantada": {"codigo", "meses", "filas_desplazadas"},
        "paquete_movido": {"codigo", "indice", "inicio_anterior", "inicio", "meses", "partidas"},
        "planificacion_alargada": {"codigo", "periodos_anteriores", "periodos"},
    }


def test_f026_r11_el_plan_no_modifica_las_cadenas_de_entrada() -> None:
    copia: dict[int, Any] = dict(CADENAS)
    plan(inicio=("ampliar", 202602), paquetes=[(0, 202610, CAPITULO_12)], cadenas=copia)
    assert copia == CADENAS
