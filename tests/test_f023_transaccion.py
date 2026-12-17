# tests/test_f023_transaccion.py
"""
F-023 T16 · la transaccion de `sigrid/presupuesto` (R31-R37) sobre el ERP de
mentira de `tests/f023_dobles.py`: applocks y su orden, relectura con bloqueo y
plan rehecho, `MAX` + 1, `INSERT` por niveles, `UPDATE` solo de lo que cambia,
`dncpro` solo `can`, `log` el ultimo, relectura que revierte, reintento,
`colision_de_clave`, `bloqueo_no_disponible` y `tiempo_agotado`. Y R31: cada
ejemplo confirmado dos veces da `sin_cambios` la segunda, sin otro `log`.
"""
from __future__ import annotations

import copy
from typing import Any

import pytest

from application.use_cases.presupuesto_textos import huella, leer_des
from application.use_cases.update_planificacion_use_case import (
    applocks as applocks_de_planificacion,
)
from application.use_cases.update_presupuesto_use_case import UpdatePresupuestoUseCase
from domain.models.presupuesto_models import PresupuestoError, PresupuestoRequest
from tests.f023_dobles import (
    AHORA,
    CD,
    DNCIDE,
    NODOS_A,
    OBRIDE,
    P0101,
    P1101,
    Mundo,
    Repositorio,
    _nodo,
    ajustes_de_escritura,
    con_transaccion,
    peticion,
    reg,
)

B = {"ambito": 3, "nodos": [{"ide": P0101, "medicion": 1200, "resumen": "Otro resumen"}]}


def confirmar(
    cuerpo: dict[str, Any], mundo: Mundo | None = None, *, reloj: Any = None, obra_falla: bool = False,
    **ajustes: Any,
) -> tuple[dict[str, Any], Repositorio]:
    repo = con_transaccion(Repositorio(mundo=mundo or Mundo()), applocks_obra_fallan=obra_falla)
    caso = UpdatePresupuestoUseCase(repo, ajustes_de_escritura(**ajustes), ahora_utc=lambda: AHORA,
                                    reloj=reloj or (lambda: 1.0))
    return caso.run(PresupuestoRequest.model_validate(peticion(commit=True, **cuerpo))), repo


def falla(
    cuerpo: dict[str, Any], mundo: Mundo, *, retocado: bool = False, **kwargs: Any
) -> tuple[PresupuestoError, Repositorio]:
    antes = copy.deepcopy({k: v for k, v in vars(mundo).items() if k != "antes_de"})
    with pytest.raises(PresupuestoError) as error:
        confirmar(cuerpo, mundo, **kwargs)
    # ROLLBACK: el mundo como estaba (salvo los retoques de `antes_de`).
    despues = {k: v for k, v in vars(mundo).items() if k != "antes_de"}
    if not retocado:
        assert despues["log"] == antes["log"] and despues["arbol"].keys() == antes["arbol"].keys()
    return error.value, Repositorio(mundo=mundo)


# --------------------------------------------------------------------------- #
# Ejemplo A (VENTA): nodos por niveles, filas pedidas y vacias, `log` el ultimo
# --------------------------------------------------------------------------- #

