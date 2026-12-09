# application/use_cases/update_planificacion_use_case.py
"""
Caso de uso de `POST /api/sigrid/planificacion` (F-026): la planificacion
valorada de la fase 0 de una obra en un ambito (COSTE 3 o VENTA 7).

Orden de design §6: topes y llaves sin leer la base (R7, R5) → `usu` (R6) →
obra (R8) → bloqueo y fila del ambito (R9-R11b) → arbol y filas (LP4, LP5) →
partidas, capitulos, paquetes y totales, con todos los fallos juntos (R12, R14)
→ plan de cabecera de seis pasos (design §7, R11-R11g, R11e) → reparto, textos
y avisos (R13-R19) → diferencias (R20, R21) → previa o transaccion (R22-R25).

La app decide el reparto y las fechas; aqui se valida y se registra la mecanica
de Sigrid. Toda la aritmetica es de `planificacion_statements` (puro); aqui
solo se lee, se orquesta y se escribe. Nunca crea la planificacion (D4).
"""
from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from application.use_cases.planificacion_statements import (
    LOG_COLUMNAS,
    TIP_PARTIDA,
    Cabecera,
    Editada,
    Fila,
    Nodo,
    PlanCabecera,
    PlanificacionStatements,
    Resueltas,
    acumulados,
    avisos_de_reparto,
    construir_log,
    en_bloques_update,
    fallo_de_total,
    mes_de_posicion,
    plan_de_cabecera,
    referencia,
    resolver,
    texto_planif,
    tiene_reparto,
    total_de_partida,
    validar_cabecera,
)
from domain.models.planificacion_models import PlanificacionError, PlanificacionRequest
from domain.models.sql_models import SqlReadRequest

logger = logging.getLogger(__name__)

ENDPOINT = "sigrid/planificacion"
Lector = Callable[[tuple[str, list[Any]]], list[tuple[Any, ...]]]


def _ahora_utc() -> datetime:
    return datetime.now(timezone.utc)


def _unicos(valores: Sequence[Any]) -> list[Any]:
    return list(dict.fromkeys(valores))


@dataclass(frozen=True)
class _Obra:
    ide: int
    cod: str
    res: str | None
    blofaspla: int
    decp: int | None
    deci: int | None


@dataclass(frozen=True)
class Lectura:
    """Lo leido de la base para calcular: la cabecera, `blofaspla`, el arbol y
    las filas del ambito y fase 0 por `paride`."""

    blofaspla: int
    cabecera: Cabecera
    arbol: list[Nodo]
    filas: dict[int, Fila]


@dataclass
class Calculo:
    """Todo lo que se escribiria (pasos 1-6 de design §7 y R21)."""

    plan: PlanCabecera
    resueltas: Resueltas
    #: `obrparpre.ide` -> texto final, solo los que difieren del actual (R21).
    cambiadas: dict[int, str]
    textos: dict[int, str | None]
    avisos: list[dict[str, Any]]

    @property
    def cambia(self) -> bool:
        return self.plan.cambia or bool(self.cambiadas)


def calcular(request: PlanificacionRequest, lectura: Lectura, decp: int | None, deci: int | None) -> Calculo:
    """Puro: resuelve (R12, R14), planifica (design §7), convierte (R13-R19) y
    compara con lo actual (R21). Lanza `PlanificacionError` con los fallos."""
    resueltas = resolver(lectura.arbol, lectura.filas, request)
    fallos = list(resueltas.fallos)
    importe = request.unidad == "importe"
    totales: dict[int, Decimal | None] = {}
    for editada in resueltas.editadas:
        total = total_de_partida(editada.fila.can, editada.fila.pre, decp, deci) if importe else None
        totales[editada.paride] = total
        if total is not None:
            ref = {"lista": "partidas", "indice": editada.indice,
                   **referencia(request.partidas[editada.indice])}
            fallo = fallo_de_total(ref, editada.meses, total)
            if fallo is not None:
                fallos.append(fallo)
    if fallos:
        raise PlanificacionError(
            "Hay partidas, capitulos o paquetes que no se pueden planificar.",
            codigo="partidas_no_validas", details={"partidas": fallos},
        )
    actuales = {fila.ide: fila.planif for fila in lectura.filas.values()}
    cabecera_in = request.cabecera
    plan = plan_de_cabecera(
        lectura.cabecera,
        cabecera_in.inicio if cabecera_in else None,
        cabecera_in.fin if cabecera_in else None,
        [rango for editada in resueltas.editadas if (rango := _rango(editada)) is not None],
        [(p.indice, p.nuevo_inicio, [m.fila.ide for m in p.miembros]) for p in resueltas.paquetes],
        actuales,
        filas_editadas={editada.fila.ide for editada in resueltas.editadas},
    )
    textos: dict[int, str | None] = {**actuales, **plan.cadenas}
    avisos = list(plan.avisos)
    for editada in resueltas.editadas:
        total = totales[editada.paride]
        reparto = acumulados(editada.meses, request.unidad or "porcentaje", plan.periodos, plan.plafec, total)
        texto = texto_planif(reparto.acumulados, reparto.primera, reparto.ultima, plan.periodos, reparto.dentro)
        avisos += avisos_de_reparto(editada.paride, editada.meses, reparto, texto, plan.plafec,
                                    request.unidad or "porcentaje", total)
        textos[editada.fila.ide] = texto
    cambiadas = {ide: texto for ide, texto in textos.items() if texto != actuales[ide] and texto is not None}
    return Calculo(plan=plan, resueltas=resueltas, cambiadas=cambiadas, textos=textos, avisos=avisos)


