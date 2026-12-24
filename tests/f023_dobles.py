# tests/f023_dobles.py
"""
F-023 · dobles y ERP de mentira de `sigrid/presupuesto`. No es un fichero de
tests: lo importan `test_f023_use_case.py`, `test_f023_transaccion.py` y
`test_f023_route.py`.

Sin red y sin base. El repositorio doble reconoce cada sentencia por su SQL
EXACTO (el de `PresupuestoStatements`, con las listas `IN (...)` y `VALUES`
de cualquier largo): una sentencia desconocida hace fallar el test. Contesta
desde `Mundo`, un ERP diminuto en memoria con OBRA PRUEBA 5 (identificadores
sinteticos) que se retoca test a test, y escribe en el: un ROLLBACK lo
devuelve a su copia.

Arbol de partida: `CD` (10, raiz) con `01.01` (13, partida con fila en 3, 5 y
7 y una linea de compras), `05.01` (11 y 12: dos capitulos con el mismo
codigo), `11.01` (14, `haymed` 1 en 3), `CP.01` (16, con formula); y `CI` (20,
raiz).
"""
from __future__ import annotations

import copy
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from application.use_cases.presupuesto_statements import (
    LOG_COLUMNAS,
    PARAMETROS_OBRPARPAR,
    PARAMETROS_OBRPARPRE,
    PresupuestoStatements,
)

BD = "ruesma"
OBRIDE = 1263034
DNCIDE = 1263053
COD_OBRA = "180501"
#: 09:00 UTC del 9 de diciembre de 2026 = 10:00 en Madrid (CET).
AHORA = datetime(2026, 12, 9, 9, 0, 0, tzinfo=UTC)

CD, CAP_A, CAP_B, P0101, P1101, CP01, CI = 10, 11, 12, 13, 14, 16, 20


def _patron(plantilla: str) -> re.Pattern[str]:
    texto = re.escape(plantilla)
    texto = texto.replace(re.escape("{valores}"), r"\(.*?\)(?:, \(.*?\))*")
    texto = texto.replace(re.escape("{marcas}"), r"\?(?:, \?)*")
    return re.compile(texto, re.DOTALL)


_S = PresupuestoStatements
PLANTILLAS: list[tuple[str, str]] = [
    ("usuario", _S.LE1_USUARIO), ("obra", _S.LE2_OBRA), ("cabeceras", _S.LE3_CABECERAS), ("arbol", _S.LE4_ARBOL),
    ("filas", _S.LE5_FILAS), ("ambitos", _S.LE6_AMBITOS), ("naturalezas", _S.LE7_NATURALEZAS),
    ("compras", _S.LE8_COMPRAS),
    ("tx_applock", _S.EE_APPLOCK), ("tx_cabeceras", _S.EE_CABECERAS), ("tx_arbol", _S.EE_ARBOL),
    ("tx_filas", _S.EE_FILAS), ("tx_compras", _S.EE_COMPRAS), ("tx_update_nodos", _S.EE_UPDATE_NODOS),
    ("tx_max_obrparpar", _S.EE_MAX_OBRPARPAR), ("tx_insert_obrparpar", _S.EE_INSERT_OBRPARPAR),
    ("tx_update_canpre", _S.EE_UPDATE_CANPRE), ("tx_update_des", _S.EE_UPDATE_DES),
    ("tx_borrar_med", _S.EE_BORRAR_MED), ("tx_max_obrparpre", _S.EE_MAX_OBRPARPRE),
    ("tx_insert_obrparpre", _S.EE_INSERT_OBRPARPRE), ("tx_update_compras", _S.EE_UPDATE_COMPRAS),
    ("tx_max_log", _S.EE_MAX_LOG), ("tx_insert_log", _S.EE_INSERT_LOG), ("tx_releer_filas", _S.EE_RELEER_FILAS),
    ("tx_releer_nodos", _S.EE_RELEER_NODOS), ("tx_releer_compras", _S.EE_RELEER_COMPRAS),
    ("tx_releer_log", _S.EE_RELEER_LOG),
]
_PATRONES = [(nombre, _patron(plantilla)) for nombre, plantilla in PLANTILLAS]