def test_f023_r32_r33_r36_ejemplo_a_confirmado() -> None:
    mundo = Mundo()
    resultado, repo = confirmar({"nodos": NODOS_A}, mundo)
    assert (resultado["estado"], resultado["committed"], resultado["dry_run"]) == ("actualizado", True, False)
    capitulo, a, b = resultado["nodos"]
    assert (capitulo["ide"], a["ide"], b["ide"]) == (430001, 430002, 430003)
    assert (a["padre_ide"], b["padre_ide"]) == (430001, 430001)
    nuevos = [mundo.arbol[i] for i in (430001, 430002, 430003)]
    assert [(n["padide"], n["pos"], n["tip"], n["cod"]) for n in nuevos] == [
        (CD, 768, 0, "15"), (430001, 128, 1, "15.01"), (430001, 256, 1, "15.02")]
    assert [(n["tipcos"], n["ctride"], n["caaide"], n["haydes"]) for n in nuevos] == [
        (1, 7001, 8001, 0), (1, 7001, 8001, 0), (1, 7001, 8001, 1)]
    filas = sorted((f["paride"], f["amb"], f["can"], f["pre"], f["haydes"]) for f in mundo.filas.values()
                   if f["ide"] > 990000)
    assert filas == [(430002, 3, 0, 0, 0), (430002, 5, 0, 0, 0), (430002, 7, 30.0, 5.0, 0),
                     (430003, 3, 0, 0, 0), (430003, 5, 0, 0, 0), (430003, 7, 2.0, 13.26, 1)]
    des = next(f["des"] for f in mundo.filas.values() if f["paride"] == 430003 and f["amb"] == 7)
    assert [r.campo(1) for r in leer_des(des)] == ["MT01", "MO01", "%MA"]
    assert mundo.log == [{
        "ide": 60001, "emp": 1, "ori": 0, "ope": 6, "fec": 20261209, "hor": 100000, "usu": "prueba", "tab": "con",
        "tip": 42, "cod": "180501", "res": "OBRA PRUEBA 5",
        "tex": "Acción : Presupuesto (API), ámbito 7, creados 3, editados 0, filas 2, compras 0, ref PRE-180501-0001",
        "est": 1, "err": None}]
    # R32: applocks de obra al empezar; los de tabla justo antes de su MAX; `log` el ultimo.
    assert repo.transacciones[0]["applock_resources"] == [f"SIGRID_PRESUP_{OBRIDE}", f"SIGRID_PLANIF_{OBRIDE}"]
    orden = [(n, p[0] if n == "tx_applock" else None) for n, p in repo.sentencias]
    secuencia = [n if r is None else r for n, r in orden if n.startswith(("tx_applock", "tx_max", "tx_insert"))]
    assert secuencia == ["SIGRID_IDE_obrparpar", "tx_max_obrparpar", "tx_insert_obrparpar", "tx_insert_obrparpar",
                         "SIGRID_IDE_obrparpre", "tx_max_obrparpre", "tx_insert_obrparpre", "SIGRID_IDE_log",
                         "tx_max_log", "tx_insert_log"]
    assert repo.escritas()[-1] == "tx_insert_log"
    assert resultado["resumen"]["duracion_transaccion_ms"] is not None


def test_f023_r31_ejemplo_a_dos_veces_da_sin_cambios() -> None:
    mundo = Mundo()
    confirmar({"nodos": NODOS_A}, mundo)
    resultado, repo = confirmar({"nodos": NODOS_A}, mundo)
    assert resultado["estado"] == "sin_cambios" and resultado["committed"] is False
    assert [n["nodo"] for n in resultado["nodos"]] == ["existente"] * 3
    assert len(mundo.log) == 1 and repo.transaccion is not None and repo.sentencias == []


# --------------------------------------------------------------------------- #
# Ejemplo B (COSTE): nodo editado, `can` y `dncpro.can`
# --------------------------------------------------------------------------- #

def test_f023_r27_r33_ejemplo_b_confirmado() -> None:
    mundo = Mundo()
    resultado, repo = confirmar(B, mundo)
    assert resultado["estado"] == "actualizado"
    assert mundo.arbol[P0101]["res"] == "Otro resumen"
    assert (mundo.filas[901]["can"], mundo.filas[901]["pre"]) == (1200.0, 4.2)
    assert mundo.compras[5001]["can"] == 600.0
    assert mundo.filas[903]["can"] == 200.0
    assert mundo.log[0]["tex"].endswith("ámbito 3, creados 0, editados 1, filas 1, compras 1, ref PRE-180501-0001")
    # R33 y R35: los UPDATE llevan sus filtros; ni planif, ni des sin cambios.
    params = dict(repo.sentencias)
    assert params["tx_update_canpre"][-3:] == [OBRIDE, 3, 0]
    assert params["tx_update_compras"] == [5001, 600.0, DNCIDE]
    assert params["tx_update_nodos"][-1] == OBRIDE
    assert "tx_insert_obrparpar" not in params and "tx_insert_obrparpre" not in params
    # Pasos 2-7 de design §8, en su orden, y el `log` el ultimo (RM7): `dncpro` antes que el `log`.
    assert repo.escritas() == ["tx_update_nodos", "tx_update_canpre", "tx_update_des", "tx_update_compras",
                               "tx_insert_log"]
    assert repo.escritas()[-1] == "tx_insert_log"
    # La `des` de COSTE con la cantidad recalculada (R26).
    assert leer_des(mundo.filas[901]["des"])[0].campo(4) == "180"
    resultado, _repo = confirmar(B, mundo)
    assert resultado["estado"] == "sin_cambios" and len(mundo.log) == 1