def _rango(editada: Editada) -> tuple[int, int] | None:
    """R11: el primer y el ultimo mes con `valor` distinto de 0 de una editada."""
    meses = [mes.mes for mes in editada.meses if mes.valor != 0]
    return (min(meses), max(meses)) if meses else None


def respuesta(
    request: PlanificacionRequest, obra: _Obra, lectura: Lectura, calculo: Calculo, *, estado: str
) -> dict[str, Any]:
    """R26: la respuesta, igual en previa, `sin_cambios` y escritura."""
    plan, resueltas, textos = calculo.plan, calculo.resueltas, calculo.textos
    editadas = {e.fila.ide for e in resueltas.editadas}
    miembros = {m.fila.ide for p in resueltas.paquetes for m in p.miembros}
    # R20 (O3): solo partidas (`tip` 1); las filas de capitulo no cuentan.
    partidas = {nodo.ide for nodo in lectura.arbol if nodo.tip == TIP_PARTIDA}
    no_enviadas = [f for f in lectura.filas.values()
                   if f.paride in partidas and f.ide not in editadas and f.ide not in miembros]
    planes = {p.indice: p for p in plan.paquetes}
    committed = estado == "actualizado"
    return {
        "ok": True,
        "estado": estado,
        "committed": committed,
        "dry_run": not committed,
        "obra": {"cod": obra.cod, "ide": obra.ide},
        "ambito": request.ambito,
        "cabecera": {
            "acciones": plan.acciones, "plafec_anterior": plan.plafec_anterior,
            "periodos_anteriores": plan.periodos_anteriores, "plafec": plan.plafec, "periodos": plan.periodos,
            "movimiento": plan.movimiento,
        },
        "mes_inicial": plan.plafec // 100,
        "mes_final": mes_de_posicion(plan.periodos, plan.plafec),
        "partidas_enviadas": len(request.partidas),
        "partidas_cambiadas": sum(e.fila.ide in calculo.cambiadas for e in resueltas.editadas),
        "partidas_sin_cambios": sum(e.fila.ide not in calculo.cambiadas for e in resueltas.editadas),
        "filas_desplazadas": sum(ide not in editadas for ide in calculo.cambiadas),
        "partidas_no_enviadas": len(no_enviadas),
        "no_enviadas_con_reparto": sum(tiene_reparto(f.planif) for f in no_enviadas),
        "partidas": [
            {"partida": e.paride, "codigo": e.codigo, "cambia": e.fila.ide in calculo.cambiadas,
             "planif": textos[e.fila.ide]}
            for e in resueltas.editadas
        ],
        "paquetes": [
            {
                "indice": p.indice, "inicio_anterior": planes[p.indice].inicio_anterior,
                "inicio": planes[p.indice].inicio, "meses": planes[p.indice].meses,
                "partidas": [
                    {"partida": m.paride, "codigo": m.codigo, "cambia": m.fila.ide in calculo.cambiadas,
                     "editada": m.fila.ide in editadas, "planif": textos[m.fila.ide]}
                    for m in p.miembros
                ],
                "sin_fila": p.sin_fila,
            }
            for p in resueltas.paquetes
        ],
        "avisos": calculo.avisos,
    }


