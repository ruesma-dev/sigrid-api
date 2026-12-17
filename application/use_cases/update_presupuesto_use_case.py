# application/use_cases/update_presupuesto_use_case.py
"""
Caso de uso de `POST /api/sigrid/presupuesto` (F-023): el presupuesto de la
fase 0 de una obra en un ambito de trabajo (3 COSTE, 5 CERTIFICACION o 7
VENTA): arbol `obrparpar`, filas `obrparpre` y, en COSTE, `dncpro.can`.

Orden de design §6: tope de nodos (R7) → descomposicion en COSTE (R5) → llaves
del commit (R4) → `usu` (R6) → obra y cabeceras (R8) → arbol, filas, compras,
ambitos y naturalezas → plan con todos los fallos (R9-R30) → tope de filas con
`commit` (R7) → previa, `sin_cambios` o transaccion (R32-R37).

La app decide los datos de negocio; aqui se valida y se registra la mecanica de
Sigrid. Toda la aritmetica es de los modulos puros (`presupuesto_statements`,
`presupuesto_textos`, `presupuesto_compras`); aqui se lee, se orquesta y se
escribe.
"""
from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from application.use_cases.planificacion_statements import decimal_de_sigrid
from application.use_cases.presupuesto_compras import LineaCompra, linea_de
from application.use_cases.presupuesto_statements import (
    FASE,
    LOG_COLUMNAS,
    TIP_PARTIDA,
    Lectura,
    Obra,
    Plan,
    PlanFila,
    PresupuestoStatements,
    construir_log,
    en_bloques_insert_obrparpar,
    en_bloques_insert_obrparpre,
    en_bloques_update,
    exigir_tope_de_filas,
    exigir_tope_de_nodos,
    fila_de,
    fila_obrparpar,
    naturalezas_pedidas,
    nodo_de_fila,
    nodos_editados,
    obra_unica,
    partidas_a_leer,
    planificar,
    resolver,
    validar_cabecera,
)
from application.use_cases.presupuesto_textos import clave_naturaleza
from domain.models.presupuesto_models import PresupuestoError, PresupuestoRequest
from domain.models.sql_models import SqlReadRequest

logger = logging.getLogger(__name__)

ENDPOINT = "sigrid/presupuesto"
Lector = Callable[[tuple[str, list[Any]]], list[tuple[Any, ...]]]
#: LE4: paginas del arbol (PR14: hasta 26.812 nodos por obra).
PAGINA_ARBOL = 5000
#: LE5-LE8: como mucho tantos valores en un `IN (...)`.
BLOQUE_DE_LECTURA = 1000


def _ahora_utc() -> datetime:
    return datetime.now(UTC)


def _unicos(valores: Sequence[Any]) -> list[Any]:
    return list(dict.fromkeys(valores))


def _trozos(valores: Sequence[Any]) -> list[list[Any]]:
    return [list(valores[i:i + BLOQUE_DE_LECTURA]) for i in range(0, len(valores), BLOQUE_DE_LECTURA)]


def leer_arbol(leer: Lector, cs: PresupuestoStatements, obride: int, pagina: int, *, bloqueo: bool = False) -> list[Any]:
    """LE4 paginado por `ide`."""
    nodos: list[Any] = []
    desde = 0
    while True:
        filas = leer(cs.arbol(obride, desde=desde, pagina=pagina, bloqueo=bloqueo))
        nodos += [nodo_de_fila(f) for f in filas]
        if len(filas) < pagina:
            return nodos
        desde = int(filas[-1][0])