def test_f023_r19_borrar_el_desglose() -> None:
    mundo = Mundo()
    cuerpo = {"ambito": 3, "nodos": [{"ide": P1101, "medicion": 100, "desglose_existente": "borrar"}]}
    resultado, _repo = confirmar(cuerpo, mundo)
    assert resultado["estado"] == "actualizado"
    assert (mundo.filas[911]["can"], mundo.filas[911]["med"], mundo.filas[911]["haymed"]) == (100.0, None, 0)
    assert confirmar(cuerpo, mundo)[0]["estado"] == "sin_cambios"


def test_f023_r31_alta_de_linea_dos_veces() -> None:
    mundo = Mundo()
    mundo.filas[903]["des"] = reg({1: "MO01", 2: "Oficial", 3: "25", 4: "20", 5: "h", 14: "0.1", 16: "8", 36: "0"})
    mundo.filas[903]["haydes"] = 1
    cuerpo = {"nodos": [{"ide": P0101, "cambios_descomposicion": [
        {"codigo": "MT02", "resumen": "Otro", "unidad": "ud", "precio": 3, "rendimiento": 1, "tipo": 10}]}]}
    assert confirmar(cuerpo, mundo)[0]["estado"] == "actualizado"
    resultado, _repo = confirmar(cuerpo, mundo)
    assert resultado["estado"] == "sin_cambios"
    assert {"codigo": "lineas_ya_presentes", "indice": 0, "k": 1} in resultado["avisos"]


# --------------------------------------------------------------------------- #
# Plan rehecho con lo releido bajo bloqueo (R32)
# --------------------------------------------------------------------------- #

def _cerrar(mundo: Mundo) -> None:
    mundo.cabeceras[7] = (1, 2)


def test_f023_r32_cabecera_cerrada_entre_medias() -> None:
    mundo = Mundo()
    mundo.antes_de["tx_cabeceras"] = _cerrar
    error, _repo = falla({"nodos": NODOS_A}, mundo, retocado=True)
    assert error.codigo == "fase_cerrada" and mundo.log == [] and 430001 not in mundo.arbol


def test_f023_r32_nodo_creado_por_otro_entre_medias() -> None:
    mundo = Mundo()

    def crear(m: Mundo) -> None:
        m.arbol[500] = _nodo(500, CD, 0, "15", 768, res="Capítulo de prueba")

    mundo.antes_de["tx_cabeceras"] = crear
    resultado, _repo = confirmar({"nodos": NODOS_A}, mundo)
    assert [n["nodo"] for n in resultado["nodos"]] == ["existente", "creado", "creado"]
    assert [n["cod"] for n in mundo.arbol.values()].count("15") == 1
    assert resultado["nodos"][1]["padre_ide"] == 500


def test_f023_r32_linea_cambiada_por_otro_entre_medias() -> None:
    mundo = Mundo()
    texto = reg({1: "MO01", 2: "Oficial", 3: "25", 4: "20", 5: "h", 14: "0.1", 16: "8", 36: "0"})
    mundo.filas[903].update(des=texto, haydes=1)
    cuerpo = {"nodos": [{"ide": P0101, "cambios_descomposicion": [
        {"linea": 1, "huella": huella(leer_des(texto)[0]), "precio": 30}]}]}

    def cambiar(m: Mundo) -> None:
        m.filas[903]["des"] = texto.replace("|25|", "|26|")

    mundo.antes_de["tx_cabeceras"] = cambiar
    error, _repo = falla(cuerpo, mundo, retocado=True)
    assert error.codigo == "nodos_no_validos"
    assert error.details["nodos"][0]["codigo_fallo"] == "linea_no_coincide"
    assert mundo.log == []


def test_f023_r31_sin_cambios_dentro_de_la_transaccion() -> None:
    mundo = Mundo()

    def adelantarse(m: Mundo) -> None:
        # Otro escribio lo mismo entre la previa y la transaccion.
        m.arbol[P0101]["res"] = "Otro resumen"
        m.filas[901]["can"] = 1200.0
        m.filas[901]["des"] = leer_des(m.filas[901]["des"])[0].texto.replace("|30|", "|180|") + "\n"
        m.compras[5001]["can"] = 600.0

    mundo.antes_de["tx_cabeceras"] = adelantarse
    resultado, repo = confirmar(B, mundo)
    assert resultado["estado"] == "sin_cambios" and mundo.log == []
    assert repo.escritas() == []


