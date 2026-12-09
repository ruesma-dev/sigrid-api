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

from typing import Any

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
    EP7_LOG = (
        "SELECT ide, emp, ori, ope, fec, hor, usu, tab, tip, cod, est, CAST(tex AS varchar(max)) "
        "FROM dbo.log WHERE ide = ?"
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