def nombre_de(sql: str) -> str | None:
    for nombre, patron in _PATRONES:
        if patron.fullmatch(sql):
            return nombre
    return None


def reg(campos: dict[int, str]) -> str:
    return "~D|" + "|".join(campos.get(n, "") for n in range(1, 37)) + "|"


DES_COSTE = reg({1: "DEMOL", 2: "Demoler", 3: "42", 4: "30", 5: "m3", 14: "0.15", 16: "8", 36: "0"}) + "\n"


def _nodo(ide: int, padide: int, tip: int, cod: str, pos: int, **extra: Any) -> dict[str, Any]:
    datos = {"ide": ide, "obride": OBRIDE, "padide": padide, "pos": pos, "tip": tip, "cod": cod, "res": f"res {cod}",
             "tex": None, "tipcos": 0, "ctride": 0, "caaide": 0, "unimed": "", "haydes": 0, "formul": ""}
    datos.update(extra)
    return datos


def _arbol() -> dict[int, dict[str, Any]]:
    nodos = [
        _nodo(CD, 0, 0, "CD", 128, tipcos=1, ctride=7001, caaide=8001),
        _nodo(CAP_A, CD, 0, "05.01", 128), _nodo(CAP_B, CD, 0, "05.01", 256),
        _nodo(P0101, CD, 1, "01.01", 384, unimed="m3", tex="uno\r\ndos"),
        _nodo(P1101, CD, 1, "11.01", 512), _nodo(CP01, CD, 1, "CP.01", 640, formul="m=med(0);p=prods"),
        _nodo(CI, 0, 0, "CI", 256),
    ]
    return {n["ide"]: n for n in nodos}


def _fila(ide: int, paride: int, amb: int, can: float, pre: float, **extra: Any) -> dict[str, Any]:
    datos = {"ide": ide, "obride": OBRIDE, "paride": paride, "amb": amb, "fas": 0, "can": can, "pre": pre,
             "haymed": 0, "med": None, "haydes": 0, "des": None, "planif": None}
    datos.update(extra)
    return datos


def _filas() -> dict[int, dict[str, Any]]:
    filas = [
        _fila(901, P0101, 3, 200.0, 4.2, haydes=1, des=DES_COSTE, planif="0|0.5|1"),
        _fila(902, P0101, 5, 0.0, 0.0), _fila(903, P0101, 7, 200.0, 6.0),
        _fila(904, P0101, 8, 200.0, 4.2),
        _fila(911, P1101, 3, 10.0, 1.0, haymed=1, med=b"2|1||\r\n;0|x|10|0|0|0||\r\n"),
        _fila(916, CP01, 3, 0.05, 1000.0), _fila(917, CP01, 7, 1.0, 50.0),
    ]
    return {f["ide"]: f for f in filas}


def _compras() -> dict[int, dict[str, Any]]:
    return {5001: {"ide": 5001, "dncide": DNCIDE, "paride": P0101, "canren": 0.5, "factip": 0, "faccan": 0.0,
                   "pre": 8.4, "can": 100.0, "adjctride": 0}}


