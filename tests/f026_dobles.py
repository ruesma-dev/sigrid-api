# tests/f026_dobles.py
"""
F-026 · dobles y ERP de mentira de `sigrid/planificacion`. No es un fichero de
tests: lo importan `test_f026_use_case.py`, `test_f026_transaccion.py` y
`test_f026_route.py`.

Sin red y sin base de datos. El repositorio doble reconoce cada sentencia por su
SQL EXACTO (el de `PlanificacionStatements`; el `VALUES` de EP4 se normaliza):
una sentencia desconocida hace fallar el test. Las respuestas salen de `Mundo`,
un ERP diminuto en memoria que se retoca test a test.

El mundo por defecto es el de los ejemplos de design §7 (OBRA PRUEBA 5, COSTE:
`plafec` 20260401, N 9 = abril a diciembre de 2026), con identificadores
sinteticos: P = `0|0|0.5|1|0|0|0|0|0`, Q = `1`, y el capitulo 12 con
X = `0|0|0|0|0.3|0.6|1|0|0`, Y = `0|0|0|0|0|0|0.5|1|0` y Z sin fila en el ambito.
"""
from __future__ import annotations

import copy
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from application.use_cases.planificacion_statements import (
    LOG_COLUMNAS,
    PlanificacionStatements,
)

BD = "ruesma"
OBRIDE = 1263034
COD_OBRA = "180501"
#: 09:00 UTC del 9 de diciembre de 2026 = 10:00 en Madrid (CET).
AHORA = datetime(2026, 12, 9, 9, 0, 0, tzinfo=timezone.utc)

_S = PlanificacionStatements(database=BD)
_VALUES = re.compile(r"VALUES \(\?, \?\)(?:, \(\?, \?\))*")

# Ides sinteticos del arbol (`obrparpar`) y de las filas (`obrparpre`).
CAP_11, CAP_12 = 40, 50
P, Q, X, Y, Z, W = 101, 102, 103, 104, 105, 106
FILA = {P: 201, Q: 202, X: 203, Y: 204, W: 206, CAP_11: 240}
CADENAS = {
    P: "0|0|0.5|1|0|0|0|0|0", Q: "1", X: "0|0|0|0|0.3|0.6|1|0|0", Y: "0|0|0|0|0|0|0.5|1|0", W: None,
    CAP_11: "0|0|0.5|1",
}


def normalizar(sql: str) -> str:
    return _VALUES.sub("VALUES (?, ?)", sql)


def aridad(sql: str) -> int:
    """Columnas que devuelve un `SELECT`: el doble contesta EXACTAMENTE esas."""
    cuerpo = sql.split(" FROM ", 1)[0].removeprefix("SELECT ").removeprefix("TOP (1) ")
    nivel, columnas = 0, 1
    for caracter in cuerpo:
        nivel += caracter == "("
        nivel -= caracter == ")"
        columnas += caracter == "," and nivel == 0
    return columnas


def _con_aridad(sql: str, filas: list[tuple[Any, ...]]) -> list[tuple[Any, ...]]:
    for fila in filas:
        assert len(fila) == aridad(sql), f"El doble devuelve {len(fila)} columnas: {sql}"
    return filas


NOMBRES: dict[str, str] = {
    normalizar(sql): nombre
    for sql, nombre in (
        (_S.usuario("x")[0], "usuario"), (_S.obra(1, "x")[0], "obra"), (_S.fase(1, 3)[0], "fase"),
        (_S.arbol(1)[0], "arbol"), (_S.filas(1, 3)[0], "filas"),
        (_S.cabecera_bloqueada(1, 3)[0], "tx_cabecera"), (_S.filas_bloqueadas(1, 3)[0], "tx_filas"),
        (_S.actualizar_cabecera(ide=1, plafec=1, planif=1, plafec_antes=1, planif_antes=1)[0],
         "tx_update_cabecera"),
        (_S.actualizar_planif(1), "tx_update_planif"), (_S.max_log()[0], "tx_max_log"),
        (_S.EP6_LOG, "tx_insert_log"), (_S.releer_cabecera(1)[0], "tx_releer_cabecera"),
        (_S.releer_filas(1, 3)[0], "tx_releer_filas"), (_S.releer_log(1)[0], "tx_releer_log"),
    )
}


def _arbol() -> list[tuple[Any, ...]]:
    return [
        (CAP_11, 0, 0, "11"), (P, CAP_11, 1, "11.01"), (Q, CAP_11, 1, "11.02"), (W, CAP_11, 1, "11.03"),
        (CAP_12, 0, 0, "12"), (X, CAP_12, 1, "12.01"), (Y, CAP_12, 1, "12.02"), (Z, CAP_12, 1, "12.03"),
    ]


def _filas() -> dict[int, list[Any]]:
    """`obrparpre.ide` -> [ide, paride, can, pre, planif] del COSTE (ambito 3)."""
    can_pre = {P: (2.0, 500.0), Q: (1.0, 1000.0), X: (3.0, 10.0), Y: (1.0, 0.0), W: (1.0, 1.0), CAP_11: (1.0, 1.0)}
    return {FILA[par]: [FILA[par], par, *can_pre[par], CADENAS[par]] for par in FILA}


