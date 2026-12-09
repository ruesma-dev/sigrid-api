# application/use_cases/planificacion_statements.py
"""
Sentencias y funciones puras de `POST /api/sigrid/planificacion` (F-026).

Todo lo que no lee ni escribe la base vive aqui: el SQL constante (`LP1`-`LP5`
fuera de la transaccion, `EP1`-`EP7` dentro), solo con marcadores `?` y
validado con `DatabaseReferenceGuard`; la resolucion de partidas, capitulos y
paquetes (R12); el plan de cabecera con sus seis pasos en orden (design §7,
R11-R11g); la conversion a % acumulado (R13-R16); el texto de `planif` (R17);
los avisos (R15, R16, R19); los `UPDATE` por bloques (R23) y la fila del
`log` (R24).

Sigrid guarda en `obrparpre.planif` el % ACUMULADO de cada mes en tanto por
uno, separado por `|`, con la posicion 1 en el mes de `obrfasamb.plafec` y
`obrfasamb.planif` = numero de periodos N (M108, M110, M116).
"""
from __future__ import annotations

import re
from collections import deque
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal, localcontext
from typing import Any

from application.use_cases.concepto_grafico_statements import hora_local_de_madrid
from domain.models.planificacion_models import (
    MesIn,
    PartidaRefIn,
    PlanificacionError,
    PlanificacionRequest,
)
from infrastructure.security.database_reference_guard import DatabaseReferenceGuard

#: R10: la planificacion valorada es la de la fase 0.
FASE = 0
#: R8: la obra es un `con` 42 sin baja.
TIP_OBRA = 42
SIN_BAJA = 0

#: R24: columnas de la fila del `log` (lista blanca, M111).
LOG_COLUMNAS: tuple[str, ...] = (
    "ide", "emp", "ori", "ope", "fec", "hor", "usu", "tab", "tip", "cod", "res", "tex", "est", "err",
)

# --------------------------------------------------------------------------- #
# T3 · SQL (design §8). Solo marcadores `?`. LP* antes de la transaccion; EP*
# dentro, con UPDLOCK, HOLDLOCK en las relecturas que deciden. Ningun DELETE;
# el unico INSERT es el del `log`.
# --------------------------------------------------------------------------- #


class PlanificacionStatements:
    """El SQL de `sigrid/planificacion`: cada metodo devuelve `(sql, params)`."""

    LP1_USUARIO = "SELECT TOP (1) cod FROM dbo.usu WHERE cod = ?"
    LP2_OBRA = (
        "SELECT c.ide, c.cod, c.res, o.blofaspla, o.decp, o.deci FROM dbo.con c JOIN dbo.obr o ON o.ide = c.ide "
        "WHERE c.tip = ? AND c.emp = ? AND c.cod = ? AND c.fecbaj = ?"
    )
    LP3_FASE = "SELECT ide, act, est, plafec, planif FROM dbo.obrfasamb WHERE obride = ? AND amb = ? AND fas = ?"
    LP4_ARBOL = "SELECT ide, padide, tip, cod FROM dbo.obrparpar WHERE obride = ?"
    LP5_FILAS = (
        "SELECT ide, paride, can, pre, CAST(planif AS varchar(max)) FROM dbo.obrparpre "
        "WHERE obride = ? AND amb = ? AND fas = ?"
    )
    EP1_CABECERA = (
        "SELECT o.blofaspla, f.ide, f.act, f.est, f.plafec, f.planif FROM dbo.obr o WITH (UPDLOCK, HOLDLOCK) "
        "JOIN dbo.obrfasamb f WITH (UPDLOCK, HOLDLOCK) ON f.obride = o.ide "
        "WHERE o.ide = ? AND f.amb = ? AND f.fas = ?"
    )
    EP2_FILAS = LP5_FILAS.replace("FROM dbo.obrparpre ", "FROM dbo.obrparpre WITH (UPDLOCK, HOLDLOCK) ")
    EP3_CABECERA = "UPDATE dbo.obrfasamb SET plafec = ?, planif = ? WHERE ide = ? AND plafec = ? AND planif = ?"
    EP4_PLANIF = (
        "UPDATE pp SET planif = CAST(v.t AS varchar(max)) FROM dbo.obrparpre pp "
        "JOIN (VALUES {valores}) AS v(ide, t) ON pp.ide = v.ide "
        "WHERE pp.obride = ? AND pp.amb = ? AND pp.fas = ?"
    )
    EP5_MAX_LOG = "SELECT ISNULL(MAX(ide), 0) + 1 FROM dbo.log WITH (UPDLOCK, HOLDLOCK)"
    EP6_LOG = (
        f"INSERT INTO dbo.log ({', '.join(LOG_COLUMNAS)}) "
        f"VALUES ({', '.join(['?'] * len(LOG_COLUMNAS))})"
    )
    EP7_CABECERA = "SELECT plafec, planif FROM dbo.obrfasamb WHERE ide = ?"
    EP7_FILAS = (
        "SELECT ide, CAST(planif AS varchar(max)) FROM dbo.obrparpre WHERE obride = ? AND amb = ? AND fas = ?"
    )
    #: R25: las 14 columnas escritas (`tex` y `err` son `text`: se leen con CAST).
    EP7_LOG = (
        "SELECT ide, emp, ori, ope, fec, hor, usu, tab, tip, cod, res, CAST(tex AS varchar(max)), est, "
        "CAST(err AS varchar(max)) FROM dbo.log WHERE ide = ?"
    )

    def __init__(self, *, database: str) -> None:
        self.database = database.strip()
        for sql in self.todas_las_sentencias():
            self._validar(sql)

    def _validar(self, sql: str) -> str:
        DatabaseReferenceGuard.validate(sql, allowed=[self.database], contexto="escritura")
        return sql

    @classmethod
    def todas_las_sentencias(cls) -> tuple[str, ...]:
        """Todas las constantes; la de `VALUES` con una sola fila."""
        return (
            cls.LP1_USUARIO, cls.LP2_OBRA, cls.LP3_FASE, cls.LP4_ARBOL, cls.LP5_FILAS,
            cls.EP1_CABECERA, cls.EP2_FILAS, cls.EP3_CABECERA, cls.EP4_PLANIF.format(valores="(?, ?)"),
            cls.EP5_MAX_LOG, cls.EP6_LOG, cls.EP7_CABECERA, cls.EP7_FILAS, cls.EP7_LOG,
        )

    # --- Lecturas (fuera) --------------------------------------------------------

    def usuario(self, usu: str) -> tuple[str, list[Any]]:
        return self.LP1_USUARIO, [usu]

    def obra(self, emp: int, cod: str) -> tuple[str, list[Any]]:
        return self.LP2_OBRA, [TIP_OBRA, emp, cod, SIN_BAJA]

    def fase(self, obride: int, amb: int) -> tuple[str, list[Any]]:
        return self.LP3_FASE, [obride, amb, FASE]

    def arbol(self, obride: int) -> tuple[str, list[Any]]:
        return self.LP4_ARBOL, [obride]

    def filas(self, obride: int, amb: int) -> tuple[str, list[Any]]:
        return self.LP5_FILAS, [obride, amb, FASE]

    # --- Dentro de la transaccion ------------------------------------------------

    def cabecera_bloqueada(self, obride: int, amb: int) -> tuple[str, list[Any]]:
        return self.EP1_CABECERA, [obride, amb, FASE]

    def filas_bloqueadas(self, obride: int, amb: int) -> tuple[str, list[Any]]:
        return self.EP2_FILAS, [obride, amb, FASE]

    def actualizar_cabecera(
        self, *, ide: int, plafec: int, planif: int, plafec_antes: int, planif_antes: int
    ) -> tuple[str, list[Any]]:
        return self.EP3_CABECERA, [plafec, planif, ide, plafec_antes, planif_antes]

    def max_log(self) -> tuple[str, list[Any]]:
        return self.EP5_MAX_LOG, []

    def insertar_log(self, fila: dict[str, Any]) -> tuple[str, list[Any]]:
        if tuple(fila) != LOG_COLUMNAS:
            raise ValueError("La fila del log no trae exactamente sus columnas.")
        return self.EP6_LOG, [fila[columna] for columna in LOG_COLUMNAS]

    def releer_cabecera(self, ide: int) -> tuple[str, list[Any]]:
        return self.EP7_CABECERA, [ide]

    def releer_filas(self, obride: int, amb: int) -> tuple[str, list[Any]]:
        return self.EP7_FILAS, [obride, amb, FASE]

    def releer_log(self, ide: int) -> tuple[str, list[Any]]:
        return self.EP7_LOG, [ide]

    def actualizar_planif(self, filas: int) -> str:
        """EP4 con `filas` pares `(?, ?)` en el `VALUES`."""
        return self._validar(self.EP4_PLANIF.format(valores=", ".join(["(?, ?)"] * filas)))