def leer_todo(
    leer: Lector, cs: PresupuestoStatements, request: PresupuestoRequest, obra: Obra, pagina: int, *,
    bloqueo: bool = False, ambitos: dict[int, list[int]] | None = None,
    naturalezas: dict[str, tuple[str, str]] | None = None,
) -> Lectura:
    """LE3-LE8 (o sus EE con `UPDLOCK, HOLDLOCK`). Dentro de la transaccion,
    los ambitos de cada nodo y las naturalezas se reutilizan de la previa."""
    abiertos = validar_cabecera(leer(cs.cabeceras(obra.ide, bloqueo=bloqueo)), request.ambito)
    arbol = leer_arbol(leer, cs, obra.ide, pagina, bloqueo=bloqueo)
    resolucion = resolver(arbol, request.nodos)
    partidas = partidas_a_leer(resolucion)
    filas = {}
    compras: dict[int, list[LineaCompra]] = {}
    for trozo in _trozos(partidas):
        for f in leer(cs.filas(obra.ide, request.ambito, trozo, bloqueo=bloqueo)):
            fila = fila_de(f)
            filas[fila.paride] = fila
        if request.ambito == 3 and obra.dncide:
            for f in leer(cs.compras(obra.dncide, trozo, bloqueo=bloqueo)):
                linea = linea_de(f)
                compras.setdefault(linea.paride, []).append(linea)
    if ambitos is None:
        ambitos = {}
        for trozo in _trozos(nodos_editados(resolucion)):
            for paride, amb in leer(cs.ambitos(obra.ide, trozo)):
                ambitos.setdefault(int(paride), []).append(int(amb))
    if naturalezas is None:
        naturalezas = {}
        for trozo in _trozos(naturalezas_pedidas(request.nodos)):
            encontradas: dict[str, list[tuple[str, str]]] = {}
            for cod, res in leer(cs.naturalezas(trozo)):
                encontradas.setdefault(clave_naturaleza(str(cod)), []).append((str(cod).rstrip(), str(res or "")))
            # R25: ninguna o varias es `naturaleza_no_encontrada` (no entra aqui).
            naturalezas.update({c: v[0] for c, v in encontradas.items() if len(v) == 1})
    return Lectura(abiertos=abiertos, arbol=arbol, filas=filas, compras=compras, ambitos=ambitos,
                   naturalezas=naturalezas)


def respuesta(
    request: PresupuestoRequest, obra: Obra, plan: Plan, *, estado: str, ides: dict[int, int] | None = None,
    duracion_ms: float | None = None,
) -> dict[str, Any]:
    """R38: la respuesta, igual en previa, `sin_cambios` y escritura. `ides`:
    indice de la peticion -> `ide` del nodo creado (solo tras escribir)."""
    ides = ides or {}
    nodos = []
    for resuelto in plan.resueltos:
        assert resuelto is not None
        i = resuelto.indice
        nuevo = plan.nuevos.get(i)
        fila = plan.filas.get(i)
        padre_ide = resuelto.padre_ide
        if nuevo is not None and nuevo.padre_indice is not None:
            padre_ide = ides.get(nuevo.padre_indice)
        nodos.append({
            "indice": i, "ref": resuelto.entrada.ref, "tipo": "partida" if resuelto.tip == TIP_PARTIDA else "capitulo",
            "codigo": resuelto.codigo, "ide": resuelto.ide if nuevo is None else ides.get(i),
            "padre_ide": padre_ide,
            "nodo": "creado" if nuevo else ("editado" if i in plan.ediciones else "existente"),
            "campos_nodo": list(plan.ediciones[i].campos) if i in plan.ediciones else [],
            "heredado": dict(nuevo.heredado) if nuevo else None,
            "fila": None if fila is None else ("creada" if fila.nueva else
                                               ("actualizada" if fila.cambia else "sin_cambios")),
            "filas_vacias": list(plan.vacias) if nuevo and nuevo.tip == TIP_PARTIDA else [],
            "campos": list(fila.campos) if fila else [],
            "precio_calculado": None if fila is None or fila.precio_calculado is None else float(fila.precio_calculado),
            "lineas": fila.lineas if fila else None,
        })
    filas = list(plan.filas.values())
    committed = estado == "actualizado"
    return {
        "ok": True, "estado": estado, "committed": committed, "dry_run": not committed,
        "obra": {"cod": obra.cod, "ide": obra.ide}, "ambito": request.ambito, "fase": request.fase,
        "referencia_externa": request.referencia_externa, "nodos": nodos,
        "resumen": {
            "nodos_creados": len(plan.nuevos), "nodos_editados": len(plan.ediciones),
            "filas_creadas": sum(f.nueva for f in filas),
            "filas_actualizadas": sum(f.cambia and not f.nueva for f in filas),
            "filas_vacias": plan.partidas_nuevas * len(plan.vacias),
            "lineas_compras": sum(len(f.compras) for f in filas),
            "filas_a_escribir": plan.filas_a_escribir, "duracion_transaccion_ms": duracion_ms,
        },
        "avisos": plan.avisos,
    }


