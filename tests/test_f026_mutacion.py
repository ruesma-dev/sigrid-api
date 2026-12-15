# tests/test_f026_mutacion.py
"""
F-026 T17 · huecos que destapo la campana de mutacion. Cada test cita la linea
cuyo mutante mata (`progress/mutacion_F-026.md`). Sin red ni BBDD.
"""
from __future__ import annotations

import json
import logging
from dataclasses import FrozenInstanceError
from decimal import Decimal, InvalidOperation
from typing import Any

import pytest
from pydantic import ValidationError

from application.use_cases.planificacion_statements import (
    Cabecera,
    Editada,
    Fila,
    Nodo,
    PaqueteResuelto,
    Reparto,
    _Resolutor,
    acumulados,
    avisos_de_reparto,
    formato_numero,
    total_de_partida,
)
from application.use_cases.update_planificacion_use_case import (
    Lectura,
    UpdatePlanificacionUseCase,
    _Obra,
)
from domain.models.planificacion_models import MesIn, PlanificacionRequest
from tests.f026_dobles import AHORA, Ajustes, Mundo, Q, Repositorio, peticion

PLAFEC = 20261001
FILA_ERP = Fila(ide=201, paride=101, can=1.0, pre=1.0, planif="0|1")


def ejecutar(cuerpo: dict[str, Any], mundo: Mundo) -> dict[str, Any]:
    caso = UpdatePlanificacionUseCase(Repositorio(mundo), Ajustes(), ahora_utc=lambda: AHORA, reloj=lambda: 1.0)
    return caso.run(PlanificacionRequest.model_validate(cuerpo))


# --------------------------------------------------------------------------- #
# La peticion (R2, R12)
# --------------------------------------------------------------------------- #


def test_f026_t17_una_partida_con_ide_1_vale() -> None:
    """Modelos :113: la cota es `> 0`, no `> 1`."""
    request = PlanificacionRequest.model_validate(
        peticion(unidad="porcentaje", partidas=[{"partida": 1, "meses": []}]))
    assert request.partidas[0].partida == 1


@pytest.mark.parametrize("capitulo", ["200", 200.0, True])
def test_f026_t17_el_capitulo_es_un_entero_estricto(capitulo: Any) -> None:
    """Modelos :140: ni texto, ni decimal, ni booleano (`true` seria el capitulo 1)."""
    with pytest.raises(ValidationError) as error:
        PlanificacionRequest.model_validate(peticion(paquetes=[{"capitulo": capitulo, "nuevo_inicio": 202606}]))
    assert [e["loc"] for e in error.value.errors()] == [("paquetes", 0, "capitulo")]


def test_f026_t17_codigo_de_capitulo_de_un_caracter() -> None:
    """Modelos :141: los capitulos de una obra suelen llamarse `1`, `2`..."""
    request = PlanificacionRequest.model_validate(
        peticion(paquetes=[{"codigo_capitulo": "1", "nuevo_inicio": 202606}]))
    assert request.paquetes[0].codigo_capitulo == "1"


def test_f026_t17_base_de_un_caracter() -> None:
    """Modelos :181: si la base vale o no lo dice la lista de bases, no su longitud."""
    request = PlanificacionRequest.model_validate(peticion(database="r", cabecera={"fin": 202703}))
    assert request.database == "r"


def test_f026_t17_fin_cero_es_un_mes_no_valido_y_no_un_fin_ausente() -> None:
    """Modelos :177: con otra operacion en la peticion, un `fin` 0 se aceptaria y se perderia en silencio."""
    with pytest.raises(ValidationError) as error:
        PlanificacionRequest.model_validate(
            peticion(cabecera={"fin": 0}, unidad="porcentaje", partidas=[{"partida": Q, "meses": []}]))
    assert [e["loc"] for e in error.value.errors()] == [("cabecera", "fin")]


# --------------------------------------------------------------------------- #
# Resolucion y lectura (R11g, R12)
# --------------------------------------------------------------------------- #


def test_f026_t17_capitulo_cero_es_un_ide_y_no_un_codigo_ausente() -> None:
    """Statements :315: el modelo no deja pasar el 0; el resolutor tampoco lo confunde con `None`."""
    resolutor = _Resolutor([Nodo(0, 0, 0, "RAIZ")], {})
    assert resolutor.capitulo(0, None, 0) == Nodo(0, 0, 0, "RAIZ")
    assert resolutor.fallos == []


def test_f026_t17_un_padide_nulo_cuelga_de_la_raiz_y_no_del_capitulo_1() -> None:
    """Caso de uso :569: `NULL` es 0, que no es el `ide` de ningun capitulo."""
    mundo = Mundo()
    mundo.arbol = [(1, 0, 0, "01"), *((ide, None if ide == Q else pad, tip, cod) for ide, pad, tip, cod in mundo.arbol)]
    resultado = ejecutar(peticion(paquetes=[{"capitulo": 1, "nuevo_inicio": 202606}]), mundo)
    assert [aviso["codigo"] for aviso in resultado["avisos"]] == ["paquete_sin_reparto"]
    assert resultado["estado"] == "sin_cambios"


