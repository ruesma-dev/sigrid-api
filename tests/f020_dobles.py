# tests/f020_dobles.py
"""
F-020 · dobles y ERP de mentira de `sigrid/comparativo`. No es un fichero de
tests: lo importan `test_f020_use_case.py`, `test_f020_transaccion.py` y
`test_f020_route.py`.

Sin red y sin base de datos. El repositorio doble reconoce cada sentencia por su
SQL EXACTO (el de `ComparativoStatements`; las listas `IN (?, ...)` se
normalizan): una sentencia desconocida hace fallar el test. Las respuestas salen
de `Mundo`, un ERP diminuto en memoria que se retoca test a test.

Datos sinteticos: ni CIF, ni obras, ni proveedores, ni identificadores reales.
"""
from __future__ import annotations

import copy
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from application.use_cases.comparativo_statements import ComparativoStatements

BD = "ruesma"
#: 09:00 UTC del 26 de noviembre de 2026 = 10:00 en Madrid (CET).
AHORA = datetime(2026, 11, 26, 9, 0, 0, tzinfo=timezone.utc)
HOY = 20261126

_S = ComparativoStatements(database=BD)
_IN = re.compile(r"IN \(\?(?:, \?)*\)")


def normalizar(sql: str) -> str:
    return _IN.sub("IN (?)", sql)


def aridad(sql: str) -> int:
    """Columnas que devuelve un `SELECT` (comas de primer nivel antes del `FROM`):
    el doble contesta EXACTAMENTE esas, para que un indice de mas en el caso de
    uso rompa aqui y no en produccion (CR1.1)."""
    cuerpo = sql.split(" FROM ", 1)[0].removeprefix("SELECT ").removeprefix("DISTINCT ")
    cuerpo = cuerpo.removeprefix("TOP (1) ")
    nivel, columnas = 0, 1
    for caracter in cuerpo:
        nivel += caracter == "("
        nivel -= caracter == ")"
        columnas += caracter == "," and nivel == 0
    return columnas


def _con_aridad(sql: str, filas: list[tuple[Any, ...]]) -> list[tuple[Any, ...]]:
    esperadas = aridad(sql)
    for fila in filas:
        assert len(fila) == esperadas, f"El doble devuelve {len(fila)} columnas y la SQL pide {esperadas}: {sql}"
    return filas


def _c(texto: Any) -> str:
    return str(texto or "").strip().casefold()


#: SQL exacto (IN normalizado) -> nombre corto. Las de dentro llevan `tx_`.
NOMBRES: dict[str, str] = {
    normalizar(sql): nombre
    for sql, nombre in (
        (_S.usuario("x")[0], "usuario"), (_S.ute()[0], "ute"), (_S.obra(1, "x")[0], "obra"),
        (_S.serie(1)[0], "serie"), (_S.actividad("x")[0], "actividad"),
        (_S.tipo_contrato("x")[0], "tipo_contrato"), (_S.empleados(1, ["x"])[0], "empleados"),
        (_S.necesidades([1])[0], "necesidades"), (_S.en_otro_comparativo([1])[0], "en_otro"),
        (_S.naturalezas_de_ficha([1])[0], "naturalezas_de_ficha"), (_S.cuentas(1, ["x"])[0], "cuentas"),
        (_S.entes([1])[0], "entes"), (_S.proveedores([1])[0], "proveedores"),
        (_S.referencias([1])[0], "referencias"), (_S.formas_pago(["x"])[0], "formas_pago"),
        (_S.ivas(1, ["x"])[0], "ivas"), (_S.estados()[0], "estados"),
        (_S.idempotencia(1, "x")[0], "idempotencia"),
        (_S.comparativo_existente(1)[0], "comparativo_existente"),
        (_S.lineas_existentes(1)[0], "lineas_existentes"),
        (_S.ofertas_existentes(1)[0], "ofertas_existentes"),
        (_S.max_cod(emp=1, tip=46, prefijo="x", bloquear=False)[0], "max_cod"),
        (_S.max_cod(emp=1, tip=46, prefijo="x", bloquear=True)[0], "tx_max_cod"),
        *((_S.max_ide(t)[0], f"tx_ide_{t}") for t in ("con", "comlin", "comprv", "dcopro", "rac", "log")),
        (_S.relectura_con(1, 2)[0], "tx_releer_con"), (_S.relectura_com(1)[0], "tx_releer_com"),
        (_S.contar_por_comide("comlin", 1)[0], "tx_contar_comlin"),
        (_S.contar_por_comide("comprv", 1)[0], "tx_contar_comprv"),
        (_S.relectura_dco(1)[0], "tx_releer_dco"), (_S.contar_dcopro(1, [1])[0], "tx_contar_dcopro"),
        (_S.contar_rango("rac", 1, 2)[0], "tx_contar_rac"), (_S.contar_rango("log", 1, 2)[0], "tx_contar_log"),
    )
}