class UpdatePresupuestoUseCase:
    def __init__(
        self,
        repository: Any,
        settings: Any,
        ahora_utc: Callable[[], datetime] = _ahora_utc,
        reloj: Callable[[], float] = time.monotonic,
    ) -> None:
        self._repo = repository
        self._settings = settings
        self._ahora_utc = ahora_utc
        self._reloj = reloj

    # ------------------------------------------------------------------ #
    # Orquestacion y traza (R39)
    # ------------------------------------------------------------------ #
    def run(self, request: PresupuestoRequest) -> dict[str, Any]:
        """Una traza por peticion: obra, `usu`, ambito, recuentos, `commit`,
        estado, codigos, duraciones y sentencias. NUNCA textos, comentarios,
        importes ni descomposiciones."""
        arranque = self._reloj()
        traza: dict[str, Any] = {
            "endpoint": ENDPOINT, "database": request.database, "obra": request.cod_obra, "usu": request.usu,
            "ambito": request.ambito, "commit": request.commit, "nodos": len(request.nodos),
            "duracion_transaccion_ms": None, "duracion_trabajo_ms": None, "sentencias": None,
        }
        try:
            resultado = self._ejecutar(request, traza, arranque)
        except PresupuestoError as exc:
            traza.update(resultado="error", codigo=exc.codigo,
                         codigos=_unicos([f["codigo_fallo"] for f in exc.details.get("nodos", [])]))
            self._trazar(traza, arranque)
            raise
        except Exception as exc:
            # El tipo y no el mensaje: puede citar valores de la peticion.
            traza.update(resultado="excepcion", codigo=type(exc).__name__, codigos=[])
            self._trazar(traza, arranque)
            raise
        resumen = resultado["resumen"]
        traza.update(
            resultado="ok", estado=resultado["estado"], nodos_creados=resumen["nodos_creados"],
            nodos_editados=resumen["nodos_editados"], filas_a_escribir=resumen["filas_a_escribir"],
            codigos=_unicos([aviso["codigo"] for aviso in resultado["avisos"]]),
        )
        self._trazar(traza, arranque)
        return resultado

    def _trazar(self, traza: dict[str, Any], arranque: float) -> None:
        traza["duracion_ms"] = round((self._reloj() - arranque) * 1000, 1)
        logger.info(json.dumps(traza, ensure_ascii=False, default=str))

    def _ejecutar(self, request: PresupuestoRequest, traza: dict[str, Any], arranque: float) -> dict[str, Any]:
        settings = self._settings
        exigir_tope_de_nodos(len(request.nodos), settings.sigrid_presupuesto_max_nodos)
        self._exigir_descomposicion_fuera_de_coste(request)
        self._exigir_llaves(request)
        cs = PresupuestoStatements(database=request.database)
        leer = self._lector(request)
        if not leer(cs.usuario(request.usu)):
            raise PresupuestoError("El usuario no existe en dbo.usu.", codigo="usuario_no_valido")
        obra = obra_unica(leer(cs.obra(request.empresa, request.cod_obra)))
        lectura = leer_todo(leer, cs, request, obra, self._pagina())
        plan = planificar(request.nodos, request.ambito, lectura, obra)
        exigir_tope_de_filas(plan.filas_a_escribir, settings.sigrid_presupuesto_max_filas_commit,
                             commit=request.commit)
        if not plan.cambia:
            return respuesta(request, obra, plan, estado="sin_cambios")
        if request.commit:
            return self._escribir(request, obra, lectura, cs, traza, arranque)
        return respuesta(request, obra, plan, estado="previsto")

    def _pagina(self) -> int:
        return min(PAGINA_ARBOL, int(self._settings.max_allowed_rows))

    # ------------------------------------------------------------------ #
    # Guardas sin leer la base (R5, R4)
    # ------------------------------------------------------------------ #
    @staticmethod
    def _exigir_descomposicion_fuera_de_coste(request: PresupuestoRequest) -> None:
        """R5 (D20 c): en COSTE la descomposicion es la planificacion de compras (F-031)."""
        if request.ambito == 3 and any(
                n.descomposicion is not None or n.cambios_descomposicion is not None for n in request.nodos):
            raise PresupuestoError(
                "En COSTE la descomposicion es la planificacion de compras: no se escribe por aqui.",
                codigo="descomposicion_de_coste_no_disponible",
            )

    def _exigir_llaves(self, request: PresupuestoRequest) -> None:
        """R4: con `commit`, todas las llaves y la base en la lista de escritura."""
        if not request.commit:
            return
        settings = self._settings
        if not (
            settings.sigrid_presupuesto_write_enabled
            and settings.sigrid_domain_write_enabled
            and settings.sql_server_write_username
            and settings.sql_server_write_password
        ):
            raise PresupuestoError(
                "Escritura del presupuesto desactivada: hacen falta SIGRID_PRESUPUESTO_WRITE_ENABLED, "
                "SIGRID_DOMAIN_WRITE_ENABLED y credenciales de escritura.",
                codigo="escritura_presupuesto_deshabilitada",
            )
        if request.database not in settings.allowed_write_databases:
            raise PresupuestoError(
                "La base no esta permitida para escritura (ALLOWED_WRITE_DATABASES).",
                codigo="base_de_datos_no_permitida",
            )

    # ------------------------------------------------------------------ #
    # Lecturas (credenciales de lectura)
    # ------------------------------------------------------------------ #
    def _lector(self, request: PresupuestoRequest) -> Lector:
        def leer(sentencia: tuple[str, list[Any]]) -> list[tuple[Any, ...]]:
            sql, params = sentencia
            _columnas, filas, truncado = self._repo.execute_read_query(
                SqlReadRequest.model_construct(
                    database=request.database, sql=sql, parameters=params,
                    max_rows=self._settings.max_allowed_rows,
                )
            )
            if truncado:
                raise ValueError("Una lectura llego truncada: no se registra.")
            return [tuple(fila) for fila in filas]

        return leer

    # ------------------------------------------------------------------ #
    # Transaccion (R32-R37)
    # ------------------------------------------------------------------ #
    def _escribir(
        self, request: PresupuestoRequest, obra: Obra, lectura: Lectura, cs: PresupuestoStatements,
        traza: dict[str, Any], arranque: float,
    ) -> dict[str, Any]:
        settings = self._settings
        timeout = settings.default_write_timeout_seconds
        instante = self._ahora_utc()
        # R34: el tope cuenta desde que llego la peticion, no desde la transaccion.
        limite = arranque + settings.sigrid_presupuesto_segundos

        def work(cursor_real: Any) -> dict[str, Any]:
            # Reentrante: el repositorio repite `work` entero ante una clave
            # duplicada. Cada intento relee con bloqueo, rehace el plan y escribe
            # desde cero; el repositorio lo llama con los applocks de la obra ya
            # tomados y hace el COMMIT al volver (ROLLBACK ante cualquier excepcion).
            cursor_real.connection.timeout = timeout
            cursor = _Contado(cursor_real, self._reloj, limite)
            arranque_trabajo = self._reloj()
            try:
                return self._trabajo(request, obra, lectura, cs, cursor, instante)
            finally:
                traza["duracion_trabajo_ms"] = round((self._reloj() - arranque_trabajo) * 1000, 1)
                traza["sentencias"] = cursor.sentencias

        inicio = self._reloj()
        try:
            resultado: dict[str, Any] = self._repo.run_in_write_transaction(
                database=request.database,
                timeout_seconds=timeout,
                applock_resources=applocks(obra.ide),
                applock_timeout_ms=settings.applock_timeout_ms,
                max_retries=settings.domain_write_max_retries,
                work=work,
            )
        except _SinCambios as sin_cambios:
            return sin_cambios.resultado
        except PresupuestoError:
            raise
        except Exception as exc:
            if _es_colision_de_clave(exc):
                raise PresupuestoError(
                    "Colision de clave repetida tras los reintentos: no se ha escrito nada. Reenvia la peticion.",
                    codigo="colision_de_clave",
                ) from exc
            if isinstance(exc, ValueError) and str(exc).startswith(PREFIJO_APPLOCK_DEL_REPOSITORIO):
                raise _bloqueo_no_disponible() from exc
            raise
        finally:
            # R38: del primer applock (lo toma el repositorio) al COMMIT o ROLLBACK.
            traza["duracion_transaccion_ms"] = round((self._reloj() - inicio) * 1000, 1)
        resultado["resumen"]["duracion_transaccion_ms"] = traza["duracion_transaccion_ms"]
        return resultado

    def _trabajo(
        self, request: PresupuestoRequest, obra: Obra, previa: Lectura, cs: PresupuestoStatements, cursor: Any,
        instante: datetime,
    ) -> dict[str, Any]:
        """Dentro de la transaccion, los pasos 1-8 de design §8 en su orden."""
        settings = self._settings

        def leer(sentencia: tuple[str, list[Any]]) -> list[tuple[Any, ...]]:
            cursor.execute(sentencia[0], *sentencia[1])
            return [tuple(fila) for fila in cursor.fetchall()]

        def bloquear(recurso: str) -> None:
            filas = leer(cs.applock(recurso, settings.applock_timeout_ms))
            codigo = filas[0][0] if filas else None
            if codigo is None or int(codigo) < 0:
                raise _bloqueo_no_disponible()

        def reservar(recurso: str, sql_max: str) -> int:
            bloquear(recurso)
            return int(leer((sql_max, []))[0][0])

        def ejecutar(bloques: Sequence[tuple[str, list[Any]]]) -> None:
            for sql, params in bloques:
                cursor.execute(sql, *params)

        # 1. Relectura con UPDLOCK, HOLDLOCK y plan rehecho (R32).
        lectura = leer_todo(leer, cs, request, obra, self._pagina(), bloqueo=True, ambitos=previa.ambitos,
                            naturalezas=previa.naturalezas)
        plan = planificar(request.nodos, request.ambito, lectura, obra)
        exigir_tope_de_filas(plan.filas_a_escribir, settings.sigrid_presupuesto_max_filas_commit, commit=True)
        if not plan.cambia:
            # R31: nada que escribir, ni `log`: ROLLBACK y `sin_cambios`.
            raise _SinCambios(respuesta(request, obra, plan, estado="sin_cambios"))
        escritura = _Escritura(plan=plan, obra=obra, ambito=request.ambito)

        # 2. Textos de los nodos existentes.
        ejecutar(en_bloques_update(cs, cs.EE_UPDATE_NODOS, escritura.nodos_editados(), [obra.ide]))
        # 3. Nodos nuevos, por niveles (R33).
        if plan.nuevos:
            escritura.reservar_nodos(reservar("SIGRID_IDE_obrparpar", cs.EE_MAX_OBRPARPAR))
            for nivel in escritura.nodos_nuevos_por_nivel():
                ejecutar(en_bloques_insert_obrparpar(cs, nivel))
        # 4. Filas existentes: solo lo que cambia.
        filtros = [obra.ide, request.ambito, FASE]
        ejecutar(en_bloques_update(cs, cs.EE_UPDATE_CANPRE, escritura.canpre(), filtros))
        ejecutar(en_bloques_update(cs, cs.EE_UPDATE_DES, escritura.des(), filtros))
        ejecutar(en_bloques_update(cs, cs.EE_BORRAR_MED, escritura.med_borrado(), filtros))
        # 5. Filas nuevas: la pedida y las vacias.
        if escritura.hay_filas_nuevas():
            escritura.reservar_filas(reservar("SIGRID_IDE_obrparpre", cs.EE_MAX_OBRPARPRE))
            ejecutar(en_bloques_insert_obrparpre(cs, escritura.filas_nuevas))
        # 6. `dncpro`: solo `can` (R27, R35).
        ejecutar(en_bloques_update(cs, cs.EE_UPDATE_COMPRAS, escritura.compras(), [obra.dncide]))
        # 7. El `log`, el ultimo (R36).
        fila_log = construir_log(emp=request.empresa, usu=request.usu, obra_cod=obra.cod, obra_res=obra.res,
                                 resumen=escritura.resumen_del_log(), referencia=request.referencia_externa,
                                 instante=instante)
        fila_log["ide"] = reservar("SIGRID_IDE_log", cs.EE_MAX_LOG) + 1
        cursor.execute(cs.EE_INSERT_LOG, *[fila_log[columna] for columna in LOG_COLUMNAS])
        # 8. Relectura antes del COMMIT (R37).
        escritura.releer(leer, cs, fila_log)
        return respuesta(request, obra, plan, estado="actualizado", ides=escritura.ides)