# --------------------------------------------------------------------------- #
# Applocks, colisiones, relectura y tiempo (R32-R34, R37)
# --------------------------------------------------------------------------- #

def test_f023_r32_bloqueo_de_obra_no_disponible() -> None:
    error, _repo = falla({"nodos": NODOS_A}, Mundo(), obra_falla=True)
    assert error.codigo == "bloqueo_no_disponible"


@pytest.mark.parametrize("recurso", ["SIGRID_IDE_obrparpar", "SIGRID_IDE_obrparpre", "SIGRID_IDE_log"])
def test_f023_r32_bloqueo_de_tabla_no_disponible(recurso: str) -> None:
    mundo = Mundo()
    mundo.applocks[recurso] = -1
    error, _repo = falla({"nodos": NODOS_A}, mundo)
    assert error.codigo == "bloqueo_no_disponible" and 430001 not in mundo.arbol and mundo.log == []


def test_f023_r32_parametros_de_la_transaccion_y_de_los_applocks() -> None:
    # Valores distintos de los defectos: un literal en su lugar no pasaria (M4, M5, M9, M10).
    _resultado, repo = confirmar({"nodos": NODOS_A}, Mundo(), applock_timeout_ms=7777,
                                 default_write_timeout_seconds=45, domain_write_max_retries=5)
    assert repo.transacciones == [{"database": "ruesma", "timeout_seconds": 45,
                                   "applock_resources": [f"SIGRID_PRESUP_{OBRIDE}", f"SIGRID_PLANIF_{OBRIDE}"],
                                   "applock_timeout_ms": 7777, "max_retries": 5}]
    # M6: el timeout de la conexion del cursor de la transaccion.
    assert [c.connection.timeout for c in repo.cursores] == [45]
    applocks = [p for n, p in repo.sentencias if n == "tx_applock"]
    assert applocks == [["SIGRID_IDE_obrparpar", 7777], ["SIGRID_IDE_obrparpre", 7777], ["SIGRID_IDE_log", 7777]]


def test_f023_r32_f026_y_f023_comparten_el_applock_de_la_obra() -> None:
    _resultado, repo = confirmar(B, Mundo())
    assert applocks_de_planificacion(OBRIDE)[0] in repo.transacciones[0]["applock_resources"]


def test_f023_r33_un_choque_de_clave_se_reintenta() -> None:
    mundo = Mundo()
    mundo.colisiones = 1
    resultado, repo = confirmar({"nodos": NODOS_A}, mundo)
    assert resultado["estado"] == "actualizado" and repo.intentos == 2
    assert len(mundo.log) == 1 and sum(n["cod"] == "15" for n in mundo.arbol.values()) == 1


def test_f023_r33_colision_de_clave_agotados_los_reintentos() -> None:
    mundo = Mundo()
    mundo.colisiones = 10
    error, _repo = falla({"nodos": NODOS_A}, mundo, retocado=True)
    assert error.codigo == "colision_de_clave" and mundo.log == [] and 430001 not in mundo.arbol


def test_f023_r37_relectura_que_no_coincide_revierte() -> None:
    mundo = Mundo()

    def estropear(m: Mundo) -> None:
        m.filas[901]["can"] = 1.0

    mundo.antes_de["tx_releer_filas"] = estropear
    error, _repo = falla(B, mundo, retocado=True)
    assert error.codigo == "filas_afectadas_inesperadas"
    assert mundo.filas[901]["can"] == 200.0 and mundo.compras[5001]["can"] == 100.0 and mundo.log == []


@pytest.mark.parametrize("sentencia", ["tx_releer_nodos", "tx_releer_compras", "tx_releer_log"])
def test_f023_r37_cada_relectura_cuenta(sentencia: str) -> None:
    mundo = Mundo()

    def estropear(m: Mundo) -> None:
        m.arbol[P0101]["res"] = "otro"
        m.compras[5001]["can"] = 1.0
        for fila in m.log:
            fila["tex"] = "otro"

    mundo.antes_de[sentencia] = estropear
    error, _repo = falla(B, mundo, retocado=True)
    assert error.codigo == "filas_afectadas_inesperadas" and mundo.log == []


