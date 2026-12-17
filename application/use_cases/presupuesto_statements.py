# application/use_cases/presupuesto_statements.py
"""
Sentencias y plan de `POST /api/sigrid/presupuesto` (F-023).

Todo lo que no lee ni escribe la base vive aqui: el SQL constante (`LE1`-`LE8`
fuera de la transaccion, `EE*` dentro), solo con marcadores `?` y validado con
`DatabaseReferenceGuard`; la cabecera (R8); la resolucion de nodos con todos
sus fallos (R9, R10); las filas nuevas de `obrparpar` y `obrparpre` (R12, R13);
la edicion de nodos (R11); el plan de cada fila (R14-R30); los topes (R7); los
bloques de `INSERT` y `UPDATE` (R33) y la fila del `log` (R36).

Los textos de `des` y sus numeros son de `presupuesto_textos`; la planificacion
de compras de COSTE (`dncpro.can` y el precio calculado), de
`presupuesto_compras`.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from application.use_cases.concepto_grafico_statements import hora_local_de_madrid
from application.use_cases.planificacion_statements import (
    decimal_de_sigrid,
    tiene_reparto,
)
from application.use_cases.presupuesto_compras import (
    LineaCompra,
    cantidades_de_compras,
    precio_compras,
)
from application.use_cases.presupuesto_textos import (
    DesNoLegible,
    a_decimal,
    aplicar_cambios_des,
    clave_naturaleza,
    descomposicion_entera,
    leer_des,
    lineas,
    precio_des,
    recalcular_cantidades,
    texto_des,
    tiene_enlace_de_compras,
)
from domain.models.presupuesto_models import NodoIn, PresupuestoError
from infrastructure.security.database_reference_guard import DatabaseReferenceGuard

#: D1: solo la fase 0.
FASE = 0
#: R8: la obra es un `con` 42 sin baja.
TIP_OBRA = 42
SIN_BAJA = 0
#: R13 (D4b): los ambitos de trabajo con cabecera propia.
AMBITOS_DE_TRABAJO = (3, 5, 7)

#: R36: columnas de la fila del `log` (lista blanca, como F-026).
LOG_COLUMNAS: tuple[str, ...] = (
    "ide", "emp", "ori", "ope", "fec", "hor", "usu", "tab", "tip", "cod", "res", "tex", "est", "err",
)

#: R12 (PR7, PR1): las 48 columnas de `obrparpar`, en su orden. `?` lo pone el
#: plan; el resto va escrito en el SQL (0 o `''`, nunca NULL: ninguna columna
#: tiene valor por defecto). `tex` NULL si no llega texto.
COLUMNAS_OBRPARPAR: tuple[tuple[str, str], ...] = (
    ("ide", "?"), ("obride", "?"), ("padide", "?"), ("pos", "?"), ("tip", "?"), ("cod", "?"), ("res", "?"),
    ("tex", "CAST(? AS varchar(max))"), ("tipcos", "?"), ("tipmed", "0"), ("tipvis", "0"), ("tipcon", "0"),
    ("tipdes", "0"), ("ctride", "?"), ("expide", "0"), ("caaide", "?"), ("ramexp", "0"), ("proide", "0"),
    ("unimed", "?"), ("fecini", "0"), ("fecfin", "0"), ("comple", "0"), ("porcen", "0"), ("haydes", "?"),
    ("cosindide", "0"), ("obrepiide", "0"), ("formul", "''"), ("tcaide", "0"), ("taride", "0"), ("parcoside", "0"),
    ("forinc", "''"), ("codcoecal", "''"), ("numord", "''"), ("tipdismen", "0"), ("codobruni", "''"), ("coside", "0"),
    ("nati", "0"), ("obrcalide", "0"), ("obrtraide", "0"), ("texcar", "''"), ("comrep", "0"), ("prvide", "0"),
    ("parvenide", "0"), ("roles", "''"), ("parideori", "0"), ("mesrevpre", "0"), ("ejerevpre", "0"), ("summed", "0"),
)
#: Los parametros de una fila de `obrparpar`, en el orden de `COLUMNAS_OBRPARPAR`.
PARAMETROS_OBRPARPAR: tuple[str, ...] = tuple(c for c, v in COLUMNAS_OBRPARPAR if "?" in v)

#: R14 (PR9, PR28; formatos.md §4): las 22 columnas de `obrparpre`. Por D5b (a)
#: una fila nueva nunca lleva desglose: `med` NULL y `haymed` 0.
COLUMNAS_OBRPARPRE: tuple[tuple[str, str], ...] = (
    ("ide", "?"), ("obride", "?"), ("paride", "?"), ("amb", "?"), ("fas", "0"), ("can", "?"), ("med", "NULL"),
    ("haymed", "0"), ("pre", "?"), ("tex", "NULL"), ("planif", "NULL"), ("totinc", "0"), ("totinc2", "0"),
    ("des", "CAST(? AS varchar(max))"), ("haydes", "?"), ("coepas", "0"), ("varest", "0"), ("tipdes", "0"),
    ("marseg", "0"), ("canedi", "0"), ("impcoe", "0"), ("impOcoe", "0"),
)
PARAMETROS_OBRPARPRE: tuple[str, ...] = tuple(c for c, v in COLUMNAS_OBRPARPRE if "?" in v)


def _insert(tabla: str, columnas: tuple[tuple[str, str], ...]) -> tuple[str, str]:
    return (
        f"INSERT INTO dbo.{tabla} ({', '.join(c for c, _v in columnas)}) VALUES {{valores}}",
        f"({', '.join(v for _c, v in columnas)})",
    )


def _marcas(n: int) -> str:
    return ", ".join(["?"] * n)


_CON_BLOQUEO = "WITH (UPDLOCK, HOLDLOCK)"


class PresupuestoStatements:
    """El SQL de `sigrid/presupuesto`: cada metodo devuelve `(sql, params)`."""

    # --- Lecturas fuera de la transaccion (design §8) ---------------------------
    LE1_USUARIO = "SELECT TOP (1) cod FROM dbo.usu WHERE cod = ?"
    LE2_OBRA = (
        "SELECT c.ide, c.cod, c.res, o.decc, o.decp, o.decmd, o.dncide FROM dbo.con c JOIN dbo.obr o ON o.ide = c.ide "
        "WHERE c.tip = ? AND c.emp = ? AND c.cod = ? AND c.fecbaj = ?"
    )
    LE3_CABECERAS = "SELECT amb, act, est FROM dbo.obrfasamb WHERE obride = ? AND fas = ? AND amb IN (?, ?, ?)"
    LE4_ARBOL = (
        "SELECT TOP (?) ide, padide, tip, cod, pos, res, unimed, CAST(tex AS varchar(max)), formul, tipcos, ctride, "
        "caaide FROM dbo.obrparpar WHERE obride = ? AND ide > ? ORDER BY ide"
    )
    LE5_FILAS = (
        "SELECT ide, paride, can, pre, haymed, DATALENGTH(med), haydes, CAST(des AS varchar(max)), "
        "CAST(planif AS varchar(max)) FROM dbo.obrparpre WHERE obride = ? AND amb = ? AND fas = ? "
        "AND paride IN ({marcas})"
    )
    LE6_AMBITOS = "SELECT DISTINCT paride, amb FROM dbo.obrparpre WHERE obride = ? AND paride IN ({marcas})"
    LE7_NATURALEZAS = "SELECT cod, res FROM dbo.auxpronat WHERE cod IN ({marcas})"
    LE8_COMPRAS = (
        "SELECT ide, paride, canren, factip, faccan, pre, can, adjctride FROM dbo.dncpro "
        "WHERE dncide = ? AND paride IN ({marcas})"
    )

    # --- Dentro de la transaccion -----------------------------------------------
    #: R32: el mismo `sp_getapplock` que el repositorio, para los de `ide` y `log`.
    EE_APPLOCK = (
        "SET NOCOUNT ON; DECLARE @r int; "
        "EXEC @r = sp_getapplock @Resource = ?, @LockMode = 'Exclusive', @LockOwner = 'Transaction', "
        "@LockTimeout = ?; SELECT @r;"
    )
    EE_CABECERAS = LE3_CABECERAS.replace("FROM dbo.obrfasamb ", f"FROM dbo.obrfasamb {_CON_BLOQUEO} ")
    EE_ARBOL = LE4_ARBOL.replace("FROM dbo.obrparpar ", f"FROM dbo.obrparpar {_CON_BLOQUEO} ")
    EE_FILAS = LE5_FILAS.replace("FROM dbo.obrparpre ", f"FROM dbo.obrparpre {_CON_BLOQUEO} ")
    EE_COMPRAS = LE8_COMPRAS.replace("FROM dbo.dncpro ", f"FROM dbo.dncpro {_CON_BLOQUEO} ")
    EE_UPDATE_NODOS = (
        "UPDATE p SET res = v.res, unimed = v.unimed, tex = CAST(v.tex AS varchar(max)) FROM dbo.obrparpar p "
        "JOIN (VALUES {valores}) AS v(ide, res, unimed, tex) ON p.ide = v.ide WHERE p.obride = ?"
    )
    EE_MAX_OBRPARPAR = f"SELECT ISNULL(MAX(ide), 0) FROM dbo.obrparpar {_CON_BLOQUEO}"
    EE_INSERT_OBRPARPAR, FILA_OBRPARPAR = _insert("obrparpar", COLUMNAS_OBRPARPAR)
    EE_UPDATE_CANPRE = (
        "UPDATE pp SET can = v.can, pre = v.pre FROM dbo.obrparpre pp "
        "JOIN (VALUES {valores}) AS v(ide, can, pre) ON pp.ide = v.ide "
        "WHERE pp.obride = ? AND pp.amb = ? AND pp.fas = ?"
    )
    EE_UPDATE_DES = (
        "UPDATE pp SET des = CAST(v.des AS varchar(max)), haydes = v.haydes FROM dbo.obrparpre pp "
        "JOIN (VALUES {valores}) AS v(ide, des, haydes) ON pp.ide = v.ide "
        "WHERE pp.obride = ? AND pp.amb = ? AND pp.fas = ?"
    )
    EE_BORRAR_MED = (
        "UPDATE pp SET med = NULL, haymed = 0 FROM dbo.obrparpre pp "
        "JOIN (VALUES {valores}) AS v(ide) ON pp.ide = v.ide "
        "WHERE pp.obride = ? AND pp.amb = ? AND pp.fas = ?"
    )
    EE_MAX_OBRPARPRE = f"SELECT ISNULL(MAX(ide), 0) FROM dbo.obrparpre {_CON_BLOQUEO}"
    EE_INSERT_OBRPARPRE, FILA_OBRPARPRE = _insert("obrparpre", COLUMNAS_OBRPARPRE)
    EE_UPDATE_COMPRAS = (
        "UPDATE d SET can = v.can FROM dbo.dncpro d JOIN (VALUES {valores}) AS v(ide, can) ON d.ide = v.ide "
        "WHERE d.dncide = ?"
    )
    EE_MAX_LOG = f"SELECT ISNULL(MAX(ide), 0) FROM dbo.log {_CON_BLOQUEO}"
    EE_INSERT_LOG = (
        f"INSERT INTO dbo.log ({', '.join(LOG_COLUMNAS)}) VALUES ({_marcas(len(LOG_COLUMNAS))})"
    )
    #: R37: las filas de fase 0 de todos los ambitos de las partidas tocadas.
    EE_RELEER_FILAS = (
        "SELECT ide, paride, amb, can, pre, haymed, DATALENGTH(med), haydes, CAST(des AS varchar(max)) "
        "FROM dbo.obrparpre WHERE obride = ? AND fas = ? AND paride IN ({marcas})"
    )
    #: R37: los nodos creados y editados, con todo lo que se escribe.
    EE_RELEER_NODOS = (
        "SELECT ide, padide, pos, tip, cod, res, unimed, CAST(tex AS varchar(max)), tipcos, ctride, caaide, haydes "
        "FROM dbo.obrparpar WHERE obride = ? AND ide IN ({marcas})"
    )
    #: R37: `can` de las lineas de compras tocadas.
    EE_RELEER_COMPRAS = "SELECT ide, can FROM dbo.dncpro WHERE dncide = ? AND ide IN ({marcas})"
    EE_RELEER_LOG = (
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
        """Todas las constantes, las de `IN` y `VALUES` con un elemento."""
        uno = {"marcas": "?"}
        return (
            cls.LE1_USUARIO, cls.LE2_OBRA, cls.LE3_CABECERAS, cls.LE4_ARBOL, cls.LE5_FILAS.format(**uno),
            cls.LE6_AMBITOS.format(**uno), cls.LE7_NATURALEZAS.format(**uno), cls.LE8_COMPRAS.format(**uno),
            cls.EE_APPLOCK, cls.EE_CABECERAS, cls.EE_ARBOL, cls.EE_FILAS.format(**uno), cls.EE_COMPRAS.format(**uno),
            cls.EE_UPDATE_NODOS.format(valores="(?, ?, ?, ?)"), cls.EE_MAX_OBRPARPAR,
            cls.EE_INSERT_OBRPARPAR.format(valores=cls.FILA_OBRPARPAR),
            cls.EE_UPDATE_CANPRE.format(valores="(?, ?, ?)"), cls.EE_UPDATE_DES.format(valores="(?, ?, ?)"),
            cls.EE_BORRAR_MED.format(valores="(?)"), cls.EE_MAX_OBRPARPRE,
            cls.EE_INSERT_OBRPARPRE.format(valores=cls.FILA_OBRPARPRE),
            cls.EE_UPDATE_COMPRAS.format(valores="(?, ?)"), cls.EE_MAX_LOG, cls.EE_INSERT_LOG,
            cls.EE_RELEER_FILAS.format(**uno), cls.EE_RELEER_NODOS.format(**uno),
            cls.EE_RELEER_COMPRAS.format(**uno), cls.EE_RELEER_LOG,
        )

    # --- Lecturas -----------------------------------------------------------------

    def usuario(self, usu: str) -> tuple[str, list[Any]]:
        return self.LE1_USUARIO, [usu]

    def obra(self, emp: int, cod: str) -> tuple[str, list[Any]]:
        return self.LE2_OBRA, [TIP_OBRA, emp, cod, SIN_BAJA]

    def cabeceras(self, obride: int, *, bloqueo: bool = False) -> tuple[str, list[Any]]:
        return (self.EE_CABECERAS if bloqueo else self.LE3_CABECERAS), [obride, FASE, *AMBITOS_DE_TRABAJO]

    def arbol(self, obride: int, *, desde: int, pagina: int, bloqueo: bool = False) -> tuple[str, list[Any]]:
        return (self.EE_ARBOL if bloqueo else self.LE4_ARBOL), [pagina, obride, desde]

    def filas(self, obride: int, amb: int, parides: list[int], *, bloqueo: bool = False) -> tuple[str, list[Any]]:
        sql = (self.EE_FILAS if bloqueo else self.LE5_FILAS).format(marcas=_marcas(len(parides)))
        return self._validar(sql), [obride, amb, FASE, *parides]

    def ambitos(self, obride: int, parides: list[int]) -> tuple[str, list[Any]]:
        return self._validar(self.LE6_AMBITOS.format(marcas=_marcas(len(parides)))), [obride, *parides]

    def naturalezas(self, codigos: list[str]) -> tuple[str, list[Any]]:
        return self._validar(self.LE7_NATURALEZAS.format(marcas=_marcas(len(codigos)))), list(codigos)

    def compras(self, dncide: int, parides: list[int], *, bloqueo: bool = False) -> tuple[str, list[Any]]:
        sql = (self.EE_COMPRAS if bloqueo else self.LE8_COMPRAS).format(marcas=_marcas(len(parides)))
        return self._validar(sql), [dncide, *parides]

    # --- Escritura ------------------------------------------------------------------

    def applock(self, recurso: str, timeout_ms: int) -> tuple[str, list[Any]]:
        return self.EE_APPLOCK, [recurso, timeout_ms]

    def insertar_obrparpar(self, filas: int) -> str:
        return self._validar(self.EE_INSERT_OBRPARPAR.format(valores=", ".join([self.FILA_OBRPARPAR] * filas)))

    def insertar_obrparpre(self, filas: int) -> str:
        return self._validar(self.EE_INSERT_OBRPARPRE.format(valores=", ".join([self.FILA_OBRPARPRE] * filas)))

    def releer_filas(self, obride: int, parides: list[int]) -> tuple[str, list[Any]]:
        return self._validar(self.EE_RELEER_FILAS.format(marcas=_marcas(len(parides)))), [obride, FASE, *parides]

    def releer_nodos(self, obride: int, ides: list[int]) -> tuple[str, list[Any]]:
        return self._validar(self.EE_RELEER_NODOS.format(marcas=_marcas(len(ides)))), [obride, *ides]

    def releer_compras(self, dncide: int, ides: list[int]) -> tuple[str, list[Any]]:
        return self._validar(self.EE_RELEER_COMPRAS.format(marcas=_marcas(len(ides)))), [dncide, *ides]

    def releer_log(self, ide: int) -> tuple[str, list[Any]]:
        return self.EE_RELEER_LOG, [ide]


# --------------------------------------------------------------------------- #
# T4 · Obra y cabecera (R8, D10)
# --------------------------------------------------------------------------- #

#: Decimales de Sigrid si la obra no los trae (los de 401 obras medidas, PR22).
DECIMALES_CANTIDAD = 3
DECIMALES_PRECIO = 2
DECIMALES_MEDICION = 2


def _entero(valor: Any) -> int:
    return int(valor or 0)


def _decimales(valor: Any, defecto: int) -> int:
    return defecto if valor is None else int(valor)


@dataclass(frozen=True)
class Obra:
    """La obra (LE2): `con` 42 sin baja con sus decimales y su necesidad."""

    ide: int
    cod: str
    res: str | None
    decc: int
    decp: int
    decmd: int
    dncide: int


def obra_unica(filas: Sequence[Sequence[Any]]) -> Obra:
    """R8: exactamente una obra sin baja de la empresa con ese codigo."""
    if len(filas) != 1:
        raise PresupuestoError(
            f"La obra no es una obra sin baja de la empresa ({len(filas)} coincidencias).",
            codigo="obra_no_encontrada",
        )
    ide, cod, res, decc, decp, decmd, dncide = filas[0]
    return Obra(ide=int(ide), cod=str(cod).strip(), res=res, decc=_decimales(decc, DECIMALES_CANTIDAD),
                decp=_decimales(decp, DECIMALES_PRECIO), decmd=_decimales(decmd, DECIMALES_MEDICION),
                dncide=_entero(dncide))


def validar_cabecera(filas: Sequence[Sequence[Any]], ambito: int) -> frozenset[int]:
    """R8 (D10) sobre las filas de LE3 (`amb`, `act`, `est`): la cabecera del
    ambito pedido existe, activa y abierta. Devuelve los ambitos de trabajo con
    cabecera `act` 1 y `est` 0, los unicos con filas vacias (R13, D4b)."""
    por_ambito = {_entero(f[0]): (_entero(f[1]), _entero(f[2])) for f in filas}
    if ambito not in por_ambito:
        raise PresupuestoError("La obra no tiene fila de obrfasamb en ese ambito y la fase 0.",
                               codigo="fase_sin_cabecera")
    act, est = por_ambito[ambito]
    if act != 1:
        raise PresupuestoError("La fase 0 de ese ambito no esta activa.", codigo="fase_no_activa")
    if est != 0:
        raise PresupuestoError("La fase 0 de ese ambito esta cerrada.", codigo="fase_cerrada")
    return frozenset(amb for amb, (act, est) in por_ambito.items() if act == 1 and est == 0)


# --------------------------------------------------------------------------- #
# T5 · Resolver los nodos (R9, R10). El arbol (LE4) se resuelve en Python.
# --------------------------------------------------------------------------- #

TIP_CAPITULO = 0
TIP_PARTIDA = 1
TIPOS = {"capitulo": TIP_CAPITULO, "partida": TIP_PARTIDA}
#: R10: `candidatos` de un padre o codigo ambiguo, como mucho estos `ide`.
MAX_CANDIDATOS = 20


@dataclass(frozen=True)
class Nodo:
    """Una fila de `obrparpar` (LE4): capitulo (`tip` 0) o partida (`tip` 1)."""

    ide: int
    padide: int
    tip: int
    cod: str
    pos: int
    res: str | None
    unimed: str | None
    tex: str | None
    formul: str | None
    tipcos: int
    ctride: int
    caaide: int


def nodo_de_fila(fila: Sequence[Any]) -> Nodo:
    """Una fila de LE4 / EE_ARBOL, en el orden de su `SELECT`."""
    ide, padide, tip, cod, pos, res, unimed, tex, formul, tipcos, ctride, caaide = fila
    return Nodo(ide=int(ide), padide=_entero(padide), tip=_entero(tip), cod=str(cod or ""), pos=_entero(pos),
                res=res, unimed=unimed, tex=tex, formul=formul, tipcos=_entero(tipcos), ctride=_entero(ctride),
                caaide=_entero(caaide))


@dataclass(frozen=True)
class Resuelto:
    """R9: un nodo de la peticion resuelto. Existente: `ide` y `existente`.
    Nuevo: `ide` None y su padre por `padre_ide` (0 en la raiz) o, si el padre
    es otro nodo nuevo de la peticion, por `padre_indice`."""

    indice: int
    entrada: NodoIn
    tip: int
    codigo: str
    ide: int | None = None
    existente: Nodo | None = None
    padre_ide: int | None = None
    padre_indice: int | None = None

    @property
    def nuevo(self) -> bool:
        return self.ide is None


@dataclass(frozen=True)
class Resolucion:
    #: Uno por nodo de la peticion, en su orden; None si el nodo fallo.
    resueltos: list[Resuelto | None]
    fallos: list[dict[str, Any]]


def clave(texto: Any) -> str:
    """R9 (Fh14): como `cod = ?` en la base, sin mayusculas ni blancos finales."""
    return str(texto or "").rstrip().casefold()


def fallo(indice: int, entrada: NodoIn, codigo: str, **extra: Any) -> dict[str, Any]:
    return {"indice": indice, "ref": entrada.ref, "codigo_fallo": codigo, **extra}


class _Resolutor:
    def __init__(self, arbol: Sequence[Nodo], nodos: Sequence[NodoIn]) -> None:
        self.nodos = nodos
        self.por_ide = {nodo.ide: nodo for nodo in arbol}
        self.por_codigo: dict[str, list[Nodo]] = {}
        self.hijos: dict[tuple[int, str], list[Nodo]] = {}
        for nodo in arbol:
            self.por_codigo.setdefault(clave(nodo.cod), []).append(nodo)
            self.hijos.setdefault((nodo.padide, clave(nodo.cod)), []).append(nodo)
        self.refs = {nodo.ref: i for i, nodo in enumerate(nodos) if nodo.ref is not None}
        self.memo: dict[int, Resuelto | None] = {}
        self.visitando: set[int] = set()
        self.fallos: list[dict[str, Any]] = []

    def _fallo(self, indice: int, codigo: str, **extra: Any) -> None:
        self.fallos.append(fallo(indice, self.nodos[indice], codigo, **extra))

    def resolver(self, indice: int) -> Resuelto | None:
        if indice not in self.memo:
            self.visitando.add(indice)
            self.memo[indice] = self._resolver(indice)
            self.visitando.discard(indice)
        return self.memo[indice]

    def _resolver(self, indice: int) -> Resuelto | None:
        entrada = self.nodos[indice]
        if entrada.ide is not None:
            existente = self.por_ide.get(entrada.ide)
            if existente is None:
                self._fallo(indice, "nodo_no_encontrado")
                return None
            if existente.tip != TIP_PARTIDA and entrada.tiene_fila:
                self._fallo(indice, "no_es_partida")
                return None
            return Resuelto(indice=indice, entrada=entrada, tip=existente.tip, codigo=existente.cod.strip(),
                            ide=existente.ide, existente=existente, padre_ide=existente.padide)
        padre = self._padre(indice, entrada)
        if padre is None:
            return None
        padre_ide, padre_indice = padre
        tip = TIPOS[str(entrada.tipo)]
        codigo = str(entrada.codigo)
        nuevo = Resuelto(indice=indice, entrada=entrada, tip=tip, codigo=codigo, padre_ide=padre_ide,
                         padre_indice=padre_indice)
        if padre_ide is None:
            return nuevo
        iguales = self.hijos.get((padre_ide, clave(codigo)), [])
        if len(iguales) > 1:
            self._fallo(indice, "codigo_ambiguo", candidatos=sorted(n.ide for n in iguales)[:MAX_CANDIDATOS])
            return None
        if not iguales:
            return nuevo
        existente = iguales[0]
        if existente.tip != tip:
            self._fallo(indice, "tipo_distinto")
            return None
        return Resuelto(indice=indice, entrada=entrada, tip=tip, codigo=existente.cod.strip(), ide=existente.ide,
                        existente=existente, padre_ide=padre_ide)

    def _padre(self, indice: int, entrada: NodoIn) -> tuple[int | None, int | None] | None:
        """`(padre_ide, None)` si el padre existe o es la raiz (0); `(None, j)` si
        es el nodo nuevo `j` de la peticion; None si fallo."""
        if entrada.padre_ide is not None:
            padre = self.por_ide.get(entrada.padre_ide)
            if padre is None:
                self._fallo(indice, "padre_no_encontrado")
                return None
            if padre.tip != TIP_CAPITULO:
                self._fallo(indice, "padre_no_es_capitulo")
                return None
            return padre.ide, None
        if entrada.padre_codigo is not None:
            todos = self.por_codigo.get(clave(entrada.padre_codigo), [])
            capitulos = [n for n in todos if n.tip == TIP_CAPITULO]
            if not capitulos:
                self._fallo(indice, "padre_no_es_capitulo" if todos else "padre_no_encontrado")
                return None
            if len(capitulos) > 1:
                self._fallo(indice, "padre_ambiguo",
                            candidatos=sorted(n.ide for n in capitulos)[:MAX_CANDIDATOS])
                return None
            return capitulos[0].ide, None
        if entrada.padre_ref is not None:
            j = self.refs.get(entrada.padre_ref)
            if j is None:
                self._fallo(indice, "ref_desconocida")
                return None
            if j in self.visitando:
                self._fallo(indice, "ref_circular")
                return None
            padre_resuelto = self.resolver(j)
            if padre_resuelto is None:
                return None
            if padre_resuelto.tip != TIP_CAPITULO:
                self._fallo(indice, "padre_no_es_capitulo")
                return None
            return (padre_resuelto.ide, None) if not padre_resuelto.nuevo else (None, j)
        return 0, None


def _clave_de_nodo(resuelto: Resuelto) -> tuple[Any, ...]:
    if not resuelto.nuevo:
        return ("ide", resuelto.ide)
    return ("nuevo", resuelto.padre_ide, resuelto.padre_indice, clave(resuelto.codigo))


def resolver(arbol: Sequence[Nodo], nodos: Sequence[NodoIn]) -> Resolucion:
    """R9-R10: resuelve cada nodo y acumula TODOS los fallos (`indice`, `ref`,
    `codigo_fallo` y, si aplica, `candidatos`), en el orden de `nodos`. El mismo
    nodo dos veces (por `ide`, por codigo o nuevo bajo el mismo padre) es
    `nodo_repetido` en la segunda aparicion."""
    resolutor = _Resolutor(arbol, nodos)
    resueltos: list[Resuelto | None] = [resolutor.resolver(i) for i in range(len(nodos))]
    vistos: set[tuple[Any, ...]] = set()
    for i, resuelto in enumerate(resueltos):
        if resuelto is None:
            continue
        clave_nodo = _clave_de_nodo(resuelto)
        if clave_nodo in vistos:
            resolutor._fallo(i, "nodo_repetido")
            resueltos[i] = None
        vistos.add(clave_nodo)
    fallos = sorted(resolutor.fallos, key=lambda f: f["indice"])
    return Resolucion(resueltos=resueltos, fallos=fallos)


def orden_de_creacion(resueltos: Sequence[Resuelto | None]) -> list[list[int]]:
    """R33: los nodos nuevos por niveles (un padre nuevo siempre en un nivel
    anterior a sus hijos), cada nivel en el orden de la peticion."""
    niveles: dict[int, int] = {}

    def nivel(i: int) -> int:
        if i not in niveles:
            resuelto = resueltos[i]
            assert resuelto is not None and resuelto.nuevo
            niveles[i] = 0 if resuelto.padre_indice is None else nivel(resuelto.padre_indice) + 1
        return niveles[i]

    nuevos = [r.indice for r in resueltos if r is not None and r.nuevo]
    por_nivel: dict[int, list[int]] = {}
    for i in nuevos:
        por_nivel.setdefault(nivel(i), []).append(i)
    return [por_nivel[k] for k in sorted(por_nivel)]


# --------------------------------------------------------------------------- #
# T6 · Estructura nueva (R12, R13; formatos.md §4). T0 la confirma en el
# escritorio; mientras, lo medido en produccion (PR7, PR8, PR28).
# --------------------------------------------------------------------------- #

#: R12 (PR8): `pos` de un nodo nuevo = mayor de sus hermanos + 128, o 128.
PASO_POS = 128


def texto_de_nodo(texto: str | None) -> str | None:
    """R11-R12 (Fh14): `obrparpar.tex` con CRLF; `''` es NULL."""
    if not texto:
        return None
    return texto.replace("\r\n", "\n").replace("\n", "\r\n")


@dataclass(frozen=True)
class NodoNuevo:
    """R12: un nodo que se crea, con su `pos` y lo que hereda del padre."""

    indice: int
    tip: int
    cod: str
    res: str
    tex: str | None
    unimed: str
    pos: int
    padre_ide: int | None
    padre_indice: int | None
    heredado: dict[str, int]


def nodos_nuevos(arbol: Sequence[Nodo], resueltos: Sequence[Resuelto | None]) -> dict[int, NodoNuevo]:
    """R12: por cada nodo nuevo, por niveles y en el orden de la peticion dentro
    de cada nivel (los hermanos estan en el mismo nivel), su `pos` (PR8: los
    hermanos existentes y los ya creados en esta peticion) y `tipcos`, `ctride` y
    `caaide` del padre (0 en la raiz; los del padre nuevo si lo es)."""
    por_ide = {nodo.ide: nodo for nodo in arbol}
    maximo: dict[tuple[str, int], int] = {}
    for nodo in arbol:
        clave_padre = ("ide", nodo.padide)
        maximo[clave_padre] = max(maximo.get(clave_padre, 0), nodo.pos)
    nuevos: dict[int, NodoNuevo] = {}
    for indice in [i for nivel in orden_de_creacion(resueltos) for i in nivel]:
        resuelto = resueltos[indice]
        assert resuelto is not None
        if resuelto.padre_indice is not None:
            clave_padre = ("nuevo", resuelto.padre_indice)
            heredado = dict(nuevos[resuelto.padre_indice].heredado)
        else:
            padre_ide = int(resuelto.padre_ide or 0)
            clave_padre = ("ide", padre_ide)
            padre = por_ide.get(padre_ide)
            heredado = {"tipcos": padre.tipcos, "ctride": padre.ctride, "caaide": padre.caaide} if padre else {
                "tipcos": 0, "ctride": 0, "caaide": 0}
        pos = maximo.get(clave_padre, 0) + PASO_POS
        maximo[clave_padre] = pos
        entrada = resuelto.entrada
        nuevos[resuelto.indice] = NodoNuevo(
            indice=resuelto.indice, tip=resuelto.tip, cod=resuelto.codigo, res=str(entrada.resumen),
            tex=texto_de_nodo(entrada.texto), unimed=entrada.unidad or "", pos=pos, padre_ide=resuelto.padre_ide,
            padre_indice=resuelto.padre_indice, heredado=heredado,
        )
    return nuevos


def fila_obrparpar(nuevo: NodoNuevo, *, ide: int, padide: int, obride: int, haydes: int) -> dict[str, Any]:
    """R12: los parametros de la fila nueva, en el orden de `PARAMETROS_OBRPARPAR`
    (el resto de columnas va a 0 o `''` en el SQL)."""
    valores = {
        "ide": ide, "obride": obride, "padide": padide, "pos": nuevo.pos, "tip": nuevo.tip, "cod": nuevo.cod,
        "res": nuevo.res, "tex": nuevo.tex, "unimed": nuevo.unimed, "haydes": haydes, **nuevo.heredado,
    }
    return {columna: valores[columna] for columna in PARAMETROS_OBRPARPAR}


def filas_vacias(ambito: int, abiertos: frozenset[int]) -> tuple[list[int], list[int]]:
    """R13 (D4b): para una partida nueva, los ambitos de trabajo distintos del
    pedido con cabecera de fase 0 `act` 1 y `est` 0 (se crean) y los demas (se
    omiten con aviso). Nunca el master (8, 9, 11) ni fases > 0."""
    otros = [amb for amb in AMBITOS_DE_TRABAJO if amb != ambito]
    return [amb for amb in otros if amb in abiertos], [amb for amb in otros if amb not in abiertos]


# --------------------------------------------------------------------------- #
# T7 · Editar un nodo existente (R11, D3, D14)
# --------------------------------------------------------------------------- #


def _igual(actual: str | None, nuevo: str | None) -> bool:
    """R11 (Fh14): `''` = NULL y CRLF = LF; el resto, letra a letra."""
    return (actual or "").replace("\r\n", "\n") == (nuevo or "").replace("\r\n", "\n")


@dataclass(frozen=True)
class EdicionNodo:
    """R11: los tres textos del nodo tal como quedan; `campos`, los que cambian."""

    ide: int
    campos: list[str]
    res: str | None
    unimed: str | None
    tex: str | None


def cambios_de_nodo(resuelto: Resuelto) -> EdicionNodo | None:
    """R11: `res`, `unimed` y `tex` de un nodo existente, solo si alguno difiere.
    Nunca `cod`, padre ni `pos`. Un nodo nuevo no se edita (se crea)."""
    existente = resuelto.existente
    if existente is None:
        return None
    entrada = resuelto.entrada
    campos: list[str] = []
    res, unimed, tex = existente.res, existente.unimed, existente.tex
    if entrada.resumen is not None and not _igual(existente.res, entrada.resumen):
        campos.append("resumen")
        res = entrada.resumen
    if entrada.unidad is not None and not _igual(existente.unimed, entrada.unidad):
        campos.append("unidad")
        unimed = entrada.unidad
    if entrada.texto is not None and not _igual(existente.tex, entrada.texto):
        campos.append("texto")
        tex = texto_de_nodo(entrada.texto)
    if not campos:
        return None
    return EdicionNodo(ide=existente.ide, campos=campos, res=res, unimed=unimed, tex=tex)


def aviso_nodo_comun(indice: int, edicion: EdicionNodo, ambitos: Sequence[int]) -> dict[str, Any]:
    """R11 (D14): el arbol es comun; se dice en que ambitos tiene filas el nodo."""
    return {"codigo": "nodo_comun_modificado", "indice": indice, "ide": edicion.ide, "campos": list(edicion.campos),
            "ambitos": sorted(set(ambitos))}


# --------------------------------------------------------------------------- #
# T10 · La fila de la partida en el ambito pedido (R14-R21; D5, D13)
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class Fila:
    """Una fila de `obrparpre` del ambito pedido y fase 0 (LE5 / EE_FILAS)."""

    ide: int
    paride: int
    can: float | None
    pre: float | None
    haymed: int
    med_bytes: int | None
    haydes: int
    des: str | None
    planif: str | None


def fila_de(fila: Sequence[Any]) -> Fila:
    """Una fila de LE5 / EE_FILAS, en el orden de su `SELECT`."""
    ide, paride, can, pre, haymed, med_bytes, haydes, des, planif = fila
    return Fila(ide=int(ide), paride=int(paride), can=can, pre=pre, haymed=_entero(haymed), med_bytes=med_bytes,
                haydes=_entero(haydes), des=des, planif=planif)


@dataclass
class PlanFila:
    """R14: lo que queda de la fila (obra, partida, ambito, 0). `can` y `pre` en
    `Decimal`; `campos`, lo que cambia de cara a la app."""

    indice: int
    paride: int | None
    ide: int | None
    nueva: bool
    can: Decimal
    pre: Decimal
    des: str | None
    haydes: int
    can_antes: Decimal = Decimal(0)
    pre_antes: Decimal = Decimal(0)
    cambia_can: bool = False
    cambia_pre: bool = False
    cambia_des: bool = False
    borrar_med: bool = False
    con_reparto: bool = False
    campos: list[str] = field(default_factory=list)
    precio_calculado: Decimal | None = None
    lineas: list[dict[str, Any]] | None = None
    avisos: list[dict[str, Any]] = field(default_factory=list)
    #: R27: `dncpro.ide` -> `can` nueva, solo las que cambian.
    compras: dict[int, Decimal] = field(default_factory=dict)

    @property
    def cambia(self) -> bool:
        return (self.nueva or self.cambia_can or self.cambia_pre or self.cambia_des or self.borrar_med
                or bool(self.compras))


@dataclass
class ResultadoFila:
    plan: PlanFila | None
    fallos: list[dict[str, Any]] = field(default_factory=list)


def _fallos_de_naturaleza(resuelto: Resuelto, naturalezas: Mapping[str, tuple[str, str]]) -> list[dict[str, Any]]:
    entrada = resuelto.entrada
    lista = entrada.descomposicion or entrada.cambios_descomposicion or []
    return [fallo(resuelto.indice, entrada, "naturaleza_no_encontrada", linea=posicion)
            for posicion, linea in enumerate(lista, start=1)
            if linea.naturaleza is not None and clave_naturaleza(linea.naturaleza) not in naturalezas]


def cambios_de_fila(
    resuelto: Resuelto, actual: Fila | None, obra: Obra, ambito: int, *,
    naturalezas: Mapping[str, tuple[str, str]], compras: Sequence[LineaCompra],
) -> ResultadoFila:
    """R14-R21 sobre una partida (nueva o existente) con algo de fila. Devuelve
    el plan de su fila del ambito pedido o sus fallos (R10), todos juntos."""
    entrada = resuelto.entrada
    if resuelto.tip != TIP_PARTIDA or not (entrada.tiene_fila or resuelto.nuevo):
        return ResultadoFila(plan=None)
    if actual is None and entrada.medicion is None:
        return ResultadoFila(plan=None, fallos=[fallo(resuelto.indice, entrada, "partida_sin_fila")])
    fallos: list[dict[str, Any]] = []
    formul = resuelto.existente.formul if resuelto.existente else ""
    if entrada.precio is not None and (formul or "").strip():
        fallos.append(fallo(resuelto.indice, entrada, "partida_con_formula"))
    can_antes = decimal_de_sigrid(actual.can) if actual else Decimal(0)
    pre_antes = decimal_de_sigrid(actual.pre) if actual else Decimal(0)
    plan = PlanFila(indice=resuelto.indice, paride=resuelto.ide, ide=actual.ide if actual else None,
                    nueva=actual is None, can=can_antes, pre=pre_antes, des=actual.des if actual else None,
                    haydes=actual.haydes if actual else 0, can_antes=can_antes, pre_antes=pre_antes,
                    con_reparto=bool(actual and tiene_reparto(actual.planif)))
    # Medicion (R15, R17-R19; D5b a: sin desglose nuevo).
    desglosada = bool(actual and actual.haymed == 1)
    if entrada.desglose_existente == "borrar" and desglosada:
        plan.borrar_med = True
        plan.campos.append("desglose")
    if entrada.medicion is not None:
        medicion = a_decimal(entrada.medicion)
        if desglosada and entrada.desglose_existente is None and medicion != can_antes:
            fallos.append(fallo(resuelto.indice, entrada, "medicion_desglosada"))
        plan.can = medicion
    plan.cambia_can = plan.nueva or plan.can != can_antes
    if plan.cambia_can and not plan.nueva:
        plan.campos.append("medicion")
    # Descomposicion (R20, R22-R25).
    fallos += _plan_de_des(resuelto, actual, obra, plan, naturalezas)
    # Planificacion de compras de COSTE (R27, D16).
    if ambito == 3 and plan.cambia_can and not plan.nueva and obra.dncide and compras:
        recalculo = cantidades_de_compras(compras, plan.can, obra.decc)
        plan.compras = recalculo.cambios
        plan.avisos.append({"codigo": "planificacion_compras_recalculada", "indice": plan.indice,
                            "lineas": recalculo.lineas, "adjudicadas": recalculo.adjudicadas,
                            "sin_tocar": recalculo.sin_tocar})
    # Precio (R28, D7b) y avisos (R30).
    _precio(entrada.precio, ambito, obra, plan, compras)
    plan.cambia_pre = plan.nueva or plan.pre != pre_antes
    if plan.cambia_pre and not plan.nueva:
        plan.campos.append("precio")
    if plan.con_reparto and (plan.cambia_can or plan.cambia_pre):
        plan.avisos.append({"codigo": "importe_planificado_cambia", "indice": plan.indice})
    if ambito in (5, 7):
        plan.lineas = lineas(leer_des(plan.des))
    return ResultadoFila(plan=None if fallos else plan, fallos=fallos)


def _aviso_precio(codigo: str, plan: PlanFila, pedido: Decimal, calculado: Decimal) -> dict[str, Any]:
    return {"codigo": codigo, "indice": plan.indice, "pedido": float(pedido), "calculado": float(calculado)}


def _precio(
    precio: float | None, ambito: int, obra: Obra, plan: PlanFila, compras: Sequence[LineaCompra]
) -> None:
    """R28 (D7b, Fh2, Fh11). En 5 y 7 manda el precio de la app; sin `precio`,
    la suma de las lineas solo en una fila nueva (hay obras con coeficiente) y
    aviso si la suma calculable no cuadra. En 3, el calculado de `dncpro` si la
    partida tiene lineas; si no, el de la app."""
    pedido = None if precio is None else a_decimal(precio)
    if ambito == 3:
        calculado = precio_compras(compras, obra.decp)
        plan.precio_calculado = calculado
        if pedido is None:
            return
        plan.pre = pedido if calculado is None else calculado
        if calculado is not None and calculado != pedido:
            plan.avisos.append(_aviso_precio("precio_recalculado", plan, pedido, calculado))
        return
    suma = precio_des(leer_des(plan.des), obra.decp)
    plan.precio_calculado = suma
    if pedido is not None:
        plan.pre = pedido
    elif plan.nueva:
        plan.pre = suma if suma is not None else Decimal(0)
        return
    elif not plan.cambia_des:
        return
    if suma is not None and suma != plan.pre:
        plan.avisos.append(_aviso_precio("descomposicion_no_cuadra", plan, plan.pre, suma))


def aviso_proporcionales(ambito: int, planes: Sequence[PlanFila], arbol: Sequence[Nodo]) -> list[dict[str, Any]]:
    """R29 (Fh9): si cambia el total de VENTA y la obra tiene partidas con
    formula, sus proporcionales de COSTE quedan por recalcular."""
    if ambito != 7 or not any((nodo.formul or "").strip() for nodo in arbol):
        return []
    antes = sum((p.can_antes * p.pre_antes for p in planes if not p.nueva), Decimal(0))
    despues = sum((p.can * p.pre for p in planes), Decimal(0))
    return [{"codigo": "proporcionales_por_recalcular"}] if antes != despues else []


def _plan_de_des(
    resuelto: Resuelto, actual: Fila | None, obra: Obra, plan: PlanFila, naturalezas: Mapping[str, tuple[str, str]],
) -> list[dict[str, Any]]:
    entrada = resuelto.entrada
    registros = leer_des(actual.des if actual else None)
    nueva_des: list[Any] | None = None
    try:
        if entrada.descomposicion is not None or entrada.cambios_descomposicion is not None:
            if tiene_enlace_de_compras(registros):
                return [fallo(resuelto.indice, entrada, "descomposicion_de_compras")]
            fallos = _fallos_de_naturaleza(resuelto, naturalezas)
            if fallos:
                return fallos
            if entrada.descomposicion is not None:
                nueva_des = descomposicion_entera(entrada.descomposicion, naturalezas, plan.can, obra.decc, obra.decp)
            else:
                resultado = aplicar_cambios_des(
                    registros, entrada.cambios_descomposicion or [], naturalezas, plan.can, obra.decc, obra.decp,
                    recalcular=plan.cambia_can and not plan.nueva)
                if resultado.fallos:
                    return [fallo(resuelto.indice, entrada, codigo, linea=posicion)
                            for posicion, codigo in resultado.fallos]
                if resultado.ya_presentes:
                    plan.avisos.append({"codigo": "lineas_ya_presentes", "indice": resuelto.indice,
                                        "k": resultado.ya_presentes})
                nueva_des = resultado.registros
        elif plan.cambia_can and registros:
            nueva_des = recalcular_cantidades(registros, plan.can, obra.decc)
    except DesNoLegible:
        return [fallo(resuelto.indice, entrada, "descomposicion_no_legible")]
    if nueva_des is not None:
        texto = texto_des(nueva_des)
        plan.cambia_des = texto != plan.des
        plan.des, plan.haydes = texto, 1 if texto else 0
        if plan.cambia_des and (entrada.descomposicion is not None or entrada.cambios_descomposicion is not None):
            plan.campos.append("descomposicion")
    return []


# --------------------------------------------------------------------------- #
# T13 · El plan entero y sus topes (R7, D11, D24)
# --------------------------------------------------------------------------- #


@dataclass
class Plan:
    """Todo lo que se escribiria: nodos nuevos (por indice de la peticion) y su
    orden por niveles, nodos editados, la fila pedida de cada partida, los
    ambitos de las filas vacias de cada partida nueva y los avisos."""

    nuevos: dict[int, NodoNuevo]
    ediciones: dict[int, EdicionNodo]
    filas: dict[int, PlanFila]
    vacias: list[int]
    omitidas: list[int]
    niveles: list[list[int]] = field(default_factory=list)
    resueltos: list[Resuelto | None] = field(default_factory=list)
    avisos: list[dict[str, Any]] = field(default_factory=list)

    @property
    def partidas_nuevas(self) -> int:
        return sum(nuevo.tip == TIP_PARTIDA for nuevo in self.nuevos.values())

    @property
    def filas_a_escribir(self) -> int:
        """R7: nodos creados y editados + filas de `obrparpre` (la pedida que
        cambia y las vacias de cada partida nueva) + lineas de `dncpro`."""
        cambian = [fila for fila in self.filas.values() if fila.cambia]
        return (len(self.nuevos) + len(self.ediciones) + len(cambian)
                + self.partidas_nuevas * len(self.vacias) + sum(len(fila.compras) for fila in cambian))

    @property
    def cambia(self) -> bool:
        return self.filas_a_escribir > 0


def exigir_tope_de_nodos(nodos: int, tope: int) -> None:
    """R7 (D11): aun en previa."""
    if nodos > tope:
        raise PresupuestoError(f"La peticion trae {nodos} nodos y el tope es {tope}.", codigo="demasiados_nodos")


def exigir_tope_de_filas(filas: int, tope: int, *, commit: bool) -> None:
    """R7 (D24): solo al confirmar; la previa las devuelve en `filas_a_escribir`."""
    if commit and filas > tope:
        raise PresupuestoError(f"Habria que escribir {filas} filas y el tope al confirmar es {tope}.",
                               codigo="demasiadas_filas")


# --------------------------------------------------------------------------- #
# T14 · Bloques de INSERT y UPDATE (R33) y la fila del `log` (R36, D8)
# --------------------------------------------------------------------------- #

#: R33: como mucho 200 filas y 2.099 parametros por sentencia (SQL Server admite 2.100).
MAX_FILAS_POR_SENTENCIA = 200
MAX_PARAMETROS = 2099

LOG_OPE_PROCESO = 6
LOG_TAB = "con"
LOG_ORI = 0
LOG_EST = 1
LOG_ACCION = "Acción : Presupuesto (API)"
#: `log.res` es texto de 128 caracteres.
LARGO_RES_LOG = 128
#: R36: lo unico que puede llevar el texto del `log`: codigos y cifras.
RESUMEN_DEL_LOG: tuple[str, ...] = ("ambito", "creados", "editados", "filas", "compras")


def _trozos(filas: Sequence[Any], por_fila: int, fijos: int = 0) -> list[Sequence[Any]]:
    tamano = min(MAX_FILAS_POR_SENTENCIA, (MAX_PARAMETROS - fijos) // por_fila)
    return [filas[desde:desde + tamano] for desde in range(0, len(filas), tamano)]


def _en_bloques_insert(
    construir: Any, filas: Sequence[dict[str, Any]], columnas: tuple[str, ...]
) -> list[tuple[str, list[Any]]]:
    return [(construir(len(trozo)), [fila[c] for fila in trozo for c in columnas])
            for trozo in _trozos(filas, len(columnas))]


def en_bloques_insert_obrparpar(cs: PresupuestoStatements, filas: Sequence[dict[str, Any]]) -> list[tuple[str, list[Any]]]:
    """R33: `INSERT` de `obrparpar` por bloques, en el orden recibido (el que
    llama los da por niveles: padres antes)."""
    return _en_bloques_insert(cs.insertar_obrparpar, filas, PARAMETROS_OBRPARPAR)


def en_bloques_insert_obrparpre(cs: PresupuestoStatements, filas: Sequence[dict[str, Any]]) -> list[tuple[str, list[Any]]]:
    return _en_bloques_insert(cs.insertar_obrparpre, filas, PARAMETROS_OBRPARPRE)


def en_bloques_update(
    cs: PresupuestoStatements, plantilla: str, filas: Sequence[Sequence[Any]], filtros: Sequence[Any]
) -> list[tuple[str, list[Any]]]:
    """R33: `UPDATE ... JOIN (VALUES ...)` por bloques, con los filtros al final
    (`obride`; `amb` y `fas` en `obrparpre`; `dncide` en `dncpro`)."""
    if not filas:
        return []
    ancho = len(filas[0])
    fila_sql = f"({_marcas(ancho)})"
    return [(cs._validar(plantilla.format(valores=", ".join([fila_sql] * len(trozo)))),
             [valor for fila in trozo for valor in fila] + list(filtros))
            for trozo in _trozos(filas, ancho, len(filtros))]


def construir_log(
    *, emp: int, usu: str, obra_cod: str, obra_res: str | None, resumen: Mapping[str, int], referencia: str,
    instante: Any,
) -> dict[str, Any]:
    """R36 (D8): la fila del `log` como F-026: `ope` 6, `tab` `con`, `tip` 42,
    `cod` y `res` de la obra, hora de Madrid y `tex` solo con codigos y cifras.
    `ide` se pone dentro de la transaccion (`MAX` + 1)."""
    if tuple(resumen) != RESUMEN_DEL_LOG:
        raise ValueError("El resumen del log solo lleva ambito, creados, editados, filas y compras.")
    local = hora_local_de_madrid(instante)
    cifras = ", ".join(f"{clave_} {int(valor)}" if clave_ != "ambito" else f"ámbito {int(valor)}"
                       for clave_, valor in resumen.items())
    return {
        "ide": None, "emp": emp, "ori": LOG_ORI, "ope": LOG_OPE_PROCESO, "fec": int(f"{local:%Y%m%d}"),
        "hor": int(f"{local:%H%M%S}"), "usu": usu, "tab": LOG_TAB, "tip": TIP_OBRA, "cod": obra_cod,
        "res": str(obra_res or "")[:LARGO_RES_LOG], "tex": f"{LOG_ACCION}, {cifras}, ref {referencia}",
        "est": LOG_EST, "err": None,
    }


# --------------------------------------------------------------------------- #
# T15 · Planificar la peticion entera sobre lo leido (design §6)
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class Lectura:
    """Lo leido para planificar: ambitos de trabajo abiertos (LE3), arbol (LE4),
    filas del ambito pedido por `paride` (LE5), lineas de compras por `paride`
    (LE8), ambitos con fila de cada nodo (LE6) y naturalezas (LE7)."""

    abiertos: frozenset[int]
    arbol: list[Nodo]
    filas: dict[int, Fila]
    compras: dict[int, list[LineaCompra]]
    ambitos: dict[int, list[int]]
    naturalezas: dict[str, tuple[str, str]]


def partidas_a_leer(resolucion: Resolucion) -> list[int]:
    """Las partidas existentes cuya fila hay que leer (LE5, LE8)."""
    return [r.ide for r in resolucion.resueltos
            if r is not None and r.ide is not None and r.tip == TIP_PARTIDA and r.entrada.tiene_fila]


def nodos_editados(resolucion: Resolucion) -> list[int]:
    """Los nodos existentes que cambian de texto (LE6, para el aviso de R11)."""
    return [r.ide for r in resolucion.resueltos if r is not None and r.ide is not None and cambios_de_nodo(r)]


def naturalezas_pedidas(nodos: Sequence[NodoIn]) -> list[str]:
    """Las naturalezas de todas las lineas, sin repetir (LE7)."""
    return list(dict.fromkeys(
        linea.naturaleza for nodo in nodos for linea in (nodo.descomposicion or nodo.cambios_descomposicion or [])
        if linea.naturaleza is not None))


def planificar(nodos: Sequence[NodoIn], ambito: int, lectura: Lectura, obra: Obra) -> Plan:
    """R9-R30: resuelve, planifica nodos y filas y junta los avisos. Lanza
    `nodos_no_validos` con TODOS los fallos (R10)."""
    resolucion = resolver(lectura.arbol, nodos)
    fallos = list(resolucion.fallos)
    ediciones: dict[int, EdicionNodo] = {}
    filas: dict[int, PlanFila] = {}
    for resuelto in resolucion.resueltos:
        if resuelto is None:
            continue
        if (edicion := cambios_de_nodo(resuelto)) is not None:
            ediciones[resuelto.indice] = edicion
        ide = resuelto.ide
        resultado = cambios_de_fila(
            resuelto, lectura.filas.get(ide) if ide is not None else None, obra, ambito,
            naturalezas=lectura.naturalezas, compras=lectura.compras.get(ide, []) if ide is not None else [])
        fallos += resultado.fallos
        if resultado.plan is not None:
            filas[resuelto.indice] = resultado.plan
    if fallos:
        raise PresupuestoError("Hay nodos que no se pueden registrar.", codigo="nodos_no_validos",
                               details={"nodos": sorted(fallos, key=lambda f: f["indice"])})
    nuevos = nodos_nuevos(lectura.arbol, resolucion.resueltos)
    vacias, omitidas = filas_vacias(ambito, lectura.abiertos)
    plan = Plan(nuevos=nuevos, ediciones=ediciones, filas=filas, vacias=vacias, omitidas=omitidas,
                niveles=orden_de_creacion(resolucion.resueltos), resueltos=resolucion.resueltos)
    for resuelto in resolucion.resueltos:
        assert resuelto is not None
        i = resuelto.indice
        if i in ediciones:
            plan.avisos.append(aviso_nodo_comun(i, ediciones[i], lectura.ambitos.get(int(resuelto.ide or 0), [])))
        if i in nuevos and nuevos[i].padre_ide == 0:
            plan.avisos.append({"codigo": "nodo_en_raiz", "indice": i, "codigo_nodo": nuevos[i].cod})
        if i in filas:
            plan.avisos += filas[i].avisos
    if plan.partidas_nuevas and omitidas:
        plan.avisos.append({"codigo": "filas_vacias_omitidas", "ambitos": omitidas})
    plan.avisos += aviso_proporcionales(ambito, list(filas.values()), lectura.arbol)
    return plan