PREFIJO_APPLOCK_DEL_REPOSITORIO = "No se pudo obtener el bloqueo de aplicacion"


def applocks(obride: int) -> list[str]:
    """R32 (Fh19): los de la obra, que toma el repositorio al empezar. El de
    planificacion es el de F-026: las dos escrituras sobre una obra se excluyen."""
    return [f"SIGRID_PRESUP_{obride}", f"SIGRID_PLANIF_{obride}"]


def _bloqueo_no_disponible() -> PresupuestoError:
    return PresupuestoError(
        "Otra escritura tiene la obra o la tabla bloqueada: reintenta mas tarde.", codigo="bloqueo_no_disponible")


def _inesperadas() -> PresupuestoError:
    return PresupuestoError(
        "La relectura no coincide con lo escrito: se ha revertido todo.", codigo="filas_afectadas_inesperadas")


class _SinCambios(Exception):
    """Dentro de la transaccion no queda nada que escribir: se lanza para que el
    repositorio haga ROLLBACK y se recoge fuera con su respuesta."""

    def __init__(self, resultado: dict[str, Any]) -> None:
        super().__init__("sin_cambios")
        self.resultado = resultado


def _numero(valor: Any) -> Decimal:
    return decimal_de_sigrid(valor)


def _texto(valor: Any) -> Any:
    """Textos cortos releidos: sin espacios de cola (una columna `char` los rellena)."""
    return valor.rstrip() if isinstance(valor, str) else valor


