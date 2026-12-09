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
    Cabecera,
    Editada,
    Fila,
    Nodo,
    PlanCabecera,
    PlanificacionStatements,
    Resueltas,
    acumulados,
    avisos_de_reparto,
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
    no_enviadas = [f for f in lectura.filas.values() if f.ide not in editadas and f.ide not in miembros]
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
            raise PlanificacionError(f"El usuario '{request.usu}' no existe en dbo.usu.", codigo="usuario_no_valido")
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
                f"La base '{request.database}' no esta permitida para escritura.",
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
                f"La obra '{request.cod_obra}' no es una obra sin baja de la empresa ({len(filas)}).",
                codigo="obra_no_encontrada",
            )
        ide, cod, res, blofaspla, decp, deci = filas[0]
        return _Obra(ide=int(ide), cod=str(cod).strip(), res=res, blofaspla=int(blofaspla or 0),
                     decp=decp, deci=deci)

    def _escribir(
        self, request: PlanificacionRequest, obra: _Obra, lectura: Lectura, calculo: Calculo,
        cs: PlanificacionStatements, traza: dict[str, Any],
    ) -> dict[str, Any]:
        raise NotImplementedError  # T14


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


__all__ = ["Calculo", "Lectura", "UpdatePlanificacionUseCase", "calcular", "respuesta"]
