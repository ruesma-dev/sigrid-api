# tests/test_f026_oraculo.py
"""
F-026 T10 · R16 y R18 contra el oraculo del datamart (`explotar_planif` de
F-157, copia literal en `tests/f026_oraculo_datamart.py`):

- todo texto que escribe una partida editada (T9), leido por el oraculo, da en
  cada mes que mando la app el A(k) a 6 decimales, salvo los meses de un aviso
  de R16, que dan su `datamart`; tambien con importes, totales negativos y
  sumas distintas de 100 %;
- toda cadena desplazada (T6) se lee igual que antes en el mes − d (paquete),
  en el mismo mes (ampliar) o en el mes − m (mover), tambien con negativos,
  ceros intermedios y cadenas cortas de M116;
- `lectura_datamart` coincide con el oraculo en todas las cadenas de prueba y
  en las de M110, M116 y M117.

Una posicion que falta al final repite el ultimo valor (M116, punto 3) y lo
anterior a la cadena es 0. Sin red ni base: casos fijos y aleatorios con semilla.
"""
from __future__ import annotations

import random
from collections.abc import Mapping
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

import pytest

from application.use_cases.planificacion_statements import (
    TOPE_DATAMART,
    Cabecera,
    acumulados,
    avisos_de_reparto,
    lectura_datamart,
    mes_de_posicion,
    meses_entre,
    plan_de_cabecera,
    posicion_de_mes,
    texto_planif,
    total_de_partida,
)
from domain.models.planificacion_models import InicioIn, MesIn
from tests.f026_oraculo_datamart import conservar, explotar_planif

SEMILLA = 20261209

#: Cadenas reales de Sigrid (M110, M116, M117), anonimas.
DE_SIGRID = (
    "0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0.5|1|0", "0.33|0.33|0|1", "0.03571429", "1.00002297",
    "0|0|0|0.49999998|0.5|1|0|0", "0|0|0|0.25|0.12|0.9|1", "0|0|0|0.25|0|0.12|0.5|1", "0|0|0|1|0|0|0|0",
    "0.01|0.1|0.25|0.9|0|0|0|1", "0|0|0|0.0999999|0.5|1", "0|0|0.05|0.0999999|0.5|1",
    "0|0|0|0|0.25|0|0.12|0.5|1", "1", "0|1", "0|0|0", "",
)


def _oraculo(texto: str | None) -> dict[int, Decimal | None]:
    """El oraculo por posicion: `None` si lo descarta por pasar de 2,5; 0 si lo
    descarta por no tener nada (lo mismo que no tener fila)."""
    lectura: dict[int, Decimal | None] = {}
    for fila in explotar_planif(texto):
        if fila.pct_acumulado > TOPE_DATAMART:
            lectura[fila.posicion_mes] = None
        else:
            assert conservar(fila) or fila.pct_acumulado == 0
            lectura[fila.posicion_mes] = fila.pct_acumulado
    return lectura


def por_mes(texto: str | None, plafec: int, desde: int, hasta: int) -> dict[int, Decimal | None]:
    """Lo que lee el datamart en cada mes de calendario de `desde` a `hasta`."""
    filas = explotar_planif(texto)
    valores = {mes_de_posicion(f.posicion_mes, plafec): f.pct_acumulado for f in filas}
    ultimo_mes = mes_de_posicion(filas[-1].posicion_mes, plafec) if filas else None
    resultado: dict[int, Decimal | None] = {}
    for k in range(meses_entre(desde, hasta) + 1):
        mes = mes_de_posicion(k + 1, desde * 100 + 1)
        if mes in valores:
            valor = valores[mes]
        elif ultimo_mes is not None and mes > ultimo_mes:
            valor = filas[-1].pct_acumulado
        else:
            valor = Decimal(0)
        resultado[mes] = None if valor > TOPE_DATAMART else valor
    return resultado


def _seis(valor: Decimal) -> Decimal:
    return valor.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)


# --------------------------------------------------------------------------- #
# lectura_datamart = oraculo
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("texto", [
    *DE_SIGRID, "0.5|-0.3|0.3", "0.5|-0.3", "-0.1|1", "3|0", "0,5|1", "0.12345650|x| 1", "0||1", "|0.5|",
    "2.5|2.5000004|2.5000006|0", "-0|0.0|1", None,
])
def test_f026_r16_lectura_datamart_coincide_con_el_oraculo(texto: str | None) -> None:
    assert lectura_datamart(texto) == _oraculo(texto)