def _normalizado(valor: Any) -> Any:
    """La fila del `log` releida, como F-026: textos sin cola y enteros como `int`."""
    if isinstance(valor, str):
        return valor.rstrip()
    if valor is None or isinstance(valor, bool):
        return valor
    return int(valor) if valor == int(valor) else valor


@dataclass
class _Escritura:
    """Las filas de cada paso de la transaccion a partir del plan, los `ide`
    reservados y lo que la relectura debe encontrar (R33, R37)."""

    plan: Plan
    obra: Obra
    ambito: int
    #: indice de la peticion -> `ide` del nodo creado.
    ides: dict[int, int] = field(default_factory=dict)
    filas_nuevas: list[dict[str, Any]] = field(default_factory=list)

    def nodos_editados(self) -> list[tuple[Any, ...]]:
        return [(e.ide, e.res or "", e.unimed or "", e.tex) for e in self.plan.ediciones.values()]

    def reservar_nodos(self, maximo: int) -> None:
        orden = [i for nivel in self.plan.niveles for i in nivel]
        self.ides = {indice: maximo + k for k, indice in enumerate(orden, start=1)}

    def _fila_de_nodo(self, indice: int) -> dict[str, Any]:
        nuevo = self.plan.nuevos[indice]
        padide = self.ides[nuevo.padre_indice] if nuevo.padre_indice is not None else int(nuevo.padre_ide or 0)
        fila = self.plan.filas.get(indice)
        return fila_obrparpar(nuevo, ide=self.ides[indice], padide=padide, obride=self.obra.ide,
                              haydes=fila.haydes if fila else 0)

    def nodos_nuevos_por_nivel(self) -> list[list[dict[str, Any]]]:
        return [[self._fila_de_nodo(i) for i in nivel] for nivel in self.plan.niveles]

    def _existentes(self) -> list[PlanFila]:
        return [f for f in self.plan.filas.values() if not f.nueva and f.cambia]

    def canpre(self) -> list[tuple[Any, ...]]:
        return [(f.ide, float(f.can), float(f.pre)) for f in self._existentes() if f.cambia_can or f.cambia_pre]

    def des(self) -> list[tuple[Any, ...]]:
        return [(f.ide, f.des, f.haydes) for f in self._existentes() if f.cambia_des]

    def med_borrado(self) -> list[tuple[Any, ...]]:
        return [(f.ide,) for f in self._existentes() if f.borrar_med]

    def compras(self) -> list[tuple[Any, ...]]:
        return [(ide, float(can)) for f in self._existentes() for ide, can in sorted(f.compras.items())]

    def _paride(self, fila: PlanFila) -> int:
        return fila.paride if fila.paride is not None else self.ides[fila.indice]

    def hay_filas_nuevas(self) -> bool:
        return any(f.nueva for f in self.plan.filas.values())

    def reservar_filas(self, maximo: int) -> None:
        """R13-R14: la fila pedida de cada partida que no la tenia y las vacias de
        cada partida nueva, con `ide` consecutivos."""
        filas: list[dict[str, Any]] = []
        for fila in self.plan.filas.values():
            if not fila.nueva:
                continue
            paride = self._paride(fila)
            filas.append({"obride": self.obra.ide, "paride": paride, "amb": self.ambito, "can": float(fila.can),
                          "pre": float(fila.pre), "des": fila.des, "haydes": fila.haydes})
            if fila.indice in self.plan.nuevos:
                filas += [{"obride": self.obra.ide, "paride": paride, "amb": amb, "can": 0.0, "pre": 0.0,
                           "des": None, "haydes": 0} for amb in self.plan.vacias]
        self.filas_nuevas = [{"ide": maximo + k, **fila} for k, fila in enumerate(filas, start=1)]

    def resumen_del_log(self) -> dict[str, int]:
        """R36: solo codigos y cifras."""
        cambian = [f for f in self.plan.filas.values() if f.cambia]
        return {"ambito": self.ambito, "creados": len(self.plan.nuevos), "editados": len(self.plan.ediciones),
                "filas": len(cambian), "compras": sum(len(f.compras) for f in cambian)}

    # --- R37 ---------------------------------------------------------------------
    def releer(self, leer: Lector, cs: PresupuestoStatements, fila_log: dict[str, Any]) -> None:
        """Nodos creados y editados, filas escritas (con `des` y `med`), `dncpro.can`
        y el `log`, campo a campo; sin fiarse de `rowcount`. Cualquier diferencia
        revierte con `filas_afectadas_inesperadas`."""
        self._releer_nodos(leer, cs)
        self._releer_filas(leer, cs)
        self._releer_compras(leer, cs)
        log = [tuple(_normalizado(v) for v in f) for f in leer(cs.releer_log(fila_log["ide"]))]
        if log != [tuple(_normalizado(fila_log[c]) for c in LOG_COLUMNAS)]:
            raise _inesperadas()

    def _releer_nodos(self, leer: Lector, cs: PresupuestoStatements) -> None:
        esperados: dict[int, dict[str, Any]] = {}
        for nivel in self.nodos_nuevos_por_nivel():
            for fila in nivel:
                esperados[fila["ide"]] = {c: v for c, v in fila.items() if c != "obride"}
        for edicion in self.plan.ediciones.values():
            esperados[edicion.ide] = {"res": edicion.res or "", "unimed": edicion.unimed or "", "tex": edicion.tex}
        releidos: dict[int, dict[str, Any]] = {}
        columnas = ("ide", "padide", "pos", "tip", "cod", "res", "unimed", "tex", "tipcos", "ctride", "caaide",
                    "haydes")
        for trozo in _trozos(list(esperados)):
            for f in leer(cs.releer_nodos(self.obra.ide, trozo)):
                releidos[int(f[0])] = dict(zip(columnas, f, strict=True))
        for ide, esperado in esperados.items():
            releido = releidos.get(ide)
            if releido is None or any(_comparable(c, releido[c]) != _comparable(c, v) for c, v in esperado.items()):
                raise _inesperadas()

    def _releer_filas(self, leer: Lector, cs: PresupuestoStatements) -> None:
        esperadas: dict[int, dict[str, Any]] = {}
        for fila in self._existentes():
            esperadas[int(fila.ide or 0)] = {"paride": fila.paride, "amb": self.ambito, "can": float(fila.can),
                                             "pre": float(fila.pre), "des": fila.des, "haydes": fila.haydes,
                                             **({"haymed": 0, "med": None} if fila.borrar_med else {})}
        for fila in self.filas_nuevas:
            esperadas[fila["ide"]] = {**{c: v for c, v in fila.items() if c not in ("ide", "obride")},
                                      "haymed": 0, "med": None}
        if not esperadas:
            return
        releidas: dict[int, dict[str, Any]] = {}
        columnas = ("ide", "paride", "amb", "can", "pre", "haymed", "med", "haydes", "des")
        parides = _unicos([v["paride"] for v in esperadas.values()])
        for trozo in _trozos(parides):
            for f in leer(cs.releer_filas(self.obra.ide, trozo)):
                releidas[int(f[0])] = dict(zip(columnas, f, strict=True))
        for ide, esperada in esperadas.items():
            releida = releidas.get(ide)
            if releida is None or any(_comparable(c, releida[c]) != _comparable(c, v) for c, v in esperada.items()):
                raise _inesperadas()

    def _releer_compras(self, leer: Lector, cs: PresupuestoStatements) -> None:
        esperadas = dict(self.compras())
        if not esperadas:
            return
        releidas: dict[int, Any] = {}
        for trozo in _trozos(list(esperadas)):
            releidas.update({int(f[0]): f[1] for f in leer(cs.releer_compras(self.obra.dncide, trozo))})
        if any(ide not in releidas or _numero(releidas[ide]) != _numero(can) for ide, can in esperadas.items()):
            raise _inesperadas()