# --------------------------------------------------------------------------- #
# T4 · Partidas, capitulos y paquetes (R12, R11g). El arbol de la obra (LP4) y
# las filas del ambito y fase 0 (LP5) se resuelven en Python, sin CTE.
# --------------------------------------------------------------------------- #

TIP_CAPITULO = 0
TIP_PARTIDA = 1
#: R12: `candidatos` de un codigo ambiguo, como mucho estos `ide`.
MAX_CANDIDATOS = 20


@dataclass(frozen=True)
class Nodo:
    """Una fila de `obrparpar` (LP4): capitulo (`tip` 0) o partida (`tip` 1)."""

    ide: int
    padide: int
    tip: int
    cod: str


@dataclass(frozen=True)
class Fila:
    """Una fila de `obrparpre` del ambito y fase 0 (LP5 / EP2)."""

    ide: int
    paride: int
    can: float | None
    pre: float | None
    planif: str | None


@dataclass(frozen=True)
class Editada:
    """R12: una partida de `partidas`, resuelta, con su fila y sus meses."""

    indice: int
    paride: int
    codigo: str
    fila: Fila
    meses: tuple[MesIn, ...]


@dataclass(frozen=True)
class Miembro:
    """R11g: una partida de un paquete con fila en el ambito."""

    paride: int
    codigo: str
    fila: Fila


@dataclass(frozen=True)
class PaqueteResuelto:
    indice: int
    nuevo_inicio: int
    miembros: list[Miembro]
    sin_fila: int


@dataclass(frozen=True)
class Resueltas:
    editadas: list[Editada]
    paquetes: list[PaqueteResuelto]
    fallos: list[dict[str, Any]]


def _clave(texto: Any) -> str:
    """Como `cod = ?` en SQL Server (CI y sin espacios de cola): sin espacios ni mayusculas."""
    return str(texto or "").strip().casefold()


def referencia(ref: PartidaRefIn) -> dict[str, Any]:
    return {"partida": ref.partida} if ref.partida is not None else {"codigo": ref.codigo}


def descendientes(arbol: Sequence[Nodo], capitulo: int) -> list[int]:
    """R11g: las partidas (`tip` 1) que cuelgan de `capitulo` por `padide`, a
    cualquier nivel, sin la fila del capitulo. Un ciclo no cuelga (cada nodo se
    visita una vez) y un huerfano no se alcanza. Ordenadas por `ide`."""
    hijos: dict[int, list[Nodo]] = {}
    for nodo in arbol:
        hijos.setdefault(nodo.padide, []).append(nodo)
    vistos = {capitulo}
    pendientes = deque([capitulo])
    partidas: list[int] = []
    while pendientes:
        for hijo in hijos.get(pendientes.popleft(), []):
            if hijo.ide in vistos:
                continue
            vistos.add(hijo.ide)
            if hijo.tip == TIP_PARTIDA:
                partidas.append(hijo.ide)
            pendientes.append(hijo.ide)
    return sorted(partidas)


