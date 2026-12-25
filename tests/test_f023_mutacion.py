# tests/test_f023_mutacion.py
"""
F-023 T20 · huecos que destapo la campana de mutacion de `99616ef`. Cada test
cita el fichero y la linea cuyo mutante mata (`progress/mutacion_F-023.md`,
analisis en `progress/mutacion_F-023_supervivientes.md`). Sin red ni BBDD.
"""
from __future__ import annotations

import json
import logging
from dataclasses import FrozenInstanceError, replace
from decimal import Decimal
from typing import Any

import pytest
from pydantic import ValidationError

from application.use_cases.presupuesto_compras import Recalculo
from application.use_cases.presupuesto_statements import (
    EdicionNodo,
    Fila,
    Nodo,
    Obra,
    PlanFila,
    PresupuestoStatements,
    Resolucion,
    Resuelto,
    cambios_de_fila,
    cambios_de_nodo,
    naturalezas_pedidas,
    resolver,
)
from application.use_cases.presupuesto_textos import (
    Registro,
    aplicar_cambios_des,
    factor_y_rendimiento,
    huella,
    linea_nueva,
)
from application.use_cases.update_presupuesto_use_case import UpdatePresupuestoUseCase
from domain.models.presupuesto_models import LineaDesIn, NodoIn, PresupuestoRequest
from tests.f023_dobles import (
    P0101,
    Ajustes,
    Mundo,
    Repositorio,
    ajustes_de_escritura,
    con_transaccion,
    peticion,
    reg,
)

D = Decimal
S = PresupuestoStatements(database="ruesma")
OBRA = Obra(ide=1, cod="180501", res="r", decc=3, decp=2, decmd=2, dncide=0)
NODO = Nodo(ide=13, padide=0, tip=1, cod="P", pos=128, res="r", unimed="m3", tex=None, formul="", tipcos=0,
            ctride=0, caaide=0)
DES = reg({1: "MT", 3: "42", 4: "1", 9: "viejo", 14: "0.15", 16: "10", 36: "0"})
FILA = Fila(ide=900, paride=13, can=200.0, pre=5.0, haymed=0, med_bytes=None, haydes=1, des=DES + "\n",
            planif=None)


def resuelto(entrada: dict[str, Any]) -> Resuelto:
    r = resolver([NODO], [NodoIn.model_validate(entrada)]).resueltos[0]
    assert r is not None
    return r


def plan_de(entrada: dict[str, Any], ambito: int = 7, fila: Fila = FILA) -> PlanFila:
    resultado = cambios_de_fila(resuelto(entrada), fila, OBRA, ambito, naturalezas={}, compras=[])
    assert resultado.fallos == [] and resultado.plan is not None
    return resultado.plan


def linea(**datos: Any) -> LineaDesIn:
    return LineaDesIn.model_validate(datos)


# --------------------------------------------------------------------------- #
# La peticion (presupuesto_models.py)
# --------------------------------------------------------------------------- #


def cuerpo(**cambios: Any) -> dict[str, Any]:
    datos = peticion(nodos=[{"ide": 13, "medicion": 2}])
    datos.update(cambios)
    return datos


def con_linea_nueva(**campos: Any) -> dict[str, Any]:
    return cuerpo(nodos=[{"ide": 13, "descomposicion": [{"codigo": "X", "rendimiento": 1, **campos}]}])


@pytest.mark.parametrize(("campo", "valor"), [("rendimiento", "1"), ("factor", "1.2"), ("tipo", "10"),
                                              ("tipo", 10.0)])
def test_f023_t20_numeros_de_la_linea_estrictos(campo: str, valor: Any) -> None:
    """Modelos :135, :136, :140: ni texto ni (en `tipo`) decimal; sin `strict` se convertirian."""
    with pytest.raises(ValidationError) as error:
        PresupuestoRequest.model_validate(con_linea_nueva(**{campo: valor}))
    assert [e["loc"][-1] for e in error.value.errors()] == [campo]


def test_f023_t20_un_nodo_con_ide_1_vale() -> None:
    """Modelos :199: la cota es `> 0`, no `> 1`."""
    assert PresupuestoRequest.model_validate(cuerpo(nodos=[{"ide": 1, "medicion": 2}])).nodos[0].ide == 1