NECESIDAD_BASE: dict[str, Any] = {
    "dncide": 900, "obride": 4040, "dnc_cod": "0730.0", "proide": 300, "pro_cod": "SM9999", "paride": 355,
    "nivpad": 0, "adjctride": 0, "cenide": 80, "caaide": 191, "unimed": "M3", "res": "Necesidad",
    "tex": None, "cod2": "D01", "prepma": 1.5,
}


def necesidad(ide: int, **cambios: Any) -> dict[str, Any]:
    return {"ide": ide, **NECESIDAD_BASE, **cambios}


@dataclass
class Mundo:
    usuarios: set[str] = field(default_factory=lambda: {"prueba"})
    empstr: list[str | None] = field(default_factory=lambda: ["", None, "25,27", "31"])
    #: (emp, cod) -> (ide, cenide, almide)
    obras: dict[tuple[int, str], tuple[int, int, int]] = field(
        default_factory=lambda: {(1, "0730"): (4040, 80, 70)})
    #: ide -> (ide, tip, emp, cod, estini)
    series: dict[int, tuple[Any, ...]] = field(default_factory=lambda: {
        5: (5, 46, 0, "<OBR>", 0), 6: (6, 46, 0, "COM<AÑO2>/", 0), 7: (7, 46, 1, "COMINST<AÑO2>/", 100),
        8: (8, 46, 2, "<OBR>", 0), 9: (9, 12, 0, "OC<AÑO2>/", 0), 10: (10, 46, 0, "RARA", 0),
    })
    conest: list[tuple[int, int]] = field(default_factory=lambda: [
        (46, 1), (46, 2), (46, 5), (46, 100), (12, 1), (12, 2), (12, 3), (12, 5), (12, 6)])
    actividades: list[tuple[Any, ...]] = field(default_factory=lambda: [(50, "SM99", 0), (51, "XX99", 20250101)])
    tipos_contrato: list[tuple[Any, ...]] = field(default_factory=lambda: [(60, "SM")])
    #: (ide, emp, cod, fecbaj) de los `con` 43
    empleados: list[tuple[Any, ...]] = field(default_factory=lambda: [
        (10, 1, "E1", 0), (20, 1, "E2", 0), (30, 1, "BAJA", 20250101)])
    necesidades: dict[int, dict[str, Any]] = field(default_factory=lambda: {
        11: necesidad(11), 12: necesidad(12)})
    en_comlin: set[int] = field(default_factory=set)
    #: proide -> (p.ide, p.natide, n.cod, n.numemp, n.fecbaj, n.caagascod, n.cuacomcod)
    fichas_pro: dict[int, tuple[Any, ...]] = field(default_factory=lambda: {
        300: (300, 50, "SM99", 0, 0, "MOD.SM", "6000000000")})
    #: (ide, emp, cod) de `cua`
    cuentas: list[tuple[Any, ...]] = field(default_factory=lambda: [(600, 1, "6000000000")])
    #: ide -> (ide, tip, emp, fecbaj, cod, res)
    entes: dict[int, tuple[Any, ...]] = field(default_factory=lambda: {
        700: (700, 40, 1, 0, "R0001", "Objetivo de la obra"), 500: (500, 5, 1, 0, "P0500", "Proveedor 1"),
        701: (701, 40, 0, 0, "R0002", "Invitado"), 702: (702, 40, 2, 0, "R0003", "Otra"),
        704: (704, 40, 1, 0, "R0004", "OFICINA TECNICA")})
    prv: dict[int, tuple[Any, ...]] = field(default_factory=lambda: {
        500: (500, "PROVEEDOR UNO", "B00000000", "01", "ES", 4001, 0, 1111, 2222, "33", "4444", "ES11", 1,
              "Calle Uno")})
    ref: dict[int, tuple[Any, ...]] = field(default_factory=lambda: {
        700: (700, "OBJETIVO", "", None, "ES"), 701: (701, "INVITADO", "B00000001", "", "ES"),
        702: (702, "OTRA EMPRESA", "", "", "ES"), 704: (704, "  ", "", "", "ES")})
    formas_pago: list[tuple[Any, ...]] = field(default_factory=lambda: [(23, "P120", "Pagare 120", "120", 7)])
    #: (ide, emp, cod, tasa)
    ivas: list[tuple[Any, ...]] = field(default_factory=lambda: [
        (777740, 1, "I21", 0.21), (887908, 1, "I21RCC", 0.21)])
    #: (tip, prefijo) -> MAX del sufijo
    maximos: dict[tuple[int, str], int | None] = field(default_factory=lambda: {
        (46, "0730.0_"): 4, (12, "OC26/"): 8646})
    siguiente_ide: dict[str, int] = field(default_factory=lambda: {
        "con": 9000, "comlin": 5000, "comprv": 3000, "dcopro": 7000, "rac": 100, "log": 60000})
    #: comparativos ya dados de alta: comide -> {cod, res, obride, dncide, lineas, ofertas[(ide, cod, est, entide)], synckey, emp}
    existentes: dict[int, dict[str, Any]] = field(default_factory=dict)
    insertadas: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    #: nombre de sentencia -> funcion que retoca el mundo ANTES de contestarla
    antes_de: dict[str, Callable[[Mundo], None]] = field(default_factory=dict)
    colisiones: int = 0

    def responder(self, nombre: str, p: list[Any]) -> list[tuple[Any, ...]]:
        return getattr(self, f"_r_{nombre.removeprefix('tx_')}")(p)

    def _r_usuario(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return [(p[0],)] if p[0] in self.usuarios else []

    def _r_ute(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return [(i, e) for i, e in enumerate(self.empstr) if (e or "") != ""]

    def _r_obra(self, p: list[Any]) -> list[tuple[Any, ...]]:
        obra = self.obras.get((p[1], p[2]))
        return [obra] if obra and p[0] == 42 and p[3] == 0 else []

    def _r_serie(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return [self.series[p[0]]] if p[0] in self.series else []

    def _r_actividad(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return [a for a in self.actividades if a[1] == p[0]]

    def _r_tipo_contrato(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return [t for t in self.tipos_contrato if t[1] == p[0]]

    def _r_empleados(self, p: list[Any]) -> list[tuple[Any, ...]]:
        cods = {_c(c) for c in p[3:]}
        return [(e[0], e[2]) for e in self.empleados if e[1] == p[1] and e[3] == p[2] and _c(e[2]) in cods]

    def _r_necesidades(self, p: list[Any]) -> list[tuple[Any, ...]]:
        from application.use_cases.comparativo_statements import NECESIDAD

        return [tuple(self.necesidades[i][c] for c in NECESIDAD) for i in p[1:] if i in self.necesidades]

    def _r_en_otro(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return [(i,) for i in p if i in self.en_comlin]

    def _r_naturalezas_de_ficha(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return [self.fichas_pro[i] for i in p if i in self.fichas_pro]

    def _r_cuentas(self, p: list[Any]) -> list[tuple[Any, ...]]:
        cods = {_c(c) for c in p[1:]}
        return [(c[0], c[2]) for c in self.cuentas if c[1] == p[0] and _c(c[2]) in cods]

    def _r_entes(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return [self.entes[i] for i in p if i in self.entes]

    def _r_proveedores(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return [self.prv[i] for i in p if i in self.prv]

    def _r_referencias(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return [self.ref[i] for i in p if i in self.ref]

    def _r_formas_pago(self, p: list[Any]) -> list[tuple[Any, ...]]:
        cods = {_c(c) for c in p}
        return [f for f in self.formas_pago if _c(f[1]) in cods]

    def _r_ivas(self, p: list[Any]) -> list[tuple[Any, ...]]:
        cods = {_c(c) for c in p[2:]}
        return [(i[0], i[2], i[3]) for i in self.ivas if p[0] == 23 and i[1] == p[1] and _c(i[2]) in cods]

    def _r_estados(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return [e for e in self.conest if e[0] in p]

    def _r_idempotencia(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return [(comide,) for comide, c in self.existentes.items() if c["emp"] == p[0] and c["synckey"] == p[2]][:1]

    def _r_comparativo_existente(self, p: list[Any]) -> list[tuple[Any, ...]]:
        c = self.existentes.get(p[0])
        return [(p[0], c["cod"], c["res"], c["obride"], c["dncide"])] if c and not c.get("sin_com") else []

    def _r_lineas_existentes(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return [(n,) for n in self.existentes[p[0]]["lineas"]]

    def _r_ofertas_existentes(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return list(self.existentes[p[0]]["ofertas"])

    def _r_max_cod(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return [(self.maximos.get((p[2], p[0])),)]

    # --- solo dentro de la transaccion --------------------------------------------

    def _filas(self, tabla: str) -> list[dict[str, Any]]:
        return self.insertadas.get(tabla, [])

    def _r_ide_con(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return self._ide("con")

    def _ide(self, tabla: str) -> list[tuple[Any, ...]]:
        ides = [f["ide"] for f in self._filas(tabla)]
        return [(max([self.siguiente_ide[tabla] - 1, *ides]) + 1,)]

    def _r_releer_con(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return [(f["ide"], f["tip"], f["cod"], f["est"]) for f in self._filas("con") if p[0] <= f["ide"] <= p[1]]

    def _r_releer_com(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return [(sum(1 for f in self._filas("com") if f["ide"] == p[0]),)]

    def _r_contar_comlin(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return [(sum(1 for f in self._filas("comlin") if f["comide"] == p[0]),)]

    def _r_contar_comprv(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return [(sum(1 for f in self._filas("comprv") if f["comide"] == p[0]),)]

    def _r_releer_dco(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return [(f["ide"], f["synckey"], f["impbru"], f["totbas"], f["totiva"], f["totdoc"])
                for f in self._filas("dco") if f["comide"] == p[0]]

    def _r_contar_dcopro(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return [(sum(1 for f in self._filas("dcopro")
                     if f["comide"] == p[0] and f["comlinide"] > p[1] and f["docide"] in p[2:]),)]

    def _r_contar_rac(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return [(sum(1 for f in self._filas("rac") if p[0] <= f["ide"] <= p[1]),)]

    def _r_contar_log(self, p: list[Any]) -> list[tuple[Any, ...]]:
        return [(sum(1 for f in self._filas("log") if p[0] <= f["ide"] <= p[1]),)]


for _t in ("comlin", "comprv", "dcopro", "rac", "log"):
    setattr(Mundo, f"_r_ide_{_t}", lambda self, p, _t=_t: self._ide(_t))


@dataclass
class AjustesComparativo:
    """Los `Settings` que lee el caso de uso, abiertos para la previa."""

    sigrid_domain_write_enabled: bool = False
    sigrid_comparativo_write_enabled: bool = False
    sql_server_write_username: str | None = None
    sql_server_write_password: str | None = None
    allowed_write_databases: list[str] = field(default_factory=list)
    sigrid_comparativo_prefijos_referencia: list[str] = field(default_factory=lambda: ["CMP-"])
    sigrid_comparativo_max_lineas: int = 400
    sigrid_comparativo_max_ofertas: int = 20
    sigrid_comparativo_max_lineas_oferta: int = 1200
    max_allowed_rows: int = 5000
    default_write_timeout_seconds: int = 30
    applock_timeout_ms: int = 10000
    domain_write_max_retries: int = 3


def ajustes_de_escritura(**cambios: Any) -> AjustesComparativo:
    base = AjustesComparativo(
        sigrid_domain_write_enabled=True, sigrid_comparativo_write_enabled=True,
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
    peeks: list[str] = field(default_factory=list)
    transaccion: Callable[..., Any] | None = None
    sentencias: list[tuple[str, list[Any]]] = field(default_factory=list)
    transacciones: list[dict[str, Any]] = field(default_factory=list)
    intentos: int = 0

    def execute_read_query(self, request: Any) -> tuple[list[str], list[tuple[Any, ...]], bool]:
        sql = normalizar(request.sql)
        nombre = NOMBRES.get(sql)
        assert nombre is not None and not nombre.startswith("tx_"), f"Lectura desconocida: {request.sql}"
        assert request.database == BD
        params = list(request.parameters)
        self.lecturas.append((nombre, params))
        return [], _con_aridad(request.sql, self.mundo.responder(nombre, params)), False

    def peek_next_ide(self, *, database: str, table: str) -> int:
        self.peeks.append(table)
        return self.mundo.siguiente_ide[table]

    def execute_write_command(self, request: Any) -> list[int]:
        raise AssertionError("sigrid/comparativo nunca usa sql/write")

    def run_in_write_transaction(self, **kwargs: Any) -> Any:
        if self.transaccion is None:
            raise AssertionError("La previa no abre transaccion")
        return self.transaccion(**kwargs)

    def nombres(self) -> list[str]:
        return [nombre for nombre, _p in self.lecturas]


class IntegrityError(Exception):
    """Como `pyodbc.IntegrityError`: el caso de uso la reconoce por su nombre."""


_INSERT = re.compile(r"^INSERT INTO dbo\.(\w+) \(([^)]*)\) VALUES ")


_REPETIDAS_DENTRO = frozenset({"idempotencia", "comparativo_existente", "lineas_existentes", "ofertas_existentes"})


class Cursor:
    """Cursor doble: lee del `Mundo` e inserta en el. Graba cada sentencia."""

    def __init__(self, repo: Repositorio) -> None:
        self.repo = repo
        self.connection = type("Conexion", (), {"timeout": None})()
        self._resultado: list[tuple[Any, ...]] = []

    def execute(self, sql: str, *params: Any) -> None:
        mundo, p = self.repo.mundo, list(params)
        assert not re.search(r"\b(UPDATE|DELETE)\b", sql), sql
        insert = _INSERT.match(sql)
        nombre = f"insertar_{insert.group(1)}" if insert else NOMBRES.get(normalizar(sql), "")
        assert nombre, f"Sentencia desconocida dentro de la transaccion: {sql}"
        # Dentro solo valen las `tx_` y las de la idempotencia, que se repiten tal cual
        # (EC1 = LC13 y LC13A-LC13C). Un `max_cod` sin UPDLOCK, HOLDLOCK dentro es un error (T15).
        if not insert and not nombre.startswith("tx_"):
            assert nombre in _REPETIDAS_DENTRO, f"Lectura de fuera dentro de la transaccion: {sql}"
            nombre = f"tx_{nombre}"
        self.repo.sentencias.append((nombre, p))
        if nombre in mundo.antes_de:
            mundo.antes_de.pop(nombre)(mundo)
        if insert:
            tabla, columnas = insert.group(1), insert.group(2).split(", ")
            assert len(p) % len(columnas) == 0 and len(p) <= 2099 and "?" not in p
            assert sql.count("?") == len(p)
            if tabla == "con" and mundo.colisiones:
                mundo.colisiones -= 1
                raise IntegrityError("clave duplicada en con")
            for i in range(0, len(p), len(columnas)):
                mundo.insertadas.setdefault(tabla, []).append(dict(zip(columnas, p[i:i + len(columnas)])))
            self._resultado = []
        else:
            self._resultado = _con_aridad(sql, mundo.responder(nombre, p))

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
            copia = copy.deepcopy({k: v for k, v in vars(repo.mundo).items() if k not in ("antes_de", "colisiones")})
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


def oferta(**cambios: Any) -> dict[str, Any]:
    datos: dict[str, Any] = {
        "ente": 700, "forma_pago": "P120", "estado": 1, "fecha": HOY, "resumen": "Oferta uno",
        "totales": {"importe_bruto": 30.0, "base": 30.0, "cuota_iva": 6.3, "total": 36.3},
        "precios": [
            {"necesidad": 12, "precio": 10.0, "importe": 10.0, "iva": "I21", "cuota_iva": 2.1},
            {"necesidad": 11, "precio": 10.0, "importe": 20.0, "iva": "I21", "cuota_iva": 4.2},
        ],
    }
    datos.update(cambios)
    return datos


def peticion(**cambios: Any) -> dict[str, Any]:
    datos: dict[str, Any] = {
        "database": BD, "usu": "prueba", "referencia_externa": "CMP-0001", "empresa": 1,
        "cod_obra": "0730", "serie": 5, "estado": 1, "fecha": HOY, "resumen": "Hormigones",
        "actividad": "SM99", "empleado": "E1",
        "lineas": [{"necesidad": 11, "cantidad": 2.0, "precio_referencia": 9.5},
                   {"necesidad": 12, "cantidad": 1.0, "precio_referencia": 9.0}],
        "ofertas": [oferta(), oferta(ente=500, resumen="Oferta dos", empleado="E2")],
    }
    datos.update(cambios)
    return datos