def test_f023_r34_tiempo_agotado_revierte() -> None:
    mundo = Mundo()
    reloj = [0.0]

    def adelantar(m: Mundo) -> None:
        reloj[0] = 121.0

    mundo.antes_de["tx_max_obrparpar"] = adelantar
    error, _repo = falla({"nodos": NODOS_A}, mundo, retocado=True, reloj=lambda: reloj[0])
    assert error.codigo == "tiempo_agotado" and 430001 not in mundo.arbol and mundo.log == []


def _confirmar_con_reloj_en(instante: float) -> tuple[Mundo, list[float]]:
    """La peticion llega en 0,0 y el reloj salta a `instante` justo antes del primer `MAX`."""
    mundo = Mundo()
    reloj = [0.0]

    def adelantar(m: Mundo) -> None:
        reloj[0] = instante

    mundo.antes_de["tx_max_obrparpar"] = adelantar
    return mundo, reloj


def test_f023_r34_en_el_limite_exacto_aun_no_se_agota() -> None:
    # Filo de R34 (M7): con 120 s de tope, a 120,0 justos todavia se escribe; una milesima despues, ya no.
    mundo, reloj = _confirmar_con_reloj_en(120.0)
    resultado, _repo = confirmar({"nodos": NODOS_A}, mundo, reloj=lambda: reloj[0])
    assert resultado["estado"] == "actualizado" and len(mundo.log) == 1
    mundo, reloj = _confirmar_con_reloj_en(120.001)
    error, _repo = falla({"nodos": NODOS_A}, mundo, retocado=True, reloj=lambda: reloj[0])
    assert error.codigo == "tiempo_agotado" and mundo.log == []


def test_f023_r33_fila_existente_y_fila_nueva_en_el_mismo_commit() -> None:
    # Una partida existente que cambia (01.01) y otra nueva bajo CD, en COSTE: el `INSERT`
    # de `obrparpre` lleva solo la nueva y sus vacias; la existente va por `UPDATE`.
    mundo = Mundo()
    cuerpo = {"ambito": 3, "nodos": [{"ide": P0101, "medicion": 300},
                                     {"codigo": "01.99", "tipo": "partida", "resumen": "Nueva", "padre_ide": CD,
                                      "medicion": 4, "precio": 2}]}
    resultado, repo = confirmar(cuerpo, mundo)
    assert [n["fila"] for n in resultado["nodos"]] == ["actualizada", "creada"]
    assert mundo.filas[901]["can"] == 300.0
    nuevas = sorted((f["amb"], f["can"]) for f in mundo.filas.values() if f["paride"] == 430001)
    assert nuevas == [(3, 4.0), (5, 0.0), (7, 0.0)]
    insertadas = [p for n, p in repo.sentencias if n == "tx_insert_obrparpre"]
    assert len(insertadas) == 1 and len(insertadas[0]) == 3 * 8
    assert confirmar(cuerpo, mundo)[0]["estado"] == "sin_cambios"


def test_f023_r37_commit_que_solo_edita_nodos() -> None:
    mundo = Mundo()
    resultado, repo = confirmar({"nodos": [{"ide": P1101, "resumen": "Resumen nuevo", "unidad": "m2"}]}, mundo)
    assert resultado["estado"] == "actualizado"
    assert (mundo.arbol[P1101]["res"], mundo.arbol[P1101]["unimed"]) == ("Resumen nuevo", "m2")
    assert repo.escritas() == ["tx_update_nodos", "tx_insert_log"]
    assert "tx_releer_filas" not in [n for n, _p in repo.sentencias]


def test_f023_r32_una_excepcion_cualquiera_revierte_y_sale_tal_cual() -> None:
    mundo = Mundo()

    def romper(m: Mundo) -> None:
        raise RuntimeError("fallo del driver")

    mundo.antes_de["tx_insert_log"] = romper
    with pytest.raises(RuntimeError, match="fallo del driver"):
        confirmar({"nodos": NODOS_A}, mundo)
    assert mundo.log == [] and 430001 not in mundo.arbol


def test_f023_r35_ninguna_escritura_prohibida() -> None:
    for cuerpo in ({"nodos": NODOS_A}, B):
        _resultado, repo = confirmar(cuerpo, Mundo())
        for nombre, params in repo.sentencias:
            assert "planif" not in nombre
            if nombre == "tx_update_compras":
                assert params[-1] == DNCIDE