def test_f023_t20_padre_ide_estricto() -> None:
    """Modelos :202: `"10"` no es el capitulo 10."""
    nodo = {"codigo": "15", "tipo": "capitulo", "resumen": "c", "padre_ide": "10"}
    with pytest.raises(ValidationError):
        PresupuestoRequest.model_validate(cuerpo(nodos=[nodo]))


@pytest.mark.parametrize("campo", ["padre_codigo", "padre_ref"])
def test_f023_t20_padre_codigo_y_ref_de_24_como_mucho(campo: str) -> None:
    """Modelos :203, :204: 24 caracteres vale, 25 no."""
    nodos = [{"ref": "x" * 24, "codigo": "C", "tipo": "capitulo", "resumen": "c"},
             {"codigo": "15", "tipo": "capitulo", "resumen": "c", campo: "x" * 24}]
    assert getattr(PresupuestoRequest.model_validate(cuerpo(nodos=nodos)).nodos[1], campo) == "x" * 24
    nodos[1][campo] = "x" * 25
    with pytest.raises(ValidationError):
        PresupuestoRequest.model_validate(cuerpo(nodos=nodos))


def test_f023_t20_descomposicion_y_cambios_vacios_no_van_juntos() -> None:
    """Modelos :252: `[]` tambien es traer `cambios_descomposicion`."""
    with pytest.raises(ValidationError):
        PresupuestoRequest.model_validate(cuerpo(nodos=[{"ide": 13, "descomposicion": [{"rendimiento": 1}],
                                                         "cambios_descomposicion": []}]))


@pytest.mark.parametrize(("campo", "largo"), [("database", 128), ("usu", 24), ("cod_obra", 24)])
def test_f023_t20_largos_de_la_cabecera(campo: str, largo: int) -> None:
    """Modelos :265, :266, :269: el tope vale y uno mas no."""
    assert getattr(PresupuestoRequest.model_validate(cuerpo(**{campo: "x" * largo})), campo) == "x" * largo
    with pytest.raises(ValidationError):
        PresupuestoRequest.model_validate(cuerpo(**{campo: "x" * (largo + 1)}))


def test_f023_t20_obra_de_un_caracter() -> None:
    """Modelos :269: si la obra existe lo dice LE2, no su longitud."""
    assert PresupuestoRequest.model_validate(cuerpo(cod_obra="1")).cod_obra == "1"


# --------------------------------------------------------------------------- #
# Lo leido es inmutable (frozen)
# --------------------------------------------------------------------------- #


def test_f023_t20_lo_leido_y_lo_resuelto_no_se_retoca() -> None:
    """Compras :65 y statements :338, :364, :384, :639: `frozen`."""
    # Copias: con el mutante el `setattr` pasaria y no debe ensuciar el NODO de los demas tests.
    r = resuelto({"ide": 13, "resumen": "otro"})
    objetos: list[tuple[Any, str]] = [
        (Recalculo(cambios={}, lineas=0, adjudicadas=0, sin_tocar=0), "lineas"), (replace(NODO), "cod"), (r, "ide"),
        (Resolucion(resueltos=[r], fallos=[]), "fallos"),
        (EdicionNodo(ide=13, campos=["resumen"], res="x", unimed=None, tex=None), "res"),
    ]
    for objeto, campo in objetos:
        with pytest.raises(FrozenInstanceError):
            setattr(objeto, campo, None)


# --------------------------------------------------------------------------- #
# Sentencias, nodo y fila (presupuesto_statements.py)
# --------------------------------------------------------------------------- #


def test_f023_t20_le4_sin_bloqueo_por_defecto() -> None:
    """Statements :226: fuera de la transaccion, la lectura sin bloqueo."""
    assert S.arbol(9, desde=0, pagina=5)[0] == S.LE4_ARBOL
    assert S.arbol(9, desde=0, pagina=5, bloqueo=True)[0] == S.EE_ARBOL != S.LE4_ARBOL


def test_f023_t20_unidad_vacia_borra_la_unidad() -> None:
    """Statements :662: `''` es NULL (R11) y es distinto de `m3`: cambia."""
    edicion = cambios_de_nodo(resuelto({"ide": 13, "unidad": ""}))
    assert edicion is not None and edicion.campos == ["unidad"] and edicion.unimed == ""


@pytest.mark.parametrize("campo", ["cambia_can", "cambia_pre"])
def test_f023_t20_cambia_con_solo_un_cambio(campo: str) -> None:
    """Statements :735: basta un cambio, sin que tenga que cambiar el otro."""
    fila = PlanFila(indice=0, paride=13, ide=900, nueva=False, can=D(1), pre=D(1), des=None, haydes=0,
                    can_antes=D(1), pre_antes=D(1), **{campo: True})
    assert fila.cambia


