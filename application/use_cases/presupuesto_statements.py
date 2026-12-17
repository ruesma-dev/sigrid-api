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

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from domain.models.presupuesto_models import PresupuestoError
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
            cls.EE_RELEER_FILAS.format(**uno), cls.EE_RELEER_LOG,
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