@dataclass
class Mundo:
    usuarios: set[str] = field(default_factory=lambda: {"prueba"})
    obras: dict[tuple[int, str], list[tuple[Any, ...]]] = field(default_factory=lambda: {
        (1, COD_OBRA): [(OBRIDE, COD_OBRA, "OBRA PRUEBA 5", 3, 2, 2, DNCIDE)]})
    #: amb -> (act, est) de la fase 0.
    cabeceras: dict[int, tuple[int, int]] = field(default_factory=lambda: {3: (1, 0), 5: (1, 0), 7: (1, 0)})
    arbol: dict[int, dict[str, Any]] = field(default_factory=_arbol)
    filas: dict[int, dict[str, Any]] = field(default_factory=_filas)
    compras: dict[int, dict[str, Any]] = field(default_factory=_compras)
    naturalezas: dict[str, str] = field(default_factory=lambda: {"MAT": "Materiales"})
    log: list[dict[str, Any]] = field(default_factory=list)
    max_obrparpar: int = 430000
    max_obrparpre: int = 990000
    max_log: int = 60000
    #: recurso -> codigo de `sp_getapplock` (por defecto 0: concedido).
    applocks: dict[str, int] = field(default_factory=dict)
    #: nombre de sentencia -> funcion que retoca el mundo ANTES de contestarla
    antes_de: dict[str, Callable[[Mundo], None]] = field(default_factory=dict)
    colisiones: int = 0

    # --- lecturas -------------------------------------------------------------

    def arbol_fila(self, n: dict[str, Any]) -> tuple[Any, ...]:
        return (n["ide"], n["padide"], n["tip"], n["cod"], n["pos"], n["res"], n["unimed"], n["tex"], n["formul"],
                n["tipcos"], n["ctride"], n["caaide"])

    def responder(self, nombre: str, p: list[Any]) -> list[tuple[Any, ...]]:
        base = nombre.removeprefix("tx_")
        if base == "usuario":
            return [(p[0],)] if p[0] in self.usuarios else []
        if base == "obra":
            assert p[0] == 42 and p[3] == 0
            return list(self.obras.get((p[1], p[2]), []))
        if base == "cabeceras":
            assert p[0] == OBRIDE and p[1] == 0 and p[2:] == [3, 5, 7]
            return [(amb, act, est) for amb, (act, est) in self.cabeceras.items()]
        if base == "arbol":
            top, obride, desde = p
            assert obride == OBRIDE
            filas = sorted((n for n in self.arbol.values() if n["ide"] > desde), key=lambda n: n["ide"])
            return [self.arbol_fila(n) for n in filas[:top]]
        if base == "filas":
            obride, amb, fas, *parides = p
            assert obride == OBRIDE and fas == 0
            return [(f["ide"], f["paride"], f["can"], f["pre"], f["haymed"], None if f["med"] is None else len(f["med"]),
                     f["haydes"], f["des"], f["planif"])
                    for f in self.filas.values() if f["amb"] == amb and f["fas"] == 0 and f["paride"] in parides]
        if base == "ambitos":
            obride, *parides = p
            return sorted({(f["paride"], f["amb"]) for f in self.filas.values() if f["paride"] in parides})
        if base == "naturalezas":
            buscados = {c.rstrip().casefold() for c in p}
            return [(cod, res) for cod, res in self.naturalezas.items() if cod.casefold() in buscados]
        if base == "compras":
            dncide, *parides = p
            return [(c["ide"], c["paride"], c["canren"], c["factip"], c["faccan"], c["pre"], c["can"], c["adjctride"])
                    for c in self.compras.values() if c["dncide"] == dncide and c["paride"] in parides]
        if base == "releer_filas":
            obride, fas, *parides = p
            return [(f["ide"], f["paride"], f["amb"], f["can"], f["pre"], f["haymed"],
                     None if f["med"] is None else len(f["med"]), f["haydes"], f["des"])
                    for f in self.filas.values() if f["fas"] == 0 and f["paride"] in parides]
        if base == "releer_nodos":
            obride, *ides = p
            return [(n["ide"], n["padide"], n["pos"], n["tip"], n["cod"], n["res"], n["unimed"], n["tex"], n["tipcos"],
                     n["ctride"], n["caaide"], n["haydes"])
                    for n in self.arbol.values() if n["obride"] == obride and n["ide"] in ides]
        if base == "releer_compras":
            dncide, *ides = p
            return [(c["ide"], c["can"]) for c in self.compras.values() if c["dncide"] == dncide and c["ide"] in ides]
        if base == "releer_log":
            return [tuple(fila[c] for c in LOG_COLUMNAS) for fila in self.log if fila["ide"] == p[0]]
        if base == "max_obrparpar":
            return [(self.max_obrparpar,)]
        if base == "max_obrparpre":
            return [(self.max_obrparpre,)]
        if base == "max_log":
            return [(self.max_log,)]
        if base == "applock":
            return [(self.applocks.get(p[0], 0),)]
        raise AssertionError(f"Sin respuesta para {nombre}")

    # --- escrituras -------------------------------------------------------------

    def escribir(self, nombre: str, p: list[Any]) -> None:
        if nombre == "tx_update_nodos":
            obride = p[-1]
            for i in range(0, len(p) - 1, 4):
                ide, res, unimed, tex = p[i:i + 4]
                nodo = self.arbol.get(ide)
                if nodo and nodo["obride"] == obride:
                    nodo.update(res=res, unimed=unimed, tex=tex)
        elif nombre == "tx_insert_obrparpar":
            ancho = len(PARAMETROS_OBRPARPAR)
            for i in range(0, len(p), ancho):
                datos = dict(zip(PARAMETROS_OBRPARPAR, p[i:i + ancho], strict=True))
                if datos["ide"] in self.arbol:
                    raise IntegrityError("clave duplicada en obrparpar")
                self.arbol[datos["ide"]] = {**datos, "formul": ""}
                self.max_obrparpar = max(self.max_obrparpar, datos["ide"])
        elif nombre in ("tx_update_canpre", "tx_update_des", "tx_borrar_med"):
            obride, amb, fas = p[-3:]
            ancho = {"tx_update_canpre": 3, "tx_update_des": 3, "tx_borrar_med": 1}[nombre]
            for i in range(0, len(p) - 3, ancho):
                fila = self.filas.get(p[i])
                if not fila or (fila["obride"], fila["amb"], fila["fas"]) != (obride, amb, fas):
                    continue
                if nombre == "tx_update_canpre":
                    fila.update(can=p[i + 1], pre=p[i + 2])
                elif nombre == "tx_update_des":
                    fila.update(des=p[i + 1], haydes=p[i + 2])
                else:
                    fila.update(med=None, haymed=0)
        elif nombre == "tx_insert_obrparpre":
            ancho = len(PARAMETROS_OBRPARPRE)
            for i in range(0, len(p), ancho):
                datos = dict(zip(PARAMETROS_OBRPARPRE, p[i:i + ancho], strict=True))
                clave = (datos["obride"], datos["paride"], datos["amb"], 0)
                if datos["ide"] in self.filas or any(
                        (f["obride"], f["paride"], f["amb"], f["fas"]) == clave for f in self.filas.values()):
                    raise IntegrityError("clave duplicada en obrparpre")
                self.filas[datos["ide"]] = {**datos, "fas": 0, "haymed": 0, "med": None, "planif": None}
                self.max_obrparpre = max(self.max_obrparpre, datos["ide"])
        elif nombre == "tx_update_compras":
            dncide = p[-1]
            for i in range(0, len(p) - 1, 2):
                linea = self.compras.get(p[i])
                if linea and linea["dncide"] == dncide:
                    linea["can"] = p[i + 1]
        elif nombre == "tx_insert_log":
            if self.colisiones:
                self.colisiones -= 1
                raise IntegrityError("clave duplicada en log")
            assert all(isinstance(v, (int, str)) or v is None for v in p)
            self.log.append(dict(zip(LOG_COLUMNAS, p, strict=True)))
            self.max_log = max(self.max_log, p[0])
        else:
            raise AssertionError(f"Escritura desconocida: {nombre}")