class _Resolutor:
    def __init__(self, arbol: Sequence[Nodo], filas: Mapping[int, Fila]) -> None:
        self.filas = filas
        self.nodos = {nodo.ide: nodo for nodo in arbol}
        self.por_codigo: dict[str, list[Nodo]] = {}
        for nodo in arbol:
            self.por_codigo.setdefault(_clave(nodo.cod), []).append(nodo)
        self.fallos: list[dict[str, Any]] = []

    def fallo(self, lista: str, indice: int, ref: Mapping[str, Any], codigo: str, **extra: Any) -> None:
        self.fallos.append({"lista": lista, "indice": indice, **ref, "codigo_fallo": codigo, **extra})

    def _unico(
        self, codigo: str, tip: int, lista: str, indice: int, clave: Mapping[str, Any], fallos: tuple[str, str, str]
    ) -> Nodo | None:
        """Por codigo: ninguno del `tip` (otro `tip` u ninguno), varios (con
        `candidatos`) o el unico."""
        no_es, no_encontrado, ambiguo = fallos
        todos = self.por_codigo.get(_clave(codigo), [])
        del_tip = [nodo for nodo in todos if nodo.tip == tip]
        if not del_tip:
            self.fallo(lista, indice, clave, no_es if todos else no_encontrado)
            return None
        if len(del_tip) > 1:
            candidatos = sorted(nodo.ide for nodo in del_tip)[:MAX_CANDIDATOS]
            self.fallo(lista, indice, clave, ambiguo, candidatos=candidatos)
            return None
        return del_tip[0]

    def _por_ide(
        self, ide: int, tip: int, lista: str, indice: int, clave: Mapping[str, Any], fallos: tuple[str, str]
    ) -> Nodo | None:
        no_encontrado, no_es = fallos
        nodo = self.nodos.get(ide)
        if nodo is None or nodo.tip != tip:
            self.fallo(lista, indice, clave, no_encontrado if nodo is None else no_es)
            return None
        return nodo

    def partida(self, ref: PartidaRefIn, lista: str, indice: int) -> Nodo | None:
        clave = referencia(ref)
        if ref.partida is not None:
            nodo = self._por_ide(ref.partida, TIP_PARTIDA, lista, indice, clave,
                                 ("partida_no_encontrada", "no_es_partida"))
        else:
            nodo = self._unico(str(ref.codigo), TIP_PARTIDA, lista, indice, clave,
                               ("no_es_partida", "partida_no_encontrada", "partida_ambigua"))
        if nodo is not None and nodo.ide not in self.filas:
            self.fallo(lista, indice, clave, "partida_sin_fila_en_ambito")
            return None
        return nodo

    def capitulo(self, ide: int | None, codigo: str | None, indice: int) -> Nodo | None:
        if ide is not None:
            return self._por_ide(ide, TIP_CAPITULO, "paquetes", indice, {"capitulo": ide},
                                 ("capitulo_no_encontrado", "no_es_capitulo"))
        return self._unico(str(codigo), TIP_CAPITULO, "paquetes", indice, {"codigo": codigo},
                           ("no_es_capitulo", "capitulo_no_encontrado", "capitulo_ambiguo"))

    def miembro(self, nodo: Nodo) -> Miembro:
        return Miembro(paride=nodo.ide, codigo=str(nodo.cod or "").strip(), fila=self.filas[nodo.ide])


def resolver(arbol: Sequence[Nodo], filas: Mapping[int, Fila], request: PlanificacionRequest) -> Resueltas:
    """R12: resuelve las partidas editadas y los paquetes y acumula TODOS los
    fallos (`lista`, `indice`, la referencia y `codigo_fallo`). `filas` va por
    `paride`. La misma partida dos veces en `partidas`, o en dos paquetes
    (tambien via capitulos), es `partida_repetida`; editada y en un paquete no
    (D16 (b)). Las hijas de un capitulo sin fila en el ambito se saltan y se
    cuentan (`sin_fila`); una partida nombrada sin fila es un fallo."""
    r = _Resolutor(arbol, filas)
    editadas: list[Editada] = []
    vistas: set[int] = set()
    for indice, partida in enumerate(request.partidas):
        nodo = r.partida(partida, "partidas", indice)
        if nodo is None:
            continue
        if nodo.ide in vistas:
            r.fallo("partidas", indice, referencia(partida), "partida_repetida")
            continue
        vistas.add(nodo.ide)
        miembro = r.miembro(nodo)
        editadas.append(Editada(indice=indice, paride=nodo.ide, codigo=miembro.codigo, fila=miembro.fila,
                                meses=tuple(partida.meses)))

    paquetes: list[PaqueteResuelto] = []
    en_paquetes: set[int] = set()
    for indice, paquete in enumerate(request.paquetes):
        miembros: list[Miembro] = []
        sin_fila = 0
        if paquete.partidas is not None:
            for ref in paquete.partidas:
                nodo = r.partida(ref, "paquetes", indice)
                if nodo is None:
                    continue
                if nodo.ide in en_paquetes:
                    r.fallo("paquetes", indice, referencia(ref), "partida_repetida")
                    continue
                en_paquetes.add(nodo.ide)
                miembros.append(r.miembro(nodo))
        else:
            capitulo = r.capitulo(paquete.capitulo, paquete.codigo_capitulo, indice)
            if capitulo is None:
                continue
            for ide in descendientes(arbol, capitulo.ide):
                if ide not in filas:
                    sin_fila += 1
                elif ide in en_paquetes:
                    r.fallo("paquetes", indice, {"partida": ide}, "partida_repetida")
                else:
                    en_paquetes.add(ide)
                    miembros.append(r.miembro(r.nodos[ide]))
        paquetes.append(PaqueteResuelto(indice=indice, nuevo_inicio=paquete.nuevo_inicio,
                                        miembros=miembros, sin_fila=sin_fila))
    return Resueltas(editadas=editadas, paquetes=paquetes, fallos=r.fallos)