#: R37: columnas numericas de cantidad o precio (se comparan como Sigrid las redondea).
_NUMERICAS = frozenset({"can", "pre"})
#: R37: textos largos, letra a letra.
_LARGOS = frozenset({"tex", "des"})


def _comparable(columna: str, valor: Any) -> Any:
    if columna in _NUMERICAS:
        return _numero(valor)
    if columna in _LARGOS or valor is None:
        return valor
    if isinstance(valor, str):
        return _texto(valor)
    return int(valor)


class _Contado:
    """El cursor de la transaccion: cuenta sentencias (R39) y mira el reloj antes
    de cada una (R34)."""

    def __init__(self, cursor: Any, reloj: Callable[[], float], limite: float) -> None:
        self._cursor = cursor
        self._reloj = reloj
        self._limite = limite
        self.sentencias = 0

    def execute(self, sql: str, *params: Any) -> Any:
        if self._reloj() > self._limite:
            raise PresupuestoError(
                "La peticion supera SIGRID_PRESUPUESTO_SEGUNDOS: se ha revertido todo.", codigo="tiempo_agotado")
        self.sentencias += 1
        return self._cursor.execute(sql, *params)

    def fetchall(self) -> Any:
        return self._cursor.fetchall()


def _es_colision_de_clave(exc: BaseException) -> bool:
    """`pyodbc.IntegrityError` sin importar `pyodbc` (como F-020 y F-026)."""
    return any(clase.__name__ == "IntegrityError" for clase in type(exc).__mro__)


__all__ = ["UpdatePresupuestoUseCase", "applocks", "leer_todo", "respuesta"]