def test_f026_r16_lectura_datamart_coincide_con_el_oraculo_en_cadenas_aleatorias() -> None:
    azar = random.Random(SEMILLA)
    piezas = ["0", "1", "0.5", "-0.25", "0.12345678", "3", "2.5", "", "x", "0.0", "-0", "1.00000049"]
    for _ in range(2000):
        texto = "|".join(azar.choice(piezas) for _ in range(azar.randint(1, 15)))
        assert lectura_datamart(texto) == _oraculo(texto), texto


# --------------------------------------------------------------------------- #
# R18 · partidas editadas
# --------------------------------------------------------------------------- #

PLAFEC = 20260401


def _comprobar_editada(valores: Mapping[int, float], n: int, unidad: str, total: Decimal | None) -> int:
    """Escribe el texto de la partida y lo lee con el oraculo; devuelve cuantos
    meses cayeron en un aviso de R16."""
    entrada = [MesIn(mes=mes, valor=valor) for mes, valor in valores.items()]
    reparto = acumulados(entrada, unidad, n, PLAFEC, total)
    texto = texto_planif(reparto.acumulados, reparto.primera, reparto.ultima, n, reparto.dentro)
    assert texto.count("|") == n - 1
    avisados: dict[int, float | None] = {}
    for aviso in avisos_de_reparto(1, entrada, reparto, texto, PLAFEC, unidad, total):
        if aviso["codigo"] == "lectura_datamart_distinta":
            avisados = {m["mes"]: m["datamart"] for m in aviso["meses"]}
    lectura = _oraculo(texto)
    for mes in valores:
        posicion = posicion_de_mes(mes, PLAFEC)
        if not 1 <= posicion <= n:
            continue
        leido = lectura.get(posicion, Decimal(0))
        if mes in avisados:
            assert (None if leido is None else float(leido)) == avisados[mes], (texto, mes)
        else:
            assert leido == _seis(reparto.acumulados[posicion - 1]), (texto, mes)
    return len(avisados)


@pytest.mark.parametrize("valores, unidad, total", [
    ({202604: 40, 202605: 35.5, 202607: 24.5}, "porcentaje", None),
    ({202604: 40, 202605: 35.5, 202607: 14.5}, "porcentaje", None),
    ({202604: 50, 202605: -80, 202606: 60}, "porcentaje", None),
    ({202604: 50, 202605: -50}, "porcentaje", None),
    ({202604: 300, 202606: -10}, "porcentaje", None),
    ({202604: -10, 202605: 110}, "porcentaje", None),
    ({202604: 1, 202605: 1, 202606: 1}, "importe", Decimal(3)),
    ({202605: -25000.5, 202608: -50245.5}, "importe", Decimal(-75246)),
    ({202604: 1234567.89, 202606: 765432.11}, "importe", Decimal(2000000)),
    ({202604: 0, 202605: 0}, "porcentaje", None),
])
def test_f026_r18_el_texto_de_una_editada_se_lee_como_lo_mando_la_app(
    valores: dict[int, float], unidad: str, total: Decimal | None
) -> None:
    _comprobar_editada(valores, 9, unidad, total)


def test_f026_r18_textos_aleatorios_con_porcentajes_e_importes() -> None:
    azar = random.Random(SEMILLA)
    avisados = 0
    for vuelta in range(600):
        n = azar.randint(1, 40)
        meses = azar.sample(range(1, n + 1), azar.randint(0, min(n, 8)))
        unidad = "porcentaje" if vuelta % 2 else "importe"
        if unidad == "porcentaje":
            valores = {mes_de_posicion(p, PLAFEC): round(azar.uniform(-60, 140), azar.randint(0, 6)) for p in meses}
            total = None
        else:
            total = total_de_partida(azar.uniform(-3, 50), azar.uniform(-40000, 90000), 2, 2)
            if total == 0:
                continue
            valores = {mes_de_posicion(p, PLAFEC): round(azar.uniform(-1, 1.4) * float(total) / 3, 2) for p in meses}
        avisados += _comprobar_editada(valores, n, unidad, total)
    assert avisados > 0  # la muestra ejercita los avisos de R16


# --------------------------------------------------------------------------- #
# R18 · cadenas desplazadas (paquetes, ampliar y mover)
# --------------------------------------------------------------------------- #