# --------------------------------------------------------------------------- #
# T5 · Cabecera del ambito (R9-R11b) y posiciones (R11)
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class Cabecera:
    """La fila de `obrfasamb` de la obra, el ambito y la fase 0 (LP3 / EP1)."""

    ide: int
    act: int
    est: int
    plafec: int
    planif: int


def _entero(valor: Any) -> int:
    return int(valor or 0)


def validar_cabecera(blofaspla: int, filas: Sequence[Sequence[Any]]) -> Cabecera:
    """R9 (D6), R10 (D10, M113) y R11b (D4): en este orden. `filas` son las de
    LP3 (`ide`, `act`, `est`, `plafec`, `planif`). Nunca crea la planificacion."""
    if _entero(blofaspla) != 0:
        raise PlanificacionError("La planificacion temporal de la obra esta bloqueada (obr.blofaspla).",
                                 codigo="planificacion_bloqueada")
    if not filas:
        raise PlanificacionError("La obra no tiene fila de obrfasamb en ese ambito y la fase 0.",
                                 codigo="fase_sin_cabecera")
    if len(filas) > 1:
        raise PlanificacionError("La obra tiene varias filas de obrfasamb en ese ambito y la fase 0.",
                                 codigo="fase_ambigua")
    ide, act, est, plafec, planif = (_entero(valor) for valor in filas[0])
    if act != 1:
        raise PlanificacionError("La fase 0 de ese ambito no esta activa.", codigo="fase_no_activa")
    if est != 0:
        raise PlanificacionError("La fase 0 de ese ambito esta cerrada.", codigo="fase_cerrada")
    if plafec <= 0 or planif <= 0:
        raise PlanificacionError(
            "La planificacion temporal de ese ambito no esta creada: se crea en el escritorio de Sigrid.",
            codigo="planificacion_no_creada",
        )
    return Cabecera(ide=ide, act=act, est=est, plafec=plafec, planif=planif)


def _indice(mes: int) -> int:
    anio, numero = divmod(mes, 100)
    return anio * 12 + numero - 1


def meses_entre(desde: int, hasta: int) -> int:
    """Meses de calendario de `desde` a `hasta` (AAAAMM), con signo."""
    return _indice(hasta) - _indice(desde)