class UpdatePlanificacionUseCase:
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
    # Orquestacion y traza (R28)
    # ------------------------------------------------------------------ #
    def run(self, request: PlanificacionRequest) -> dict[str, Any]:
        """Una traza por peticion: obra, `usu`, ambito, unidad, cuantas partidas
        editadas y movidas, paquetes, acciones y meses de cabecera, `commit`,
        estado, codigos, filas, duraciones y sentencias. NUNCA valores, importes
        ni textos de `planif`."""
        arranque = self._reloj()
        traza: dict[str, Any] = {
            "endpoint": ENDPOINT, "database": request.database, "obra": request.cod_obra, "usu": request.usu,
            "ambito": request.ambito, "unidad": request.unidad, "commit": request.commit,
            "partidas_editadas": len(request.partidas), "paquetes": len(request.paquetes),
            "duracion_transaccion_ms": None, "duracion_trabajo_ms": None, "sentencias": None,
        }
        try:
            resultado = self._ejecutar(request, traza)
        except PlanificacionError as exc:
            traza.update(resultado="error", codigo=exc.codigo,
                         codigos=_unicos([f["codigo_fallo"] for f in exc.details.get("partidas", [])]))
            self._trazar(traza, arranque)
            raise
        except Exception as exc:
            # El tipo y no el mensaje: puede citar valores de la peticion.
            traza.update(resultado="excepcion", codigo=type(exc).__name__, codigos=[])
            self._trazar(traza, arranque)
            raise
        traza.update(
            resultado="ok", estado=resultado["estado"], partidas_cambiadas=resultado["partidas_cambiadas"],
            filas_desplazadas=resultado["filas_desplazadas"],
            codigos=_unicos([aviso["codigo"] for aviso in resultado["avisos"]]),
        )
        self._trazar(traza, arranque)
        return resultado

    def _trazar(self, traza: dict[str, Any], arranque: float) -> None:
        traza["duracion_ms"] = round((self._reloj() - arranque) * 1000, 1)
        logger.info(json.dumps(traza, ensure_ascii=False, default=str))

    def _ejecutar(self, request: PlanificacionRequest, traza: dict[str, Any]) -> dict[str, Any]:
        # 1. Topes y llaves, sin leer la base (R7, R5).
        self._comprobar_guardas(request)
        cs = PlanificacionStatements(database=request.database)
        leer = self._lector(request)
        # 2. `usu` (R6) y 3. obra (R8).
        if not leer(cs.usuario(request.usu)):
            raise PlanificacionError("El usuario no existe en dbo.usu.", codigo="usuario_no_valido")
        obra = self._obra(request, leer, cs)
        # 4. Bloqueo y fila del ambito (R9-R11b), 5. arbol y filas (LP4, LP5).
        lectura = leer_planificacion(leer, cs, obra.ide, request.ambito, obra.blofaspla)
        # 6-9. Partidas (R12, R14), plan (§7, R11e), reparto (R13-R19) y diferencias (R21).
        calculo = calcular(request, lectura, obra.decp, obra.deci)
        _trazar_plan(traza, calculo.plan)
        if not calculo.cambia:
            return respuesta(request, obra, lectura, calculo, estado="sin_cambios")
        if request.commit:
            return self._escribir(request, obra, lectura, calculo, cs, traza)
        return respuesta(request, obra, lectura, calculo, estado="previsto")

    # ------------------------------------------------------------------ #
    # Guardas sin leer la base (R7, R5)
    # ------------------------------------------------------------------ #
    def _comprobar_guardas(self, request: PlanificacionRequest) -> None:
        settings = self._settings
        tope = settings.sigrid_planificacion_max_partidas
        if request.partidas_nombradas > tope:
            raise PlanificacionError(
                f"La peticion nombra {request.partidas_nombradas} partidas y el tope es {tope}.",
                codigo="demasiadas_partidas",
            )
        if not request.commit:
            return
        if not (
            settings.sigrid_planificacion_write_enabled
            and settings.sigrid_domain_write_enabled
            and settings.sql_server_write_username
            and settings.sql_server_write_password
        ):
            raise PlanificacionError(
                "Escritura de la planificacion desactivada: hacen falta SIGRID_PLANIFICACION_WRITE_ENABLED, "
                "SIGRID_DOMAIN_WRITE_ENABLED y credenciales de escritura.",
                codigo="escritura_planificacion_deshabilitada",
            )
        if request.database not in settings.allowed_write_databases:
            raise PlanificacionError(
                "La base no esta permitida para escritura (ALLOWED_WRITE_DATABASES).",
                codigo="base_de_datos_no_permitida",
            )

    # ------------------------------------------------------------------ #
    # Lecturas (credenciales de lectura)
    # ------------------------------------------------------------------ #
    def _lector(self, request: PlanificacionRequest) -> Lector:
        def leer(sentencia: tuple[str, list[Any]]) -> list[tuple[Any, ...]]:
            sql, params = sentencia
            _columnas, filas, truncado = self._repo.execute_read_query(
                SqlReadRequest.model_construct(
                    database=request.database, sql=sql, parameters=params,
                    max_rows=self._settings.max_allowed_rows,
                )
            )
            if truncado:
                raise ValueError("Una lectura llego truncada: no se planifica.")
            return [tuple(fila) for fila in filas]

        return leer

    def _obra(self, request: PlanificacionRequest, leer: Lector, cs: PlanificacionStatements) -> _Obra:
        filas = leer(cs.obra(request.empresa, request.cod_obra))
        if len(filas) != 1:
            raise PlanificacionError(
                f"La obra no es una obra sin baja de la empresa ({len(filas)} coincidencias).",
                codigo="obra_no_encontrada",
            )
        ide, cod, res, blofaspla, decp, deci = filas[0]
        return _Obra(ide=int(ide), cod=str(cod).strip(), res=res, blofaspla=int(blofaspla or 0),
                     decp=decp, deci=deci)

    # ------------------------------------------------------------------ #
    # Transaccion (R22-R25)
    # ------------------------------------------------------------------ #
    def _escribir(
        self, request: PlanificacionRequest, obra: _Obra, lectura: Lectura, calculo: Calculo,
        cs: PlanificacionStatements, traza: dict[str, Any],
    ) -> dict[str, Any]:
        settings = self._settings
        timeout = settings.default_write_timeout_seconds
        instante = self._ahora_utc()

        def work(cursor_real: Any) -> dict[str, Any]:
            # Reentrante: el repositorio repite `work` entero ante una clave
            # duplicada del `log`. Cada intento relee, recalcula y escribe desde
            # cero; el repositorio lo llama con los applocks ya tomados y hace el
            # COMMIT al volver (ROLLBACK ante cualquier excepcion).
            cursor_real.connection.timeout = timeout
            cursor = _Contado(cursor_real)
            arranque_trabajo = self._reloj()
            try:
                return self._trabajo(request, obra, lectura, calculo, cs, cursor, instante)
            finally:
                traza["duracion_trabajo_ms"] = round((self._reloj() - arranque_trabajo) * 1000, 1)
                traza["sentencias"] = cursor.sentencias
                traza["sentencias_update"] = cursor.updates

        inicio = self._reloj()
        try:
            return self._repo.run_in_write_transaction(
                database=request.database,
                timeout_seconds=timeout,
                applock_resources=applocks(obra.ide),
                applock_timeout_ms=settings.applock_timeout_ms,
                max_retries=settings.domain_write_max_retries,
                work=work,
            )
        except _SinCambios as sin_cambios:
            return sin_cambios.resultado
        except Exception as exc:
            if _es_colision_de_clave(exc):
                raise PlanificacionError(
                    "Colision de clave repetida en dbo.log tras los reintentos: no se ha escrito nada. "
                    "Reenvia la peticion.",
                    codigo="colision_de_clave",
                ) from exc
            raise
        finally:
            # R28: del primer applock (lo toma el repositorio) al COMMIT o ROLLBACK.
            traza["duracion_transaccion_ms"] = round((self._reloj() - inicio) * 1000, 1)

    def _trabajo(
        self, request: PlanificacionRequest, obra: _Obra, previa: Lectura, calculo_previo: Calculo,
        cs: PlanificacionStatements, cursor: Any, instante: datetime,
    ) -> dict[str, Any]:
        """Dentro de la transaccion: EP1-EP2 (R22), recalculo, EP3-EP6 (R23-R24)
        y EP7 (R25), en ese orden (design §8)."""

        def leer(sentencia: tuple[str, list[Any]]) -> list[tuple[Any, ...]]:
            cursor.execute(sentencia[0], *sentencia[1])
            return [tuple(fila) for fila in cursor.fetchall()]

        amb = request.ambito
        # EP1-EP2: relectura con UPDLOCK, HOLDLOCK y R22.
        cabeceras = leer(cs.cabecera_bloqueada(obra.ide, amb))
        if len(cabeceras) != 1:
            raise _modificada()
        blofaspla, *fila_cabecera = cabeceras[0]
        cabecera = Cabecera(*(int(valor or 0) for valor in fila_cabecera))
        if (int(blofaspla or 0), cabecera) != (previa.blofaspla, previa.cabecera):
            raise _modificada()
        lectura = Lectura(blofaspla=previa.blofaspla, cabecera=cabecera, arbol=previa.arbol,
                          filas=filas_por_paride(leer(cs.filas_bloqueadas(obra.ide, amb))))
        _comprobar_r22(request, calculo_previo.resueltas, lectura.filas, obra)
        calculo = calcular(request, lectura, obra.decp, obra.deci)
        if _miembros(calculo.resueltas) != _miembros(calculo_previo.resueltas):
            raise _modificada()
        if not calculo.cambia:
            # R21: nada que escribir, ni `log`: ROLLBACK y `sin_cambios`.
            raise _SinCambios(respuesta(request, obra, lectura, calculo, estado="sin_cambios"))

        # EP3: la cabecera, solo si cambia.
        plan = calculo.plan
        if plan.cambia:
            sql, params = cs.actualizar_cabecera(ide=cabecera.ide, plafec=plan.plafec, planif=plan.periodos,
                                                 plafec_antes=cabecera.plafec, planif_antes=cabecera.planif)
            cursor.execute(sql, *params)
        # EP4: solo `planif`, por bloques de 1.000 filas.
        for sql, params in en_bloques_update(sorted(calculo.cambiadas.items()), obra.ide, amb):
            cursor.execute(sql, *params)
        # EP5-EP6: el `log`, con `MAX` + 1.
        fila_log = construir_log(emp=request.empresa, usu=request.usu, obra_cod=obra.cod, obra_res=obra.res,
                                 resumen=_resumen_del_log(request, calculo), instante=instante)
        fila_log["ide"] = int(leer(cs.max_log())[0][0])
        cursor.execute(*_aplanar(cs.insertar_log(fila_log)))
        # EP7: relectura letra a letra antes del COMMIT (R25).
        _releer(leer, cs, obra, amb, cabecera.ide, calculo, fila_log)
        return respuesta(request, obra, lectura, calculo, estado="actualizado")