def test_f023_t20_medicion_cero_es_una_medicion() -> None:
    """Statements :779: `medicion` 0 deja la fila a 0, no la ignora."""
    plan = plan_de({"ide": 13, "medicion": 0.0}, fila=replace(FILA, des=None, haydes=0))
    assert plan.can == 0 and plan.cambia_can and "medicion" in plan.campos


def test_f023_t20_campo_precio_solo_en_la_fila_existente() -> None:
    """Statements :799: `precio` va en `campos` de una fila que existe."""
    assert "precio" in plan_de({"ide": 13, "precio": 7.0}).campos


def test_f023_t20_precio_cero_es_un_precio() -> None:
    """Statements :819: `precio` 0 es el precio de la app (R28), no su ausencia."""
    plan = plan_de({"ide": 13, "precio": 0.0})
    assert plan.pre == 0 and plan.cambia_pre and "precio" in plan.campos


def test_f023_t20_descomposicion_vacia_vacia_el_des() -> None:
    """Statements :886: `descomposicion: []` deja el `des` vacio y lo dice en `campos`."""
    plan = plan_de({"ide": 13, "descomposicion": []})
    assert plan.des is None and plan.cambia_des and "descomposicion" in plan.campos


def test_f023_t20_naturaleza_vacia_no_llega_a_buscarse() -> None:
    """Statements :1050, reescrito por F-037 (hallazgo H1 de T20): `''` ya no pasa el
    modelo, asi que LE7 solo ve naturalezas de verdad; la linea sin ella no busca nada."""
    with pytest.raises(ValidationError):
        NodoIn.model_validate({"ide": 13, "descomposicion": [{"rendimiento": 1, "naturaleza": ""}]})
    nodo = NodoIn.model_validate({"ide": 13, "descomposicion": [{"rendimiento": 1, "naturaleza": "M"},
                                                                 {"rendimiento": 1}]})
    assert naturalezas_pedidas([nodo]) == ["M"]


# --------------------------------------------------------------------------- #
# El `des` (presupuesto_textos.py)
# --------------------------------------------------------------------------- #


def test_f023_t20_un_registro_de_17_campos_es_legible() -> None:
    """Textos :40: 17 campos es el minimo (R20), 16 no."""
    assert Registro("~D|" + "|" * 17).campos == 17 and Registro("~D|" + "|" * 17).legible
    assert not Registro("~D|" + "|" * 16).legible


def test_f023_t20_campos_mira_el_ultimo_elemento() -> None:
    """Textos :123: solo el ultimo `|` deja una cadena vacia que no es campo."""
    assert Registro("~A|a|b|").campos == 2
    assert Registro("~A|a||b").campos == 3


def test_f023_t20_factor_cero_es_un_factor() -> None:
    """Textos :101: `0x5` son dos numeros, aunque el primero sea 0."""
    assert factor_y_rendimiento("0x5") == (D(0), D(5))


def test_f023_t20_linea_nueva_con_rendimiento_cero() -> None:
    """Textos :242: rendimiento 0 escribe 0, no 1."""
    nuevo = linea_nueva(linea(codigo="X", precio=3.0, rendimiento=0.0), [], {}, D(10), 3, 2)
    assert (nuevo.campo(14), nuevo.campo(4)) == ("0", "0")


def test_f023_t20_linea_nueva_sin_naturaleza_vacia() -> None:
    """Textos :250, reescrito por F-037 (hallazgo H1 de T20): `''` ya no llega a la
    linea nueva; una naturaleza se escribe con lo que da la base y sin ella no hay nada."""
    with pytest.raises(ValidationError):
        linea(codigo="X", rendimiento=1.0, naturaleza="")
    con = linea_nueva(linea(codigo="X", rendimiento=1.0, naturaleza="M"), [], {"m": ("N", "Nat")}, D(1), 3, 2)
    sin = linea_nueva(linea(codigo="X", rendimiento=1.0), [], {}, D(1), 3, 2)
    assert (con.campo(11), con.campo(17), sin.campo(11), sin.campo(17)) == ("N", "Nat", "", "")