ESCRITURAS = {"tx_update_nodos", "tx_insert_obrparpar", "tx_update_canpre", "tx_update_des", "tx_borrar_med",
              "tx_insert_obrparpre", "tx_update_compras", "tx_insert_log"}


@dataclass
class Ajustes:
    sigrid_domain_write_enabled: bool = False
    sigrid_presupuesto_write_enabled: bool = False
    sql_server_write_username: str | None = None
    sql_server_write_password: str | None = None
    allowed_write_databases: list[str] = field(default_factory=list)
    sigrid_presupuesto_max_nodos: int = 10000
    sigrid_presupuesto_max_filas_commit: int = 2000
    sigrid_presupuesto_segundos: int = 120
    max_allowed_rows: int = 500000
    default_write_timeout_seconds: int = 30
    applock_timeout_ms: int = 10000
    domain_write_max_retries: int = 3


def ajustes_de_escritura(**cambios: Any) -> Ajustes:
    base = Ajustes(
        sigrid_domain_write_enabled=True, sigrid_presupuesto_write_enabled=True,
        sql_server_write_username="usuario", sql_server_write_password="clave-de-prueba",
        allowed_write_databases=[BD],
    )
    for nombre, valor in cambios.items():
        setattr(base, nombre, valor)
    return base


class IntegrityError(Exception):
    """Como `pyodbc.IntegrityError`: el caso de uso la reconoce por su nombre."""