class _SinCambios(Exception):
    """Dentro de la transaccion no queda nada que escribir: se lanza para que el
    repositorio haga ROLLBACK y se recoge fuera con su respuesta."""

    def __init__(self, resultado: dict[str, Any]) -> None:
        super().__init__("sin_cambios")
        self.resultado = resultado


def applocks(obride: int) -> list[str]:
    """R22 (D5 (a)): la obra y el `ide` del `log`, este el ultimo (como F-008/F-020)."""
    return [f"SIGRID_PLANIF_{obride}", "SIGRID_IDE_log"]


def _modificada() -> PlanificacionError:
    return PlanificacionError(
        "La planificacion cambio entre la previa y la escritura: vuelve a pedir la previa.",
        codigo="planificacion_modificada",
    )


def _miembros(resueltas: Resueltas) -> list[tuple[Any, ...]]:
    return [(p.indice, [m.fila.ide for m in p.miembros], p.sin_fila) for p in resueltas.paquetes] + [
        (e.indice, e.fila.ide) for e in resueltas.editadas]


def _comprobar_r22(request: PlanificacionRequest, previas: Resueltas, filas: dict[int, Fila], obra: _Obra) -> None:
    """R22: el `planif` de cada partida de un paquete y (con `importe`) el total
    de cada editada, como en la previa; y cada fila, la misma."""
    for paquete in previas.paquetes:
        for miembro in paquete.miembros:
            fila = filas.get(miembro.paride)
            if fila is None or (fila.ide, fila.planif) != (miembro.fila.ide, miembro.fila.planif):
                raise _modificada()
    for editada in previas.editadas:
        fila = filas.get(editada.paride)
        if fila is None or fila.ide != editada.fila.ide:
            raise _modificada()
        if request.unidad == "importe" and total_de_partida(fila.can, fila.pre, obra.decp, obra.deci) != (
            total_de_partida(editada.fila.can, editada.fila.pre, obra.decp, obra.deci)
        ):
            raise _modificada()