@pytest.mark.parametrize(("cambio", "campo", "esperado"), [
    ({"texto": ""}, 9, ""),          # Textos :290: texto vacio borra el texto
    ({"precio": 0.0}, 3, "0"),       # Textos :294: precio 0
    ({"rendimiento": 0.0}, 14, "0"),  # Textos :301: rendimiento 0
])
def test_f023_t20_cambios_a_cero_o_vacio(cambio: dict[str, Any], campo: int, esperado: str) -> None:
    registro = Registro(DES)
    resultado = aplicar_cambios_des([registro], [linea(linea=1, huella=huella(registro), **cambio)], {}, D(1), 3, 2,
                                    recalcular=False)
    assert resultado.fallos == [] and resultado.registros[0].campo(campo) == esperado


def _des_de(*campos: dict[int, str]) -> list[Registro]:
    return [Registro(reg({14: "1", 36: "0", **c})) for c in campos]


def test_f023_t20_base_del_porcentaje_entre_dos_cambios() -> None:
    """Textos :344: la base se recalcula desde el PRIMER cambio, no desde el ultimo."""
    registros = _des_de({3: "10"}, {3: "10", 14: "0.1", 16: "13"}, {3: "5"})
    cambios = [linea(linea=1, huella=huella(registros[0]), precio=20.0),
               linea(linea=3, huella=huella(registros[2]), precio=6.0)]
    resultado = aplicar_cambios_des(registros, cambios, {}, D(1), 3, 2, recalcular=False)
    assert [r.campo(3) for r in resultado.registros] == ["20", "20", "6"]


def test_f023_t20_tras_un_cambio_solo_se_rebasan_los_porcentajes() -> None:
    """Textos :346: una linea normal detras del cambio conserva su precio."""
    registros = _des_de({3: "10"}, {3: "5"})
    resultado = aplicar_cambios_des(registros, [linea(linea=1, huella=huella(registros[0]), precio=20.0)], {}, D(1),
                                    3, 2, recalcular=False)
    assert [r.campo(3) for r in resultado.registros] == ["20", "5"]


# --------------------------------------------------------------------------- #
# El caso de uso (update_presupuesto_use_case.py)
# --------------------------------------------------------------------------- #


def test_f023_t20_pagina_del_arbol_de_5000() -> None:
    """Caso de uso :65: LE4 pide paginas de 5.000 si `MAX_ALLOWED_ROWS` lo permite."""
    assert UpdatePresupuestoUseCase(Repositorio(), Ajustes())._pagina() == 5000


def _trazas(caplog: pytest.LogCaptureFixture) -> list[dict[str, Any]]:
    return [json.loads(r.getMessage()) for r in caplog.records if r.getMessage().startswith('{"endpoint"')]


def test_f023_t20_duraciones_con_reloj_parado(caplog: pytest.LogCaptureFixture) -> None:
    """Caso de uso :228, :359: duracion = ahora - arranque (no `+`)."""
    caplog.set_level(logging.INFO)
    repo = con_transaccion(Repositorio(mundo=Mundo()))
    caso = UpdatePresupuestoUseCase(repo, ajustes_de_escritura(), reloj=lambda: 1.0)
    cuerpo_b = peticion(commit=True, ambito=3, nodos=[{"ide": P0101, "medicion": 1200}])
    resultado = caso.run(PresupuestoRequest.model_validate(cuerpo_b))
    assert resultado["resumen"]["duracion_transaccion_ms"] == 0.0
    (traza,) = _trazas(caplog)
    assert (traza["duracion_ms"], traza["duracion_transaccion_ms"], traza["duracion_trabajo_ms"]) == (0.0, 0.0, 0.0)


def test_f023_t20_trabajo_en_decimas_y_sentencias_contadas(caplog: pytest.LogCaptureFixture) -> None:
    """Caso de uso :331 (decimas de ms) y :635 (una sentencia, una cuenta)."""
    caplog.set_level(logging.INFO)
    ticks = iter(range(10**6))
    repo = con_transaccion(Repositorio(mundo=Mundo()))
    caso = UpdatePresupuestoUseCase(repo, ajustes_de_escritura(), reloj=lambda: next(ticks) * 0.00012345)
    cuerpo_b = peticion(commit=True, ambito=3, nodos=[{"ide": P0101, "medicion": 1200}])
    caso.run(PresupuestoRequest.model_validate(cuerpo_b))
    (traza,) = _trazas(caplog)
    assert traza["sentencias"] == len(repo.sentencias) > 0
    trabajo = traza["duracion_trabajo_ms"]
    assert trabajo > 0 and trabajo == round(trabajo, 1)