@dataclass
class Repositorio:
    """`SqlRepository` doble. La previa NO puede llamar a nada de escritura."""

    mundo: Mundo = field(default_factory=Mundo)
    lecturas: list[tuple[str, list[Any]]] = field(default_factory=list)
    transaccion: Callable[..., Any] | None = None
    sentencias: list[tuple[str, list[Any]]] = field(default_factory=list)
    transacciones: list[dict[str, Any]] = field(default_factory=list)
    intentos: int = 0
    #: Un cursor por intento, para mirar lo que el caso de uso le pone (`connection.timeout`).
    cursores: list[Any] = field(default_factory=list)
    truncar: bool = False

    def execute_read_query(self, request: Any) -> tuple[list[str], list[tuple[Any, ...]], bool]:
        nombre = nombre_de(request.sql)
        assert nombre is not None and not nombre.startswith("tx_"), f"Lectura desconocida: {request.sql}"
        assert request.database == BD and request.sql.count("?") == len(request.parameters)
        params = list(request.parameters)
        self.lecturas.append((nombre, params))
        return [], self.mundo.responder(nombre, params), self.truncar

    def execute_write_command(self, request: Any) -> list[int]:
        raise AssertionError("sigrid/presupuesto nunca usa sql/write")

    def run_in_write_transaction(
        self, *, database: str, timeout_seconds: int, applock_resources: list[str], applock_timeout_ms: int,
        max_retries: int, work: Callable[[Any], Any],
    ) -> Any:
        """La firma keyword-only del repositorio real: un nombre mal escrito falla."""
        if self.transaccion is None:
            raise AssertionError("La previa no abre transaccion")
        return self.transaccion(database=database, timeout_seconds=timeout_seconds,
                                applock_resources=applock_resources, applock_timeout_ms=applock_timeout_ms,
                                max_retries=max_retries, work=work)

    def nombres(self) -> list[str]:
        return [nombre for nombre, _p in self.lecturas]

    def escritas(self) -> list[str]:
        return [n for n, _p in self.sentencias if n in ESCRITURAS]