DESPLAZABLES: dict[int, str | None] = {
    1: "0|0|0.5|1|0|0|0|0|0", 2: "1", 3: "0|0|0|0|0.3|0.6|1|0|0", 4: "0|0|0|0|0|0|0.5|1|0",
    5: "0|0|0|0.25|0|0.12|0.5|1", 6: "0.5|-0.3|0.3", 7: "0|0|0|0.0999999|0.5|1", 8: "0.33|0.33|0|1",
    9: "0|0|3|0", 10: None, 11: "", 12: "0|0|0", 13: "0|-0.2|0.4|1|0|0|0|0|0",
}
CAB = Cabecera(ide=1, act=1, est=0, plafec=PLAFEC, planif=9)
HORIZONTE = (202301, 203012)


def _mismo_en(antes: Mapping[int, str | None], despues: Mapping[int, str | None], plafec_antes: int,
              plafec_despues: int, corrimiento: Mapping[int, int]) -> None:
    for ide, texto in antes.items():
        viejo = por_mes(texto, plafec_antes, *HORIZONTE)
        nuevo = por_mes(despues[ide], plafec_despues, *HORIZONTE)
        d = corrimiento.get(ide, 0)
        for mes, valor in nuevo.items():
            origen = mes_de_posicion(posicion_de_mes(mes, 20000101) - d, 20000101)
            if HORIZONTE[0] <= origen <= HORIZONTE[1]:
                assert valor == viejo[origen], (ide, texto, despues[ide], mes)


def _aplicar(inicio: tuple[str, int] | None = None, fin: int | None = None,
             paquetes: list[tuple[int, int, list[int]]] | None = None, cab: Cabecera = CAB) -> tuple[Any, dict]:
    plan = plan_de_cabecera(cab, InicioIn(modo=inicio[0], mes=inicio[1]) if inicio else None, fin, [],  # type: ignore[arg-type]
                            paquetes or [], DESPLAZABLES)
    return plan, {ide: plan.cadenas.get(ide, texto) for ide, texto in DESPLAZABLES.items()}


@pytest.mark.parametrize("mes", [202602, 202512, 202604, 202601])
def test_f026_r18_ampliar_se_lee_igual_en_el_mismo_mes(mes: int) -> None:
    plan, despues = _aplicar(inicio=("ampliar", mes))
    _mismo_en(DESPLAZABLES, despues, PLAFEC, plan.plafec, {})


@pytest.mark.parametrize("mes", [202606, 202601, 202711])
def test_f026_r18_mover_se_lee_igual_m_meses_despues(mes: int) -> None:
    plan, despues = _aplicar(inicio=("mover", mes))
    assert despues == DESPLAZABLES
    _mismo_en(DESPLAZABLES, despues, PLAFEC, plan.plafec, {ide: plan.movida for ide in DESPLAZABLES})


@pytest.mark.parametrize("nuevo_inicio, miembros", [
    (202610, [3, 4]), (202606, [3, 4]), (202603, [2]), (202512, [1, 5, 13]), (202701, [5, 6, 7, 8, 9]),
    (202604, [1]), (202801, [10, 11, 12, 1]),
])
def test_f026_r18_un_paquete_se_lee_igual_d_meses_despues(nuevo_inicio: int, miembros: list[int]) -> None:
    plan, despues = _aplicar(paquetes=[(0, nuevo_inicio, miembros)], fin=202612)
    d = plan.paquetes[0].meses
    _mismo_en(DESPLAZABLES, despues, PLAFEC, plan.plafec, {ide: d for ide in plan.paquetes[0].con_reparto})


@pytest.mark.parametrize("inicio, paquetes", [
    (("mover", 202606), [(0, 202607, [1, 2]), (1, 202703, [3, 4])]),
    (("ampliar", 202602), [(0, 202601, [1, 2]), (1, 202703, [3, 4])]),
], ids=["mover_y_paquetes", "ampliar_y_paquetes"])
def test_f026_r18_combinado_cabecera_y_paquetes(inicio: tuple[str, int], paquetes: list[Any]) -> None:
    """v6.1 (D13 (b)): `mover` ya no se combina con nada antes del nuevo inicio;
    se combina con paquetes despues, y `ampliar` con paquetes antes."""
    plan, despues = _aplicar(inicio=inicio, paquetes=paquetes)
    assert all(p.meses for p in plan.paquetes)
    corrimiento = {ide: plan.movida for ide in DESPLAZABLES}
    for paquete in plan.paquetes:
        for ide in paquete.con_reparto:
            corrimiento[ide] = plan.movida + paquete.meses
    _mismo_en(DESPLAZABLES, despues, PLAFEC, plan.plafec, corrimiento)