@dataclass
class Mundo:
    usuarios: set[str] = field(default_factory=lambda: {"prueba"})
    #: (emp, cod) -> [(ide, cod, res, blofaspla, decp, deci)]
    obras: dict[tuple[int, str], list[tuple[Any, ...]]] = field(
        default_factory=lambda: {(1, COD_OBRA): [(OBRIDE, COD_OBRA, "OBRA PRUEBA 5", 0, 2, 2)]})
    #: (obride, amb) -> [[ide, act, est, plafec, planif]]
    fases: dict[tuple[int, int], list[list[Any]]] = field(default_factory=lambda: {
        (OBRIDE, 3): [[77, 1, 0, 20260401, 9]], (OBRIDE, 7): [[78, 1, 0, 0, 0]]})
    blofaspla: int = 0
    arbol: list[tuple[Any, ...]] = field(default_factory=_arbol)
    #: (obride, amb) -> {ide de obrparpre: [ide, paride, can, pre, planif]}
    filas: dict[tuple[int, int], dict[int, list[Any]]] = field(default_factory=lambda: {
        (OBRIDE, 3): _filas(), (OBRIDE, 7): {}})
    log: list[dict[str, Any]] = field(default_factory=list)
    max_log: int = 60000
    #: nombre de sentencia -> funcion que retoca el mundo ANTES de contestarla
    antes_de: dict[str, Callable[[Mundo], None]] = field(default_factory=dict)
    #: nombre de sentencia -> funcion que retoca el mundo DESPUES de ejecutarla
    despues_de: dict[str, Callable[[Mundo], None]] = field(default_factory=dict)
    colisiones: int = 0

    def responder(self, nombre: str, p: list[Any]) -> list[tuple[Any, ...]]:
        return getattr(self, f"_r_{nombre.removeprefix('tx_')}")(p)

    def _r_usuario(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return [(p[0],)] if p[0] in self.usuarios else []

    def _r_obra(self, p: list[Any]) -> list[tuple[Any, ...]]:
        assert p[0] == 42 and p[3] == 0
        return list(self.obras.get((p[1], p[2]), []))

    def _r_fase(self, p: list[Any]) -> list[tuple[Any, ...]]:
        assert p[2] == 0
        return [tuple(f) for f in self.fases.get((p[0], p[1]), [])]

    def _r_arbol(self, p: list[Any]) -> list[tuple[Any, ...]]:
        assert p == [OBRIDE]
        return list(self.arbol)

    def _r_filas(self, p: list[Any]) -> list[tuple[Any, ...]]:
        assert p[2] == 0
        return [tuple(f) for f in self.filas.get((p[0], p[1]), {}).values()]

    def _r_cabecera(self, p: list[Any]) -> list[tuple[Any, ...]]:
        assert p[2] == 0
        return [(self.blofaspla, *f) for f in self.fases.get((p[0], p[1]), [])]

    def _r_max_log(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return [(self.max_log + 1,)]

    def _r_releer_cabecera(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return [(f[3], f[4]) for filas in self.fases.values() for f in filas if f[0] == p[0]]

    def _r_releer_filas(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return [(f[0], f[4]) for f in self.filas.get((p[0], p[1]), {}).values()]

    def _r_releer_log(self, p: list[Any]) -> list[tuple[Any, ...]]:
        columnas = ("ide", "emp", "ori", "ope", "fec", "hor", "usu", "tab", "tip", "cod", "est", "tex")
        return [tuple(fila[c] for c in columnas) for fila in self.log if fila["ide"] == p[0]]

    def cadena(self, paride: int, amb: int = 3) -> str | None:
        return next(f[4] for f in self.filas[(OBRIDE, amb)].values() if f[1] == paride)

    def poner(self, paride: int, texto: str | None, amb: int = 3) -> None:
        next(f for f in self.filas[(OBRIDE, amb)].values() if f[1] == paride)[4] = texto


@dataclass
class Ajustes:
    sigrid_domain_write_enabled: bool = False
    sigrid_planificacion_write_enabled: bool = False
    sql_server_write_username: str | None = None
    sql_server_write_password: str | None = None
    allowed_write_databases: list[str] = field(default_factory=list)
    sigrid_planificacion_max_partidas: int = 8000
    max_allowed_rows: int = 5000
    default_write_timeout_seconds: int = 30
    applock_timeout_ms: int = 10000
    domain_write_max_retries: int = 3


def ajustes_de_escritura(**cambios: Any) -> Ajustes:
    base = Ajustes(
        sigrid_domain_write_enabled=True, sigrid_planificacion_write_enabled=True,
        sql_server_write_username="usuario", sql_server_write_password="clave-de-prueba",
        allowed_write_databases=[BD],
    )
    for nombre, valor in cambios.items():
        setattr(base, nombre, valor)
    return base


@dataclass
class Repositorio:
    """`SqlRepository` doble. La previa NO puede llamar a nada de escritura."""

    mundo: Mundo = field(default_factory=Mundo)
    lecturas: list[tuple[str, list[Any]]] = field(default_factory=list)
    transaccion: Callable[..., Any] | None = None
    sentencias: list[tuple[str, list[Any]]] = field(default_factory=list)
    transacciones: list[dict[str, Any]] = field(default_factory=list)
    intentos: int = 0
    truncar: bool = False

    def execute_read_query(self, request: Any) -> tuple[list[str], list[tuple[Any, ...]], bool]:
        nombre = NOMBRES.get(normalizar(request.sql))
        assert nombre is not None and not nombre.startswith("tx_"), f"Lectura desconocida: {request.sql}"
        assert request.database == BD and request.sql.count("?") == len(request.parameters)
        params = list(request.parameters)
        self.lecturas.append((nombre, params))
        return [], _con_aridad(request.sql, self.mundo.responder(nombre, params)), self.truncar

    def execute_write_command(self, request: Any) -> list[int]:
        raise AssertionError("sigrid/planificacion nunca usa sql/write")

    def run_in_write_transaction(self, **kwargs: Any) -> Any:
        if self.transaccion is None:
            raise AssertionError("La previa no abre transaccion")
        return self.transaccion(**kwargs)

    def nombres(self) -> list[str]:
        return [nombre for nombre, _p in self.lecturas]

    def escritas(self) -> list[str]:
        return [n for n, _p in self.sentencias if n in ("tx_update_cabecera", "tx_update_planif", "tx_insert_log")]


class IntegrityError(Exception):
    """Como `pyodbc.IntegrityError`: el caso de uso la reconoce por su nombre."""


class Cursor:
    """Cursor doble: lee del `Mundo` y escribe en el. Graba cada sentencia."""

    def __init__(self, repo: Repositorio) -> None:
        self.repo = repo
        self.connection = type("Conexion", (), {"timeout": None})()
        self._resultado: list[tuple[Any, ...]] = []

    def execute(self, sql: str, *params: Any) -> None:
        mundo, p = self.repo.mundo, list(params)
        assert "DELETE" not in sql and sql.count("?") == len(p) <= 2099, sql
        nombre = NOMBRES.get(normalizar(sql), "")
        assert nombre.startswith("tx_"), f"Sentencia desconocida o de fuera dentro de la transaccion: {sql}"
        self.repo.sentencias.append((nombre, p))
        if nombre in mundo.antes_de:
            mundo.antes_de.pop(nombre)(mundo)
        self._resultado = []
        if nombre == "tx_update_cabecera":
            plafec, planif, ide, plafec_antes, planif_antes = p
            for filas in mundo.fases.values():
                for f in filas:
                    if f[0] == ide and (f[3], f[4]) == (plafec_antes, planif_antes):
                        f[3], f[4] = plafec, planif
        elif nombre == "tx_update_planif":
            obride, amb, fas = p[-3:]
            assert fas == 0
            filas = mundo.filas[(obride, amb)]
            for i in range(0, len(p) - 3, 2):
                if p[i] in filas:
                    filas[p[i]][4] = p[i + 1]
        elif nombre == "tx_insert_log":
            if mundo.colisiones:
                mundo.colisiones -= 1
                raise IntegrityError("clave duplicada en log")
            assert all(isinstance(v, (int, str)) or v is None for v in p)
            mundo.log.append(dict(zip(LOG_COLUMNAS, p)))
            mundo.max_log = max(mundo.max_log, p[0])
        else:
            self._resultado = _con_aridad(sql, mundo.responder(nombre, p))
        if nombre in mundo.despues_de:
            mundo.despues_de.pop(nombre)(mundo)

    def fetchall(self) -> list[tuple[Any, ...]]:
        return list(self._resultado)

    def fetchone(self) -> tuple[Any, ...] | None:
        return self._resultado[0] if self._resultado else None


def con_transaccion(repo: Repositorio) -> Repositorio:
    """Como el repositorio real: cursor nuevo por intento, ROLLBACK (el `Mundo`
    vuelve a su copia) ante cualquier excepcion y reintento ante
    `IntegrityError` hasta `max_retries`."""

    def transaccion(**kwargs: Any) -> Any:
        repo.transacciones.append({k: v for k, v in kwargs.items() if k != "work"})
        intento = 0
        while True:
            intento += 1
            fuera = ("antes_de", "despues_de", "colisiones")
            copia = copy.deepcopy({k: v for k, v in vars(repo.mundo).items() if k not in fuera})
            repo.intentos += 1
            try:
                return kwargs["work"](Cursor(repo))
            except Exception as exc:
                for clave_, valor in copia.items():
                    setattr(repo.mundo, clave_, valor)
                if isinstance(exc, IntegrityError) and intento <= kwargs["max_retries"]:
                    continue
                raise

    repo.transaccion = transaccion
    return repo


def peticion(**cambios: Any) -> dict[str, Any]:
    datos: dict[str, Any] = {"database": BD, "usu": "prueba", "empresa": 1, "cod_obra": COD_OBRA, "ambito": 3}
    datos.update(cambios)
    return datos