def posicion_de_mes(mes: int, plafec: int) -> int:
    """R11: p = 12·(año(M) − año(plafec)) + (mes(M) − mes(plafec)) + 1; el dia de
    `plafec` no cuenta (la posicion 1 es su mes, M108)."""
    return meses_entre(plafec // 100, mes) + 1


def mes_de_posicion(posicion: int, plafec: int) -> int:
    anio, numero = divmod(_indice(plafec // 100) + posicion - 1, 12)
    return anio * 100 + numero + 1


_NUMERO = re.compile(r"-?[0-9]+([.,][0-9]+)?")


def _numero(token: str) -> Decimal | None:
    """Un valor de la cadena como lo lee el datamart (punto o coma); `None` si no lo es."""
    limpio = token.strip()
    return Decimal(limpio.replace(",", ".")) if _NUMERO.fullmatch(limpio) else None


def _es_cero(token: str) -> bool:
    """Sin reparto: una posicion vacia o un numero igual a 0 (`0`, `0.0`). Lo que no
    es un numero cuenta como reparto (nunca se descarta en silencio)."""
    if not token.strip():
        return True
    valor = _numero(token)
    return valor is not None and valor == 0


def _tokens(texto: str | None) -> list[str]:
    return [] if texto is None or not texto.strip() else texto.split("|")


def posiciones_con_reparto(texto: str | None) -> tuple[int, int] | None:
    """La primera y la ultima posicion (1..) con un valor ≠ 0, o `None`."""
    con = [p for p, token in enumerate(_tokens(texto), start=1) if not _es_cero(token)]
    return (con[0], con[-1]) if con else None


def meses_con_reparto(texto: str | None, plafec: int) -> tuple[int, int] | None:
    """R11: el primer y el ultimo mes de calendario con un valor ≠ 0 de una cadena."""
    posiciones = posiciones_con_reparto(texto)
    if posiciones is None:
        return None
    return mes_de_posicion(posiciones[0], plafec), mes_de_posicion(posiciones[1], plafec)


def tiene_reparto(texto: str | None) -> bool:
    """R11g, R20: alguna posicion ≠ 0 (`NULL`, vacia, todo ceros o `0.0`: no)."""
    return posiciones_con_reparto(texto) is not None


# --------------------------------------------------------------------------- #
# T6 · Plan de cabecera y desplazamientos (R11c-R11g, design §7). Seis pasos,
# siempre en este orden: 1 mover, 2 calcular el d de cada paquete, 3 ampliar,
# 4 desplazar paquetes, 5 alargar, 6 editar (fuera, con la cabecera final).
# Ningun paso acorta N ni retrasa `plafec`, salvo mover. Todo es absoluto.
# --------------------------------------------------------------------------- #

#: R11e: tope de periodos (maximo medido 39, M108). Constante, no ajuste (R29).
MAX_PERIODOS = 120


def desplazar(texto: str | None, d: int, n: int | None = None) -> str | None:
    """R11d, R11g: `d` > 0 pone `d` ceros delante; `d` < 0 quita |d| posiciones
    de delante, que tienen que ser ceros (si no, `ValueError`: el paso 3 ya amplio
    lo bastante). Con `n`, quita los `0` finales mas alla de la posicion `n` (se
    leen igual, M116). Una cadena `NULL` o vacia no se toca. Los numeros se
    conservan tal cual (R17)."""
    tokens = _tokens(texto)
    if not tokens or d == 0:
        return texto
    if d > 0:
        tokens = ["0"] * d + tokens
    else:
        delante = tokens[:-d]
        if len(delante) < -d or not all(_es_cero(token) for token in delante):
            raise ValueError("Desplazar hacia atras solo puede quitar ceros de delante.")
        tokens = tokens[-d:]
    while n is not None and len(tokens) > n and _es_cero(tokens[-1]):
        tokens.pop()
    return "|".join(tokens)


@dataclass
class PaquetePlan:
    """R11g: el paquete `indice`: su inicio S (`inicio_anterior`), el nuevo y
    d = `meses`; `con_reparto`, las filas que se desplazan. Sin reparto: `None`."""

    indice: int
    inicio_anterior: int | None
    inicio: int | None
    meses: int
    con_reparto: list[int]


@dataclass
class PlanCabecera:
    plafec_anterior: int
    periodos_anteriores: int
    plafec: int
    periodos: int
    movimiento: dict[str, int] | None
    movida: int
    adelantada: int
    alargada: bool
    paquetes: list[PaquetePlan]
    #: Fila -> cadena tras los pasos 3-5, solo las que cambian.
    cadenas: dict[int, str | None]
    filas_ampliadas: int
    avisos: list[dict[str, Any]]

    @property
    def acciones(self) -> list[str]:
        """R26: lista ordenada de `movida`, `adelantada` y `alargada`."""
        hechas = (("movida", self.movida != 0), ("adelantada", self.adelantada > 0), ("alargada", self.alargada))
        return [accion for accion, hecha in hechas if hecha]

    @property
    def cambia(self) -> bool:
        return (self.plafec, self.periodos) != (self.plafec_anterior, self.periodos_anteriores)


def plan_de_cabecera(
    cabecera: Cabecera,
    inicio: Any,
    fin: int | None,
    editadas: Sequence[tuple[int, int]],
    paquetes: Sequence[tuple[int, int, Sequence[int]]],
    cadenas: Mapping[int, str | None],
    *,
    filas_editadas: Collection[int] = (),
) -> PlanCabecera:
    """Los pasos 1-5 de design §7. `inicio` es `InicioIn` o `None`; `editadas`,
    el primer y el ultimo mes con valor ≠ 0 de cada partida editada con
    movimiento; `paquetes`, `(indice, nuevo_inicio, filas)`; `cadenas`, la
    cadena actual de cada fila del ambito y fase 0; `filas_editadas`, las filas
    de las partidas editadas, que en un paquete ni cuentan para S ni se
    desplazan (D16 (b), v6.1: el paso 6 las escribe enteras). Meses de
    calendario."""
    plafec, n = cabecera.plafec, cabecera.planif
    avisos: list[dict[str, Any]] = []

    # 1 · mover (R11f, D12): solo `plafec`, antes de todo; todo cambia m meses.
    # D13 (b): con `mover`, nada puede caer antes del nuevo inicio (ni ampliar
    # sobre el inicio movido, que no seria idempotente): `mes_antes_del_inicio`.
    movimiento: dict[str, int] | None = None
    movida = 0
    if inicio is not None and inicio.modo == "mover":
        anteriores = [primero for primero, _ultimo in editadas] + [nuevo for _i, nuevo, _f in paquetes]
        if any(mes < inicio.mes for mes in anteriores):
            raise PlanificacionError(
                "Con mover el inicio, ningun mes editado ni el nuevo inicio de un paquete puede caer antes del "
                "nuevo inicio: manda primero el movimiento y despues lo demas.",
                codigo="mes_antes_del_inicio",
            )
        movida = meses_entre(plafec // 100, inicio.mes)
        movimiento = {"inicio_anterior": plafec // 100, "inicio_pedido": inicio.mes, "meses": movida}
        if movida:
            plafec = inicio.mes * 100 + 1
            avisos.append({"codigo": "planificacion_movida", "inicio_anterior": movimiento["inicio_anterior"],
                           "inicio": inicio.mes, "meses": movida})

    # 2 · S y d de cada paquete, con el calendario del paso 1, solo con sus
    # partidas con reparto NO editadas (D16 (b), v6.1): asi el reintento da d = 0.
    planes: list[PaquetePlan] = []
    for indice, nuevo_inicio, filas in paquetes:
        rangos = {ide: posiciones_con_reparto(cadenas.get(ide)) for ide in filas if ide not in filas_editadas}
        con_reparto = [ide for ide in rangos if rangos[ide] is not None]
        if not con_reparto:
            planes.append(PaquetePlan(indice, None, None, 0, []))
            continue
        inicio_s = mes_de_posicion(min(rangos[ide][0] for ide in con_reparto), plafec)  # type: ignore[index]
        planes.append(PaquetePlan(indice, inicio_s, nuevo_inicio, meses_entre(inicio_s, nuevo_inicio), con_reparto))

    # 3 · ampliar (R11d): lo mas temprano antes de `plafec`; ceros delante de
    # TODA cadena no vacia, para que nada cambie de mes (D2). Con `mover`, el
    # paso 1 ya garantiza que nada cae antes (D13 (b)): aqui no amplia.
    tempranos = [primero for primero, _ultimo in editadas]
    tempranos += [p.inicio for p in planes if p.meses and p.inicio is not None]
    if inicio is not None and inicio.modo == "ampliar":
        tempranos.append(inicio.mes)
    nuevas = dict(cadenas)
    adelantada = filas_ampliadas = 0
    if tempranos and meses_entre(min(tempranos), plafec // 100) > 0:
        adelantada = meses_entre(min(tempranos), plafec // 100)
        plafec, n = min(tempranos) * 100 + 1, n + adelantada
        for ide, texto in cadenas.items():
            if _tokens(texto):
                nuevas[ide] = desplazar(texto, adelantada)
                filas_ampliadas += 1
        avisos.append({"codigo": "planificacion_adelantada", "meses": adelantada,
                       "filas_desplazadas": filas_ampliadas})

    # 4 · paquetes (R11g): d posiciones; atras solo quita ceros; fuera los `0`
    # finales mas alla de N.
    tardios = [ultimo for _primero, ultimo in editadas]
    for p in planes:
        if p.inicio is None:
            avisos.append({"codigo": "paquete_sin_reparto", "indice": p.indice})
            continue
        if not p.meses:
            continue
        for ide in p.con_reparto:
            nuevas[ide] = desplazar(nuevas[ide], p.meses, n)
            tardios.append(mes_de_posicion(posiciones_con_reparto(nuevas[ide])[1], plafec))  # type: ignore[index]
        avisos.append({"codigo": "paquete_movido", "indice": p.indice, "inicio_anterior": p.inicio_anterior,
                       "inicio": p.inicio, "meses": p.meses, "partidas": len(p.con_reparto)})

    # 5 · alargar (R11c): lo mas tardio despues del periodo N; nunca acorta.
    if fin is not None:
        tardios.append(fin)
    alargada = False
    if tardios and posicion_de_mes(max(tardios), plafec) > n:
        avisos.append({"codigo": "planificacion_alargada", "periodos_anteriores": n,
                       "periodos": posicion_de_mes(max(tardios), plafec)})
        n, alargada = posicion_de_mes(max(tardios), plafec), True
    if n > MAX_PERIODOS:
        raise PlanificacionError(
            f"La planificacion pasaria a {n} periodos y el tope es {MAX_PERIODOS}.",
            codigo="periodos_fuera_de_rango",
        )
    return PlanCabecera(
        plafec_anterior=cabecera.plafec, periodos_anteriores=cabecera.planif, plafec=plafec, periodos=n,
        movimiento=movimiento, movida=movida, adelantada=adelantada, alargada=alargada, paquetes=planes,
        cadenas={ide: texto for ide, texto in nuevas.items() if texto != cadenas[ide]},
        filas_ampliadas=filas_ampliadas, avisos=avisos,
    )


# --------------------------------------------------------------------------- #
# T7 · Total de la partida en el ambito (R14, M112): como el datamart.
# --------------------------------------------------------------------------- #

#: R14: `decp`/`deci` de la obra cuando faltan.
DECIMALES_POR_DEFECTO = 2


def decimal_de_sigrid(valor: float | None) -> Decimal:
    """Un `float` de Sigrid con 15 cifras significativas, como `float8::numeric`
    del datamart (`format(x, ".15g")`). `NULL` es 0."""
    return Decimal(0) if valor is None else Decimal(format(valor, ".15g"))


def _redondear(valor: Decimal, decimales: int) -> Decimal:
    return valor.quantize(Decimal(1).scaleb(-decimales), rounding=ROUND_HALF_UP)


def total_de_partida(can: float | None, pre: float | None, decp: int | None, deci: int | None) -> Decimal:
    """R14: T = R_deci(can · R_decp(pre)), mitad hacia arriba (`impcoe` no
    interviene: 0 en toda la fase 0, M112)."""
    decp = DECIMALES_POR_DEFECTO if decp is None else int(decp)
    deci = DECIMALES_POR_DEFECTO if deci is None else int(deci)
    with localcontext() as contexto:
        contexto.prec = 40
        return _redondear(decimal_de_sigrid(can) * _redondear(decimal_de_sigrid(pre), decp), deci)


# --------------------------------------------------------------------------- #
# T8 · Conversion a % acumulado (R13-R16, D3 (b), D7 (a), D9 (b)). Solo compara:
# nada se rechaza salvo `total_partida_cero`.
# --------------------------------------------------------------------------- #

#: R15: tolerancias de la suma del reparto. Constantes medidas, no ajustes (R29).
TOLERANCIA_PORCENTAJE = Decimal("0.0001")
TOLERANCIA_IMPORTE = Decimal("0.01")
#: R19: diferencia de importe a partir de la cual se avisa del redondeo.
TOLERANCIA_REDONDEO = Decimal("0.01")
#: R16: el datamart descarta los acumulados de mas de 2,5 (F-157, `conservar`).
TOPE_DATAMART = Decimal("2.5")
_CIEN = Decimal(100)
_OCHO_DECIMALES = Decimal("1E-8")
_SEIS_DECIMALES = Decimal("0.000001")


def _valor(mes: MesIn) -> Decimal:
    """El valor tal como lo escribio la app (`repr`, ya validado en R2)."""
    return Decimal(repr(mes.valor))


@dataclass(frozen=True)
class Reparto:
    """R13-R15: A(1..N) (con el `1` exacto del ultimo mes con movimiento si la
    suma esta dentro de la tolerancia), la primera y la ultima posicion con
    movimiento (`None` si se vacia) y la suma frente a lo esperado."""

    acumulados: list[Decimal]
    primera: int | None
    ultima: int | None
    suma: Decimal
    esperado: Decimal
    dentro: bool

    @property
    def vacia(self) -> bool:
        return self.primera is None


def movimientos(meses: Sequence[MesIn], plafec: int, n: int) -> dict[int, Decimal]:
    """Posicion -> valor del mes, solo los distintos de 0. Un mes a 0 fuera de
    1..N no importa; uno con movimiento fuera es un error interno (el plan ya
    amplio y alargo para que quepa)."""
    resultado: dict[int, Decimal] = {}
    for mes in meses:
        valor = _valor(mes)
        if valor == 0:
            continue
        posicion = posicion_de_mes(mes.mes, plafec)
        if not 1 <= posicion <= n:
            raise ValueError("Un mes con movimiento cae fuera de la planificacion tras el plan de cabecera.")
        resultado[posicion] = valor
    return resultado


def acumulados(
    meses: Sequence[MesIn], unidad: str, n: int, plafec: int, total: Decimal | None
) -> Reparto:
    """R13 (`porcentaje`: A(k) = suma de valor(i <= k) / 100, exacto) y R14
    (`importe`: A(k) = R8(suma de importe(i <= k) / T), precision 40); R15
    (dentro de la tolerancia, el ultimo mes con movimiento y los siguientes
    valen 1)."""
    mov = movimientos(meses, plafec, n)
    suma = sum((_valor(mes) for mes in meses), Decimal(0))
    porcentaje = unidad == "porcentaje"
    esperado = _CIEN if porcentaje else (total or Decimal(0))
    tolerancia = TOLERANCIA_PORCENTAJE if porcentaje else TOLERANCIA_IMPORTE
    primera, ultima = (min(mov), max(mov)) if mov else (None, None)
    dentro = bool(mov) and abs(suma - esperado) <= tolerancia
    serie: list[Decimal] = []
    acumulado = Decimal(0)
    with localcontext() as contexto:
        contexto.prec = 40
        for posicion in range(1, n + 1):
            acumulado += mov.get(posicion, Decimal(0))
            if porcentaje:
                valor = acumulado / _CIEN
            elif esperado == 0:
                valor = Decimal(0)
            else:
                valor = (acumulado / esperado).quantize(_OCHO_DECIMALES, rounding=ROUND_HALF_UP)
            if dentro and ultima is not None and posicion >= ultima:
                valor = Decimal(1)
            serie.append(valor)
    return Reparto(acumulados=serie, primera=primera, ultima=ultima, suma=suma, esperado=esperado, dentro=dentro)


def fallo_de_total(referencia: dict[str, Any], meses: Sequence[MesIn], total: Decimal) -> dict[str, Any] | None:
    """R14: con `importe`, T = 0 y algun valor distinto de 0 no se puede convertir."""
    if total != 0 or all(_valor(mes) == 0 for mes in meses):
        return None
    suma = sum((_valor(mes) for mes in meses), Decimal(0))
    return {**referencia, "codigo_fallo": "total_partida_cero", "esperado": 0.0, "diferencia": float(suma)}


_NUMERO_DATAMART = re.compile(r"-?[0-9]+([.,][0-9]+)?")


def lectura_datamart(texto: str | None) -> dict[int, Decimal | None]:
    """R16: lo que lee el datamart en cada posicion (regla de F-157, copiada):
    las posiciones vacias se quitan sin renumerar; un valor que no es numero
    cuenta como no positivo; positivo, literal a 6 decimales; no positivo con un
    positivo despues, 0; si no, el ultimo positivo (0 sin positivo antes). Mas
    de 2,5 se descarta (`None`)."""
    if texto is None:
        return {}
    posiciones: list[tuple[int, Decimal | None]] = []
    for posicion, token in enumerate(texto.split("|"), start=1):
        if not token.strip():
            continue
        valor = (
            Decimal(token.replace(",", ".")).quantize(_SEIS_DECIMALES, rounding=ROUND_HALF_UP)
            if _NUMERO_DATAMART.fullmatch(token) else None
        )
        posiciones.append((posicion, valor))
    positivo_despues = [False] * len(posiciones)
    hay = False
    for i in range(len(posiciones) - 1, -1, -1):
        positivo_despues[i] = hay
        valor = posiciones[i][1]
        hay = hay or (valor is not None and valor > 0)
    lectura: dict[int, Decimal | None] = {}
    ultimo_positivo: Decimal | None = None
    for i, (posicion, valor) in enumerate(posiciones):
        if valor is not None and valor > 0:
            ultimo_positivo = efectivo = valor
        elif positivo_despues[i] or ultimo_positivo is None:
            efectivo = Decimal(0)
        else:
            efectivo = ultimo_positivo
        lectura[posicion] = None if efectivo > TOPE_DATAMART else efectivo
    return lectura


def _motivo(acumulado: Decimal) -> str:
    if acumulado > TOPE_DATAMART:
        return "mayor_250"
    return "negativo" if acumulado < 0 else "cero_tras_positivo"


def avisos_de_reparto(
    partida: int, meses: Sequence[MesIn], reparto: Reparto, texto: str, plafec: int, unidad: str,
    total: Decimal | None,
) -> list[dict[str, Any]]:
    """R15 (`reparto_no_suma_total`), R16 (`lectura_datamart_distinta`, en los
    meses que mando la app dentro de 1..N) y R19 (`redondeo_de_planif`). Solo
    compara: nada se rechaza (D9 (b)). Es la parte de avisos de
    `fallos_y_avisos_de_reparto` de design §6; el fallo es `fallo_de_total`."""
    if reparto.vacia:
        return []
    avisos: list[dict[str, Any]] = []
    if not reparto.dentro:
        avisos.append({"codigo": "reparto_no_suma_total", "partida": partida, "esperado": float(reparto.esperado),
                       "suma": float(reparto.suma), "diferencia": float(reparto.suma - reparto.esperado)})
    lectura = lectura_datamart(texto)
    distintos: list[dict[str, Any]] = []
    for mes in sorted(meses, key=lambda m: m.mes):
        posicion = posicion_de_mes(mes.mes, plafec)
        if not 1 <= posicion <= len(reparto.acumulados):
            continue
        acumulado = reparto.acumulados[posicion - 1]
        datamart = lectura.get(posicion, Decimal(0))
        if datamart != _redondear(acumulado, 6):
            distintos.append({"mes": mes.mes, "acumulado": float(acumulado),
                              "datamart": None if datamart is None else float(datamart),
                              "motivo": _motivo(acumulado)})
    if distintos:
        avisos.append({"codigo": "lectura_datamart_distinta", "partida": partida, "meses": distintos})
    if unidad == "importe" and total:
        redondeo = _peor_redondeo(meses, reparto, plafec, total)
        if redondeo is not None:
            avisos.append({"codigo": "redondeo_de_planif", "partida": partida, **redondeo})
    return avisos


def _peor_redondeo(meses: Sequence[MesIn], reparto: Reparto, plafec: int, total: Decimal) -> dict[str, Any] | None:
    """R19: el mes en que |R2(T * A(k)) - suma de importe(i <= k)| mas pasa de 0,01."""
    mov = movimientos(meses, plafec, len(reparto.acumulados))
    peor: tuple[Decimal, int] | None = None
    acumulado = Decimal(0)
    with localcontext() as contexto:
        contexto.prec = 40
        for posicion in range(1, len(reparto.acumulados) + 1):
            acumulado += mov.get(posicion, Decimal(0))
            if reparto.primera is None or not reparto.primera <= posicion <= (reparto.ultima or 0):
                continue
            diferencia = _redondear(total * reparto.acumulados[posicion - 1], 2) - acumulado
            if abs(diferencia) > TOLERANCIA_REDONDEO and (peor is None or abs(diferencia) > abs(peor[0])):
                peor = (diferencia, posicion)
    if peor is None:
        return None
    return {"mes": mes_de_posicion(peor[1], plafec), "diferencia": float(peor[0])}


# --------------------------------------------------------------------------- #
# T9 · El texto de `planif` (R17, M110): N posiciones, `|`, punto decimal, como
# mucho 8 decimales, sin ceros a la derecha ni exponente, nunca `-0`.
# --------------------------------------------------------------------------- #


def formato_numero(valor: Decimal) -> str:
    """R17: mitad hacia arriba a 8 decimales; `0` y `1` sin decimales."""
    with localcontext() as contexto:
        contexto.prec = 60
        texto = format(valor.quantize(_OCHO_DECIMALES, rounding=ROUND_HALF_UP), "f")
    if "." in texto:
        texto = texto.rstrip("0").rstrip(".")
    return "0" if texto in ("-0", "") else texto


def texto_planif(acum: Sequence[Decimal], primera: int | None, ultima: int | None, n: int, uno_final: bool) -> str:
    """R17: `0` antes de la primera posicion con movimiento; A(k) desde ella hasta
    la ultima (repetido en las intermedias sin movimiento); `1` en la ultima si
    `uno_final` (R15); `0` despues. Exactamente `n` posiciones."""
    tokens: list[str] = []
    for posicion in range(1, n + 1):
        if primera is None or ultima is None or not primera <= posicion <= ultima:
            tokens.append("0")
        elif posicion == ultima and uno_final:
            tokens.append("1")
        else:
            tokens.append(formato_numero(acum[posicion - 1]))
    return "|".join(tokens)


# --------------------------------------------------------------------------- #
# T12 · UPDATE por bloques (R23) y la fila del `log` (R24, D5 (a), M111)
# --------------------------------------------------------------------------- #

#: R23: topes de SQL Server por sentencia: 2.100 parametros (uno de margen) y
#: 1.000 filas en un `VALUES` (M93): 1.000 pares + obride, amb y fas = 2.003.
MAX_PARAMETROS = 2099
MAX_FILAS_POR_UPDATE = 1000

LOG_OPE_PROCESO = 6
LOG_TAB = "con"
LOG_ORI = 0
LOG_EST = 1
LOG_ACCION = "Acción : Planificación temporal (API)"
#: `log.res` es texto de 128 caracteres (diccionario de Sigrid).
LARGO_RES_LOG = 128
#: R24: lo unico que puede llevar el texto del `log`: codigos y cifras.
RESUMEN_DEL_LOG: tuple[str, ...] = ("ambito", "editadas", "paquetes", "movida", "adelantada", "alargada")


def en_bloques_update(filas: Sequence[tuple[int, str]], obride: int, amb: int) -> list[tuple[str, list[Any]]]:
    """R23: `UPDATE ... FROM ... JOIN (VALUES (?, ?), ...)` con como mucho 1.000
    filas `(ide de obrparpre, texto)` por sentencia, en su orden, filtrado por
    `obride`, `amb` y la fase 0. Solo la columna `planif`."""
    por_sentencia = min(MAX_FILAS_POR_UPDATE, (MAX_PARAMETROS - 3) // 2)
    sentencias: list[tuple[str, list[Any]]] = []
    for desde in range(0, len(filas), por_sentencia):
        trozo = filas[desde:desde + por_sentencia]
        sql = PlanificacionStatements.EP4_PLANIF.format(valores=", ".join(["(?, ?)"] * len(trozo)))
        sentencias.append((sql, [valor for fila in trozo for valor in fila] + [obride, amb, FASE]))
    return sentencias


def texto_del_log(resumen: Mapping[str, Any]) -> str:
    """R24: «Acción : Planificación temporal (API)» con el ambito, el numero de
    partidas editadas y, si los hay, `paquetes n`, `movida ±m`, `adelantada d` y
    `alargada`. Solo codigos y cifras: nunca cadenas ni valores."""
    if set(resumen) != set(RESUMEN_DEL_LOG):
        raise ValueError("El resumen del log solo lleva ambito, editadas, paquetes, movida, adelantada y alargada.")
    partes = [f"{LOG_ACCION}, ámbito {int(resumen['ambito'])}", f"partidas {int(resumen['editadas'])}"]
    if resumen["paquetes"]:
        partes.append(f"paquetes {int(resumen['paquetes'])}")
    if resumen["movida"]:
        partes.append(f"movida {int(resumen['movida']):+d}")
    if resumen["adelantada"]:
        partes.append(f"adelantada {int(resumen['adelantada'])}")
    if resumen["alargada"]:
        partes.append("alargada")
    return ", ".join(partes)


def construir_log(
    *, emp: int, usu: str, obra_cod: str, obra_res: str | None, resumen: Mapping[str, Any], instante: datetime
) -> dict[str, Any]:
    """R24: la fila del `log` como las del escritorio (M111): `ope` 6, `tab` `con`,
    `tip` 42, `cod` y `res` de la obra, `est` 1, `ori` 0, fecha y hora de Madrid.
    `ide` se pone dentro de la transaccion (`MAX` + 1)."""
    local = hora_local_de_madrid(instante)
    return {
        "ide": None, "emp": emp, "ori": LOG_ORI, "ope": LOG_OPE_PROCESO, "fec": int(f"{local:%Y%m%d}"),
        "hor": int(f"{local:%H%M%S}"), "usu": usu, "tab": LOG_TAB, "tip": TIP_OBRA, "cod": obra_cod,
        "res": str(obra_res or "")[:LARGO_RES_LOG], "tex": texto_del_log(resumen), "est": LOG_EST, "err": None,
    }