# --------------------------------------------------------------------------- #
# Reparto, avisos y precision (R13-R19)
# --------------------------------------------------------------------------- #


def test_f026_t17_vacia_es_no_tener_primera_posicion() -> None:
    """Statements :729: `None`, no «falso»."""
    datos: dict[str, Any] = {"acumulados": [], "ultima": 0, "suma": Decimal(0), "esperado": Decimal(0), "dentro": False}
    assert Reparto(primera=None, **datos).vacia is True
    assert Reparto(primera=0, **datos).vacia is False


def test_f026_t17_una_posicion_que_el_texto_no_trae_se_lee_como_cero() -> None:
    """Statements :854: sin posicion el datamart no tiene reparto ese mes: 0, no 1."""
    meses = [MesIn(mes=202610, valor=40), MesIn(mes=202611, valor=60)]
    reparto = acumulados(meses, "porcentaje", 3, PLAFEC, None)
    assert avisos_de_reparto(7, meses, reparto, "0.4", PLAFEC, "porcentaje", None) == [
        {"codigo": "lectura_datamart_distinta", "partida": 7, "meses": [
            {"mes": 202611, "acumulado": 1.0, "datamart": 0.0, "motivo": "cero_tras_positivo"}]}]


def test_f026_t17_el_total_llega_a_40_cifras_y_no_se_recorta_en_silencio() -> None:
    """Statements :688: precision 40 (design §7): 38 enteras + 2 decimales caben; una mas, error y no un total falso."""
    assert total_de_partida(1.0, 1e37, 2, 2) == Decimal("1E+37")
    with pytest.raises(InvalidOperation):
        total_de_partida(1.0, 1e38, 2, 2)


def test_f026_t17_el_redondeo_se_compara_con_40_cifras() -> None:
    """Statements :874: la misma precision que el total."""
    def avisos(total: float) -> list[dict[str, Any]]:
        meses = [MesIn(mes=202610, valor=total)]
        reparto = acumulados(meses, "importe", 1, PLAFEC, Decimal(repr(total)))
        return avisos_de_reparto(7, meses, reparto, "1", PLAFEC, "importe", Decimal(repr(total)))

    assert avisos(1e37) == []
    with pytest.raises(InvalidOperation):
        avisos(1e38)


def test_f026_t17_el_texto_admite_60_cifras() -> None:
    """Statements :896: 52 enteras + 8 decimales; una mas, error y no un texto recortado."""
    assert formato_numero(Decimal(10) ** 51) == "1" + "0" * 51
    with pytest.raises(InvalidOperation):
        formato_numero(Decimal(10) ** 52)


# --------------------------------------------------------------------------- #
# Lo leido y lo resuelto no se retocan; la traza se lee tal cual (R21, R22, R28)
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("objeto, campo", [
    (FILA_ERP, "planif"),
    (Editada(indice=0, paride=101, codigo="11.01", fila=FILA_ERP, meses=()), "fila"),
    (PaqueteResuelto(indice=0, nuevo_inicio=202606, miembros=[], sin_fila=0), "nuevo_inicio"),
    (_Obra(ide=1, cod="180501", res=None, blofaspla=0, decp=2, deci=2), "blofaspla"),
    (Lectura(blofaspla=0, cabecera=Cabecera(77, 1, 0, 20260401, 9), arbol=[], filas={}), "cabecera"),
], ids=["fila", "editada", "paquete", "obra", "lectura"])
def test_f026_t17_lo_leido_y_lo_resuelto_es_inmutable(objeto: Any, campo: str) -> None:
    """Statements :186, :197 y :217, caso de uso :68 y :78: lo que se compara con la
    relectura de dentro de la transaccion (R22) es lo que se leyo, sin retoques."""
    with pytest.raises(FrozenInstanceError):
        setattr(objeto, campo, None)


def test_f026_t17_la_traza_lleva_las_letras_y_no_sus_escapes(caplog: pytest.LogCaptureFixture) -> None:
    """Caso de uso :261: un `usu` con ñ se busca en los registros escrito como es."""
    caplog.set_level(logging.INFO, logger="application.use_cases.update_planificacion_use_case")
    mundo = Mundo(usuarios={"muñoz"})
    ejecutar(peticion(usu="muñoz", cabecera={"fin": 202703}), mundo)
    mensaje = caplog.records[-1].getMessage()
    assert '"usu": "muñoz"' in mensaje and json.loads(mensaje)["usu"] == "muñoz"