def _resumen_del_log(request: PlanificacionRequest, calculo: Calculo) -> dict[str, Any]:
    """R24: solo codigos y cifras."""
    plan = calculo.plan
    return {"ambito": request.ambito, "editadas": len(calculo.resueltas.editadas),
            "paquetes": sum(1 for p in plan.paquetes if p.meses), "movida": plan.movida,
            "adelantada": plan.adelantada, "alargada": plan.alargada}


def _aplanar(sentencia: tuple[str, list[Any]]) -> list[Any]:
    return [sentencia[0], *sentencia[1]]


#: R25: todas las columnas que se escriben, en el orden de `EP7_LOG` (= `LOG_COLUMNAS`).
_RELEIDAS_DEL_LOG = LOG_COLUMNAS


def _releer(
    leer: Lector, cs: PlanificacionStatements, obra: _Obra, amb: int, ide_cabecera: int, calculo: Calculo,
    fila_log: dict[str, Any],
) -> None:
    """R25: cabecera, cada fila escrita y el `log`, letra a letra; sin fiarse de
    `rowcount`. Cualquier diferencia revierte."""
    plan = calculo.plan
    cabecera = [(int(f[0] or 0), int(f[1] or 0)) for f in leer(cs.releer_cabecera(ide_cabecera))]
    releidas = {int(f[0]): f[1] for f in leer(cs.releer_filas(obra.ide, amb))}
    log = [tuple(_normalizado(valor) for valor in f) for f in leer(cs.releer_log(fila_log["ide"]))]
    esperado_log = [tuple(_normalizado(fila_log[columna]) for columna in _RELEIDAS_DEL_LOG)]
    if (
        cabecera != [(plan.plafec, plan.periodos)]
        or any(releidas.get(ide) != texto for ide, texto in calculo.cambiadas.items())
        or log != esperado_log
    ):
        raise PlanificacionError(
            "La relectura no coincide con lo escrito: se ha revertido todo.",
            codigo="filas_afectadas_inesperadas",
        )