class Cursor:
    """Cursor doble: lee del `Mundo` y escribe en el. Graba cada sentencia."""

    def __init__(self, repo: Repositorio) -> None:
        self.repo = repo
        self.connection = type("Conexion", (), {"timeout": None})()
        self._resultado: list[tuple[Any, ...]] = []

    def execute(self, sql: str, *params: Any) -> None:
        mundo, p = self.repo.mundo, list(params)
        assert "DELETE" not in sql.upper() and sql.count("?") == len(p) <= 2099, sql
        nombre = nombre_de(sql) or ""
        assert nombre.startswith("tx_"), f"Sentencia desconocida o de fuera dentro de la transaccion: {sql}"
        self.repo.sentencias.append((nombre, p))
        if nombre in mundo.antes_de:
            mundo.antes_de.pop(nombre)(mundo)
        self._resultado = []
        if nombre in ESCRITURAS:
            mundo.escribir(nombre, p)
        else:
            self._resultado = mundo.responder(nombre, p)

    def fetchall(self) -> list[tuple[Any, ...]]:
        return list(self._resultado)

    def fetchone(self) -> tuple[Any, ...] | None:
        return self._resultado[0] if self._resultado else None


class ErrorDeApplock(ValueError):
    pass


def con_transaccion(repo: Repositorio, applocks_obra_fallan: bool = False) -> Repositorio:
    """Como el repositorio real: applocks de la obra (o su `ValueError`), cursor
    nuevo por intento, ROLLBACK (el `Mundo` vuelve a su copia) ante cualquier
    excepcion y reintento ante `IntegrityError` hasta `max_retries`."""

    def transaccion(
        *, database: str, timeout_seconds: int, applock_resources: list[str], applock_timeout_ms: int,
        max_retries: int, work: Callable[[Any], Any],
    ) -> Any:
        repo.transacciones.append({"database": database, "timeout_seconds": timeout_seconds,
                                   "applock_resources": applock_resources, "applock_timeout_ms": applock_timeout_ms,
                                   "max_retries": max_retries})
        if applocks_obra_fallan:
            recurso = applock_resources[0]
            raise ValueError(f"No se pudo obtener el bloqueo de aplicacion para '{recurso}' (codigo -1).")
        intento = 0
        while True:
            intento += 1
            fuera = ("antes_de", "colisiones")
            copia = copy.deepcopy({k: v for k, v in vars(repo.mundo).items() if k not in fuera})
            repo.intentos += 1
            try:
                cursor = Cursor(repo)
                repo.cursores.append(cursor)
                return work(cursor)
            except Exception as exc:
                for clave_, valor in copia.items():
                    setattr(repo.mundo, clave_, valor)
                if isinstance(exc, IntegrityError) and intento <= max_retries:
                    continue
                raise

    repo.transaccion = transaccion
    return repo


def peticion(**cambios: Any) -> dict[str, Any]:
    datos: dict[str, Any] = {"database": BD, "usu": "prueba", "empresa": 1, "cod_obra": COD_OBRA, "ambito": 7,
                             "fase": 0, "referencia_externa": "PRE-180501-0001"}
    datos.update(cambios)
    return datos


#: Ejemplo A de design §7 (VENTA): capitulo `15` bajo `CD` y dos partidas.
NODOS_A: list[dict[str, Any]] = [
    {"ref": "c15", "codigo": "15", "tipo": "capitulo", "resumen": "Capítulo de prueba", "padre_codigo": "CD"},
    {"codigo": "15.01", "tipo": "partida", "resumen": "Partida A", "unidad": "m2", "padre_ref": "c15",
     "medicion": 30, "precio": 5},
    {"codigo": "15.02", "tipo": "partida", "resumen": "Partida B", "unidad": "ud", "padre_ref": "c15", "medicion": 2,
     "descomposicion": [
         {"codigo": "MT01", "resumen": "Material", "unidad": "ud", "precio": 10, "rendimiento": 1, "tipo": 10,
          "codigo_alternativo": "HORM", "texto": "Texto largo\nde dos líneas", "naturaleza": "mat"},
         {"codigo": "MO01", "resumen": "Oficial", "unidad": "h", "precio": 25, "rendimiento": 0.1, "factor": 1.2,
          "tipo": 8},
         {"codigo": "%MA", "resumen": "Medios auxiliares", "rendimiento": 0.02, "tipo": 13}]},
]