def _normalizado(valor: Any) -> Any:
    """La fila del `log` releida: los textos sin espacios de cola (una columna
    `char` los rellena) y los numeros enteros como `int` (pueden llegar como
    `Decimal`); un numero no entero se deja tal cual, sin truncar, para que no
    se iguale a su entero (revision de escritura, H2). `planif` NO pasa por
    aqui: se compara letra a letra."""
    if isinstance(valor, str):
        return valor.rstrip()
    if valor is None or isinstance(valor, bool):
        return valor
    return int(valor) if valor == int(valor) else valor


class _Contado:
    """El cursor de la transaccion, contando sentencias y `UPDATE` (R28)."""

    def __init__(self, cursor: Any) -> None:
        self._cursor = cursor
        self.sentencias = 0
        self.updates = 0

    def execute(self, sql: str, *params: Any) -> Any:
        self.sentencias += 1
        self.updates += sql.startswith("UPDATE ")
        return self._cursor.execute(sql, *params)

    def fetchall(self) -> Any:
        return self._cursor.fetchall()


def _es_colision_de_clave(exc: BaseException) -> bool:
    """`pyodbc.IntegrityError` sin importar `pyodbc` (como F-006, F-008, F-009 y F-020)."""
    return any(clase.__name__ == "IntegrityError" for clase in type(exc).__mro__)


def _trazar_plan(traza: dict[str, Any], plan: PlanCabecera) -> None:
    """R28: acciones y meses de cabecera y cuantas partidas mueven los paquetes."""
    traza.update(
        acciones=plan.acciones, movida=plan.movida, adelantada=plan.adelantada, periodos=plan.periodos,
        partidas_movidas=sum(len(p.con_reparto) for p in plan.paquetes if p.meses),
    )


def leer_planificacion(leer: Lector, cs: PlanificacionStatements, obride: int, amb: int, blofaspla: int) -> Lectura:
    """R9-R11b (LP3) y el arbol y las filas del ambito y fase 0 (LP4, LP5)."""
    cabecera = validar_cabecera(blofaspla, leer(cs.fase(obride, amb)))
    arbol = [Nodo(ide=int(f[0]), padide=int(f[1] or 0), tip=int(f[2] or 0), cod=str(f[3] or ""))
             for f in leer(cs.arbol(obride))]
    return Lectura(blofaspla=blofaspla, cabecera=cabecera, arbol=arbol,
                   filas=filas_por_paride(leer(cs.filas(obride, amb))))


def filas_por_paride(filas: Sequence[Sequence[Any]]) -> dict[int, Fila]:
    return {int(f[1]): Fila(ide=int(f[0]), paride=int(f[1]), can=f[2], pre=f[3], planif=f[4]) for f in filas}


__all__ = ["Calculo", "Lectura", "UpdatePlanificacionUseCase", "applocks", "calcular", "respuesta"]
